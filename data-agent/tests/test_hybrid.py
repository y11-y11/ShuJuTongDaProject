"""阶段 6 混合检索验证：RRF 融合 + HybridRetriever（mock 向量/全文/rerank）。"""
import asyncio

from app.retrievers.hybrid import HybridRetriever
from app.retrievers.rrf import rrf_fusion


class _V:
    def __init__(self, items): self._items = items
    async def search(self, q, k): return self._items


class _R:
    def __init__(self, order): self._order = order
    async def rerank(self, q, texts, n): return self._order


class _Bad:
    async def search(self, q, k): raise RuntimeError("down")


async def main() -> None:
    # RRF：两路都出现的实体排第一
    fused = rrf_fusion([[{"id": "a"}, {"id": "b"}], [{"id": "b"}, {"id": "c"}]], key="id")
    assert fused[0]["id"] == "b"

    # Hybrid：RRF 顺序 [c2, c1, c3]；rerank 后 [c1, c3, c2]
    h = HybridRetriever(
        key="column_id",
        vector=_V([{"column_id": "c1"}, {"column_id": "c2"}]),
        fulltext=_V([{"column_id": "c2"}, {"column_id": "c3"}]),
        reranker=_R([(1, 0.9), (2, 0.8), (0, 0.3)]),
    )
    assert [x["column_id"] for x in await h.retrieve("q", ["q"])] == ["c1", "c3", "c2"]

    # 无 reranker：保持 RRF 顺序
    h2 = HybridRetriever(
        key="column_id",
        vector=_V([{"column_id": "c1"}, {"column_id": "c2"}]),
        fulltext=_V([{"column_id": "c2"}, {"column_id": "c3"}]),
    )
    assert [x["column_id"] for x in await h2.retrieve("q", ["q"])] == ["c2", "c1", "c3"]

    # 全部失败 → fallback
    async def fb(kw, k): return [{"column_id": "fb1"}]
    h3 = HybridRetriever(key="column_id", vector=_Bad(), fulltext=_Bad(), fallback=fb)
    assert await h3.retrieve("x", ["x"]) == [{"column_id": "fb1"}]

    print("混合检索测试通过（RRF / rerank / fallback）")


if __name__ == "__main__":
    asyncio.run(main())
