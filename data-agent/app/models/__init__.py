"""ORM 模型（meta 库 10 张表，对应 TDD §8.1）。

导入本包即完成全部模型到 Base.metadata 的注册，供 Alembic autogenerate 使用。
"""
from app.models.base import Base, CreatedAtMixin, PrimaryKeyMixin, UpdatedAtMixin
from app.models.conversation import Conversation, Message, QueryHistory
from app.models.eval import EvalCase
from app.models.metadata import ColumnInfo, ColumnMetric, MetricInfo, TableInfo
from app.models.permission import Permission
from app.models.user import User

__all__ = [
    "Base",
    "PrimaryKeyMixin",
    "CreatedAtMixin",
    "UpdatedAtMixin",
    "User",
    "Permission",
    "Conversation",
    "Message",
    "QueryHistory",
    "TableInfo",
    "ColumnInfo",
    "MetricInfo",
    "ColumnMetric",
    "EvalCase",
]
