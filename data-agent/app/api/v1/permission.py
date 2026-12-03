"""数据权限接口（FR-PERM-002，仅 admin）。"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_admin
from app.core.database import get_session
from app.core.response import ok
from app.models import User
from app.schemas import PermissionCreate
from app.services.permission import PermissionService

router = APIRouter(prefix="/permissions", tags=["数据权限"])


@router.get("")
async def list_permissions(
    role: str | None = Query(default=None, max_length=32),
    _: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    """权限列表（可按角色筛选，仅 admin）。"""
    return ok(await PermissionService(session).list(role))


@router.post("")
async def add_permission(
    req: PermissionCreate,
    _: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    """添加权限：角色 → 表/字段 映射（仅 admin）。"""
    return ok(await PermissionService(session).add(req.role, req.resource_type, req.resource_id))


@router.delete("/{permission_id}")
async def delete_permission(
    permission_id: str,
    _: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    """删除权限记录（仅 admin）。"""
    await PermissionService(session).delete(permission_id)
    return ok()
