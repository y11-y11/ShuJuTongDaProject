"""用户相关 Schema。"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    role: str
    display_name: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
