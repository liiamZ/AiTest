# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段二：用户认证与权限基础，JWT 令牌与密码哈希工具
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是（纯工具函数，无 I/O）
# ==============
"""
模块名：security.py
功能：JWT Token 生成与校验、密码哈希与验证、获取当前用户依赖注入
依赖：python-jose, bcrypt, app.core.config, app.models.user
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证明文密码与哈希密码是否匹配。

    Args:
        plain_password: 用户输入的明文密码。
        hashed_password: 数据库中存储的 bcrypt 哈希密码。

    Returns:
        bool: 密码匹配返回 True，否则返回 False。
    """
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


def hash_password(password: str) -> str:
    """
    使用 bcrypt 算法对明文密码进行哈希处理。

    Args:
        password: 明文密码。

    Returns:
        str: bcrypt 哈希后的密码字符串。
    """
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(),
    ).decode("utf-8")


def create_access_token(
    user_id: UUID,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    创建 JWT 访问令牌。

    Args:
        user_id: 用户 UUID。
        expires_delta: 令牌过期时间增量，默认使用配置中的 ACCESS_TOKEN_EXPIRE_MINUTES。

    Returns:
        str: 编码后的 JWT 令牌字符串。
    """
    if expires_delta is None:
        # JWT 令牌有效期固定为 8 小时，超时前端自动刷新
        expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    now = datetime.now(timezone.utc)
    expire = now + expires_delta

    payload = {
        "sub": str(user_id),  # JWT 主题字段存储用户 ID
        "iat": now,  # 签发时间
        "exp": expire,  # 过期时间
        "type": "access",  # 令牌类型
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> Optional[dict]:
    """
    解码并验证 JWT 访问令牌。

    Args:
        token: JWT 令牌字符串。

    Returns:
        Optional[dict]: 解码后的 payload 字典，验证失败返回 None。
    """
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        # 验证令牌类型
        if payload.get("type") != "access":
            return None
        return payload
    except JWTError:
        return None


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    FastAPI 依赖注入函数：从请求头解析 JWT Token，获取当前登录用户。

    Args:
        token: 从 Authorization 头提取的 Bearer Token。
        db: 异步数据库会话。

    Returns:
        User: 当前登录的用户 ORM 对象。

    Raises:
        HTTPException 401: Token 无效或用户不存在/已禁用时抛出。
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证凭据，请重新登录",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # 解码 JWT Token
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    # 从 payload 中提取用户 ID
    user_id_str: Optional[str] = payload.get("sub")
    if user_id_str is None:
        raise credentials_exception

    try:
        user_id = UUID(user_id_str)
    except ValueError:
        raise credentials_exception

    # 查询用户
    result = await db.execute(
        select(User).where(User.id == user_id, User.is_deleted == False)
    )
    user = result.scalar_one_or_none()

    if user is None:
        raise credentials_exception

    # 检查账户是否被禁用
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="账户已被禁用，请联系管理员",
        )

    return user


async def get_current_superuser(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    FastAPI 依赖注入函数：获取当前登录用户，并验证是否为超级管理员。

    Args:
        current_user: 当前登录用户。

    Returns:
        User: 超级管理员用户对象。

    Raises:
        HTTPException 403: 当前用户不是超级管理员时抛出。
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足，需要超级管理员权限",
        )
    return current_user