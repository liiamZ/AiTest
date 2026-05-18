# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段二：用户认证与权限基础，认证 API 接口
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是
# ==============
"""
模块名：auth.py
功能：用户认证 API 路由，包括注册、登录、获取当前用户信息
依赖：app.services.auth_service, app.core.security, app.schemas.auth
"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.auth import (
    LoginResponse,
    TokenResponse,
    UserInfoResponse,
    UserLogin,
    UserRegister,
)
from app.services.auth_service import login_user, register_user

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post(
    "/register",
    response_model=UserInfoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="用户注册",
)
async def register(
    user_in: UserRegister,
    db: AsyncSession = Depends(get_db),
) -> UserInfoResponse:
    """
    注册新用户，密码使用 bcrypt 加密存储。
    返回 400 错误如果用户名或邮箱已存在。
    """
    user = await register_user(db, user_in)
    return UserInfoResponse.model_validate(user)


@router.post(
    "/login",
    response_model=LoginResponse,
    summary="用户登录",
)
async def login(
    user_in: UserLogin,
    db: AsyncSession = Depends(get_db),
) -> LoginResponse:
    """
    用户登录接口，支持用户名或邮箱登录。
    登录成功返回 JWT access_token 和用户信息。
    返回 401 错误如果用户名或密码错误。
    """
    return await login_user(db, user_in.username, user_in.password)


@router.get(
    "/me",
    response_model=UserInfoResponse,
    summary="获取当前用户信息",
)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
) -> UserInfoResponse:
    """
    获取当前登录用户的详细信息。
    需要在请求头中携带有效的 Bearer Token。
    """
    return UserInfoResponse.model_validate(current_user)