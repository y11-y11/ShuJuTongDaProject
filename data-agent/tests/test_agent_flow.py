"""阶段 5 单轮 Agent 闭环验证（用 mock LLM 跑通全链路，不依赖真实 LLM / Qdrant / ES）。"""
import asyncio

from app.agent import build_graph
from app.core.database import dw_engine
from app.retrievers import ColumnRetriever, MetricRetriever, ValueRetriever

FIXED_SQL = (
    "SELECT r.province, SUM(f.order_amount) AS sales "
    "FROM fact_order f "
    "JOIN dim_region r ON f.region_id = r.region_id "
    "JOIN dim_date d ON f.date_id = d.date_id "
    "WHERE r.region_name = '华东' AND d.year = 2025 "
    "GROUP BY r.province ORDER BY sales DESC LIMIT 3"
)


class MockLLM:
    """模拟 LLM：按提示词返回关键字 / SQL。"""

    async def ainvoke(self, messages):
        content = messages[-1].content
        if "关键字" in content:
            text = '["销售额", "华东", "省份"]'
        elif "解释" in content:
            text = "该查询按省份分组统计华东地区 2025 年的订单金额总和，并降序取前三名。"
        else:
            text = FIXED_SQL

        class _Resp:
            pass

        resp = _Resp()
        resp.content = text
        return resp


async def main() -> None:
    ctx = {
        "llm": MockLLM(),
        "column_retriever": ColumnRetriever(),
        "metric_retriever": MetricRetriever(),
        "value_retriever": ValueRetriever(),
        "dw_engine": dw_engine,
        "date_info": "2026-08-19",
        "db_info": "MySQL（data_agent_dw，只读）",
    }

    graph = build_graph()  # 无 checkpointer，单轮
    events: list[dict] = []
    final: dict = {}
    async for mode, payload in graph.astream(
        {"query": "去年华东区销售额前三的省份"}, context=ctx, stream_mode=["custom", "values"],
    ):
        if mode == "custom":
            events.append(payload)
        elif mode == "values":
            final = payload

    print("=== 事件流 ===")
    for e in events:
        print(f"  {e.get('type'):8} ->", {k: v for k, v in e.items() if k != "type"})

    print("=== 召回（中间状态）===")
    print("  columns:", [(c["column_name"], c["table_name"]) for c in final.get("retrieved_columns", [])])
    print("  tables:", [t["table_name"] for t in final.get("table_infos", [])])

    print("=== 执行结果 ===")
    print("  columns:", final.get("result_columns"))
    print("  rows:", final.get("result_rows"))
    print("  explain:", final.get("explain_text"))
    print("  viz:", final.get("viz"))
    print("  error:", final.get("error"), "| validation_error:", final.get("validation_error"))
    assert final.get("explain_text"), "应生成解释"
    assert final.get("viz", {}).get("chart_type") == "bar", "省份+销售额应推荐柱状图"


if __name__ == "__main__":
    asyncio.run(main())
