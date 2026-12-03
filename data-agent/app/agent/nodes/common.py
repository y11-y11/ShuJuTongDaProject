"""节点公共工具：进度推送 / LLM 调用 / 耗时统计。"""
import json
import time

from langchain_core.messages import HumanMessage
from loguru import logger


def emit(runtime, event: dict) -> None:
    runtime.stream_writer(event)


def emit_progress(runtime, step: str) -> None:
    emit(runtime, {"type": "progress", "step": step})


def emit_sql(runtime, sql: str) -> None:
    emit(runtime, {"type": "sql", "sql": sql})


async def call_llm(runtime, prompt: str) -> str:
    """调用 LLM，返回去除代码块围栏的纯文本；接入 Langfuse 追踪 token/耗时。"""
    llm = runtime.context["llm"]
    config: dict = {}
    handler = runtime.context.get("langfuse_handler")
    if handler is not None:
        config["callbacks"] = [handler]
    resp = await llm.ainvoke([HumanMessage(content=prompt)], config=config)
    content = resp.content if isinstance(resp.content, str) else str(resp.content)
    return _strip_code_fence(content.strip())


def timed_node(name: str):
    """节点耗时统计装饰器（NFR-OBS-002）。"""

    def decorator(fn):
        async def wrapper(state, runtime):
            start = time.perf_counter()
            try:
                return await fn(state, runtime)
            finally:
                duration = int((time.perf_counter() - start) * 1000)
                logger.info(f"节点耗时 {name}={duration}ms")

        return wrapper

    return decorator


async def call_llm_json(runtime, prompt: str) -> list:
    """调用 LLM，解析返回的 JSON 数组。"""
    text = await call_llm(runtime, prompt)
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end <= start:
        return []
    try:
        parsed = json.loads(text[start:end + 1])
        return parsed if isinstance(parsed, list) else []
    except json.JSONDecodeError:
        return []


def _strip_code_fence(text: str) -> str:
    lines = text.splitlines()
    if lines and lines[0].lstrip().startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()
