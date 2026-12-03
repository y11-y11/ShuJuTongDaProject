"""查询历史数据访问。"""
from sqlalchemy import func, select

from app.models import QueryHistory
from app.repositories.base import BaseRepository


class QueryHistoryRepository(BaseRepository):
    async def create(
        self, user_id: str, session_id: str | None, query_text: str,
        generated_sql: str | None, result_preview: dict | None,
        explain_text: str | None, status: str, duration_ms: int,
    ) -> QueryHistory:
        h = QueryHistory(
            user_id=user_id, session_id=session_id, query_text=query_text,
            generated_sql=generated_sql, result_preview=result_preview,
            explain_text=explain_text, status=status, duration_ms=duration_ms,
        )
        self.session.add(h)
        await self.session.flush()
        return h

    async def list_by_user(
        self, user_id: str, page: int, page_size: int, status: str | None, keyword: str | None,
    ) -> tuple[list[QueryHistory], int]:
        conditions = [QueryHistory.user_id == user_id]
        if status:
            conditions.append(QueryHistory.status == status)
        if keyword:
            conditions.append(QueryHistory.query_text.like(f"%{keyword}%"))

        total = (
            await self.session.execute(select(func.count()).select_from(QueryHistory).where(*conditions))
        ).scalar_one()
        rows = (
            await self.session.execute(
                select(QueryHistory)
                .where(*conditions)
                .order_by(QueryHistory.created_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        ).scalars().all()
        return list(rows), total

    async def get_by_id_and_user(self, history_id: str, user_id: str) -> QueryHistory | None:
        result = await self.session.execute(
            select(QueryHistory).where(QueryHistory.id == history_id, QueryHistory.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def delete(self, history_id: str, user_id: str) -> bool:
        h = await self.get_by_id_and_user(history_id, user_id)
        if h is None:
            return False
        await self.session.delete(h)
        await self.session.commit()
        return True
