"""认证与用户管理业务逻辑（FR-AUTH / FR-ADMIN）。"""
from app.core.config import settings
from app.core.exceptions import (
    AccountDisabledError,
    AuthError,
    InvalidTokenError,
    NotFoundError,
    OldPasswordError,
    PermissionDeniedError,
    UsernameExistsError,
)
from app.core.security import create_access_token, create_refresh_token, decode_token, hash_password, verify_password
from app.models import User
from app.repositories.user import UserRepository
from app.schemas.user import UserOut


class AuthService:
    def __init__(self, session) -> None:
        self.session = session
        self.repo = UserRepository(session)

    async def login(self, username: str, password: str) -> dict:
        user = await self.repo.get_by_username(username)
        if user is None or not verify_password(password, user.password_hash):
            raise AuthError()
        if not user.is_active:
            raise AccountDisabledError()
        return self._token_pair(user)

    async def refresh(self, refresh_token: str) -> dict:
        payload = decode_token(refresh_token, "refresh")
        user = await self.repo.get_by_id(payload["sub"])
        if user is None or not user.is_active:
            raise InvalidTokenError()
        return self._access_token(user)

    async def change_password(self, user: User, old_password: str, new_password: str) -> None:
        if not verify_password(old_password, user.password_hash):
            raise OldPasswordError()
        user.password_hash = hash_password(new_password)
        await self.session.commit()

    async def create_user(self, username: str, password: str, role: str, display_name: str | None) -> User:
        if await self.repo.get_by_username(username) is not None:
            raise UsernameExistsError()
        user = User(
            username=username,
            password_hash=hash_password(password),
            role=role,
            display_name=display_name,
        )
        await self.repo.create(user)
        await self.session.commit()
        return user

    async def list_users(self, page: int, page_size: int, keyword: str | None) -> dict:
        items, total = await self.repo.list_users(page, page_size, keyword)
        return {
            "items": [UserOut.model_validate(u).model_dump(mode="json") for u in items],
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    async def update_role(self, operator: User, target_id: str, role: str) -> User:
        if operator.id == target_id:
            raise PermissionDeniedError("不能修改本人角色")
        target = await self.repo.get_by_id(target_id)
        if target is None:
            raise NotFoundError("用户不存在")
        target.role = role
        await self.session.commit()
        return target

    async def set_status(self, operator: User, target_id: str, is_active: bool) -> User:
        if operator.id == target_id:
            raise PermissionDeniedError("不能修改本人状态")
        target = await self.repo.get_by_id(target_id)
        if target is None:
            raise NotFoundError("用户不存在")
        target.is_active = is_active
        await self.session.commit()
        return target

    def _token_pair(self, user: User) -> dict:
        return {
            "access_token": create_access_token(user.id),
            "refresh_token": create_refresh_token(user.id),
            "token_type": "bearer",
            "expires_in": settings.jwt.access_token_expire_minutes * 60,
            "user": UserOut.model_validate(user).model_dump(mode="json"),
        }

    def _access_token(self, user: User) -> dict:
        return {
            "access_token": create_access_token(user.id),
            "token_type": "bearer",
            "expires_in": settings.jwt.access_token_expire_minutes * 60,
        }
