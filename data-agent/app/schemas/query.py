"""问答请求 Schema。"""
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4096)
    session_id: str | None = Field(default=None, max_length=64)  # 阶段 7 多轮会话使用
