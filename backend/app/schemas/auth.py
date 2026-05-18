# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段二：用户认证与权限基础，认证相关 Pydantic Schema
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是（Schema 无 I/O）
# ==============
"""
模块名：auth.py
功能：认证相关的 Pydantic 请求/响应模型
依赖：pydantic
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class UserRegister(BaseModel):
    """
    用户注册请求模型。
    """

    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="用户名，3-50 个字符",
        examples=["zhangsan"],
    )
    email: str = Field(
        ...,
        min_length=1,
        max_length=255,
        pattern=r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$",
        description="邮箱地址",
        examples=["zhangsan@example.com"],
    )
    password: str = Field(
        ...,
        min_length=6,
        max_length=128,
        description="密码，6-128 个字符",
        examples=["password123"],
    )


class UserLogin(BaseModel):
    """
    用户登录请求模型，支持用户名或邮箱登录。
    """

    username: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="用户名或邮箱",
        examples=["zhangsan"],
    )
    password: str = Field(
        ...,
        min_length=1,
        description="密码",
        examples=["password123"],
    )


class TokenResponse(BaseModel):
    """
    JWT Token 响应模型。
    """

    access_token: str = Field(..., description="JWT 访问令牌")
    token_type: str = Field(default="bearer", description="令牌类型")


class UserInfoResponse(BaseModel):
    """
    用户基本信息响应模型。
    """

    id: UUID = Field(..., description="用户 ID")
    username: str = Field(..., description="用户名")
    email: str = Field(..., description="邮箱")
    is_active: bool = Field(..., description="账户启用状态")
    is_superuser: bool = Field(..., description="超级管理员标记")
    created_at: datetime = Field(..., description="创建时间")

    model_config = {"from_attributes": True}


class LoginResponse(BaseModel):
    """
    登录完整响应模型，包含 Token 和用户信息。
    """

    access_token: str = Field(..., description="JWT 访问令牌")
    token_type: str = Field(default="bearer", description="令牌类型")
    user: UserInfoResponse = Field(..., description="用户信息")