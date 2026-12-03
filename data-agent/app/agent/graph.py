"""Agent 编排图（TDD §5.1 + §5.3，含 checkpointer，暂不含 explain 节点）。"""
from langgraph.graph import END, START, StateGraph

from app.agent.context import AgentContext
from app.agent.nodes import (
    add_extra_context, correct_sql, execute_sql, extract_keywords, filter_metric,
    filter_table, generate_explain, generate_sql, merge_retrieved_info, recall_column,
    recall_metric, recall_value, recommend_visualization, resolve_reference, validate_sql,
)
from app.agent.nodes.common import timed_node
from app.agent.state import AgentState

MAX_CORRECTIONS = 3

_NODES = {
    "resolve_reference": resolve_reference,
    "extract_keywords": extract_keywords,
    "recall_column": recall_column,
    "recall_value": recall_value,
    "recall_metric": recall_metric,
    "merge_retrieved_info": merge_retrieved_info,
    "filter_table": filter_table,
    "filter_metric": filter_metric,
    "add_extra_context": add_extra_context,
    "generate_sql": generate_sql,
    "validate_sql": validate_sql,
    "correct_sql": correct_sql,
    "execute_sql": execute_sql,
    "generate_explain": generate_explain,
    "recommend_visualization": recommend_visualization,
}


def route_after_validate(state: AgentState) -> str:
    """validate_sql 后的条件边：通过→执行，失败且未超限→校正，超限→终止。"""
    if state.get("validation_error") is None:
        return "execute_sql"
    if state.get("correction_count", 0) >= MAX_CORRECTIONS:
        return END
    return "correct_sql"


def route_on_error(state: AgentState) -> str:
    """节点置 error 后立即终止，否则进入校验。"""
    return END if state.get("error") else "validate_sql"


def route_after_execute(state: AgentState) -> str:
    """execute_sql 后的条件边：成功→解释+可视化，失败→终止。"""
    return END if state.get("error") else "generate_explain"


def build_graph(checkpointer=None):
    g = StateGraph(AgentState, context_schema=AgentContext)

    for name, fn in _NODES.items():
        g.add_node(name, timed_node(name)(fn))  # 节点耗时统计（NFR-OBS-002）

    g.add_edge(START, "resolve_reference")
    g.add_edge("resolve_reference", "extract_keywords")
    # 三路召回并行
    g.add_edge("extract_keywords", "recall_column")
    g.add_edge("extract_keywords", "recall_value")
    g.add_edge("extract_keywords", "recall_metric")

    g.add_edge("recall_column", "merge_retrieved_info")
    g.add_edge("recall_value", "merge_retrieved_info")
    g.add_edge("recall_metric", "merge_retrieved_info")
    # filter_table / filter_metric 并行
    g.add_edge("merge_retrieved_info", "filter_table")
    g.add_edge("merge_retrieved_info", "filter_metric")
    g.add_edge("filter_table", "add_extra_context")
    g.add_edge("filter_metric", "add_extra_context")
    # 生成 → 校验 → 条件分流（执行 | 校正循环）
    g.add_edge("add_extra_context", "generate_sql")
    g.add_conditional_edges("generate_sql", route_on_error, {"validate_sql": "validate_sql", END: END})
    
    g.add_conditional_edges(
        "validate_sql", route_after_validate,
        {"execute_sql": "execute_sql", "correct_sql": "correct_sql", END: END},
    )
    g.add_conditional_edges("correct_sql", route_on_error, {"validate_sql": "validate_sql", END: END})
    
    # 执行成功 → 解释 → 可视化推荐；失败 → 终止
    g.add_conditional_edges("execute_sql", route_after_execute, {"generate_explain": "generate_explain", END: END})
    g.add_edge("generate_explain", "recommend_visualization")
    g.add_edge("recommend_visualization", END)

    return g.compile(checkpointer=checkpointer)
