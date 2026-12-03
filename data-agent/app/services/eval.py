"""评测体系：评测集管理 + 批量评测（FR-EVAL）。"""
import json
import time
import uuid
from datetime import date, datetime
from decimal import Decimal

from app.agent import build_graph
from app.agent.llm import get_llm
from app.core.config import settings
from app.core.database import dw_engine
from app.core.exceptions import NotFoundError, ValidationError
from app.models import EvalCase
from app.repositories.eval import EvalCaseRepository
from app.retrievers import ColumnRetriever, MetricRetriever, ValueRetriever
from app.schemas.eval import EvalCaseOut


def _jsonable(v):
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, bytes):
        return v.decode("utf-8", errors="replace")
    return v


def _normalize_value(v):
    v = _jsonable(v)
    if isinstance(v, float):
        return round(v, 4)
    return v


def _result_match(result_columns: list[str], result_rows: list[list], expected: dict | None) -> bool:
    """比较生成结果与预期结果（列名集合 + 行集合，忽略顺序，浮点取整）。"""
    if expected is None:
        return True
    exp_cols = expected.get("columns", [])
    exp_rows = expected.get("rows", [])
    if set(result_columns) != set(exp_cols):
        return False
    actual = sorted(json.dumps(dict(zip(result_columns, [_normalize_value(v) for v in row])), sort_keys=True) for row in result_rows)
    exp = sorted(json.dumps(dict(zip(exp_cols, [_normalize_value(v) for v in row])), sort_keys=True) for row in exp_rows)
    return actual == exp


def build_eval_context() -> dict:
    """评测运行上下文：以 admin（无权限过滤）跑 Agent，隔离线上会话。"""
    return {
        "llm": get_llm(),
        "column_retriever": ColumnRetriever(),
        "metric_retriever": MetricRetriever(),
        "value_retriever": ValueRetriever(),
        "dw_engine": dw_engine,
        "date_info": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "db_info": f"MySQL（{settings.db_dw.database}，只读）",
        "user_role": "admin",
        "accessible_tables": None,
        "accessible_columns": None,
    }


async def _evaluate_case(case: EvalCase, graph, ctx: dict) -> dict:
    start = time.perf_counter()
    try:
        final = await graph.ainvoke(
            {"query": case.query_text},
            context=ctx,
            config={"configurable": {"thread_id": uuid.uuid4().hex}},
        )
        error = final.get("error") or final.get("validation_error")
        duration_ms = int((time.perf_counter() - start) * 1000)

        result_columns = final.get("result_columns")
        result_rows = final.get("result_rows") or []
        exec_success = result_columns is not None and not error
        accurate = exec_success and _result_match(result_columns, result_rows, case.expected_result)

        key_columns = (case.expected_result or {}).get("key_columns", [])
        retrieved_names = {c.get("column_name") for c in final.get("retrieved_columns", [])}
        recall_hit = len(set(key_columns) & retrieved_names) / len(key_columns) if key_columns else 1.0

        return {
            "case_id": case.id, "query": case.query_text,
            "exec_success": exec_success, "accurate": accurate,
            "recall_hit": round(recall_hit, 4), "duration_ms": duration_ms,
            "generated_sql": final.get("sql"), "error": error,
        }
    except Exception as e:  # noqa: BLE001
        return {
            "case_id": case.id, "query": case.query_text,
            "exec_success": False, "accurate": False, "recall_hit": 0.0,
            "duration_ms": int((time.perf_counter() - start) * 1000),
            "generated_sql": None, "error": str(e),
        }


async def run_evaluation(cases: list[EvalCase], ctx: dict | None = None) -> dict:
    """批量运行 Agent，统计准确率/召回命中率/执行成功率/平均耗时。"""
    graph = build_graph()  # 无 checkpointer，隔离线上会话状态（BR-EVAL-001）
    if ctx is None:
        ctx = build_eval_context()
    details = [await _evaluate_case(case, graph, ctx) for case in cases]

    total = len(details)
    if total == 0:
        return {"metrics": {}, "total": 0, "details": []}
    metrics = {
        "accuracy": round(sum(1 for d in details if d["accurate"]) / total, 4),
        "recall_hit_rate": round(sum(d["recall_hit"] for d in details) / total, 4),
        "execution_success_rate": round(sum(1 for d in details if d["exec_success"]) / total, 4),
        "avg_duration_ms": round(sum(d["duration_ms"] for d in details) / total, 2),
    }
    return {"metrics": metrics, "total": total, "details": details}


class EvalService:
    def __init__(self, session) -> None:
        self.session = session
        self.repo = EvalCaseRepository(session)

    async def list(self, page: int, page_size: int) -> dict:
        items, total = await self.repo.list(page, page_size)
        return {
            "items": [EvalCaseOut.model_validate(c).model_dump(mode="json") for c in items],
            "total": total, "page": page, "page_size": page_size,
        }

    async def add(self, query_text: str, expected_sql: str | None, expected_result: dict | None) -> dict:
        case = await self.repo.add(query_text, expected_sql, expected_result)
        await self.session.commit()
        return EvalCaseOut.model_validate(case).model_dump(mode="json")

    async def import_cases(self, items: list) -> int:
        for it in items:
            await self.repo.add(it.query_text, it.expected_sql, it.expected_result)
        await self.session.commit()
        return len(items)

    async def delete(self, case_id: str) -> None:
        if not await self.repo.delete(case_id):
            raise NotFoundError("评测样本不存在")

    async def run(self) -> dict:
        cases = await self.repo.all()
        if not cases:
            raise ValidationError("评测集为空，请先导入标准题")
        return await run_evaluation(cases)
