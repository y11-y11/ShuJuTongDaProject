"""SQL 可解释性与图表类型推荐节点（FR-EXPL / FR-VIZ）。"""
import json

from app.agent.nodes.common import call_llm, emit_progress
from app.agent.prompts import GENERATE_EXPLAIN_PROMPT

_TIME_KEYWORDS = ("date", "year", "quarter", "month", "day", "time", "时间", "日期", "年", "月", "季度", "周")


def _is_time_column(name: str) -> bool:
    n = str(name).lower()
    return any(k in n for k in _TIME_KEYWORDS)


def _is_numeric(rows: list[list]) -> bool:
    for r in rows:
        try:
            float(r[1])
        except (ValueError, TypeError, IndexError):
            return False
    return True


def _is_ratio(rows: list[list]) -> bool:
    values = []
    for r in rows:
        try:
            values.append(float(r[1]))
        except (ValueError, TypeError, IndexError):
            return False
    if not values:
        return False
    return all(0 <= v <= 1 for v in values) and 0.99 <= sum(values) <= 1.01


def recommend_chart_type(columns: list[str], rows: list[list]) -> dict:
    """按结果结构推荐图表类型（FR-VIZ-001）。"""
    if not rows or not columns:
        return {"chart_type": None, "reason": "无数据"}
    n = len(columns)
    if n == 1:
        return {"chart_type": "table", "reason": "单列结果"}
    if n == 2:
        dim = str(columns[0])
        if _is_time_column(dim):
            return {"chart_type": "line", "reason": "时间维度 + 度量"}
        if _is_ratio(rows):
            return {"chart_type": "pie", "reason": "占比数据"}
        if _is_numeric(rows):
            return {"chart_type": "bar", "reason": "单维分组 + 单度量"}
        return {"chart_type": "table", "reason": "明细数据"}
    return {"chart_type": "table", "reason": "多列明细"}


async def generate_explain(state, runtime) -> dict:
    emit_progress(runtime, "generate_explain")
    query = state.get("resolved_query") or state.get("query", "")
    sql = state.get("sql", "")
    columns = state.get("result_columns", [])
    rows = state.get("result_rows", [])
    prompt = GENERATE_EXPLAIN_PROMPT.format(
        query=query, sql=sql,
        columns=json.dumps(columns, ensure_ascii=False),
        rows=json.dumps(rows[:10], ensure_ascii=False),
    )
    try:
        text = await call_llm(runtime, prompt)
    except Exception:  # noqa: BLE001 - LLM 不可用时无解释
        text = ""
    runtime.stream_writer({"type": "explain", "text": text})
    return {"explain_text": text}


async def recommend_visualization(state, runtime) -> dict:
    emit_progress(runtime, "recommend_visualization")
    rec = recommend_chart_type(state.get("result_columns", []), state.get("result_rows", []))
    runtime.stream_writer({"type": "viz", **rec})
    return {"viz": rec}
