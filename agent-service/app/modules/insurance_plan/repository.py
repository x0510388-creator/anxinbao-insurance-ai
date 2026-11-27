from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.insurance_plan.models import (
    InsurancePlan,
    InsurancePlanItem,
)
from app.modules.insurance_plan.schemas import InsurancePlanCreate


class InsurancePlanRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        user_id: int,
        data: InsurancePlanCreate,
    ) -> InsurancePlan:
        # 1.计算方案年缴总预算
        item_budgets = [
            item.annual_premium_budget
            for item in data.items
            if item.annual_premium_budget is not None
        ]
        annual_premium_budget = (
            sum(item_budgets, Decimal("0"))
            if item_budgets
            else None
        )

        # 2.保存保险方案
        plan = InsurancePlan(
            user_id=user_id,
            plan_name=data.plan_name,
            summary=data.summary,
            insured_profile=data.insured_profile,
            annual_premium_budget=annual_premium_budget,
        )
        self.session.add(plan)
        await self.session.flush()

        # 3.保存方案项（product_name/category 仅用于展示，不落库）
        plan_items = [
            InsurancePlanItem(
                plan_id=plan.id,
                product_id=item.product_id,
                priority=item.priority,
                recommendation_reason=item.recommendation_reason,
                annual_premium_budget=item.annual_premium_budget,
            )
            for item in data.items
        ]
        self.session.add_all(plan_items)
        return plan

    async def find_by_id(self, plan_id: UUID) -> InsurancePlan | None:
        """根据 ID 查询保险方案（包含方案项及对应产品）"""
        result = await self.session.execute(
            select(InsurancePlan)
            .where(InsurancePlan.id == plan_id)
            .options(
                selectinload(InsurancePlan.items)
                .selectinload(InsurancePlanItem.product),
            )
        )
        return result.scalar_one_or_none()
