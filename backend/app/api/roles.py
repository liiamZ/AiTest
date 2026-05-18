# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段三：系统设置模块，角色/权限 API 接口
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是
# ==============
"""
模块名：roles.py
功能：角色和权限管理 API 路由
依赖：app.services.role_service, app.core.security, app.schemas.role
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_superuser, get_current_user
from app.models.user import User
from app.schemas.role import (
    PermissionCreate,
    PermissionListResponse,
    PermissionResponse,
    PermissionUpdate,
    RoleCreate,
    RoleListResponse,
    RolePermissionAssign,
    RoleResponse,
    RoleUpdate,
)
from app.services.role_service import (
    assign_permissions_to_role,
    create_permission,
    create_role,
    delete_permission,
    delete_role,
    get_all_permissions,
    get_all_roles,
    get_permissions_paginated,
    get_role_by_id,
    get_roles_paginated,
    update_permission,
    update_role,
)

router = APIRouter(prefix="/roles", tags=["角色管理"])

# ==================== 权限管理 ====================

permission_router = APIRouter(prefix="/permissions", tags=["权限管理"])


@permission_router.get(
    "",
    response_model=PermissionListResponse,
    summary="获取权限列表",
)
async def list_permissions(
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=50, ge=1, le=200, description="每页大小"),
    keyword: Optional[str] = Query(default=None, description="搜索关键词"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PermissionListResponse:
    """分页查询权限列表。"""
    permissions, total = await get_permissions_paginated(db, page, page_size, keyword)
    return PermissionListResponse(
        items=[PermissionResponse.model_validate(p) for p in permissions],
        total=total,
    )


@permission_router.get(
    "/all",
    response_model=list[PermissionResponse],
    summary="获取所有权限",
)
async def list_all_permissions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PermissionResponse]:
    """获取所有权限列表（不分页，用于角色分配）。"""
    permissions = await get_all_permissions(db)
    return [PermissionResponse.model_validate(p) for p in permissions]


@permission_router.post(
    "",
    response_model=PermissionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建权限",
)
async def create_permission_api(
    permission_in: PermissionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> PermissionResponse:
    """创建新权限，需要超级管理员权限。"""
    permission = await create_permission(db, permission_in)
    return PermissionResponse.model_validate(permission)


@permission_router.put(
    "/{permission_id}",
    response_model=PermissionResponse,
    summary="更新权限",
)
async def update_permission_api(
    permission_id: UUID,
    permission_in: PermissionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> PermissionResponse:
    """更新权限信息，需要超级管理员权限。"""
    permission = await update_permission(db, permission_id, permission_in)
    return PermissionResponse.model_validate(permission)


@permission_router.delete(
    "/{permission_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除权限",
)
async def delete_permission_api(
    permission_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> None:
    """软删除权限，需要超级管理员权限。"""
    await delete_permission(db, permission_id)


# ==================== 角色管理 ====================


@router.get(
    "",
    response_model=RoleListResponse,
    summary="获取角色列表",
)
async def list_roles(
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页大小"),
    keyword: Optional[str] = Query(default=None, description="搜索关键词"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RoleListResponse:
    """分页查询角色列表。"""
    roles, total = await get_roles_paginated(db, page, page_size, keyword)
    return RoleListResponse(
        items=[RoleResponse.model_validate(r) for r in roles],
        total=total,
    )


@router.get(
    "/all",
    response_model=list[RoleResponse],
    summary="获取所有角色",
)
async def list_all_roles(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[RoleResponse]:
    """获取所有角色列表（不分页，用于用户分配）。"""
    roles = await get_all_roles(db)
    return [RoleResponse.model_validate(r) for r in roles]


@router.get(
    "/{role_id}",
    response_model=RoleResponse,
    summary="获取角色详情",
)
async def get_role(
    role_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RoleResponse:
    """根据 ID 获取角色详情（含权限列表）。"""
    role = await get_role_by_id(db, role_id)
    if role is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="角色不存在")
    return RoleResponse.model_validate(role)


@router.post(
    "",
    response_model=RoleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建角色",
)
async def create_role_api(
    role_in: RoleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> RoleResponse:
    """创建新角色，可同时分配权限，需要超级管理员权限。"""
    role = await create_role(db, role_in)
    return RoleResponse.model_validate(role)


@router.put(
    "/{role_id}",
    response_model=RoleResponse,
    summary="更新角色",
)
async def update_role_api(
    role_id: UUID,
    role_in: RoleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> RoleResponse:
    """更新角色信息和权限关联，需要超级管理员权限。"""
    role = await update_role(db, role_id, role_in)
    return RoleResponse.model_validate(role)


@router.delete(
    "/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除角色",
)
async def delete_role_api(
    role_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> None:
    """软删除角色（系统内置角色不可删除），需要超级管理员权限。"""
    await delete_role(db, role_id)


@router.get(
    "/{role_id}/permissions",
    response_model=list[PermissionResponse],
    summary="查询角色权限",
)
async def get_role_permissions(
    role_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PermissionResponse]:
    """查询指定角色的权限列表。"""
    role = await get_role_by_id(db, role_id)
    if role is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="角色不存在")
    return [PermissionResponse.model_validate(p) for p in role.permissions]


@router.put(
    "/{role_id}/permissions",
    response_model=RoleResponse,
    summary="分配角色权限",
)
async def assign_role_permissions(
    role_id: UUID,
    permission_in: RolePermissionAssign,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> RoleResponse:
    """为角色分配权限（全量替换），需要超级管理员权限。"""
    role = await assign_permissions_to_role(db, role_id, permission_in.permission_ids)
    return RoleResponse.model_validate(role)