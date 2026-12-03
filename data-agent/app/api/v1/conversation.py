"""会话接口：创建 / 列表 / 删除（FR-CONV-001/005，仅本人）。"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_session
from app.core.response import ok
from app.models import User
from app.schemas import ConversationCreate
from app.services.conversation import ConversationService

router = APIRouter(prefix="/conversations", tags=["会话"])


@router.post("")
async def create_conversation(
    req: ConversationCreate | None = None,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """创建会话，返回 session_id（归属当前用户）。"""
    data = await ConversationService(session).create(current_user.id, req.title if req else None)
    return ok(data)


@router.get("")
async def list_conversations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """会话列表（按更新时间倒序，仅本人）。"""
    return ok(await ConversationService(session).list(current_user.id, page, page_size))


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """删除会话（仅本人，级联删除其消息）。"""
    await ConversationService(session).delete(current_user.id, conversation_id)
    return ok()
