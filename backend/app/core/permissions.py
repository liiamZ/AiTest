# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段二：用户认证与权限基础，权限校验装饰器
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是
# ==============
"""
模块名：permissions.py
功能：权限校验依赖注入函数，用于 API 接口的细粒度权限控制
依赖：app.core.security, app.models.user, app.models.role
"""
from typing import List

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User


def require_permission(permission_code: str):
    """
    权限校验依赖注入工厂函数：生成一个 FastAPI 依赖项，用于校验当前用户是否拥有指定权限。

    用法示例：
        @router.post("/users", dependencies=[Depends(require_permission("user:create"))])

    Args:
        permission_code: 需要的权限编码，如 "user:create"。

    Returns:
        Callable: FastAPI 依赖注入函数。
    """

    async def permission_checker(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        """
        校验当前用户是否拥有指定权限。

        Args:
            current_user: 当前登录用户。
            db: 异步数据库会话。

        Returns:
            User: 校验通过的用户对象。

        Raises:
            HTTPException 403: 权限不足时抛出。
        """
        # 超级管理员拥有所有权限，直接放行
        if current_user.is_superuser:
            return current_user

        # 重新查询用户及其角色和权限（确保加载最新数据）
        result = await db.execute(
            select(User)
            .where(User.id == current_user.id)
            .options(
                selectinload(User.roles).selectinload("permissions")
            )
        )
        user_with_roles = result.scalar_one_or_none()

        if user_with_roles is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="用户不存在",
            )

        # 遍历用户的所有角色，检查是否拥有所需权限
        for role in user_with_roles.roles:
            for permission in role.permissions:
                if permission.code == permission_code:
                    return current_user

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"权限不足，需要权限: {permission_code}",
        )

    return permission_checker


def require_permissions(permission_codes: List[str]):
    """
    多权限校验依赖注入工厂函数：校验当前用户是否拥有所有指定权限（AND 逻辑）。

    Args:
        permission_codes: 需要的权限编码列表。

    Returns:
        Callable: FastAPI 依赖注入函数。
    """

    async def permissions_checker(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        """
        校验当前用户是否拥有所有指定权限。

        Args:
            current_user: 当前登录用户。
            db: 异步数据库会话。

        Returns:
            User: 校验通过的用户对象。

        Raises:
            HTTPException 403: 任一权限不足时抛出。
        """
        # 超级管理员拥有所有权限
        if current_user.is_superuser:
            return current_user

        # 重新查询用户及其角色和权限
        result = await db.execute(
            select(User)
            .where(User.id == current_user.id)
            .options(
                selectinload(User.roles).selectinload("permissions")
            )
        )
        user_with_roles = result.scalar_one_or_none()

        if user_with_roles is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="用户不存在",
            )

        # 收集用户拥有的所有权限编码
        user_permissions: set[str] = set()
        for role in user_with_roles.roles:
            for permission in role.permissions:
                user_permissions.add(permission.code)

        # 检查是否拥有所有需要的权限
        missing = set(permission_codes) - user_permissions
        if missing:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"权限不足，缺少权限: {', '.join(missing)}",
            )

        return current_user

    return permissions_checker