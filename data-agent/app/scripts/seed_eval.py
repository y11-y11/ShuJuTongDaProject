"""评测集种子：生成标准题（问题 → 标准 SQL → 预期结果），对应 TDD §14.2 make eval。

预期结果由标准 SQL 在 dw 库上实际执行得到，与 Agent 生成结果对比。
用法：python -m app.scripts.seed_eval
"""
import asyncio
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import delete, text

from app.core.database import async_session_factory, dw_engine
from app.models import EvalCase

# (问题, 标准 SQL, 关键字段——用于召回命中率)
STANDARD_CASES = [
    (
        "华东区销售额前三的省份",
        "SELECT r.province, SUM(f.order_amount) AS sales FROM fact_order f JOIN dim_region r ON f.region_id = r.region_id WHERE r.region_name = '华东' GROUP BY r.province ORDER BY sales DESC LIMIT 3",
        ["province", "order_amount"],
    ),
    (
        "2025年总销售额",
        "SELECT SUM(f.order_amount) AS total FROM fact_order f JOIN dim_date d ON f.date_id = d.date_id WHERE d.year = 2025",
        ["order_amount", "year"],
    ),
    (
        "订单总笔数",
        "SELECT COUNT(*) AS cnt FROM fact_order",
        ["order_id"],
    ),
    (
        "客单价（平均订单金额）",
        "SELECT AVG(order_amount) AS avg_amount FROM fact_order",
        ["order_amount"],
    ),
    (
        "广东的订单总金额",
        "SELECT SUM(f.order_amount) AS total FROM fact_order f JOIN dim_region r ON f.region_id = r.region_id WHERE r.province = '广东'",
        ["province", "order_amount"],
    ),
    (
        "2025年各季度销售额",
        "SELECT d.quarter, SUM(f.order_amount) AS sales FROM fact_order f JOIN dim_date d ON f.date_id = d.date_id WHERE d.year = 2025 GROUP BY d.quarter ORDER BY d.quarter",
        ["quarter", "order_amount"],
    ),
    (
        "各会员等级的客户数",
        "SELECT member_level, COUNT(*) AS cnt FROM dim_customer GROUP BY member_level",
        ["member_level", "customer_id"],
    ),
    (
        "上海2025年的订单金额",
        "SELECT SUM(f.order_amount) AS total FROM fact_order f JOIN dim_region r ON f.region_id = r.region_id JOIN dim_date d ON f.date_id = d.date_id WHERE r.province = '上海' AND d.year = 2025",
        ["province", "order_amount", "year"],
    ),
]


def _jsonable(v):
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, bytes):
        return v.decode("utf-8", errors="replace")
    return v


async def main() -> None:
    cases = []
    async with dw_engine.connect() as conn:
        for query, sql, key_columns in STANDARD_CASES:
            result = await conn.execute(text(sql))
            rows = result.fetchall()
            columns = list(result.keys())
            cases.append({
                "query_text": query,
                "expected_sql": sql,
                "expected_result": {
                    "columns": columns,
                    "rows": [[_jsonable(c) for c in row] for row in rows],
                    "key_columns": key_columns,
                },
            })

    async with async_session_factory() as session:
        await session.execute(delete(EvalCase))
        for c in cases:
            session.add(EvalCase(query_text=c["query_text"], expected_sql=c["expected_sql"], expected_result=c["expected_result"]))
        await session.commit()
    print(f"评测集就绪：{len(cases)} 题")


if __name__ == "__main__":
    asyncio.run(main())
