"""会话、消息、查询历史（阶段 7 使用）。"""
from sqlalchemy import Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, PrimaryKeyMixin, UpdatedAtMixin


class Conversation(Base, PrimaryKeyMixin, UpdatedAtMixin):
    __tablename__ = "conversation"

    user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str | None] = mapped_column(String(256))

    __table_args__ = (Index("idx_user_id", "user_id"),)


class Message(Base, PrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "message"

    conversation_id: Mapped[str] = mapped_column(String(64), nullable=False)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)  # user / assistant
    query_text: Mapped[str | None] = mapped_column(Text)
    generated_sql: Mapped[str | None] = mapped_column(Text)
    result_preview: Mapped[dict | None] = mapped_column(JSON)
    explain_text: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        Index("idx_conversation_id", "conversation_id"),
        Index("idx_user_id", "user_id"),
    )


class QueryHistory(Base, PrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "query_history"

    user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    session_id: Mapped[str | None] = mapped_column(String(64))
    query_text: Mapped[str | None] = mapped_column(Text)
    generated_sql: Mapped[str | None] = mapped_column(Text)
    result_preview: Mapped[dict | None] = mapped_column(JSON)
    explain_text: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str | None] = mapped_column(String(32))  # success / failed
    duration_ms: Mapped[int | None] = mapped_column(Integer)

    __table_args__ = (Index("idx_user_id", "user_id"),)
