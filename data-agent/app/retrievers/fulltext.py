"""全文检索（Elasticsearch）：独立 retriever（TDD §5.2）。"""
from app.clients.elasticsearch import ElasticsearchStore


class FulltextRetriever:
    def __init__(self, index: str, field: str = "value", store: ElasticsearchStore | None = None) -> None:
        self.index = index
        self.field = field
        self.store = store or ElasticsearchStore(index=index)

    async def search(self, query_text: str, top_k: int = 10) -> list[dict]:
        """ik 分词全文检索，返回 _source + score 列表。"""
        return await self.store.search(query_text, top_k, index=self.index, field=self.field)

    async def close(self) -> None:
        try:
            await self.store.close()
        except Exception:
            pass
