"""应用入口。"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from loguru import logger

from app.agent import build_graph, set_graph
from app.agent.checkpointer import checkpointer, init_checkpointer
from app.api.middleware import setup_middleware
from app.api.v1 import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.core.tracing import setup_tracing

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 初始化会话 checkpointer 并编译带 checkpointer 的编排图（多轮会话持久化）
    await init_checkpointer()
    set_graph(build_graph(checkpointer))
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

setup_middleware(app)
register_exception_handlers(app)
setup_tracing(app)
app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
async def health() -> dict:
    """存活探针。"""
    return {"status": "ok"}


@app.get("/health/ready")
async def health_ready() -> dict:
    """就绪探针。依赖（MySQL/Qdrant/Redis）在阶段 5 起接入后补齐，异常返回 503。"""
    return {"status": "ok", "dependencies": {}}
