"""LLM 实例（OpenAI 兼容，可插拔 DeepSeek / Qwen / GLM）。"""
from langchain_openai import ChatOpenAI

from app.core.config import settings


def get_llm() -> ChatOpenAI:
    if not settings.llm.api_key:
        raise RuntimeError("LLM api_key 未配置：请通过环境变量 LLM__API_KEY 注入")
    return ChatOpenAI(
        model=settings.llm.model_name,
        base_url=settings.llm.base_url or None,
        api_key=settings.llm.api_key,
        temperature=settings.llm.temperature,
        timeout=60,
        max_retries=2,
    )
