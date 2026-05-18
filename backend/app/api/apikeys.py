# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段三：系统设置模块，API Key 管理 API 接口
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是
# ==============
"""
模块名：apikeys.py
功能：API 密钥管理 API 路由，包括生成、列表、启用/禁用、删除
依赖：app.services.api_key_service, app.core.security, app.schemas.api_key
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_superuser, get_current_user
from app.models.user import User
from app.schemas.api_key import (
    ApiKeyCreate,
    ApiKeyCreateResponse,
    ApiKeyListResponse,
    ApiKeyResponse,
    ApiKeyToggle,
)
from app.services.api_key_service import (
    create_api_key,
    delete_api_key,
    get_api_keys_paginated,
    toggle_api_key_status,
)

router = APIRouter(prefix="/api-keys", tags=["KEY 管理"])


@router.get(
    "",
    response_model=ApiKeyListResponse,
    summary="获取 API 密钥列表",
)
async def list_api_keys(
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页大小"),
    keyword: Optional[str] = Query(default=None, description="搜索关键词"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiKeyListResponse:
    """分页查询 API 密钥列表（不包含完整密钥）。"""
    keys, total = await get_api_keys_paginated(db, page, page_size, keyword)
    return ApiKeyListResponse(
        items=[ApiKeyResponse.model_validate(k) for k in keys],
        total=total,
    )


@router.post(
    "",
    response_model=ApiKeyCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="生成 API 密钥",
)
async def create_api_key_api(
    key_in: ApiKeyCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> ApiKeyCreateResponse:
    """
    生成新的 API 密钥。
    完整密钥仅在创建时返回一次，请妥善保管。
    需要超级管理员权限。
    """
    api_key, full_key = await create_api_key(db, key_in, current_user.id)
    return ApiKeyCreateResponse(
        id=api_key.id,
        name=api_key.name,
        full_key=full_key,
        key_prefix=api_key.key_prefix,
        is_active=api_key.is_active,
        expires_at=api_key.expires_at,
        created_at=api_key.created_at,
    )


@router.put(
    "/{key_id}/toggle",
    response_model=ApiKeyResponse,
    summary="启用/禁用 API 密钥",
)
async def toggle_api_key(
    key_id: UUID,
    toggle_in: ApiKeyToggle,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> ApiKeyResponse:
    """启用或禁用指定的 API 密钥，需要超级管理员权限。"""
    api_key = await toggle_api_key_status(db, key_id, toggle_in.is_active)
    return ApiKeyResponse.model_validate(api_key)


@router.delete(
    "/{key_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除 API 密钥",
)
async def delete_api_key_api(
    key_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> None:
    """软删除 API 密钥，需要超级管理员权限。"""
    await delete_api_key(db, key_id)