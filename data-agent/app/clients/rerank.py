"""Rerank 服务客户端（独立 HTTP 服务，OpenAI 兼容 /v1/rerank）。

不在应用内做本地 CPU 推理，重排序统一走外部 Rerank 服务（bge-reranker）。
"""
import httpx

from app.core.config import settings
from app.core.exceptions import ServiceError


class RerankClient:
    def __init__(self, base_url: str | None = None, model: str | None = None) -> None:
        self.base_url = (base_url or f"http://{settings.rerank.host}:{settings.rerank.port}").rstrip("/")
        self.model = model or settings.rerank.model

    async def rerank(self, query: str, texts: list[str], top_n: int | None = None) -> list[tuple[int, float]]:
        """重排序，返回 (原始下标, 相关性分数) 列表，按分数降序。"""
        if not texts:
            return []
        payload: dict = {"model": self.model, "query": query, "documents": texts}
        if top_n is not None:
            payload["top_n"] = top_n
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                resp = await client.post(f"{self.base_url}/v1/rerank", json=payload)
                resp.raise_for_status()
                results = resp.json()["results"]
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as e:
            raise ServiceError(f"Rerank 服务调用失败：{e}")
        ranked = sorted(results, key=lambda x: -x.get("relevance_score", 0.0))
        return [(r["index"], r.get("relevance_score", 0.0)) for r in ranked]
