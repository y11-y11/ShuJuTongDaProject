"""元数据知识库：表 / 字段 / 指标 / 字段-指标关联（阶段 4 构建）。"""
from sqlalchemy import Boolean, Index, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, PrimaryKeyMixin


class TableInfo(Base, PrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "table_info"

    db_name: Mapped[str] = mapped_column(String(64), nullable=False)
    table_name: Mapped[str] = mapped_column(String(128), nullable=False)
    table_alias: Mapped[str | None] = mapped_column(String(128))
    description: Mapped[str | None] = mapped_column(Text)
    is_dimension: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("0"))

    __table_args__ = (UniqueConstraint("db_name", "table_name", name="uk_db_table"),)


class ColumnInfo(Base, PrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "column_info"

    table_id: Mapped[str] = mapped_column(String(64), nullable=False)
    column_name: Mapped[str] = mapped_column(String(128), nullable=False)
    column_type: Mapped[str | None] = mapped_column(String(64))
    column_alias: Mapped[str | None] = mapped_column(String(128))
    description: Mapped[str | None] = mapped_column(Text)
    is_primary_key: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("0"))
    is_foreign_key: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("0"))
    ref_table_id: Mapped[str | None] = mapped_column(String(64))
    ref_column_id: Mapped[str | None] = mapped_column(String(64))

    __table_args__ = (Index("idx_table_id", "table_id"),)


class MetricInfo(Base, PrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "metric_info"

    metric_name: Mapped[str] = mapped_column(String(128), nullable=False)
    metric_alias: Mapped[str | None] = mapped_column(String(128))
    description: Mapped[str | None] = mapped_column(Text)
    calculation: Mapped[str | None] = mapped_column(Text)  # 计算逻辑 / 口径
    filter_condition: Mapped[str | None] = mapped_column(Text)  # 过滤规则
    time_range: Mapped[str | None] = mapped_column(String(128))  # 时间口径
    relevant_columns: Mapped[str | None] = mapped_column(Text)  # 相关字段（column_id 列表）


class ColumnMetric(Base):
    """字段-指标关联，联合主键（column_id + metric_id）。"""

    __tablename__ = "column_metric"

    column_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    metric_id: Mapped[str] = mapped_column(String(64), primary_key=True)

    __table_args__ = (Index("idx_metric_id", "metric_id"),)
