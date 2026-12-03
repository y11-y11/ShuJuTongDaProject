"""评测集 Schema（FR-EVAL）。"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EvalCaseCreate(BaseModel):
    query_text: str = Field(min_length=1, max_length=4096)
    expected_sql: str | None = None
    expected_result: dict | None = None


class EvalCaseImportRequest(BaseModel):
    items: list[EvalCaseCreate]


class EvalCaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    query_text: str
    expected_sql: str | None
    expected_result: dict | None
    created_at: datetime


class EvalCaseListResponse(BaseModel):
    items: list[EvalCaseOut]
    total: int
    page: int
    page_size: int
