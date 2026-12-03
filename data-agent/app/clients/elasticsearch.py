"""Elasticsearch 客户端封装（ik 分词全文索引）。"""
from elasticsearch import AsyncElasticsearch

from app.core.config import settings

VALUE_MAPPINGS = {
    "properties": {
        "value": {"type": "text", "analyzer": "ik_max_word", "search_analyzer": "ik_smart"},
        "column_id": {"type": "keyword"},
        "column_name": {"type": "keyword"},
        "table_id": {"type": "keyword"},
        "table_name": {"type": "keyword"},
        "db_name": {"type": "keyword"},
    }
}

TEXT_MAPPINGS = {
    "properties": {
        "text": {"type": "text", "analyzer": "ik_max_word", "search_analyzer": "ik_smart"},
    }
}


class ElasticsearchStore:
    def __init__(self, host: str | None = None, port: int | None = None, index: str | None = None) -> None:
        self.client = AsyncElasticsearch(f"http://{host or settings.es.host}:{port or settings.es.port}")
        self.index = index or settings.es.index_name

    async def ensure_index(self, index: str | None = None, mappings: dict | None = None) -> None:
        """索引不存在则创建；value 用 VALUE_MAPPINGS，字段/指标全文用 TEXT_MAPPINGS。"""
        idx = index or self.index
        if await self.client.indices.exists(index=idx):
            return
        await self.client.indices.create(
            index=idx,
            settings={"number_of_shards": 1, "number_of_replicas": 0},
            mappings=mappings or VALUE_MAPPINGS,
        )

    async def index_docs(self, docs: list[dict], index: str | None = None) -> None:
        """批量写入；docs 每项含 _id（幂等键）与 _source。"""
        if not docs:
            return
        idx = index or self.index
        operations = []
        for d in docs:
            operations.append({"index": {"_index": idx, "_id": d["_id"]}})
            operations.append(d["_source"])
        await self.client.bulk(operations=operations, refresh=True)

    async def search(self, query_text: str, top_k: int = 10, index: str | None = None, field: str = "value") -> list[dict]:
        """全文检索（ik 分词），返回 _source + score 列表。"""
        idx = index or self.index
        resp = await self.client.search(
            index=idx,
            query={"match": {field: query_text}},
            size=top_k,
        )
        return [{**hit["_source"], "score": hit["_score"]} for hit in resp["hits"]["hits"]]

    async def close(self) -> None:
        await self.client.close()
