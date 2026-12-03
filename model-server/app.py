"""数据通达 —— 本地 Embedding / Rerank 模型服务。

对外提供 OpenAI 兼容接口：
  - POST /v1/embeddings   （bge-m3，端口 8081）
  - POST /v1/rerank       （bge-reranker-base，端口 8082）

通过环境变量 MODEL_TYPE 区分进程：
  - MODEL_TYPE=embedding → 只加载 bge-m3
  - MODEL_TYPE=rerank     → 只加载 bge-reranker-base

模型下载走 HF_ENDPOINT（建议 https://hf-mirror.com）。
"""
from __future__ import annotations

import os

import numpy as np
import torch
from fastapi import FastAPI
from pydantic import BaseModel

MODE = os.environ.get("MODEL_TYPE", "embedding")
EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "BAAI/bge-m3")
RERANK_MODEL = os.environ.get("RERANK_MODEL", "BAAI/bge-reranker-base")

app = FastAPI(title=f"data-agent model server ({MODE})")

_embedding_model = None
_rerank_model = None


def _use_fp16() -> bool:
    return torch.cuda.is_available()


def get_embedding_model():
    global _embedding_model
    if _embedding_model is None:
        from FlagEmbedding import BGEM3FlagModel

        _embedding_model = BGEM3FlagModel(EMBEDDING_MODEL, use_fp16=_use_fp16())
    return _embedding_model


def get_rerank_model():
    global _rerank_model
    if _rerank_model is None:
        from FlagEmbedding import FlagReranker

        _rerank_model = FlagReranker(RERANK_MODEL, use_fp16=_use_fp16())
    return _rerank_model


class EmbeddingRequest(BaseModel):
    model: str = "bge-m3"
    input: list[str]


class RerankRequest(BaseModel):
    model: str = "bge-reranker-base"
    query: str
    documents: list[str]
    top_n: int | None = None


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "mode": MODE}


@app.post("/v1/embeddings")
async def embeddings(req: EmbeddingRequest) -> dict:
    if not req.input:
        return {"object": "list", "data": [], "model": req.model}
    model = get_embedding_model()
    out = model.encode(
        req.input,
        batch_size=8,
        max_length=8192,
        return_dense=True,
        return_sparse=False,
        return_colbert_vecs=False,
    )
    vecs: np.ndarray = out["dense_vecs"]
    return {
        "object": "list",
        "data": [
            {"object": "embedding", "index": i, "embedding": v}
            for i, v in enumerate(vecs.tolist())
        ],
        "model": req.model,
    }


@app.post("/v1/rerank")
async def rerank(req: RerankRequest) -> dict:
    if not req.documents:
        return {"results": [], "model": req.model}
    model = get_rerank_model()
    pairs = [[req.query, d] for d in req.documents]
    scores = model.compute_score(pairs, normalize=True)
    results = [
        {"index": i, "relevance_score": float(s)}
        for i, s in enumerate(scores)
    ]
    results.sort(key=lambda x: -x["relevance_score"])
    if req.top_n is not None:
        results = results[: req.top_n]
    return {"results": results, "model": req.model}
