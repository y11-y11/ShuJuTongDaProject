"""评测集数据访问。"""
from __future__ import annotations

from sqlalchemy import func, select

from app.models import EvalCase
from app.repositories.base import BaseRepository


class EvalCaseRepository(BaseRepository):
    async def list(self, page: int, page_size: int) -> tuple[list[EvalCase], int]:
        total = (await self.session.execute(select(func.count()).select_from(EvalCase))).scalar_one()
        rows = (
            await self.session.execute(
                select(EvalCase).order_by(EvalCase.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
            )
        ).scalars().all()
        return list(rows), total

    async def all(self) -> list[EvalCase]:
        rows = (await self.session.execute(select(EvalCase).order_by(EvalCase.created_at.asc()))).scalars().all()
        return list(rows)

    async def add(self, query_text: str, expected_sql: str | None, expected_result: dict | None) -> EvalCase:
        case = EvalCase(query_text=query_text, expected_sql=expected_sql, expected_result=expected_result)
        self.session.add(case)
        await self.session.flush()
        return case

    async def delete(self, case_id: str) -> bool:
        case = await self.session.get(EvalCase, case_id)
        if case is None:
            return False
        await self.session.delete(case)
        await self.session.commit()
        return True
