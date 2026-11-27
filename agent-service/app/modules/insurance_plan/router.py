from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from app.modules.insurance_plan.schemas import InsurancePlanDetail
from app.modules.insurance_plan.service import InsurancePlanService

router = APIRouter(prefix="/api/v1/insurance-plans", tags=["保险方案"])


async def get_service(
    session: AsyncSession = Depends(get_session),
) -> InsurancePlanService:
    return InsurancePlanService(session)


@router.get("/{plan_id}", response_model=InsurancePlanDetail)
async def get_plan(
    plan_id: UUID,
    user_id: Annotated[int, Header(alias="x-user-id")],
    service: InsurancePlanService = Depends(get_service),
) -> InsurancePlanDetail:
    """获取指定用户的保险方案详情"""
    return await service.get_plan_by_user(plan_id, user_id)


@router.patch(
    "/{plan_id}/items/{item_id}/insured",
    response_model=InsurancePlanDetail,
)
async def mark_item_insured(
    plan_id: UUID,
    item_id: UUID,
    user_id: Annotated[int, Header(alias="x-user-id")],
    service: InsurancePlanService = Depends(get_service),
) -> InsurancePlanDetail:
    """将指定方案项标记为已投保"""
    return await service.mark_item_insured(plan_id, item_id, user_id)
