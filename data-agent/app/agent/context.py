"""Agent Runtime Context 定义（TypedDict），承载跨节点依赖（TDD §4）。"""
from typing import Any, TypedDict


class AgentContext(TypedDict, total=False):
    llm: Any               # LLM 实例（OpenAI 兼容）
    column_retriever: Any  # 字段召回
    metric_retriever: Any  # 指标召回
    value_retriever: Any   # 取值召回
    dw_engine: Any         # 数仓只读引擎（execute_sql 使用）
    date_info: str         # 当前时间信息
    db_info: str           # 数据库环境信息（dw 只读库）
    user_role: str         # 当前用户角色（数据权限过滤）
    accessible_tables: set[str] | None   # 可访问表 id 集合；None 表示不限（admin）
    accessible_columns: set[str] | None  # 可访问字段 id 集合；None 表示不限（admin）
