"""向量检索（Qdrant）：独立 retriever（TDD §5.2）。"""
from app.clients.embedding import EmbeddingClient
from app.clients.qdrant import QdrantStore


class VectorRetriever:
    def __init__(self, collection: str, embedder: EmbeddingClient | None = None, store: QdrantStore | None = None) -> None:
        self.collection = collection
        self.embedder = embedder or EmbeddingClient()
        self.store = store or QdrantStore()

    async def search(self, query_text: str, top_k: int = 10) -> list[dict]:
        """文本向量化后做相似度检索，返回 payload + score 列表。"""
        vectors = await self.embedder.embed([query_text])
        return await self.store.search(self.collection, vectors[0], top_k)

    async def close(self) -> None:
        try:
            await self.store.close()
        except Exception:
            pass
