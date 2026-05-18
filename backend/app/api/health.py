# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段一：项目脚手架与基础框架，健康检查接口
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是
# ==============
"""
模块名：health.py
功能：健康检查接口，用于验证后端服务运行状态和数据库连接
依赖：app.core.database
"""
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db

router = APIRouter()


@router.get(
    "/health",
    summary="健康检查",
    description="检查后端服务运行状态和数据库连接是否正常",
)
async def health_check(
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    健康检查接口：验证服务运行状态和数据库连接。

    Args:
        db: 异步数据库会话，由 FastAPI 依赖注入。

    Returns:
        dict: 包含服务状态、数据库状态和版本信息的字典。
    """
    db_status = "healthy"
    try:
        # 执行简单查询验证数据库连接
        await db.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    return {
        "status": "running",
        "database": db_status,
        "version": "0.1.0",
    }