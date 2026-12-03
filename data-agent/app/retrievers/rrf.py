"""RRF（Reciprocal Rank Fusion）多路结果融合。"""


def rrf_fusion(result_lists: list[list[dict]], key: str, k: int = 60) -> list[dict]:
    """融合多路排序结果，返回按 RRF 分数降序的列表（附 rrf_score 字段）。

    RRF 无需调权、对异构分数鲁棒：score(d) = Σ 1 / (k + rank(d) + 1)。
    `key` 用于跨路识别同一实体（如 column_id / metric_id）。
    """
    scores: dict = {}
    items: dict = {}
    for lst in result_lists:
        for rank, item in enumerate(lst):
            kid = item.get(key)
            if kid is None:
                continue
            scores[kid] = scores.get(kid, 0.0) + 1.0 / (k + rank + 1)
            items.setdefault(kid, item)

    fused = [{**items[kid], "rrf_score": round(scores[kid], 6)} for kid in scores]
    fused.sort(key=lambda x: x["rrf_score"], reverse=True)
    return fused
