# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段二+三：用户管理 API 接口（CRUD、分页、角色分配）
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是
# ==============
"""
模块名：users.py
功能：用户管理 API 路由，包括用户 CRUD、分页查询、密码重置
依赖：app.services.user_service, app.core.security, app.schemas.user
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.permissions import require_permission
from app.core.security import get_current_superuser, get_current_user
from app.models.user import User
from app.schemas.user import (
    UserCreate,
    UserListResponse,
    UserPasswordReset,
    UserResponse,
    UserUpdate,
)
from app.services.user_service import (
    create_user,
    delete_user,
    get_all_users,
    get_user_by_id,
    get_users_paginated,
    reset_user_password,
    update_user,
)

router = APIRouter(prefix="/users", tags=["用户管理"])


@router.get(
    "",
    response_model=UserListResponse,
    summary="获取用户列表",
)
async def list_users(
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页大小"),
    keyword: Optional[str] = Query(default=None, description="搜索关键词"),
    is_active: Optional[bool] = Query(default=None, description="启用状态筛选"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserListResponse:
    """
    分页查询用户列表，支持关键词搜索和状态筛选。
    需要登录才能访问。
    """
    users, total = await get_users_paginated(
        db,
        page=page,
        page_size=page_size,
        keyword=keyword,
        is_active=is_active,
    )

    return UserListResponse(
        items=[UserResponse.model_validate(u) for u in users],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/all",
    response_model=list[UserResponse],
    summary="获取所有用户",
)
async def list_all_users(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[UserResponse]:
    """获取所有用户列表（不分页，用于下拉选择）。"""
    users = await get_all_users(db)
    return [UserResponse.model_validate(u) for u in users]


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="获取用户详情",
)
async def get_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """
    根据 ID 获取用户详细信息。
    """
    user = await get_user_by_id(db, user_id)
    if user is None:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在",
        )
    return UserResponse.model_validate(user)


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建用户",
)
async def create_user_api(
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> UserResponse:
    """
    管理员创建新用户，可同时分配角色。
    需要超级管理员权限。
    """
    user = await create_user(db, user_in)
    return UserResponse.model_validate(user)


@router.put(
    "/{user_id}",
    response_model=UserResponse,
    summary="更新用户",
)
async def update_user_api(
    user_id: UUID,
    user_in: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> UserResponse:
    """
    更新用户信息和角色关联。
    需要超级管理员权限。
    """
    user = await update_user(db, user_id, user_in)
    return UserResponse.model_validate(user)


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除用户",
)
async def delete_user_api(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> None:
    """
    软删除用户（设置 is_deleted 标记）。
    需要超级管理员权限。
    """
    await delete_user(db, user_id)


@router.put(
    "/{user_id}/reset-password",
    status_code=status.HTTP_200_OK,
    summary="重置用户密码",
)
async def reset_password_api(
    user_id: UUID,
    password_in: UserPasswordReset,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> dict:
    """
    管理员重置用户密码。
    需要超级管理员权限。
    """
    await reset_user_password(db, user_id, password_in.new_password)
    return {"detail": "密码重置成功"}