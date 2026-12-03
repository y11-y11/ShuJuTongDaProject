"""公共依赖：当前用户、角色校验。"""
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.exceptions import AccountDisabledError, InvalidTokenError, PermissionDeniedError
from app.core.security import decode_token
from app.models import User
from app.repositories.user import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)

# 角色层级：viewer < analyst < admin（BR-AUTH-002）
_ROLE_RANK = {"viewer": 0, "analyst": 1, "admin": 2}


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_session),
) -> User:
    """解析 access 令牌，加载当前用户；缺失/无效返回 401，账号禁用返回 403。"""
    if credentials is None:
        raise InvalidTokenError("缺少访问令牌")
    payload = decode_token(credentials.credentials, "access")
    user = await UserRepository(session).get_by_id(payload["sub"])
    if user is None:
        raise InvalidTokenError("用户不存在")
    if not user.is_active:
        raise AccountDisabledError()
    return user


def require_role(min_role: str):
    """返回要求当前用户角色 >= min_role 的依赖。"""

    async def _dependency(current_user: User = Depends(get_current_user)) -> User:
        if _ROLE_RANK.get(current_user.role, -1) < _ROLE_RANK.get(min_role, 99):
            raise PermissionDeniedError()
        return current_user

    return _dependency


require_admin = require_role("admin")
