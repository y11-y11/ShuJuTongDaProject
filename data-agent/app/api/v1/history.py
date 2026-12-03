"""查询历史接口：列表 / 详情 / 删除（FR-HIST-001~003，仅本人）。"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_session
from app.core.response import ok
from app.models import User
from app.services.history import HistoryService

router = APIRouter(prefix="/history", tags=["历史"])


@router.get("")
async def list_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: str | None = Query(default=None, max_length=32),
    keyword: str | None = Query(default=None, max_length=128),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """历史列表：分页 + 状态/关键词筛选，仅本人可见。"""
    return ok(await HistoryService(session).list(current_user.id, page, page_size, status, keyword))


@router.get("/{history_id}")
async def get_history(
    history_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """历史详情：问题/SQL/结果预览/耗时/状态，仅本人。"""
    return ok(await HistoryService(session).detail(current_user.id, history_id))


@router.delete("/{history_id}")
async def delete_history(
    history_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """删除历史记录（仅本人）。"""
    await HistoryService(session).delete(current_user.id, history_id)
    return ok()
