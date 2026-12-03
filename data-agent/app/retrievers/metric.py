"""指标召回（阶段 6：混合检索 = 向量 + 全文 + RRF + rerank）。"""
from sqlalchemy import or_, select

from app.clients.rerank import RerankClient
from app.core.database import async_session_factory
from app.models import MetricInfo
from app.retrievers.fulltext import FulltextRetriever
from app.retrievers.hybrid import HybridRetriever
from app.retrievers.synonyms import expand_keywords
from app.retrievers.vector import VectorRetriever

METRIC_COLLECTION = "data-agent-metric"      # Qdrant 向量集合
METRIC_FULLTEXT_INDEX = "data-agent-metric"  # ES 全文索引


class MetricRetriever:
    def __init__(self, hybrid: HybridRetriever | None = None) -> None:
        self.hybrid = hybrid or HybridRetriever(
            key="metric_id",
            vector=VectorRetriever(collection=METRIC_COLLECTION),
            fulltext=FulltextRetriever(index=METRIC_FULLTEXT_INDEX, field="text"),
            reranker=RerankClient(),
            fallback=self._mysql_fallback,
        )

    async def retrieve(self, keywords: list[str], top_k: int = 10) -> list[dict]:
        text = " ".join(keywords).strip()
        if not text:
            return []
        return await self.hybrid.retrieve(text, keywords, top_k)

    async def _mysql_fallback(self, keywords: list[str], top_k: int) -> list[dict]:
        """向量/全文服务不可用时的 MySQL 关键字检索回退。"""
        keywords = expand_keywords(keywords)
        conditions = []
        for kw in keywords:
            like = f"%{kw}%"
            conditions.append(or_(
                MetricInfo.metric_name.like(like),
                MetricInfo.metric_alias.like(like),
                MetricInfo.description.like(like),
            ))
        if not conditions:
            return []
        async with async_session_factory() as session:
            result = await session.execute(
                select(MetricInfo).where(or_(*conditions)).limit(top_k)
            )
            rows = result.scalars().all()
        return [
            {
                "metric_id": mi.id, "name": mi.metric_name, "alias": mi.metric_alias,
                "description": mi.description, "calculation": mi.calculation, "score": 0.0,
            }
            for mi in rows
        ]
