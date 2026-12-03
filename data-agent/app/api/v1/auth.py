"""认证接口：登录 / 刷新 / 当前用户 / 改密码（FR-AUTH-001~004）。"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_session
from app.core.response import ok
from app.models import User
from app.schemas import ChangePasswordRequest, LoginRequest, RefreshRequest, UserOut
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/login")
async def login(req: LoginRequest, session: AsyncSession = Depends(get_session)):
    """登录：返回 access + refresh 双令牌与用户信息。"""
    return ok(await AuthService(session).login(req.username, req.password))


@router.post("/refresh")
async def refresh(req: RefreshRequest, session: AsyncSession = Depends(get_session)):
    """刷新：凭 refresh 令牌换发新 access 令牌。"""
    return ok(await AuthService(session).refresh(req.refresh_token))


@router.get("/me")
async def me(current_user: User = Depends(get_current_user)):
    """当前用户：返回 id/username/role/display_name/is_active。"""
    return ok(UserOut.model_validate(current_user).model_dump(mode="json"))


@router.put("/password")
async def change_password(
    req: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """修改密码：校验原密码，成功后旧密码失效。"""
    await AuthService(session).change_password(current_user, req.old_password, req.new_password)
    return ok()
