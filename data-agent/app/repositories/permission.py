"""数据权限数据访问（角色-表/字段映射）。"""
from sqlalchemy import select

from app.models import Permission
from app.repositories.base import BaseRepository


class PermissionRepository(BaseRepository):
    async def list_by_role(self, role: str | None) -> list[Permission]:
        stmt = select(Permission)
        if role:
            stmt = stmt.where(Permission.role == role)
        result = await self.session.execute(stmt.order_by(Permission.created_at.desc()))
        return list(result.scalars().all())

    async def exists(self, role: str, resource_type: str, resource_id: str) -> bool:
        result = await self.session.execute(
            select(Permission.id).where(
                Permission.role == role,
                Permission.resource_type == resource_type,
                Permission.resource_id == resource_id,
            )
        )
        return result.scalar_one_or_none() is not None

    async def add(self, role: str, resource_type: str, resource_id: str) -> Permission:
        p = Permission(role=role, resource_type=resource_type, resource_id=resource_id)
        self.session.add(p)
        await self.session.flush()
        return p

    async def delete(self, permission_id: str) -> bool:
        p = await self.session.get(Permission, permission_id)
        if p is None:
            return False
        await self.session.delete(p)
        await self.session.commit()
        return True

    async def get_role_table_ids(self, role: str) -> set[str]:
        result = await self.session.execute(
            select(Permission.resource_id).where(Permission.role == role, Permission.resource_type == "table")
        )
        return {r[0] for r in result.all()}

    async def get_role_column_ids(self, role: str) -> set[str]:
        result = await self.session.execute(
            select(Permission.resource_id).where(Permission.role == role, Permission.resource_type == "column")
        )
        return {r[0] for r in result.all()}
