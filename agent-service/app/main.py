from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
import uvicorn
import sys

# 会话路由
from app.modules.chat.router import router as chat_router
# 导入产品模块路由
from app.modules.product.router import router as product_router
# 导入会话模块路由
from app.modules.chat_thread.router import router as chat_thread_router
# 导入业务异常基类
from app.core.exceptions import ApplicationError
# ========== 修改这里：删掉 init_insurance_agent，换成 init_insurance_advisor ==========
from app.agents.insurance_advisor import init_insurance_advisor
from app.infra.checkpointer import close_checkpointer, init_checkpointer
from app.infra.database import check_database, close_database

configure_logging(settings.logging.level)
logger = get_logger(__name__)

from app.agents.orchestrator import init_insurance_orchestrator

# 生命周期管理（预留）
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"【{settings.app.name}】应用启动中...")
    from app.infra.database import check_database, close_database
    from app.rag import close_rag
    try:
        # 1.检查业务数据库连接
        await check_database()
        # 2.初始化Checkpointer
        checkpointer = await init_checkpointer()
        # 3.初始化保险顾问Agent
        app.state.agent = init_insurance_orchestrator(checkpointer)
        yield
    finally:
        logger.info("应用关闭中... ")
        # 3.关闭RAG资源
        close_rag()
        # 4.关闭Checkpointer连接池
        await close_checkpointer()
        # 5.关闭SQLAlchemy连接池
        await close_database()

app = FastAPI(
    title=settings.app.name,
    debug=settings.app.debug,
    lifespan=lifespan,
)

# 全局统一业务异常处理器（所有继承ApplicationError的异常都会走这里）
@app.exception_handler(ApplicationError)
async def handle_application_error(
    request: Request,
    exc: ApplicationError,
) -> JSONResponse:
    logger.error(f"处理异常, 请求路径: {request.url}, 异常信息: {exc}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": exc.code,
            "message": exc.message,
        },
    )

# 注册所有路由
app.include_router(chat_router)
app.include_router(product_router)
app.include_router(chat_thread_router)

# 健康检测接口
@app.get("/health", summary="健康检测接口")
async def health_check() -> dict[str, str]:
    logger.info("执行健康检查")
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.app.host,
        port=settings.app.port,
        reload=False,
        loop="asyncio:SelectorEventLoop" if sys.platform == "win32" else "auto",
    )
