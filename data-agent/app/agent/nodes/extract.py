"""关键字抽取节点。"""
import re

from app.agent.nodes.common import call_llm_json, emit_progress
from app.agent.prompts import EXTRACT_KEYWORDS_PROMPT


async def extract_keywords(state, runtime) -> dict:
    emit_progress(runtime, "extract_keywords")
    query = state.get("resolved_query") or state.get("query", "")
    try:
        keywords = await call_llm_json(runtime, EXTRACT_KEYWORDS_PROMPT.format(query=query))
    except Exception:  # noqa: BLE001 - LLM 不可用时回退简单切分
        keywords = []
    if not keywords:
        keywords = [w for w in re.split(r"[\s,，。;；、]+", query) if w]
    return {"keywords": keywords}
