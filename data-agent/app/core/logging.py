"""loguru 日志初始化（patch request_id / trace_id，NFR-OBS-001）。"""
import sys

from loguru import logger

from app.core.config import settings
from app.core.request_id import request_id_var

_LOG_FORMAT = (
    "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
    "<level>{level: <8}</level> | "
    "req=<yellow>{extra[request_id]}</yellow> | "
    "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
    "<level>{message}</level>"
)


def _patch(record) -> None:
    record["extra"].setdefault("request_id", request_id_var.get())
    record["extra"].setdefault("trace_id", _current_trace_id())


def _current_trace_id() -> str:
    try:
        from opentelemetry import trace
        ctx = trace.get_current_span().get_span_context()
        return format(ctx.trace_id, "032x") if ctx.is_valid else ""
    except Exception:  # noqa: BLE001
        return ""


def setup_logging() -> None:
    logger.remove()
    logger.configure(patcher=_patch)
    logger.add(sys.stderr, level="DEBUG" if settings.debug else "INFO", format=_LOG_FORMAT)
    logger.add("logs/app.log", rotation="10 MB", retention="7 days", level="INFO", encoding="utf-8", format=_LOG_FORMAT)
