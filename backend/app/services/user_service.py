# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段二：用户认证与权限基础，用户管理业务逻辑
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是
# ==============
"""
模块名：user_service.py
功能：用户管理业务逻辑，包括 CRUD、分页查询、角色关联
依赖：app.models.user, app.models.role, app.core.security
"""
from typing import List, Optional, Tuple
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import hash_password
from app.models.role import Role
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate


async def get_user_by_id(
    db: AsyncSession,
    user_id: UUID,
) -> Optional[User]:
    """
    根据 ID 查询用户（含角色关联）。

    Args:
        db: 异步数据库会话。
        user_id: 用户 UUID。

    Returns:
        Optional[User]: 用户对象，不存在返回 None。
    """
    result = await db.execute(
        select(User)
        .where(User.id == user_id, User.is_deleted == False)
        .options(selectinload(User.roles))
    )
    return result.scalar_one_or_none()


async def get_users_paginated(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    keyword: Optional[str] = None,
    is_active: Optional[bool] = None,
) -> Tuple[List[User], int]:
    """
    分页查询用户列表，支持关键词搜索和状态筛选。

    Args:
        db: 异步数据库会话。
        page: 页码，从 1 开始。
        page_size: 每页大小。
        keyword: 搜索关键词（匹配用户名或邮箱）。
        is_active: 启用状态筛选。

    Returns:
        Tuple[List[User], int]: (用户列表, 总记录数)。
    """
    # 构建基础查询条件
    conditions = [User.is_deleted == False]

    if keyword:
        # 模糊搜索用户名或邮箱
        keyword_filter = or_(
            User.username.ilike(f"%{keyword}%"),
            User.email.ilike(f"%{keyword}%"),
        )
        conditions.append(keyword_filter)

    if is_active is not None:
        conditions.append(User.is_active == is_active)

    # 查询总记录数
    count_query = select(func.count()).select_from(User).where(*conditions)
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # 分页查询用户列表
    query = (
        select(User)
        .where(*conditions)
        .options(selectinload(User.roles))
        .order_by(User.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    result = await db.execute(query)
    users = list(result.scalars().all())

    return users, total


async def create_user(
    db: AsyncSession,
    user_create: UserCreate,
) -> User:
    """
    创建新用户（管理员操作），支持同时分配角色。

    Args:
        db: 异步数据库会话。
        user_create: 用户创建请求模型。

    Returns:
        User: 新创建的用户对象。

    Raises:
        HTTPException 400: 用户名或邮箱已存在时抛出。
    """
    # 检查用户名或邮箱是否已存在
    existing = await db.execute(
        select(User).where(
            or_(User.username == user_create.username, User.email == user_create.email),
            User.is_deleted == False,
        )
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名或邮箱已存在",
        )

    # 创建用户
    user = User(
        username=user_create.username,
        email=user_create.email,
        hashed_password=hash_password(user_create.password),
        is_active=user_create.is_active,
        is_superuser=user_create.is_superuser,
    )

    # 分配角色
    if user_create.role_ids:
        roles_result = await db.execute(
            select(Role).where(Role.id.in_(user_create.role_ids))
        )
        user.roles = list(roles_result.scalars().all())

    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


async def update_user(
    db: AsyncSession,
    user_id: UUID,
    user_update: UserUpdate,
) -> User:
    """
    更新用户信息。

    Args:
        db: 异步数据库会话。
        user_id: 用户 UUID。
        user_update: 用户更新请求模型。

    Returns:
        User: 更新后的用户对象。

    Raises:
        HTTPException 404: 用户不存在时抛出。
    """
    user = await get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在",
        )

    # 更新基本字段
    update_data = user_update.model_dump(exclude_unset=True, exclude={"role_ids"})

    # 如果更新了用户名或邮箱，检查唯一性
    if "username" in update_data and update_data["username"] != user.username:
        existing = await db.execute(
            select(User).where(
                User.username == update_data["username"],
                User.id != user_id,
                User.is_deleted == False,
            )
        )
        if existing.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="用户名已存在",
            )

    if "email" in update_data and update_data["email"] != user.email:
        existing = await db.execute(
            select(User).where(
                User.email == update_data["email"],
                User.id != user_id,
                User.is_deleted == False,
            )
        )
        if existing.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已存在",
            )

    for field, value in update_data.items():
        setattr(user, field, value)

    # 更新角色关联
    if user_update.role_ids is not None:
        roles_result = await db.execute(
            select(Role).where(Role.id.in_(user_update.role_ids))
        )
        user.roles = list(roles_result.scalars().all())

    await db.flush()
    await db.refresh(user)
    return user


async def delete_user(
    db: AsyncSession,
    user_id: UUID,
) -> None:
    """
    软删除用户。

    Args:
        db: 异步数据库会话。
        user_id: 用户 UUID。

    Raises:
        HTTPException 404: 用户不存在时抛出。
    """
    user = await get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在",
        )

    # 软删除：设置 is_deleted 标记
    user.is_deleted = True
    await db.flush()


async def get_all_users(
    db: AsyncSession,
) -> List[User]:
    """
    获取所有未删除的用户列表（不分页，用于下拉选择等场景）。

    Args:
        db: 异步数据库会话。

    Returns:
        List[User]: 用户列表。
    """
    result = await db.execute(
        select(User)
        .where(User.is_deleted == False)
        .order_by(User.username)
    )
    return list(result.scalars().all())


async def reset_user_password(
    db: AsyncSession,
    user_id: UUID,
    new_password: str,
) -> None:
    """
    重置用户密码。

    Args:
        db: 异步数据库会话。
        user_id: 用户 UUID。
        new_password: 新密码（明文）。

    Raises:
        HTTPException 404: 用户不存在时抛出。
    """
    user = await get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在",
        )

    # 使用 bcrypt 哈希新密码
    user.hashed_password = hash_password(new_password)
    await db.flush()