"""查询历史 Schema（FR-HIST）。"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class QueryHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str | None
    query_text: str | None
    generated_sql: str | None
    result_preview: dict | None
    explain_text: str | None
    status: str | None
    duration_ms: int | None
    created_at: datetime


class QueryHistoryListResponse(BaseModel):
    items: list[QueryHistoryOut]
    total: int
    page: int
    page_size: int
