# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段一：项目脚手架与基础框架，搭建可运行的项目骨架
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否，仅使用 requirements.txt 中定义的依赖
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是
# ==============
"""
模块名：main.py
功能：FastAPI 应用入口，注册路由、中间件、全局异常处理器
依赖：app.api, app.core.config, app.core.database
"""
from app.core.patch_asyncio import apply_patch

apply_patch()

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import ai_chat, ai_models, apikeys, auth, dashboard, health, organizations, roles, test_cases, users
from app.core.config import settings
from app.core.database import engine, Base
from app.models import ai_model, api_key, organization, role, test_case, user  # noqa: F401 确保模型被注册
from app.utils.logger import logger


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    应用生命周期管理：启动时初始化数据库表，关闭时释放引擎连接。
    """
    logger.info(f"🚀 {settings.APP_NAME} v{settings.APP_VERSION} 启动中...")
    if settings.DEBUG:
        async with engine.begin() as conn:
            from sqlalchemy import text, inspect
            try:
                columns = await conn.run_sync(
                    lambda sync_conn: [
                        c["name"]
                        for c in inspect(sync_conn).get_columns("ai_model_configs")
                    ]
                )
            except Exception:
                columns = []
            if columns and "api_key_value" not in columns and "api_key_id" in columns:
                await conn.execute(text("DROP TABLE IF EXISTS ai_model_configs CASCADE"))
                logger.info("🔧 已清理旧版 ai_model_configs 表，将重建新表结构")
            await conn.run_sync(Base.metadata.create_all)
    logger.info("✅ 应用启动完成")
    yield
    # 关闭时释放数据库引擎
    await engine.dispose()
    logger.info("👋 应用已关闭")


# 创建 FastAPI 应用实例
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

# 配置 CORS 跨域中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 全局异常处理器：将未捕获异常转换为标准 JSON 格式
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    全局异常处理器，捕获所有未处理的异常，返回统一格式的错误响应。
    """
    logger.error(f"未捕获异常: {type(exc).__name__}: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"detail": f"服务器内部错误: {str(exc)}"},
    )


# 注册路由
app.include_router(health.router, prefix="/api", tags=["健康检查"])
app.include_router(auth.router, prefix="/api", tags=["认证"])
app.include_router(dashboard.router, prefix="/api", tags=["仪表盘"])
app.include_router(users.router, prefix="/api", tags=["用户管理"])
app.include_router(roles.router, prefix="/api", tags=["角色管理"])
app.include_router(roles.permission_router, prefix="/api", tags=["权限管理"])
app.include_router(organizations.router, prefix="/api", tags=["组织管理"])
app.include_router(apikeys.router, prefix="/api", tags=["KEY 管理"])
app.include_router(ai_models.router, prefix="/api", tags=["AI 模型配置"])
app.include_router(ai_chat.router, prefix="/api", tags=["AI 对话"])
app.include_router(test_cases.router, prefix="/api", tags=["用例管理"])


@app.get("/", summary="根路径")
async def root() -> dict:
    """
    根路径，返回应用基本信息。
    """
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }