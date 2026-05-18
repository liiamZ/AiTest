# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段三：系统设置模块，角色/权限业务逻辑
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是
# ==============
"""
模块名：role_service.py
功能：角色和权限管理业务逻辑，包括 CRUD、权限分配
依赖：app.models.role, app.schemas.role
"""
from typing import List, Optional, Tuple
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.role import Permission, Role
from app.schemas.role import (
    PermissionCreate,
    PermissionUpdate,
    RoleCreate,
    RoleUpdate,
)


async def get_permissions_paginated(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 50,
    keyword: Optional[str] = None,
) -> Tuple[List[Permission], int]:
    """
    分页查询权限列表。

    Args:
        db: 异步数据库会话。
        page: 页码。
        page_size: 每页大小。
        keyword: 搜索关键词。

    Returns:
        Tuple[List[Permission], int]: (权限列表, 总记录数)。
    """
    conditions = [Permission.is_deleted == False]

    if keyword:
        conditions.append(
            Permission.name.ilike(f"%{keyword}%")
            | Permission.code.ilike(f"%{keyword}%")
        )

    count_query = select(func.count()).select_from(Permission).where(*conditions)
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = (
        select(Permission)
        .where(*conditions)
        .order_by(Permission.resource, Permission.action)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    result = await db.execute(query)
    permissions = list(result.scalars().all())

    return permissions, total


async def get_all_permissions(db: AsyncSession) -> List[Permission]:
    """
    获取所有权限列表（不分页）。

    Args:
        db: 异步数据库会话。

    Returns:
        List[Permission]: 所有权限列表。
    """
    result = await db.execute(
        select(Permission)
        .where(Permission.is_deleted == False)
        .order_by(Permission.resource, Permission.action)
    )
    return list(result.scalars().all())


async def create_permission(
    db: AsyncSession,
    permission_in: PermissionCreate,
) -> Permission:
    """
    创建新权限。

    Args:
        db: 异步数据库会话。
        permission_in: 权限创建请求模型。

    Returns:
        Permission: 新创建的权限对象。

    Raises:
        HTTPException 400: 权限编码已存在时抛出。
    """
    existing = await db.execute(
        select(Permission).where(
            Permission.code == permission_in.code,
            Permission.is_deleted == False,
        )
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="权限编码已存在",
        )

    permission = Permission(**permission_in.model_dump())
    db.add(permission)
    await db.flush()
    await db.refresh(permission)
    return permission


async def update_permission(
    db: AsyncSession,
    permission_id: UUID,
    permission_in: PermissionUpdate,
) -> Permission:
    """
    更新权限信息。

    Args:
        db: 异步数据库会话。
        permission_id: 权限 ID。
        permission_in: 权限更新请求模型。

    Returns:
        Permission: 更新后的权限对象。
    """
    result = await db.execute(
        select(Permission).where(
            Permission.id == permission_id,
            Permission.is_deleted == False,
        )
    )
    permission = result.scalar_one_or_none()
    if permission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="权限不存在",
        )

    update_data = permission_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(permission, field, value)

    await db.flush()
    await db.refresh(permission)
    return permission


async def delete_permission(
    db: AsyncSession,
    permission_id: UUID,
) -> None:
    """
    软删除权限。

    Args:
        db: 异步数据库会话。
        permission_id: 权限 ID。
    """
    result = await db.execute(
        select(Permission).where(
            Permission.id == permission_id,
            Permission.is_deleted == False,
        )
    )
    permission = result.scalar_one_or_none()
    if permission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="权限不存在",
        )

    permission.is_deleted = True
    await db.flush()


async def get_roles_paginated(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    keyword: Optional[str] = None,
) -> Tuple[List[Role], int]:
    """
    分页查询角色列表。

    Args:
        db: 异步数据库会话。
        page: 页码。
        page_size: 每页大小。
        keyword: 搜索关键词。

    Returns:
        Tuple[List[Role], int]: (角色列表, 总记录数)。
    """
    conditions = [Role.is_deleted == False]

    if keyword:
        conditions.append(
            Role.name.ilike(f"%{keyword}%")
            | Role.code.ilike(f"%{keyword}%")
        )

    count_query = select(func.count()).select_from(Role).where(*conditions)
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = (
        select(Role)
        .where(*conditions)
        .options(selectinload(Role.permissions))
        .order_by(Role.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    result = await db.execute(query)
    roles = list(result.scalars().all())

    return roles, total


async def get_all_roles(db: AsyncSession) -> List[Role]:
    """
    获取所有角色列表（不分页，用于下拉选择）。

    Args:
        db: 异步数据库会话。

    Returns:
        List[Role]: 所有角色列表。
    """
    result = await db.execute(
        select(Role)
        .where(Role.is_deleted == False)
        .options(selectinload(Role.permissions))
        .order_by(Role.name)
    )
    return list(result.scalars().all())


async def get_role_by_id(
    db: AsyncSession,
    role_id: UUID,
) -> Optional[Role]:
    """
    根据 ID 查询角色（含权限关联）。

    Args:
        db: 异步数据库会话。
        role_id: 角色 ID。

    Returns:
        Optional[Role]: 角色对象。
    """
    result = await db.execute(
        select(Role)
        .where(Role.id == role_id, Role.is_deleted == False)
        .options(selectinload(Role.permissions))
    )
    return result.scalar_one_or_none()


async def create_role(
    db: AsyncSession,
    role_in: RoleCreate,
) -> Role:
    """
    创建新角色。

    Args:
        db: 异步数据库会话。
        role_in: 角色创建请求模型。

    Returns:
        Role: 新创建的角色对象。
    """
    existing = await db.execute(
        select(Role).where(
            Role.code == role_in.code,
            Role.is_deleted == False,
        )
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="角色编码已存在",
        )

    role = Role(
        name=role_in.name,
        code=role_in.code,
        description=role_in.description,
    )

    # 分配权限
    if role_in.permission_ids:
        perm_result = await db.execute(
            select(Permission).where(Permission.id.in_(role_in.permission_ids))
        )
        role.permissions = list(perm_result.scalars().all())

    db.add(role)
    await db.flush()
    await db.refresh(role)
    return role


async def update_role(
    db: AsyncSession,
    role_id: UUID,
    role_in: RoleUpdate,
) -> Role:
    """
    更新角色信息。

    Args:
        db: 异步数据库会话。
        role_id: 角色 ID。
        role_in: 角色更新请求模型。

    Returns:
        Role: 更新后的角色对象。
    """
    role = await get_role_by_id(db, role_id)
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="角色不存在",
        )

    # 系统内置角色不允许修改名称和编码
    if role.is_system:
        if role_in.name is not None or role_in.code is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="系统内置角色不允许修改名称和编码",
            )

    update_data = role_in.model_dump(exclude_unset=True, exclude={"permission_ids"})
    for field, value in update_data.items():
        setattr(role, field, value)

    # 更新权限关联
    if role_in.permission_ids is not None:
        perm_result = await db.execute(
            select(Permission).where(Permission.id.in_(role_in.permission_ids))
        )
        role.permissions = list(perm_result.scalars().all())

    await db.flush()
    await db.refresh(role)
    return role


async def delete_role(
    db: AsyncSession,
    role_id: UUID,
) -> None:
    """
    软删除角色。

    Args:
        db: 异步数据库会话。
        role_id: 角色 ID。
    """
    role = await get_role_by_id(db, role_id)
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="角色不存在",
        )

    if role.is_system:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="系统内置角色不允许删除",
        )

    role.is_deleted = True
    await db.flush()


async def assign_permissions_to_role(
    db: AsyncSession,
    role_id: UUID,
    permission_ids: List[UUID],
) -> Role:
    """
    为角色分配权限。

    Args:
        db: 异步数据库会话。
        role_id: 角色 ID。
        permission_ids: 权限 ID 列表。

    Returns:
        Role: 更新后的角色对象。
    """
    role = await get_role_by_id(db, role_id)
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="角色不存在",
        )

    perm_result = await db.execute(
        select(Permission).where(Permission.id.in_(permission_ids))
    )
    role.permissions = list(perm_result.scalars().all())

    await db.flush()
    await db.refresh(role)
    return role