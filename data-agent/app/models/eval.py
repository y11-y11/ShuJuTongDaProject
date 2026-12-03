"""评测用例（阶段 10 使用）。"""
from sqlalchemy import JSON, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, PrimaryKeyMixin


class EvalCase(Base, PrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "eval_case"

    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    expected_sql: Mapped[str | None] = mapped_column(Text)
    expected_result: Mapped[dict | None] = mapped_column(JSON)
