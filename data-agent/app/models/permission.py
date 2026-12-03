"""数据权限表：角色 → 表/字段 映射（阶段 9 使用）。"""
from sqlalchemy import Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, PrimaryKeyMixin


class Permission(Base, PrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "permission"

    role: Mapped[str] = mapped_column(String(32), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(16), nullable=False)  # table / column
    resource_id: Mapped[str] = mapped_column(String(64), nullable=False)

    __table_args__ = (Index("idx_role", "role"),)
