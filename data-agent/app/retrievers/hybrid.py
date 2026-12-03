"""混合检索：向量 + 全文 → RRF 融合 → Rerank 精排（TDD §5.2）。"""
from app.retrievers.rrf import rrf_fusion


def entity_text(item: dict) -> str:
    """构造用于 rerank 的实体文本（name/alias/description）。"""
    parts = [item.get("alias"), item.get("description"), item.get("column_name") or item.get("name")]
    return " ".join(str(p) for p in parts if p)


class HybridRetriever:
    def __init__(self, key: str, vector, fulltext, reranker=None, fallback=None) -> None:
        self.key = key
        self.vector = vector
        self.fulltext = fulltext
        self.reranker = reranker
        self.fallback = fallback  # 可选 async 回退 callable(keywords, top_k) -> list[dict]

    async def retrieve(self, query_text: str, keywords: list[str], top_k: int = 10) -> list[dict]:
        try:
            return await self._do_retrieve(query_text, keywords, top_k)
        finally:
            await self._close(self.vector)
            await self._close(self.fulltext)

    async def _do_retrieve(self, query_text: str, keywords: list[str], top_k: int) -> list[dict]:
        vec: list[dict] = []
        full: list[dict] = []
        try:
            vec = await self.vector.search(query_text, top_k)
        except Exception:
            pass
        try:
            full = await self.fulltext.search(query_text, top_k)
        except Exception:
            pass

        if not vec and not full:
            if self.fallback is not None:
                return await self.fallback(keywords, top_k)
            return []

        fused = rrf_fusion([vec, full], key=self.key)

        if self.reranker is not None and fused:
            try:
                texts = [entity_text(x) for x in fused]
                ranked = await self.reranker.rerank(query_text, texts, top_k)
                fused = [fused[i] for i, _ in ranked if 0 <= i < len(fused)]
            except Exception:
                pass  # rerank 不可用，保留 RRF 顺序

        return fused[:top_k]

    @staticmethod
    async def _close(obj) -> None:
        if hasattr(obj, "close"):
            try:
                await obj.close()
            except Exception:
                pass
