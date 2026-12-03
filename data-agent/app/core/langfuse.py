"""Langfuse LLM 追踪（token、耗时，NFR-OBS-003）。"""
import os

from loguru import logger

from app.core.config import settings

_handler = None


def get_langfuse_handler():
    """返回 LangChain 回调处理器；未配置密钥时返回 None（不追踪）。"""
    global _handler
    if not (settings.langfuse.public_key and settings.langfuse.secret_key):
        return None
    if _handler is None:
        try:
            os.environ.setdefault("LANGFUSE_PUBLIC_KEY", settings.langfuse.public_key)
            os.environ.setdefault("LANGFUSE_SECRET_KEY", settings.langfuse.secret_key)
            if settings.langfuse.host:
                os.environ.setdefault("LANGFUSE_HOST", settings.langfuse.host)
            from langfuse.langchain import CallbackHandler
            _handler = CallbackHandler(public_key=settings.langfuse.public_key)
            logger.info("Langfuse 追踪已启用")
        except Exception as e:  # noqa: BLE001
            logger.warning(f"Langfuse 初始化失败：{e}")
            _handler = None
    return _handler
