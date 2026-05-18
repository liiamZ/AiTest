# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段三：系统设置模块，角色/权限 Pydantic Schema
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是（Schema 无 I/O）
# ==============
"""
模块名：role.py
功能：角色和权限相关的 Pydantic 请求/响应模型
依赖：pydantic
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class PermissionCreate(BaseModel):
    """创建权限请求模型。"""

    name: str = Field(..., min_length=1, max_length=100, description="权限名称")
    code: str = Field(..., min_length=1, max_length=100, description="权限编码")
    resource: str = Field(..., min_length=1, max_length=50, description="资源类型")
    action: str = Field(..., min_length=1, max_length=50, description="操作类型")
    description: Optional[str] = Field(default=None, max_length=255, description="权限描述")


class PermissionUpdate(BaseModel):
    """更新权限请求模型。"""

    name: Optional[str] = Field(default=None, max_length=100, description="权限名称")
    description: Optional[str] = Field(default=None, max_length=255, description="权限描述")


class PermissionResponse(BaseModel):
    """权限响应模型。"""

    id: UUID = Field(..., description="权限 ID")
    name: str = Field(..., description="权限名称")
    code: str = Field(..., description="权限编码")
    resource: str = Field(..., description="资源类型")
    action: str = Field(..., description="操作类型")
    description: Optional[str] = Field(default=None, description="权限描述")
    created_at: datetime = Field(..., description="创建时间")

    model_config = {"from_attributes": True}


class PermissionListResponse(BaseModel):
    """权限列表响应模型。"""

    items: List[PermissionResponse] = Field(..., description="权限列表")
    total: int = Field(..., description="总记录数")


class RoleCreate(BaseModel):
    """创建角色请求模型。"""

    name: str = Field(..., min_length=1, max_length=100, description="角色名称")
    code: str = Field(..., min_length=1, max_length=100, description="角色编码")
    description: Optional[str] = Field(default=None, max_length=255, description="角色描述")
    permission_ids: Optional[List[UUID]] = Field(default=None, description="关联权限 ID 列表")


class RoleUpdate(BaseModel):
    """更新角色请求模型。"""

    name: Optional[str] = Field(default=None, max_length=100, description="角色名称")
    description: Optional[str] = Field(default=None, max_length=255, description="角色描述")
    permission_ids: Optional[List[UUID]] = Field(default=None, description="关联权限 ID 列表")


class RoleResponse(BaseModel):
    """角色响应模型。"""

    id: UUID = Field(..., description="角色 ID")
    name: str = Field(..., description="角色名称")
    code: str = Field(..., description="角色编码")
    description: Optional[str] = Field(default=None, description="角色描述")
    is_system: bool = Field(..., description="系统内置角色标记")
    permissions: List[PermissionResponse] = Field(default_factory=list, description="关联权限列表")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")

    model_config = {"from_attributes": True}


class RoleListResponse(BaseModel):
    """角色列表响应模型。"""

    items: List[RoleResponse] = Field(..., description="角色列表")
    total: int = Field(..., description="总记录数")


class RolePermissionAssign(BaseModel):
    """角色权限分配请求模型。"""

    permission_ids: List[UUID] = Field(..., description="权限 ID 列表")