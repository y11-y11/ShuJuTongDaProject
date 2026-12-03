"""三路召回节点（并行，字段/指标走混合检索，取值走全文检索）。"""
from loguru import logger

from app.agent.nodes.common import emit_progress


async def recall_column(state, runtime) -> dict:
    emit_progress(runtime, "recall_column")
    retriever = runtime.context["column_retriever"]
    results = await retriever.retrieve(state.get("keywords", []))
    logger.info(f"召回命中 recall_column={len(results)} 项")
    return {"retrieved_columns": results}


async def recall_value(state, runtime) -> dict:
    emit_progress(runtime, "recall_value")
    retriever = runtime.context["value_retriever"]
    results = await retriever.retrieve(state.get("keywords", []))
    logger.info(f"召回命中 recall_value={len(results)} 项")
    return {"retrieved_values": results}


async def recall_metric(state, runtime) -> dict:
    emit_progress(runtime, "recall_metric")
    retriever = runtime.context["metric_retriever"]
    results = await retriever.retrieve(state.get("keywords", []))
    logger.info(f"召回命中 recall_metric={len(results)} 项")
    return {"retrieved_metrics": results}
