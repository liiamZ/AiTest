# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段二：用户认证与权限基础，用户相关 Pydantic Schema
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是（Schema 无 I/O）
# ==============
"""
模块名：user.py
功能：用户管理相关的 Pydantic 请求/响应模型
依赖：pydantic
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    """
    创建用户请求模型（管理员创建）。
    """

    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="用户名",
    )
    email: str = Field(
        ...,
        min_length=1,
        max_length=255,
        pattern=r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$",
        description="邮箱",
    )
    password: str = Field(
        ...,
        min_length=6,
        max_length=128,
        description="密码",
    )
    is_active: bool = Field(default=True, description="是否启用")
    is_superuser: bool = Field(default=False, description="是否超级管理员")
    role_ids: Optional[List[UUID]] = Field(
        default=None,
        description="关联角色 ID 列表",
    )


class UserUpdate(BaseModel):
    """
    更新用户请求模型。
    """

    username: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=50,
        description="用户名",
    )
    email: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=255,
        pattern=r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$",
        description="邮箱",
    )
    is_active: Optional[bool] = Field(default=None, description="是否启用")
    is_superuser: Optional[bool] = Field(default=None, description="是否超级管理员")
    role_ids: Optional[List[UUID]] = Field(
        default=None,
        description="关联角色 ID 列表",
    )


class UserPasswordReset(BaseModel):
    """
    重置密码请求模型。
    """

    new_password: str = Field(
        ...,
        min_length=6,
        max_length=128,
        description="新密码",
    )


class RoleBrief(BaseModel):
    """
    角色简要信息。
    """

    id: UUID = Field(..., description="角色 ID")
    name: str = Field(..., description="角色名称")
    code: str = Field(..., description="角色编码")

    model_config = {"from_attributes": True}


class UserResponse(BaseModel):
    """
    用户完整响应模型。
    """

    id: UUID = Field(..., description="用户 ID")
    username: str = Field(..., description="用户名")
    email: str = Field(..., description="邮箱")
    is_active: bool = Field(..., description="是否启用")
    is_superuser: bool = Field(..., description="是否超级管理员")
    roles: List[RoleBrief] = Field(default_factory=list, description="关联角色列表")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")

    model_config = {"from_attributes": True}


class UserListResponse(BaseModel):
    """
    用户分页列表响应模型。
    """

    items: List[UserResponse] = Field(..., description="用户列表")
    total: int = Field(..., description="总记录数")
    page: int = Field(..., description="当前页码")
    page_size: int = Field(..., description="每页大小")