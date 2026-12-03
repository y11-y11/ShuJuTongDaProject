"""用户表（角色：viewer / analyst / admin）。"""
from sqlalchemy import Boolean, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, PrimaryKeyMixin, UpdatedAtMixin


class User(Base, PrimaryKeyMixin, UpdatedAtMixin):
    __tablename__ = "user"

    username: Mapped[str] = mapped_column(String(128), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)  # viewer / analyst / admin
    display_name: Mapped[str | None] = mapped_column(String(128))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("1"))

    __table_args__ = (UniqueConstraint("username", name="uk_username"),)
