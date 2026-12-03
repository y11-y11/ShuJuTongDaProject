"""用户数据访问。"""
from sqlalchemy import func, or_, select

from app.models import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository):
    async def get_by_id(self, user_id: str) -> User | None:
        return await self.session.get(User, user_id)

    async def get_by_username(self, username: str) -> User | None:
        result = await self.session.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    async def create(self, user: User) -> User:
        self.session.add(user)
        await self.session.flush()
        return user

    async def list_users(self, page: int, page_size: int, keyword: str | None = None) -> tuple[list[User], int]:
        conditions = []
        if keyword:
            like = f"%{keyword}%"
            conditions.append(or_(User.username.like(like), User.display_name.like(like)))

        total = (
            await self.session.execute(select(func.count()).select_from(User).where(*conditions))
        ).scalar_one()

        stmt = (
            select(User)
            .where(*conditions)
            .order_by(User.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        return list(rows), total
