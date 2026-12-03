"""数仓测试数据生成（对应 TDD §14.2 make seed）。

创建 data_agent_dw 库 + 5 张表（dim_region / dim_customer / dim_product / dim_date / fact_order），
写入维度与订单事实数据，供阶段 5 单轮 Agent 的 execute_sql 使用。

用法：python -m app.scripts.seed_dw
"""
import asyncio

import asyncmy

from app.core.config import settings

HOST = settings.db_dw.host
PORT = settings.db_dw.port
USER = settings.db_dw.user
PASSWORD = settings.db_dw.password
DB = settings.db_dw.database

DDL = [
    """CREATE TABLE IF NOT EXISTS dim_region (
        region_id BIGINT PRIMARY KEY,
        province VARCHAR(64),
        region_name VARCHAR(64),
        country VARCHAR(64)
    )""",
    """CREATE TABLE IF NOT EXISTS dim_customer (
        customer_id BIGINT PRIMARY KEY,
        customer_name VARCHAR(128),
        gender VARCHAR(16),
        member_level VARCHAR(64)
    )""",
    """CREATE TABLE IF NOT EXISTS dim_product (
        product_id BIGINT PRIMARY KEY,
        product_name VARCHAR(128),
        category VARCHAR(64),
        brand VARCHAR(64)
    )""",
    """CREATE TABLE IF NOT EXISTS dim_date (
        date_id BIGINT PRIMARY KEY,
        year INT,
        quarter INT,
        month INT,
        day INT
    )""",
    """CREATE TABLE IF NOT EXISTS fact_order (
        order_id BIGINT PRIMARY KEY,
        customer_id BIGINT,
        product_id BIGINT,
        date_id BIGINT,
        region_id BIGINT,
        order_quantity INT,
        order_amount DECIMAL(12,2)
    )""",
]

REGIONS = [
    (1, "上海", "华东", "中国"),
    (2, "江苏", "华东", "中国"),
    (3, "浙江", "华东", "中国"),
    (4, "广东", "华南", "中国"),
    (5, "北京", "华北", "中国"),
    (6, "四川", "西南", "中国"),
]

DATES = [
    (20250101, 2025, 1, 1, 1), (20250201, 2025, 1, 2, 1),
    (20250301, 2025, 1, 3, 1), (20250401, 2025, 2, 4, 1),
    (20260101, 2026, 1, 1, 1), (20260201, 2026, 1, 2, 1),
]

CUSTOMERS = [
    (1, "张三", "男", "金卡会员"),
    (2, "李四", "女", "银卡会员"),
    (3, "王五", "男", "普通会员"),
]

PRODUCTS = [
    (1, "智能手机", "手机", "华为"),
    (2, "笔记本电脑", "电脑", "联想"),
    (3, "蓝牙耳机", "数码", "小米"),
]

# (order_id, customer_id, product_id, date_id, region_id, quantity, amount)
ORDERS = [
    (1, 1, 1, 20250101, 1, 2, 12000.00),
    (2, 2, 2, 20250101, 2, 1, 8500.00),
    (3, 3, 3, 20250201, 3, 3, 900.00),
    (4, 1, 2, 20250201, 1, 1, 7600.00),
    (5, 2, 1, 20250301, 2, 2, 11800.00),
    (6, 3, 2, 20250301, 4, 1, 8200.00),
    (7, 1, 3, 20250401, 3, 5, 1500.00),
    (8, 2, 1, 20250401, 5, 1, 6400.00),
    (9, 3, 1, 20260101, 1, 1, 6300.00),
    (10, 1, 2, 20260101, 2, 1, 7900.00),
    (11, 2, 3, 20260201, 6, 2, 600.00),
    (12, 3, 2, 20260201, 3, 1, 8100.00),
]


async def main() -> None:
    conn = await asyncmy.connect(host=HOST, port=PORT, user=USER, password=PASSWORD)
    cur = await conn.cursor()
    await cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB} DEFAULT CHARACTER SET utf8mb4")
    await cur.execute(f"USE {DB}")
    for ddl in DDL:
        await cur.execute(ddl)
    await cur.execute("DELETE FROM fact_order")
    await cur.execute("DELETE FROM dim_date")
    await cur.execute("DELETE FROM dim_region")
    await cur.execute("DELETE FROM dim_product")
    await cur.execute("DELETE FROM dim_customer")
    await cur.executemany("INSERT INTO dim_region VALUES (%s,%s,%s,%s)", REGIONS)
    await cur.executemany("INSERT INTO dim_date VALUES (%s,%s,%s,%s,%s)", DATES)
    await cur.executemany("INSERT INTO dim_customer VALUES (%s,%s,%s,%s)", CUSTOMERS)
    await cur.executemany("INSERT INTO dim_product VALUES (%s,%s,%s,%s)", PRODUCTS)
    await cur.executemany("INSERT INTO fact_order VALUES (%s,%s,%s,%s,%s,%s,%s)", ORDERS)
    await conn.commit()
    await cur.execute("SELECT COUNT(*) FROM fact_order")
    n = (await cur.fetchone())[0]
    print(f"dw 数据就绪：fact_order {n} 条")
    conn.close()


if __name__ == "__main__":
    asyncio.run(main())
