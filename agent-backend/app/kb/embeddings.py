from __future__ import annotations

from typing import Any

import httpx
from langchain_core.embeddings import Embeddings

from app.core.config import settings


class DashScopeEmbeddings(Embeddings):
    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str | None = None,
        dimensions: int | None = None,
        batch_size: int = 10,
    ) -> None:
        self.api_key = api_key or settings.dashscope_api_key
        self.model = model or settings.embedding_model
        self.dimensions = dimensions or settings.embedding_dim
        self.batch_size = batch_size
        self.url = (
            "https://dashscope.aliyuncs.com/compatible-mode/v1/embeddings"
        )

    def _embed(self, texts: list[str]) -> list[list[float]]:
        if not self.api_key:
            raise RuntimeError("DASHSCOPE_API_KEY 未配置")
        result: list[list[float]] = []
        with httpx.Client(timeout=60) as client:
            for start in range(0, len(texts), self.batch_size):
                batch = texts[start : start + self.batch_size]
                response = client.post(
                    self.url,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "input": batch,
                        "dimensions": self.dimensions,
                        "encoding_format": "float",
                    },
                )
                if response.status_code >= 400:
                    raise RuntimeError(
                        f"Embedding 失败 {response.status_code}: {response.text[:300]}"
                    )
                payload: dict[str, Any] = response.json()
                data = sorted(payload["data"], key=lambda item: item["index"])
                result.extend([item["embedding"] for item in data])
        return result

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._embed(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text])[0]
