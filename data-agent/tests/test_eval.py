"""阶段 10 评测体系验证（mock LLM 跑批量评测 + 指标统计）。"""
import asyncio

import aiosqlite  # noqa: F401 - 保持依赖显式
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver  # noqa: F401

from app.core.database import async_session_factory, dw_engine
from app.repositories.eval import EvalCaseRepository
from app.retrievers import ColumnRetriever, MetricRetriever, ValueRetriever
from app.services.eval import run_evaluation

# 固定 SQL（与"华东区销售额前三的省份"标准题一致）
FIXED_SQL = (
    "SELECT r.province, SUM(f.order_amount) AS sales FROM fact_order f "
    "JOIN dim_region r ON f.region_id = r.region_id WHERE r.region_name = '华东' "
    "GROUP BY r.province ORDER BY sales DESC LIMIT 3"
)


class MockLLM:
    async def ainvoke(self, messages):
        content = messages[-1].content
        if "关键字" in content:
            text = '["销售额", "省份", "订单金额"]'
        elif "解释" in content:
            text = "按省份统计华东销售额"
        else:
            text = FIXED_SQL

        class _R:
            pass

        r = _R()
        r.content = text
        return r


async def main() -> None:
    async with async_session_factory() as session:
        cases = await EvalCaseRepository(session).all()
    print(f"评测集：{len(cases)} 题")

    ctx = {
        "llm": MockLLM(),
        "column_retriever": ColumnRetriever(),
        "metric_retriever": MetricRetriever(),
        "value_retriever": ValueRetriever(),
        "dw_engine": dw_engine,
        "date_info": "2026-08-20",
        "db_info": "MySQL（data_agent_dw，只读）",
        "user_role": "admin",
        "accessible_tables": None,
        "accessible_columns": None,
    }

    result = await run_evaluation(cases, ctx)
    m = result["metrics"]
    print("=== 指标 ===")
    print("  准确率:", m["accuracy"])
    print("  召回命中率:", m["recall_hit_rate"])
    print("  执行成功率:", m["execution_success_rate"])
    print("  平均耗时(ms):", m["avg_duration_ms"])
    print("=== 明细 ===")
    for d in result["details"]:
        print(f"  [{'√' if d['accurate'] else '×'}] {d['query']} | 执行:{d['exec_success']} | 召回:{d['recall_hit']}")

    # 固定 SQL 对应第 1 题"华东区销售额前三的省份"，应准确
    assert m["accuracy"] >= 1 / len(cases), "至少第 1 题应命中"
    assert m["execution_success_rate"] == 1.0, "固定 SQL 可执行，执行成功率应为 1"
    assert m["recall_hit_rate"] > 0, "召回命中率应 > 0"
    print("评测体系测试通过")


if __name__ == "__main__":
    asyncio.run(main())
