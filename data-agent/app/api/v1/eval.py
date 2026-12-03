"""评测接口：评测集管理 + 批量评测（FR-EVAL，仅 admin）。"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_admin
from app.core.database import get_session
from app.core.response import ok
from app.models import User
from app.schemas import EvalCaseCreate, EvalCaseImportRequest
from app.services.eval import EvalService

router = APIRouter(prefix="/eval", tags=["评测"])


@router.get("/cases")
async def list_cases(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    _: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    """评测集列表（仅 admin）。"""
    return ok(await EvalService(session).list(page, page_size))


@router.post("/cases")
async def add_case(
    req: EvalCaseCreate,
    _: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    """添加单条评测样本（仅 admin）。"""
    return ok(await EvalService(session).add(req.query_text, req.expected_sql, req.expected_result))


@router.post("/cases/import")
async def import_cases(
    req: EvalCaseImportRequest,
    _: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    """批量导入评测样本（仅 admin）。"""
    n = await EvalService(session).import_cases(list(req.items))
    return ok({"imported": n})


@router.delete("/cases/{case_id}")
async def delete_case(
    case_id: str,
    _: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    """删除评测样本（仅 admin）。"""
    await EvalService(session).delete(case_id)
    return ok()


@router.post("/run")
async def run_eval(
    _: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
):
    """批量运行评测，返回准确率/召回命中率/执行成功率/平均耗时及逐题明细（仅 admin）。"""
    return ok(await EvalService(session).run())
