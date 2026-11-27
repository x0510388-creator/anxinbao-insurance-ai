from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.insurance_plan.exceptions import (
    PlanItemNotFoundError,
    PlanNotFoundError,
)
from app.modules.insurance_plan.models import InsurancePlanItem
from app.modules.insurance_plan.repository import InsurancePlanRepository
from app.modules.insurance_plan.schemas import (
    InsurancePlanCreate,
    InsurancePlanDetail,
    InsurancePlanItemDetail,
)


class InsurancePlanService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = InsurancePlanRepository(session)

    async def create_plan(
        self,
        user_id: int,
        data: InsurancePlanCreate,
    ) -> UUID:
        try:
            plan = await self.repository.create(
                user_id=user_id,
                data=data,
            )
            await self.session.commit()
            return plan.id
        except Exception:
            await self.session.rollback()
            raise

    async def get_plan_by_user(
        self,
        plan_id: UUID,
        user_id: int,
    ) -> InsurancePlanDetail:
        """获取指定用户的保险方案详情"""
        plan = await self.repository.find_by_id(plan_id)
        if plan is None or plan.user_id != user_id:
            raise PlanNotFoundError
        return self._to_detail(plan)

    async def mark_item_insured(
        self,
        plan_id: UUID,
        item_id: UUID,
        user_id: int,
    ) -> InsurancePlanDetail:
        """将方案项标记为已投保，并回写方案整体投保状态"""
        try:
            plan = await self.repository.find_by_id(plan_id)
            if plan is None or plan.user_id != user_id:
                raise PlanNotFoundError

            item = next(
                (item for item in plan.items if item.id == item_id),
                None,
            )
            if item is None:
                raise PlanItemNotFoundError

            item.status = "insured"
            plan.status = self._derive_plan_status(plan.items)
            await self.session.commit()
            return self._to_detail(plan)
        except Exception:
            await self.session.rollback()
            raise

    @staticmethod
    def _derive_plan_status(items: list[InsurancePlanItem]) -> str:
        """根据方案项投保状态推导方案整体状态"""
        if not items:
            return "uninsured"
        if all(item.status == "insured" for item in items):
            return "insured"
        if any(item.status == "insured" for item in items):
            return "applying"
        return "uninsured"

    @staticmethod
    def _to_detail(plan) -> InsurancePlanDetail:
        """把 ORM 模型转换成响应结构，产品名称/险种从 products 表读取"""
        return InsurancePlanDetail(
            id=str(plan.id),
            plan_name=plan.plan_name,
            summary=plan.summary,
            insured_profile=plan.insured_profile,
            annual_premium_budget=plan.annual_premium_budget,
            status=plan.status,
            items=[
                InsurancePlanItemDetail(
                    id=str(item.id),
                    product_id=item.product_id,
                    product_name=item.product.name,
                    category=item.product.category,
                    priority=item.priority,
                    recommendation_reason=item.recommendation_reason,
                    annual_premium_budget=item.annual_premium_budget,
                    status=item.status,
                )
                for item in plan.items
            ],
        )
