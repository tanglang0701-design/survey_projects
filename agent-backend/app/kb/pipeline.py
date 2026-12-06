from __future__ import annotations

import asyncio
import hashlib
import re
from typing import Any

import frontmatter
from langchain_core.documents import Document
from langchain_milvus import BM25BuiltInFunction, Milvus
from pymilvus import DataType
from sqlalchemy.dialects.postgresql import insert

from app.core.config import settings
from app.core.db import AsyncSessionLocal
from app.kb.embeddings import DashScopeEmbeddings
from app.kb.reranker import DashScopeReranker
from app.models import KBDocument, KBDocumentStatus

HEADING_RE = re.compile(r"^(#{1,3})\s+(.+?)\s*$", re.MULTILINE)
PRODUCT_AREA_BY_SLUG = {
    "create": "survey",
    "survey-edit": "survey",
    "answer": "survey",
    "publish-share": "survey",
    "webpage": "webpage",
    "stats-export": "report",
    "ai-points": "billing",
    "account": "account",
    "glossary": "general",
    "index": "general",
    "faq": "general",
    "agent": "general",
}
METADATA_SCHEMA = {
    "doc_slug": {"dtype": DataType.VARCHAR, "kwargs": {"max_length": 64}},
    "title": {"dtype": DataType.VARCHAR, "kwargs": {"max_length": 256}},
    "heading_path": {"dtype": DataType.VARCHAR, "kwargs": {"max_length": 512}},
    "parent_content": {"dtype": DataType.VARCHAR, "kwargs": {"max_length": 65535}},
    "source_url": {"dtype": DataType.VARCHAR, "kwargs": {"max_length": 512}},
    "doc_type": {"dtype": DataType.VARCHAR, "kwargs": {"max_length": 32}},
    "product_area": {"dtype": DataType.VARCHAR, "kwargs": {"max_length": 32}},
    "audience": {"dtype": DataType.VARCHAR, "kwargs": {"max_length": 16}},
    "locale": {"dtype": DataType.VARCHAR, "kwargs": {"max_length": 16}},
    "version": {"dtype": DataType.VARCHAR, "kwargs": {"max_length": 32}},
    "tags": {
        "dtype": DataType.ARRAY,
        "kwargs": {
            "element_type": DataType.VARCHAR,
            "max_capacity": 18,
            "max_length": 64,
        },
    },
    "is_active": {"dtype": DataType.BOOL},
    "content_hash": {"dtype": DataType.VARCHAR, "kwargs": {"max_length": 64}},
    "chunk_index": {"dtype": DataType.INT64},
}
INDEX_PARAMS = [
    {
        "index_type": "HNSW",
        "metric_type": "COSINE",
        "params": {"M": 16, "efConstruction": 200},
    },
    {
        "index_type": "SPARSE_INVERTED_INDEX",
        "metric_type": "BM25",
        "params": {},
    },
]
SEARCH_PARAMS = [
    {"metric_type": "COSINE", "params": {"ef": 64}},
    {"metric_type": "BM25", "params": {}},
]


def _split_sections(body: str) -> list[tuple[str, str]]:
    matches = list(HEADING_RE.finditer(body))
    if not matches:
        return [("", body.strip())]
    sections: list[tuple[str, str]] = []
    for index, match in enumerate(matches):
        level = len(match.group(1))
        if level == 1:
            continue
        title = match.group(2).strip()
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        content = body[start:end].strip()
        if content:
            sections.append((title, content))
    return sections or [("", body.strip())]


def _split_children(text: str, limit: int = 380) -> list[str]:
    paragraphs = [item.strip() for item in re.split(r"\n{2,}", text) if item.strip()]
    chunks: list[str] = []
    buffer = ""
    for paragraph in paragraphs:
        if len(paragraph) > limit and not buffer:
            for start in range(0, len(paragraph), limit - 40):
                chunks.append(paragraph[start : start + limit])
            continue
        if len(buffer) + len(paragraph) + 1 <= limit:
            buffer = f"{buffer}\n\n{paragraph}".strip()
        else:
            if buffer:
                chunks.append(buffer)
            buffer = paragraph
    if buffer:
        chunks.append(buffer)
    return chunks


def load_documents() -> list[tuple[str, dict[str, Any], str, str, str]]:
    root = settings.help_content_dir
    if not root.exists():
        return []
    result = []
    for path in sorted(root.glob("*.md")):
        post = frontmatter.loads(path.read_text(encoding="utf-8"))
        meta = dict(post.metadata or {})
        slug = str(meta.get("slug") or path.stem)
        title = str(meta.get("title") or slug)
        body = post.content
        content_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
        result.append((slug, meta, title, body, content_hash))
    return result


def _normalize_tags(meta: dict[str, Any]) -> list[str]:
    tags = meta.get("tags") or meta.get("keywords") or []
    if isinstance(tags, str):
        tags = [item.strip() for item in re.split(r"[,，]", tags) if item.strip()]
    return [str(item)[:64] for item in tags][:18]


def build_chunks(
    slug: str, meta: dict[str, Any], title: str, body: str, content_hash: str
) -> list[Document]:
    product_area = str(
        meta.get("product_area") or PRODUCT_AREA_BY_SLUG.get(slug, "general")
    )
    tags = meta.get("tags") or meta.get("keywords") or []
    if isinstance(tags, str):
        tags = [item.strip() for item in re.split(r"[,，]", tags) if item.strip()]
    tags = [str(item)[:64] for item in tags][:18]
    base_meta = {
        "doc_slug": slug,
        "title": title,
        "doc_type": str(meta.get("doc_type") or "help"),
        "product_area": product_area,
        "audience": str(meta.get("audience") or "all"),
        "locale": str(meta.get("locale") or "zh-CN"),
        "version": str(meta.get("version") or ""),
        "tags": tags,
        "is_active": True,
        "content_hash": content_hash,
    }
    documents: list[Document] = []
    chunk_index = 0
    for section_title, section_text in _split_sections(body):
        heading_path = f"{title} > {section_title}" if section_title else title
        parent_content = section_text[:16000]
        for child in _split_children(section_text):
            text = f"{heading_path}\n\n{child}"
            documents.append(
                Document(
                    page_content=text,
                    metadata={
                        **base_meta,
                        "heading_path": heading_path,
                        "parent_content": parent_content,
                        "source_url": f"{settings.main_site_url.rstrip('/')}/help/{slug}",
                        "chunk_index": chunk_index,
                    },
                )
            )
            chunk_index += 1
    return documents


class RAGService:
    def __init__(self) -> None:
        self._store: Milvus | None = None
        self._reranker = DashScopeReranker()

    def _create_store(self, drop_old: bool = False) -> Milvus:
        return Milvus(
            embedding_function=DashScopeEmbeddings(),
            collection_name=settings.milvus_collection,
            builtin_function=BM25BuiltInFunction(
                analyzer_params={"type": "chinese"}
            ),
            vector_field=["dense", "sparse"],
            connection_args={
                "uri": settings.milvus_uri,
                "token": settings.milvus_token,
                "db_name": settings.milvus_db,
            },
            metadata_schema=METADATA_SCHEMA,
            index_params=INDEX_PARAMS,
            search_params=SEARCH_PARAMS,
            auto_id=True,
            drop_old=drop_old,
        )

    def store(self, drop_old: bool = False) -> Milvus:
        if self._store is None or drop_old:
            self._store = self._create_store(drop_old=drop_old)
        return self._store

    async def reindex(self, force: bool = False) -> dict[str, Any]:
        docs = load_documents()
        if not docs:
            return {"indexed": 0, "documents": 0, "note": "help content not found"}
        # 本期 11 篇小文档，直接全量重建；后续再改为增量 + alias。
        store = await asyncio.to_thread(self.store, True)
        all_docs: list[Document] = []
        async with AsyncSessionLocal() as db:
            for slug, meta, title, body, content_hash in docs:
                chunks = build_chunks(slug, meta, title, body, content_hash)
                all_docs.extend(chunks)
                stmt = (
                    insert(KBDocument)
                    .values(
                        slug=slug,
                        title=title,
                        doc_type=str(meta.get("doc_type") or "help"),
                        product_area=str(
                            meta.get("product_area")
                            or PRODUCT_AREA_BY_SLUG.get(slug, "general")
                        ),
                        audience=str(meta.get("audience") or "all"),
                        locale=str(meta.get("locale") or "zh-CN"),
                        version=str(meta.get("version") or ""),
                        tags=_normalize_tags(meta),
                        content_hash=content_hash,
                        chunk_count=len(chunks),
                        status=KBDocumentStatus.indexed.value,
                    )
                    .on_conflict_do_update(
                        index_elements=["slug"],
                        set_={
                            "title": title,
                            "content_hash": content_hash,
                            "chunk_count": len(chunks),
                            "status": KBDocumentStatus.indexed.value,
                        },
                    )
                )
                await db.execute(stmt)
            await db.commit()
        if all_docs:
            await asyncio.to_thread(store.add_documents, all_docs)
        return {"indexed": len(all_docs), "documents": len(docs)}

    def _filter_expr(self, scope: str) -> str:
        expr = "is_active == true"
        if scope and scope != "all":
            expr += f' && (product_area == "{scope}" || ARRAY_CONTAINS(tags, "{scope}"))'
        return expr

    def _search_sync(
        self, query: str, top_k: int, scope: str
    ) -> list[Document]:
        store = self.store()
        docs = store.similarity_search(
            query,
            k=max(top_k * 4, 20),
            fetch_k=max(top_k * 8, 40),
            expr=self._filter_expr(scope),
            ranker_type="rrf",
            ranker_params={"k": 60},
        )
        if len(docs) < 3 and scope != "all":
            docs = store.similarity_search(
                query,
                k=max(top_k * 4, 20),
                fetch_k=max(top_k * 8, 40),
                expr="is_active == true",
                ranker_type="rrf",
                ranker_params={"k": 60},
            )
        return docs

    async def search(
        self, query: str, top_k: int = 5, scope: str = "all"
    ) -> dict[str, Any]:
        try:
            docs = await asyncio.to_thread(self._search_sync, query, top_k, scope)
        except Exception:
            # SSH 隧道/SDK 连接可能已经失效；重建一次再试。
            self._store = None
            docs = await asyncio.to_thread(self._search_sync, query, top_k, scope)
        if not docs:
            return {"query": query, "scope": scope, "items": [], "note": "未命中"}
        texts = [doc.page_content for doc in docs]
        ranked = await asyncio.to_thread(self._reranker.rerank, query, texts, top_k)
        items = []
        for index, score in ranked:
            if index >= len(docs):
                continue
            doc = docs[index]
            items.append(
                {
                    "content": doc.page_content,
                    "parent_content": doc.metadata.get("parent_content", ""),
                    "title": doc.metadata.get("title"),
                    "heading_path": doc.metadata.get("heading_path"),
                    "source_url": doc.metadata.get("source_url"),
                    "product_area": doc.metadata.get("product_area"),
                    "score": score,
                }
            )
        return {"query": query, "scope": scope, "items": items}


rag_service = RAGService()
