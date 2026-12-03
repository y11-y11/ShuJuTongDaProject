"""取值召回（ES 全文检索，ik 分词，取值无向量表示故纯全文）。"""
from app.retrievers.fulltext import FulltextRetriever

VALUE_INDEX = "data-agent-value"


class ValueRetriever:
    def __init__(self, fulltext: FulltextRetriever | None = None) -> None:
        self.fulltext = fulltext or FulltextRetriever(index=VALUE_INDEX, field="value")

    async def retrieve(self, keywords: list[str], top_k: int = 10) -> list[dict]:
        text = " ".join(keywords).strip()
        if not text:
            return []
        try:
            return await self.fulltext.search(text, top_k)
        except Exception:
            return []  # ES 不可用时无取值召回
        finally:
            try:
                await self.fulltext.close()
            except Exception:
                pass
