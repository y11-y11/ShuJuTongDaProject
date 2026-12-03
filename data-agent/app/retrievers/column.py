"""字段召回（阶段 6：混合检索 = 向量 + 全文 + RRF + rerank）。"""
from sqlalchemy import or_, select

from app.clients.rerank import RerankClient
from app.core.database import async_session_factory
from app.models import ColumnInfo, TableInfo
from app.retrievers.fulltext import FulltextRetriever
from app.retrievers.hybrid import HybridRetriever
from app.retrievers.synonyms import expand_keywords
from app.retrievers.vector import VectorRetriever

COLUMN_COLLECTION = "data-agent-column"      # Qdrant 向量集合
COLUMN_FULLTEXT_INDEX = "data-agent-column"  # ES 全文索引


class ColumnRetriever:
    def __init__(self, hybrid: HybridRetriever | None = None) -> None:
        self.hybrid = hybrid or HybridRetriever(
            key="column_id",
            vector=VectorRetriever(collection=COLUMN_COLLECTION),
            fulltext=FulltextRetriever(index=COLUMN_FULLTEXT_INDEX, field="text"),
            reranker=RerankClient(),
            fallback=self._mysql_fallback,
        )

    async def retrieve(self, keywords: list[str], top_k: int = 10) -> list[dict]:
        text = " ".join(keywords).strip()
        if not text:
            return []
        return await self.hybrid.retrieve(text, keywords, top_k)

    async def _mysql_fallback(self, keywords: list[str], top_k: int) -> list[dict]:
        """向量/全文服务不可用时的 MySQL 关键字检索回退。

        采用表级召回：命中任意字段即返回该表全部字段，让 LLM 看到完整表结构
        （否则"销售额"匹配不到"订单金额"，生成 SQL 会缺字段）。
        """
        keywords = expand_keywords(keywords)
        conditions = []
        for kw in keywords:
            like = f"%{kw}%"
            conditions.append(or_(
                ColumnInfo.column_name.like(like),
                ColumnInfo.column_alias.like(like),
                ColumnInfo.description.like(like),
            ))
        if not conditions:
            return []
        async with async_session_factory() as session:
            table_ids = (
                await session.execute(select(ColumnInfo.table_id).where(or_(*conditions)).distinct())
            ).scalars().all()
            if table_ids:
                stmt = (
                    select(ColumnInfo, TableInfo)
                    .join(TableInfo, ColumnInfo.table_id == TableInfo.id)
                    .where(ColumnInfo.table_id.in_(table_ids))
                    .limit(max(top_k, 50))
                )
            else:
                # 关键字未命中：返回全部表字段，保证 LLM 有完整上下文（小规模元数据下可行）
                stmt = (
                    select(ColumnInfo, TableInfo)
                    .join(TableInfo, ColumnInfo.table_id == TableInfo.id)
                )
            result = await session.execute(stmt)
            rows = result.all()
        return [
            {
                "column_id": ci.id, "table_id": ti.id, "table_name": ti.table_name,
                "column_name": ci.column_name, "alias": ci.column_alias,
                "description": ci.description, "score": 0.0,
            }
            for ci, ti in rows
        ]
