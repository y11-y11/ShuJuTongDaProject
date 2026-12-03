"""指代消解节点：解析"那、换成、再、对比"等指代（FR-CONV-004 / TDD §5.3）。"""
from app.agent.nodes.common import call_llm, emit_progress
from app.agent.prompts import RESOLVE_REFERENCE_PROMPT

ANAPHORA_MARKERS = ("那", "换成", "再", "对比", "其中", "它", "然后", "只看", "仅看")


def _has_anaphora(query: str) -> bool:
    return any(m in query for m in ANAPHORA_MARKERS)


async def resolve_reference(state, runtime) -> dict:
    emit_progress(runtime, "resolve_reference")
    query = state.get("query", "")
    history = state.get("history", [])
    if not history or not _has_anaphora(query):
        return {"resolved_query": query}

    hist_text = "\n".join(f"- 问题：{h.get('query')}（SQL：{h.get('sql')}）" for h in history[-3:])
    try:
        resolved = await call_llm(runtime, RESOLVE_REFERENCE_PROMPT.format(history=hist_text, query=query))
        if resolved:
            return {"resolved_query": resolved}
    except Exception:
        pass  # LLM 不可用，保留原问题
    return {"resolved_query": query}
