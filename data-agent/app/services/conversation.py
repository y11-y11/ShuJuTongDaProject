"""会话业务逻辑（FR-CONV）。"""
from app.core.exceptions import NotFoundError
from app.repositories.conversation import ConversationRepository
from app.schemas.conversation import ConversationOut


class ConversationService:
    def __init__(self, session) -> None:
        self.session = session
        self.repo = ConversationRepository(session)

    async def create(self, user_id: str, title: str | None) -> dict:
        conv = await self.repo.create(user_id, title or "新会话")
        await self.session.commit()
        return ConversationOut.model_validate(conv).model_dump(mode="json")

    async def list(self, user_id: str, page: int, page_size: int) -> dict:
        items, total = await self.repo.list_by_user(user_id, page, page_size)
        return {
            "items": [ConversationOut.model_validate(c).model_dump(mode="json") for c in items],
            "total": total, "page": page, "page_size": page_size,
        }

    async def delete(self, user_id: str, conversation_id: str) -> None:
        if not await self.repo.delete(conversation_id, user_id):
            raise NotFoundError("会话不存在")
