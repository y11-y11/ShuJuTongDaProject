"""管理接口：用户列表 / 创建 / 改角色 / 启停（FR-ADMIN-001~004，仅 admin）。"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_admin
from app.core.database import get_session
from app.core.response import ok
from app.models import User
from app.schemas import CreateUserRequest, UpdateRoleRequest, UpdateStatusRequest, UserOut
from app.services.auth import AuthService

router = APIRouter(prefix="/admin", tags=["管理"])


@router.get("/users")
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: str | None = Query(default=None, max_length=128),
    _: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    """用户列表：分页 + 关键字筛选（仅 admin）。"""
    return ok(await AuthService(session).list_users(page, page_size, keyword))


@router.post("/users")
async def create_user(
    req: CreateUserRequest,
    _: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    """创建用户：用户名唯一，角色合法（仅 admin）。"""
    user = await AuthService(session).create_user(req.username, req.password, req.role, req.display_name)
    return ok(UserOut.model_validate(user).model_dump(mode="json"))


@router.put("/users/{user_id}/role")
async def update_role(
    user_id: str,
    req: UpdateRoleRequest,
    current_user: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    """修改角色：不能修改本人（仅 admin）。"""
    target = await AuthService(session).update_role(current_user, user_id, req.role)
    return ok(UserOut.model_validate(target).model_dump(mode="json"))


@router.put("/users/{user_id}/status")
async def update_status(
    user_id: str,
    req: UpdateStatusRequest,
    current_user: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    """启用 / 禁用：不能禁用本人（仅 admin）。"""
    target = await AuthService(session).set_status(current_user, user_id, req.is_active)
    return ok(UserOut.model_validate(target).model_dump(mode="json"))
