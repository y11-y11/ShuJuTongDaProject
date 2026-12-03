"""SQL 生成 / 校验 / 校正 / 执行节点。"""
import json
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import text

from app.agent.nodes.common import call_llm, emit_progress, emit_sql
from app.agent.prompts import CORRECT_SQL_PROMPT, GENERATE_SQL_PROMPT
from app.core.sql_security import validate_read_only


def _dump(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


def _jsonable(v):
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, bytes):
        return v.decode("utf-8", errors="replace")
    return v


async def _llm_or_error(runtime, prompt: str) -> str | None:
    """调用 LLM，失败返回 None（不向上抛，由节点置 error）。"""
    try:
        return await call_llm(runtime, prompt)
    except Exception:  # noqa: BLE001
        return None


async def generate_sql(state, runtime) -> dict:
    emit_progress(runtime, "generate_sql")
    if not state.get("table_infos"):
        return {"error": "无可用数据表（可能权限不足或无相关召回）"}
    extra = state.get("extra_context", {})
    query = state.get("resolved_query") or state.get("query", "")
    history = extra.get("history", [])
    history_text = "\n".join(f"- 问题：{h.get('query')}（SQL：{h.get('sql')}）" for h in history[-3:]) or "无"
    prompt = GENERATE_SQL_PROMPT.format(
        table_infos=_dump(state.get("table_infos", [])),
        metric_infos=_dump(state.get("metric_infos", [])),
        date_info=extra.get("date_info", ""),
        db_info=extra.get("db_info", ""),
        history=history_text,
        query=query,
    )
    sql = await _llm_or_error(runtime, prompt)
    if sql is None:
        return {"error": "SQL 生成失败（LLM 服务不可用）"}
    emit_sql(runtime, sql)
    return {"sql": sql}


async def validate_sql(state, runtime) -> dict:
    emit_progress(runtime, "validate_sql")
    sql = state.get("sql", "")
    err = validate_read_only(sql)
    if err is not None:
        return {"validation_error": err}
    err = await _explain_check(sql, runtime)
    return {"validation_error": err}


async def _explain_check(sql: str, runtime) -> str | None:
    """EXPLAIN 语法校验：提前暴露 GROUP BY 等语义错误，驱动 correct_sql 校正。"""
    engine = runtime.context.get("dw_engine")
    if engine is None:
        return None
    try:
        async with engine.connect() as conn:
            await conn.execute(text(f"EXPLAIN {sql}"))
        return None
    except Exception as e:  # noqa: BLE001
        return f"SQL 语法错误：{e}"


async def correct_sql(state, runtime) -> dict:
    emit_progress(runtime, "correct_sql")
    prompt = CORRECT_SQL_PROMPT.format(
        sql=state.get("sql", ""), error=state.get("validation_error", ""),
    )
    sql = await _llm_or_error(runtime, prompt)
    if sql is None:
        return {"error": "SQL 校正失败（LLM 服务不可用）"}
    emit_sql(runtime, sql)
    return {
        "sql": sql,
        "correction_count": state.get("correction_count", 0) + 1,
        "validation_error": None,  # 交由 validate_sql 重新校验
    }


async def execute_sql(state, runtime) -> dict:
    emit_progress(runtime, "execute_sql")
    sql = state.get("sql", "")
    err = validate_read_only(sql)  # 执行前再次只读校验（防御）
    if err is not None:
        return {"error": f"SQL 校验失败：{err}"}

    engine = runtime.context["dw_engine"]
    try:
        async with engine.connect() as conn:
            result = await conn.execute(text(sql))
            rows = result.fetchall()
            columns = list(result.keys())
    except Exception as e:  # noqa: BLE001 - 执行失败上报为结果错误
        return {"error": f"SQL 执行失败：{e}"}

    query = state.get("resolved_query") or state.get("query", "")
    return {
        "result_columns": columns,
        "result_rows": [[_jsonable(c) for c in row] for row in rows],
        "history": [{"query": query, "sql": sql}],  # 写回会话历史（供下轮指代消解/上下文）
    }
