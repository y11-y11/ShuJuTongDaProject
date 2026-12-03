"""Embedding 服务客户端（独立 HTTP 服务，OpenAI 兼容 /v1/embeddings）。

不在应用内做本地 CPU 推理，向量化统一走外部 Embedding 服务（bge-m3）。
"""
import httpx

from app.core.config import settings
from app.core.exceptions import ServiceError


class EmbeddingClient:
    def __init__(self, base_url: str | None = None, model: str | None = None) -> None:
        self.base_url = (base_url or f"http://{settings.embedding.host}:{settings.embedding.port}").rstrip("/")
        self.model = model or settings.embedding.model

    async def embed(self, texts: list[str]) -> list[list[float]]:
        """批量向量化，返回与输入顺序一致的向量列表。"""
        if not texts:
            return []
        try:
            async with httpx.AsyncClient(timeout=120) as client:
                resp = await client.post(
                    f"{self.base_url}/v1/embeddings",
                    json={"model": self.model, "input": texts},
                )
                resp.raise_for_status()
                data = resp.json()["data"]
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as e:
            raise ServiceError(f"Embedding 服务调用失败：{e}")
        # OpenAI 兼容接口按 index 返回，排序保证顺序一致
        return [item["embedding"] for item in sorted(data, key=lambda x: x["index"])]
