"""问答接口：POST /query，SSE 流式返回（FR-QA-001），带 session_id 时多轮。"""
import json
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from loguru import logger

from app.agent import get_graph
from app.agent.llm import get_llm
from app.api.dependencies import get_current_user
from app.core.config import settings
from app.core.database import async_session_factory, dw_engine
from app.core.langfuse import get_langfuse_handler
from app.models import User
from app.repositories.conversation import ConversationRepository
from app.repositories.history import QueryHistoryRepository
from app.repositories.permission import PermissionRepository
from app.retrievers import ColumnRetriever, MetricRetriever, ValueRetriever
from app.schemas import QueryRequest

router = APIRouter(prefix="/query", tags=["问答"])


async def _build_context(user: User) -> dict:
    """构建 Agent Runtime Context（依赖注入，TDD §4），含数据权限。"""
    accessible_tables: set[str] | None = None
    accessible_columns: set[str] | None = None
    if user.role != "admin":
        async with async_session_factory() as session:
            repo = PermissionRepository(session)
            accessible_tables = await repo.get_role_table_ids(user.role)
            accessible_columns = await repo.get_role_column_ids(user.role)
    return {
        "llm": get_llm(),
        "column_retriever": ColumnRetriever(),
        "metric_retriever": MetricRetriever(),
        "value_retriever": ValueRetriever(),
        "dw_engine": dw_engine,
        "date_info": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "db_info": f"MySQL（{settings.db_dw.database}，只读）",
        "user_role": user.role,
        "accessible_tables": accessible_tables,
        "accessible_columns": accessible_columns,
        "langfuse_handler": get_langfuse_handler(),
    }


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


async def _record_query(
    user_id: str, session_id: str | None, query: str,
    final_state: dict, status: str, duration_ms: int,
) -> None:
    """落库查询历史与消息（NFR-STAB-003：失败不影响主流程）。"""
    try:
        preview = {
            "columns": final_state.get("result_columns") or [],
            "rows": (final_state.get("result_rows") or [])[:50],
        }
        sql = final_state.get("sql")
        async with async_session_factory() as session:
            await QueryHistoryRepository(session).create(
                user_id=user_id, session_id=session_id, query_text=query,
                generated_sql=sql, result_preview=preview,
                explain_text=final_state.get("explain_text"), status=status, duration_ms=duration_ms,
            )
            if session_id:
                conv_repo = ConversationRepository(session)
                if await conv_repo.get_by_id_and_user(session_id, user_id) is not None:
                    await conv_repo.add_message(session_id, user_id, "user", query_text=query)
                    await conv_repo.add_message(session_id, user_id, "assistant", generated_sql=sql, result_preview=preview)
            await session.commit()
    except Exception as e:  # noqa: BLE001
        logger.warning(f"查询历史落库失败：{e}")


@router.post("")
async def query(req: QueryRequest, current_user: User = Depends(get_current_user)):
    """自然语言问答，SSE 推送 progress / sql / result / error 事件；带 session_id 时多轮。"""
    initial = {"query": req.query}
    thread_id = req.session_id or uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}

    async def event_stream():
        graph = get_graph()
        if graph is None:
            yield _sse({"type": "error", "message": "服务未就绪，请稍后重试"})
            return

        final_state: dict = {}
        start = datetime.now()
        try:
            async for mode, payload in graph.astream(
                initial, context=await _build_context(current_user), config=config, stream_mode=["custom", "values"],
            ):
                if mode == "custom" and isinstance(payload, dict):
                    yield _sse(payload)
                elif mode == "values":
                    final_state = payload
        except Exception as e:  # noqa: BLE001 - 流内异常以 error 事件推送，不中断连接
            await _record_query(current_user.id, req.session_id, req.query, final_state, "failed", _elapsed_ms(start))
            yield _sse({"type": "error", "message": f"查询失败：{e}"})
            return

        status = "success" if final_state.get("result_columns") is not None else "failed"
        await _record_query(current_user.id, req.session_id, req.query, final_state, status, _elapsed_ms(start))

        if final_state.get("error"):
            yield _sse({"type": "error", "message": final_state["error"]})
        elif final_state.get("validation_error"):
            yield _sse({"type": "error", "message": f"SQL 校验失败：{final_state['validation_error']}"})
        else:
            yield _sse({"type": "result", "data": {
                "columns": final_state.get("result_columns", []),
                "rows": final_state.get("result_rows", []),
            }})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _elapsed_ms(start: datetime) -> int:
    return int((datetime.now() - start).total_seconds() * 1000)
