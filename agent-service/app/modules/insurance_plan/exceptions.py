from app.core.exceptions import ApplicationError


class PlanNotFoundError(ApplicationError):
    """保险方案不存在或不属于当前用户"""

    status_code = 400
    code = "PLAN_NOT_FOUND"
    message = "保险方案不存在或不属于当前用户"


class PlanItemNotFoundError(ApplicationError):
    """保险方案项不存在或不属于当前用户"""

    status_code = 400
    code = "PLAN_ITEM_NOT_FOUND"
    message = "保险方案项不存在或不属于当前用户"
