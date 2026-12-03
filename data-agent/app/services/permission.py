"""数据权限业务逻辑（FR-PERM）。"""
from sqlalchemy import select

from app.core.exceptions import NotFoundError, ValidationError
from app.models import ColumnInfo, Permission, TableInfo
from app.repositories.permission import PermissionRepository


class PermissionService:
    def __init__(self, session) -> None:
        self.session = session
        self.repo = PermissionRepository(session)

    async def list(self, role: str | None) -> list[dict]:
        perms = await self.repo.list_by_role(role)
        table_ids = [p.resource_id for p in perms if p.resource_type == "table"]
        column_ids = [p.resource_id for p in perms if p.resource_type == "column"]

        table_names = {}
        if table_ids:
            rows = (await self.session.execute(select(TableInfo).where(TableInfo.id.in_(table_ids)))).scalars().all()
            table_names = {t.id: t.table_name for t in rows}
        column_names = {}
        if column_ids:
            rows = (await self.session.execute(select(ColumnInfo).where(ColumnInfo.id.in_(column_ids)))).scalars().all()
            column_names = {c.id: c.column_name for c in rows}

        return [
            {
                "id": p.id, "role": p.role, "resource_type": p.resource_type, "resource_id": p.resource_id,
                "resource_name": table_names.get(p.resource_id) if p.resource_type == "table" else column_names.get(p.resource_id),
                "created_at": p.created_at,
            }
            for p in perms
        ]

    async def add(self, role: str, resource_type: str, resource_id: str) -> dict:
        # 校验资源存在
        if resource_type == "table":
            if await self.session.get(TableInfo, resource_id) is None:
                raise ValidationError("表不存在")
            name = (await self.session.get(TableInfo, resource_id)).table_name
        else:
            if await self.session.get(ColumnInfo, resource_id) is None:
                raise ValidationError("字段不存在")
            name = (await self.session.get(ColumnInfo, resource_id)).column_name

        if await self.repo.exists(role, resource_type, resource_id):
            raise ValidationError("该权限已存在")

        p = await self.repo.add(role, resource_type, resource_id)
        await self.session.commit()
        return {
            "id": p.id, "role": p.role, "resource_type": p.resource_type,
            "resource_id": p.resource_id, "resource_name": name, "created_at": p.created_at,
        }

    async def delete(self, permission_id: str) -> None:
        if not await self.repo.delete(permission_id):
            raise NotFoundError("权限记录不存在")
