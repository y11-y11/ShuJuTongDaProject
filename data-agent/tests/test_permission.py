"""阶段 9 数据权限验证：无权限的表/字段不进入生成 SQL 的提示词。"""
import asyncio

import asyncmy

from app.agent import build_graph
from app.core.database import dw_engine
from app.retrievers import ColumnRetriever, MetricRetriever, ValueRetriever

FIXED_SQL = "SELECT order_amount FROM fact_order"


class MockLLM:
    def __init__(self):
        self.generate_prompt = ""

    async def ainvoke(self, messages):
        content = messages[-1].content
        if "关键字" in content:
            text = '["省份", "金额"]'
        elif "解释" in content:
            text = "查询订单金额"
        else:  # generate_sql
            self.generate_prompt = content
            text = FIXED_SQL

        class _R:
            pass

        r = _R()
        r.content = text
        return r


async def _get_ids():
    conn = await asyncmy.connect(host="127.0.0.1", port=3306, user="root", password="root", database="data_agent_meta")
    cur = await conn.cursor()
    await cur.execute("SELECT table_name, id FROM table_info")
    tables = {r[0]: r[1] for r in await cur.fetchall()}
    conn.close()
    return tables


async def main() -> None:
    tables = await _get_ids()
    fact_order_id = tables["fact_order"]

    llm = MockLLM()
    ctx = {
        "llm": llm,
        "column_retriever": ColumnRetriever(),
        "metric_retriever": MetricRetriever(),
        "value_retriever": ValueRetriever(),
        "dw_engine": dw_engine,
        "date_info": "2026-08-20",
        "db_info": "MySQL（data_agent_dw，只读）",
        "user_role": "viewer",
        "accessible_tables": {fact_order_id},  # 仅授权 fact_order 表
        "accessible_columns": None,
    }

    graph = build_graph()
    final = await graph.ainvoke({"query": "省份金额"}, context=ctx)

    prompt = llm.generate_prompt
    print("=== 权限过滤结果 ===")
    print("table_infos:", [(t["table_name"], [c["column_name"] for c in t["columns"]]) for t in final.get("table_infos", [])])
    print("prompt 含 dim_region:", "dim_region" in prompt, "| 含 fact_order:", "fact_order" in prompt)

    # 关键断言：无权限的 dim_region 不出现在提示词/上下文
    assert "dim_region" not in prompt, "无权限的 dim_region 不应出现在提示词"
    table_names = {t["table_name"] for t in final.get("table_infos", [])}
    assert table_names == {"fact_order"}, f"过滤后应只剩 fact_order，实际 {table_names}"
    print("数据权限过滤测试通过")


if __name__ == "__main__":
    asyncio.run(main())
