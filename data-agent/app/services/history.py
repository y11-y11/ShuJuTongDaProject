"""查询历史业务逻辑（FR-HIST）。"""
from app.core.exceptions import NotFoundError
from app.repositories.history import QueryHistoryRepository
from app.schemas.history import QueryHistoryOut


class HistoryService:
    def __init__(self, session) -> None:
        self.session = session
        self.repo = QueryHistoryRepository(session)

    async def list(self, user_id: str, page: int, page_size: int, status: str | None, keyword: str | None) -> dict:
        items, total = await self.repo.list_by_user(user_id, page, page_size, status, keyword)
        return {
            "items": [QueryHistoryOut.model_validate(h).model_dump(mode="json") for h in items],
            "total": total, "page": page, "page_size": page_size,
        }

    async def detail(self, user_id: str, history_id: str) -> dict:
        h = await self.repo.get_by_id_and_user(history_id, user_id)
        if h is None:
            raise NotFoundError("历史记录不存在")
        return QueryHistoryOut.model_validate(h).model_dump(mode="json")

    async def delete(self, user_id: str, history_id: str) -> None:
        if not await self.repo.delete(history_id, user_id):
            raise NotFoundError("历史记录不存在")
