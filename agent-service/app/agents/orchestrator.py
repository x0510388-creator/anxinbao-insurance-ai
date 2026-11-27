from typing import Literal
from langchain_core.messages import AIMessage, BaseMessage
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from app.agents.schemas import (
    InsuranceAgentState,
    RouteResult,
    Intent,
    InsuranceAgentContext,
)
from .intent_router import intent_router
# 导入闲聊子Agent初始化函数
from app.agents.chitchat import init_chitchat_agent
# 导入保险推荐子Agent
from app.agents.insurance_advisor import init_insurance_advisor


# 一、定义节点
# 1.路由节点
async def route_node(
    state: InsuranceAgentState,
) -> Command[Literal["chitchat", "recommendation_plan", "claim", "human_handoff", "fallback", "__end__"]]:
    """意图识别路由节点：更新主Graph工作流状态，分发到子图/业务节点"""
    messages = state.get("messages", [])
    if not messages:
        return Command(goto="fallback")

    # 读取上一轮工作流
    previous_workflow = state.get("active_workflow", "")
    previous_ai_message = find_previous_ai_message(messages)
    context = f"上轮对话工作流:{previous_workflow}\n上轮对话AI回复:{previous_ai_message}"
    user_query = messages[-1].content

    result = await intent_router.route(user_query, context)

    # 分支1：返回RouteResult对象，跳转到对应节点（recommendation_plan进入保险顾问子Agent）
    if isinstance(result, RouteResult):
        return Command(
            update={
                "previous_workflow": previous_workflow,
                "active_workflow": result.intent,
            },
            goto=result.intent,
        )

    # 分支2：返回字符串闲聊回复（可选，如果你想全部交给子图，可以删掉这个分支）
    if isinstance(result, str):
        return Command(
            update={
                "messages": [AIMessage(content=result)],
                "previous_workflow": previous_workflow,
                "active_workflow": "chitchat",
            },
            goto=END,
        )

    # 兜底异常
    return Command(goto="fallback")


def find_previous_ai_message(messages: list[BaseMessage]) -> str:
    """查找本轮用户消息之前最近一条可展示的AI回复"""
    for message in reversed(messages[:-1]):
        if not isinstance(message, AIMessage):
            continue
        if message.tool_calls and len(message.tool_calls) > 0:
            continue
        if message.content:
            return str(message.content)
    return ""


# 4.理赔节点
async def claim_node(state: InsuranceAgentState) -> dict:
    return {"messages": [AIMessage("理赔工作流暂未接入。")]}


# 5.人工节点
def human_handoff_node(state: InsuranceAgentState) -> dict:
    return {"messages": [AIMessage("已记录转人工请求，后续可接入人工客服系统。")]}


# 6.fallback兜底节点
def fallback_node(state: InsuranceAgentState) -> dict:
    return {"messages": [AIMessage("我还不能确定你的需求，请说明是想咨询保险、推荐方案还是办理理赔。")]}


# 二、定义主Graph
def init_insurance_orchestrator(
    checkpointer: AsyncPostgresSaver,
):
    """初始化保险顾问主Graph
    chitchat：闲聊子Agent子图
    recommendation_plan：保险推荐子Agent子图
    """
    builder = StateGraph(
        InsuranceAgentState,
        context_schema=InsuranceAgentContext,
    )
    builder.add_node("route", route_node)
    builder.add_node("chitchat", init_chitchat_agent())
    # ✅ recommendation_plan注册为保险顾问编译后的子图，替换临时函数节点
    builder.add_node("recommendation_plan", init_insurance_advisor())
    builder.add_node("claim", claim_node)
    builder.add_node("human_handoff", human_handoff_node)
    builder.add_node("fallback", fallback_node)

    builder.add_edge(START, "route")
    builder.add_edge("chitchat", END)
    builder.add_edge("recommendation_plan", END)
    builder.add_edge("claim", END)
    builder.add_edge("human_handoff", END)
    builder.add_edge("fallback", END)

    return builder.compile(checkpointer=checkpointer)
