"""会话与消息数据访问。"""
from datetime import datetime

from sqlalchemy import func, select

from app.models import Conversation, Message
from app.repositories.base import BaseRepository


class ConversationRepository(BaseRepository):
    async def get_by_id_and_user(self, conversation_id: str, user_id: str) -> Conversation | None:
        result = await self.session.execute(
            select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def create(self, user_id: str, title: str | None) -> Conversation:
        conv = Conversation(user_id=user_id, title=title)
        self.session.add(conv)
        await self.session.flush()
        return conv

    async def list_by_user(self, user_id: str, page: int, page_size: int) -> tuple[list[Conversation], int]:
        total = (
            await self.session.execute(select(func.count()).select_from(Conversation).where(Conversation.user_id == user_id))
        ).scalar_one()
        rows = (
            await self.session.execute(
                select(Conversation)
                .where(Conversation.user_id == user_id)
                .order_by(Conversation.updated_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        ).scalars().all()
        return list(rows), total

    async def delete(self, conversation_id: str, user_id: str) -> bool:
        conv = await self.get_by_id_and_user(conversation_id, user_id)
        if conv is None:
            return False
        await self.session.execute(
            Message.__table__.delete().where(Message.conversation_id == conversation_id)
        )
        await self.session.delete(conv)
        await self.session.commit()
        return True

    async def add_message(
        self, conversation_id: str, user_id: str, role: str,
        query_text: str | None = None, generated_sql: str | None = None, result_preview: dict | None = None,
    ) -> Message:
        msg = Message(
            conversation_id=conversation_id, user_id=user_id, role=role,
            query_text=query_text, generated_sql=generated_sql, result_preview=result_preview,
        )
        self.session.add(msg)
        # 更新会话 updated_at（会话列表按活跃时间倒序）
        conv = await self.get_by_id_and_user(conversation_id, user_id)
        if conv is not None:
            conv.updated_at = datetime.now()
        await self.session.flush()
        return msg
