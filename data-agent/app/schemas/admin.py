"""管理端请求 / 响应 Schema（FR-ADMIN 系列）。"""
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.user import UserOut

Role = Literal["viewer", "analyst", "admin"]


class CreateUserRequest(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=6, max_length=32)
    role: Role = "viewer"
    display_name: str | None = Field(default=None, max_length=128)


class UpdateRoleRequest(BaseModel):
    role: Role


class UpdateStatusRequest(BaseModel):
    is_active: bool


class UserListResponse(BaseModel):
    items: list[UserOut]
    total: int
    page: int
    page_size: int
