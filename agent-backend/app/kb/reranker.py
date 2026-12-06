from __future__ import annotations

import httpx

from app.core.config import settings


class DashScopeReranker:
    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self.api_key = api_key or settings.dashscope_api_key
        self.model = model or settings.rerank_model
        self.url = (
            "https://dashscope.aliyuncs.com/api/v1/services/rerank/"
            "text-rerank/text-rerank"
        )

    def rerank(
        self, query: str, documents: list[str], top_n: int = 5
    ) -> list[tuple[int, float]]:
        if not documents:
            return []
        if not self.api_key:
            return [(index, 1.0 - index * 0.01) for index in range(min(top_n, len(documents)))]
        response = httpx.post(
            self.url,
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model,
                "input": {"query": query, "documents": documents},
                "parameters": {"return_documents": False, "top_n": top_n},
            },
            timeout=30,
        )
        if response.status_code >= 400:
            raise RuntimeError(
                f"Rerank 失败 {response.status_code}: {response.text[:300]}"
            )
        results = response.json().get("output", {}).get("results", [])
        return [
            (int(item["index"]), float(item.get("relevance_score", 0)))
            for item in results
        ]
