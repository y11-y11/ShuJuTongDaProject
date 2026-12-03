"""阶段 7 多轮对话验证（AsyncSqliteSaver checkpointer + mock LLM）。"""
import asyncio

import aiosqlite
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from app.agent import build_graph
from app.core.database import dw_engine
from app.retrievers import ColumnRetriever, MetricRetriever, ValueRetriever

FIXED_SQL = (
    "SELECT r.province, SUM(f.order_amount) AS sales FROM fact_order f "
    "JOIN dim_region r ON f.region_id = r.region_id WHERE r.region_name = '华东' "
    "GROUP BY r.province ORDER BY sales DESC LIMIT 3"
)


class MockLLM:
    def __init__(self):
        self.calls = []

    async def ainvoke(self, messages):
        content = messages[-1].content
        self.calls.append(content)
        if "指代消解" in content:
            text = "各季度销售额，只看华东地区"
        elif "关键字" in content:
            text = '["销售额", "省份"]'
        elif "修正" in content:
            text = FIXED_SQL
        else:
            text = FIXED_SQL

        class _R:
            pass

        r = _R()
        r.content = text
        return r


async def main() -> None:
    conn = await aiosqlite.connect(":memory:")
    saver = AsyncSqliteSaver(conn)
    await saver.setup()
    graph = build_graph(saver)

    llm = MockLLM()
    ctx = {
        "llm": llm,
        "column_retriever": ColumnRetriever(),
        "metric_retriever": MetricRetriever(),
        "value_retriever": ValueRetriever(),
        "dw_engine": dw_engine,
        "date_info": "2026-08-20",
        "db_info": "MySQL（data_agent_dw，只读）",
    }
    config = {"configurable": {"thread_id": "sess-1"}}

    # 第一轮
    f1 = await graph.ainvoke({"query": "各季度销售额"}, context=ctx, config=config)
    print("Turn1 history:", [(h["query"], h["sql"][:20]) for h in f1.get("history", [])])
    assert len(f1.get("history", [])) == 1

    # 第二轮（指代消解）
    f2 = await graph.ainvoke({"query": "只看华东"}, context=ctx, config=config)
    print("Turn2 resolved_query:", f2.get("resolved_query"))
    print("Turn2 history:", [(h["query"], h["sql"][:20]) for h in f2.get("history", [])])
    assert len(f2.get("history", [])) == 2
    assert "华东" in f2.get("resolved_query", "")

    ref_calls = [c for c in llm.calls if "指代消解" in c]
    print("指代消解调用次数:", len(ref_calls))
    assert len(ref_calls) == 1
    print("多轮对话测试通过")


if __name__ == "__main__":
    asyncio.run(main())
