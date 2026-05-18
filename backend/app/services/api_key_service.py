# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段三：系统设置模块，API Key 管理业务逻辑
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是
# ==============
"""
模块名：api_key_service.py
功能：API 密钥管理业务逻辑，包括生成、列表、启用/禁用、删除
依赖：app.models.api_key, app.schemas.api_key
"""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.api_key import ApiKey
from app.schemas.api_key import ApiKeyCreate


def _generate_api_key() -> Tuple[str, str, str]:
    """
    生成 API 密钥：使用 UUID4 + 随机 hex 组合。

    Returns:
        Tuple[str, str, str]: (完整密钥, 密钥前缀, 密钥哈希)。
    """
    # 生成格式：ak_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
    random_part = secrets.token_hex(24)  # 48 字符随机 hex
    full_key = f"ak_{random_part}"

    # 密钥前缀：取前 8 位明文用于列表展示
    key_prefix = full_key[:16]

    # 使用 SHA256 哈希存储完整密钥
    hashed = hashlib.sha256(full_key.encode("utf-8")).hexdigest()

    return full_key, key_prefix, hashed


async def get_api_keys_paginated(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    keyword: Optional[str] = None,
) -> Tuple[List[ApiKey], int]:
    """
    分页查询 API 密钥列表。

    Args:
        db: 异步数据库会话。
        page: 页码。
        page_size: 每页大小。
        keyword: 搜索关键词。

    Returns:
        Tuple[List[ApiKey], int]: (密钥列表, 总记录数)。
    """
    conditions = [ApiKey.is_deleted == False]

    if keyword:
        conditions.append(ApiKey.name.ilike(f"%{keyword}%"))

    count_query = select(func.count()).select_from(ApiKey).where(*conditions)
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = (
        select(ApiKey)
        .where(*conditions)
        .order_by(ApiKey.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    result = await db.execute(query)
    api_keys = list(result.scalars().all())

    return api_keys, total


async def create_api_key(
    db: AsyncSession,
    key_in: ApiKeyCreate,
    created_by_id: UUID,
) -> Tuple[ApiKey, str]:
    """
    创建新的 API 密钥。

    Args:
        db: 异步数据库会话。
        key_in: 密钥创建请求模型。
        created_by_id: 创建者用户 ID。

    Returns:
        Tuple[ApiKey, str]: (密钥 ORM 对象, 完整密钥明文)。
        注意：完整密钥仅在创建时返回一次，之后无法获取。
    """
    # 生成密钥
    full_key, key_prefix, hashed_key = _generate_api_key()

    # 计算过期时间
    expires_at = None
    if key_in.expires_in_days:
        expires_at = datetime.now(timezone.utc) + timedelta(days=key_in.expires_in_days)

    api_key = ApiKey(
        name=key_in.name,
        key_prefix=key_prefix,
        hashed_key=hashed_key,
        created_by_id=created_by_id,
        user_id=key_in.user_id,
        expires_at=expires_at,
    )
    db.add(api_key)
    await db.flush()
    await db.refresh(api_key)

    return api_key, full_key


async def toggle_api_key_status(
    db: AsyncSession,
    key_id: UUID,
    is_active: bool,
) -> ApiKey:
    """
    启用/禁用 API 密钥。

    Args:
        db: 异步数据库会话。
        key_id: 密钥 ID。
        is_active: 目标启用状态。

    Returns:
        ApiKey: 更新后的密钥对象。
    """
    result = await db.execute(
        select(ApiKey).where(
            ApiKey.id == key_id,
            ApiKey.is_deleted == False,
        )
    )
    api_key = result.scalar_one_or_none()
    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API 密钥不存在",
        )

    api_key.is_active = is_active
    await db.flush()
    await db.refresh(api_key)
    return api_key


async def delete_api_key(
    db: AsyncSession,
    key_id: UUID,
) -> None:
    """
    软删除 API 密钥。

    Args:
        db: 异步数据库会话。
        key_id: 密钥 ID。
    """
    result = await db.execute(
        select(ApiKey).where(
            ApiKey.id == key_id,
            ApiKey.is_deleted == False,
        )
    )
    api_key = result.scalar_one_or_none()
    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API 密钥不存在",
        )

    api_key.is_deleted = True
    await db.flush()