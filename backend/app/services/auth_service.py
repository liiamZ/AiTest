# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段二：用户认证与权限基础，认证业务逻辑服务
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是
# ==============
"""
模块名：auth_service.py
功能：用户认证业务逻辑，包括注册、登录、Token 生成
依赖：app.core.security, app.models.user, app.schemas.auth
"""
from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import LoginResponse, TokenResponse, UserInfoResponse, UserRegister


async def register_user(
    db: AsyncSession,
    user_register: UserRegister,
) -> User:
    """
    注册新用户并持久化到数据库。

    Args:
        db: 异步数据库会话。
        user_register: Pydantic 校验后的用户注册模型。

    Returns:
        User: 新创建的 User ORM 对象。

    Raises:
        HTTPException 400: 用户名或邮箱已存在时抛出。
    """
    # 检查用户名是否已存在
    existing_user = await db.execute(
        select(User).where(
            or_(
                User.username == user_register.username,
                User.email == user_register.email,
            ),
            User.is_deleted == False,
        )
    )
    if existing_user.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名或邮箱已存在",
        )

    # 使用 bcrypt 哈希密码，cost factor=12 平衡安全与性能
    hashed = hash_password(user_register.password)

    # 创建用户对象
    user = User(
        username=user_register.username,
        email=user_register.email,
        hashed_password=hashed,
    )
    db.add(user)
    await db.flush()  # 刷新以获取数据库生成的 ID
    await db.refresh(user)
    return user


async def authenticate_user(
    db: AsyncSession,
    username: str,
    password: str,
) -> Optional[User]:
    """
    验证用户凭据：根据用户名或邮箱查找用户并验证密码。

    Args:
        db: 异步数据库会话。
        username: 用户名或邮箱。
        password: 明文密码。

    Returns:
        Optional[User]: 验证成功返回 User 对象，失败返回 None。
    """
    # 支持用户名或邮箱登录
    result = await db.execute(
        select(User).where(
            or_(User.username == username, User.email == username),
            User.is_deleted == False,
        )
    )
    user = result.scalar_one_or_none()

    if user is None:
        return None

    # 验证密码
    if not verify_password(password, user.hashed_password):
        return None

    # 检查账户是否被禁用
    if not user.is_active:
        return None

    return user


async def login_user(
    db: AsyncSession,
    username: str,
    password: str,
) -> LoginResponse:
    """
    用户登录：验证凭据并生成 JWT Token。

    Args:
        db: 异步数据库会话。
        username: 用户名或邮箱。
        password: 明文密码。

    Returns:
        LoginResponse: 包含 Token 和用户信息的响应。

    Raises:
        HTTPException 401: 用户名或密码错误时抛出。
    """
    user = await authenticate_user(db, username, password)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 生成 JWT 访问令牌
    access_token = create_access_token(user.id)

    # 构建用户信息响应
    user_info = UserInfoResponse.model_validate(user)

    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        user=user_info,
    )