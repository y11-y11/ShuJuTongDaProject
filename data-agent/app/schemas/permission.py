"""数据权限 Schema（FR-PERM）。"""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class PermissionCreate(BaseModel):
    role: Literal["viewer", "analyst", "admin"]
    resource_type: Literal["table", "column"]
    resource_id: str = Field(min_length=1, max_length=64)


class PermissionOut(BaseModel):
    id: str
    role: str
    resource_type: str
    resource_id: str
    resource_name: str | None
    created_at: datetime
