"""召回合并 / 过滤 / 上下文补充节点。"""
from app.agent.nodes.common import emit_progress


def _dedup(items: list[dict], key: str) -> list[dict]:
    seen: set = set()
    out: list[dict] = []
    for it in items:
        k = it.get(key)
        if k and k not in seen:
            seen.add(k)
            out.append(it)
    return out


async def merge_retrieved_info(state, runtime) -> dict:
    emit_progress(runtime, "merge_retrieved_info")
    columns = _dedup(state.get("retrieved_columns", []), "column_id")
    values = _dedup(state.get("retrieved_values", []), "value")
    metrics = _dedup(state.get("retrieved_metrics", []), "metric_id")

    # 从取值回溯补充字段/表（BR-META-001）
    col_ids = {c["column_id"] for c in columns}
    for v in values:
        if v.get("column_id") and v["column_id"] not in col_ids:
            columns.append({
                "column_id": v["column_id"], "table_id": v.get("table_id"),
                "table_name": v.get("table_name"), "column_name": v.get("column_name"),
                "alias": None, "description": None, "score": v.get("score", 0.0),
            })
            col_ids.add(v["column_id"])

    return {"retrieved_columns": columns, "retrieved_values": values, "retrieved_metrics": metrics}


async def filter_table(state, runtime) -> dict:
    emit_progress(runtime, "filter_table")
    tables: dict[str, dict] = {}
    for c in state.get("retrieved_columns", []):
        tid = c.get("table_id")
        if not tid:
            continue
        t = tables.setdefault(tid, {"table_id": tid, "table_name": c.get("table_name"), "columns": []})
        t["columns"].append({
            "column_id": c.get("column_id"), "column_name": c.get("column_name"),
            "alias": c.get("alias"), "description": c.get("description"),
        })
    return {"table_infos": list(tables.values())}


async def filter_metric(state, runtime) -> dict:
    emit_progress(runtime, "filter_metric")
    return {"metric_infos": state.get("retrieved_metrics", [])}


def filter_tables_by_permission(table_infos: list[dict], accessible_tables: set | None, accessible_columns: set | None) -> list[dict]:
    """按角色权限过滤可用表/字段（BR-PERM-001）；accessible_* 为 None 表示不限（admin）。

    语义：表授权（resource_type=table）隐含该表全部字段可用；
    列授权（resource_type=column）为细粒度补充，可单独放行某字段（即使其表未整表授权）。
    """
    if accessible_tables is None and accessible_columns is None:
        return table_infos
    result = []
    for t in table_infos:
        tid = t.get("table_id")
        table_granted = accessible_tables is not None and tid in accessible_tables
        columns = t.get("columns", [])
        if not table_granted:
            # 非整表授权：仅保留显式授权的字段
            if accessible_columns is not None:
                columns = [c for c in columns if c.get("column_id") in accessible_columns]
            else:
                columns = []
        if not columns:
            continue
        item = dict(t)
        item["columns"] = columns
        result.append(item)
    return result


async def add_extra_context(state, runtime) -> dict:
    emit_progress(runtime, "add_extra_context")
    # 数据权限过滤：无权限的表/字段不会进入生成 SQL 的上下文（FR-PERM-001）
    table_infos = filter_tables_by_permission(
        state.get("table_infos", []),
        runtime.context.get("accessible_tables"),
        runtime.context.get("accessible_columns"),
    )
    return {
        "table_infos": table_infos,
        "extra_context": {
            "date_info": runtime.context.get("date_info", ""),
            "db_info": runtime.context.get("db_info", ""),
            "history": state.get("history", []),
        },
    }
