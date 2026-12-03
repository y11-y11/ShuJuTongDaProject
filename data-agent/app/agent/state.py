"""Agent State 定义（TypedDict），贯穿编排全流程（TDD §5）。"""
from operator import add
from typing import Annotated, TypedDict


class AgentState(TypedDict, total=False):
    # 输入 / 指代消解
    query: str                    # 原始问题（本轮输入）
    resolved_query: str           # 指代消解后的完整问题
    history: Annotated[list[dict], add]  # 会话历史 [{query, sql}]，多轮累积
    # 关键字抽取
    keywords: list[str]
    # 三路召回（并行）
    retrieved_columns: list[dict]
    retrieved_values: list[dict]
    retrieved_metrics: list[dict]
    # 过滤后
    table_infos: list[dict]
    metric_infos: list[dict]
    # 补充上下文（日期 / 数据库 / 会话历史）
    extra_context: dict
    # SQL 生成与校验
    sql: str
    validation_error: str | None
    correction_count: int
    # 执行结果
    result_columns: list[str]
    result_rows: list[list]
    # 可解释性与可视化（阶段 8）
    explain_text: str
    viz: dict
    # 错误
    error: str | None
