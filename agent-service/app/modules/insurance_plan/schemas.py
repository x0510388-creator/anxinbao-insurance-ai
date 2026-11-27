from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class InsurancePlanItemCreate(BaseModel):
    """保险方案项"""

    product_id: int
    # 以下两个字段仅用于保存前的方案展示，不落库，保存后以 products 表中的数据为准
    product_name: str = Field(description="产品展示名称")
    category: str = Field(description="产品展示险种类型")
    priority: int = Field(default=1, ge=1)
    recommendation_reason: str | None = None
    annual_premium_budget: Decimal | None = Field(default=None, ge=0, description="该产品的最低保费")


class InsurancePlanCreate(BaseModel):
    """保险方案"""

    plan_name: str = Field(min_length=1, max_length=120)
    summary: str | None = None
    insured_profile: dict[str, Any] = Field(default_factory=dict)
    items: list[InsurancePlanItemCreate] = Field(min_length=1)


class InsurancePlanItemDetail(BaseModel):
    """保险方案项详情"""

    id: str
    product_id: int
    product_name: str
    category: str
    priority: int
    recommendation_reason: str | None
    annual_premium_budget: Decimal | None
    status: str


class InsurancePlanDetail(BaseModel):
    """保险方案详情"""

    id: str
    plan_name: str
    summary: str | None
    insured_profile: dict[str, Any]
    annual_premium_budget: Decimal | None
    status: str
    items: list[InsurancePlanItemDetail]
