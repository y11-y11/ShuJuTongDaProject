"""Qdrant 向量库客户端封装（集合初始化 + 向量写入）。"""
from qdrant_client import AsyncQdrantClient
from qdrant_client.http import models

from app.core.config import settings


class QdrantStore:
    def __init__(self, host: str | None = None, port: int | None = None) -> None:
        self.client = AsyncQdrantClient(host=host or settings.qdrant.host, port=port or settings.qdrant.port)

    async def ensure_collection(self, name: str, vector_size: int) -> None:
        """集合不存在则创建（Cosine 距离）。"""
        collections = await self.client.get_collections()
        existing = {c.name for c in collections.collections}
        if name not in existing:
            await self.client.create_collection(
                collection_name=name,
                vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
            )

    async def upsert(self, name: str, ids: list[str], vectors: list[list[float]], payloads: list[dict]) -> None:
        points = [
            models.PointStruct(id=pid, vector=vec, payload=payload)
            for pid, vec, payload in zip(ids, vectors, payloads)
        ]
        await self.client.upsert(collection_name=name, points=points)

    async def search(self, name: str, query_vector: list[float], top_k: int = 10) -> list[dict]:
        """向量相似度检索，返回 payload + score 列表。"""
        result = await self.client.query_points(
            collection_name=name,
            query=query_vector,
            limit=top_k,
        )
        return [{**hit.payload, "score": hit.score} for hit in result.points]

    async def close(self) -> None:
        await self.client.close()
