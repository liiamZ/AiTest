# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段三：系统设置模块，仪表盘统计 API
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是
# ==============
"""
模块名：dashboard.py
功能：仪表盘统计 API，提供系统概览数据
依赖：app.core.database, app.models
"""
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.ai_model import AiModelConfig
from app.models.organization import Organization
from app.models.role import Role
from app.models.test_case import TestCase
from app.models.user import User

router = APIRouter(prefix="/dashboard", tags=["仪表盘"])


@router.get(
    "/stats",
    summary="获取仪表盘统计数据",
)
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """
    获取系统概览统计数据：用户数、角色数、组织数、AI 模型配置数。
    """
    # 统计用户总数
    users_count_result = await db.execute(
        select(func.count()).select_from(User).where(User.is_deleted == False)
    )
    users_count = users_count_result.scalar() or 0

    # 统计角色总数
    roles_count_result = await db.execute(
        select(func.count()).select_from(Role).where(Role.is_deleted == False)
    )
    roles_count = roles_count_result.scalar() or 0

    # 统计组织总数
    orgs_count_result = await db.execute(
        select(func.count()).select_from(Organization).where(Organization.is_deleted == False)
    )
    orgs_count = orgs_count_result.scalar() or 0

    # 统计 AI 模型配置总数
    models_count_result = await db.execute(
        select(func.count()).select_from(AiModelConfig).where(AiModelConfig.is_deleted == False)
    )
    models_count = models_count_result.scalar() or 0

    # 统计测试用例总数
    cases_count_result = await db.execute(
        select(func.count()).select_from(TestCase).where(TestCase.is_deleted == False)
    )
    cases_count = cases_count_result.scalar() or 0

    return {
        "users_count": users_count,
        "roles_count": roles_count,
        "organizations_count": orgs_count,
        "ai_models_count": models_count,
        "test_cases_count": cases_count,
    }