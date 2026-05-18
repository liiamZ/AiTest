# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段三：系统设置模块，组织 Pydantic Schema
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是（Schema 无 I/O）
# ==============
"""
模块名：organization.py
功能：组织相关的 Pydantic 请求/响应模型
依赖：pydantic
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class OrganizationCreate(BaseModel):
    """创建组织请求模型。"""

    name: str = Field(..., min_length=1, max_length=100, description="组织名称")
    code: str = Field(..., min_length=1, max_length=100, description="组织编码")
    parent_id: Optional[UUID] = Field(default=None, description="父组织 ID")
    description: Optional[str] = Field(default=None, max_length=500, description="组织描述")
    sort_order: int = Field(default=0, ge=0, description="排序序号")


class OrganizationUpdate(BaseModel):
    """更新组织请求模型。"""

    name: Optional[str] = Field(default=None, max_length=100, description="组织名称")
    code: Optional[str] = Field(default=None, max_length=100, description="组织编码")
    parent_id: Optional[UUID] = Field(default=None, description="父组织 ID")
    description: Optional[str] = Field(default=None, max_length=500, description="组织描述")
    sort_order: Optional[int] = Field(default=None, ge=0, description="排序序号")


class OrganizationResponse(BaseModel):
    """组织响应模型（不含子组织）。"""

    id: UUID = Field(..., description="组织 ID")
    name: str = Field(..., description="组织名称")
    code: str = Field(..., description="组织编码")
    parent_id: Optional[UUID] = Field(default=None, description="父组织 ID")
    description: Optional[str] = Field(default=None, description="组织描述")
    sort_order: int = Field(..., description="排序序号")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")

    model_config = {"from_attributes": True}


class OrganizationTreeResponse(BaseModel):
    """组织树形响应模型（含子组织递归）。"""

    id: UUID = Field(..., description="组织 ID")
    name: str = Field(..., description="组织名称")
    code: str = Field(..., description="组织编码")
    parent_id: Optional[UUID] = Field(default=None, description="父组织 ID")
    description: Optional[str] = Field(default=None, description="组织描述")
    sort_order: int = Field(..., description="排序序号")
    children: List["OrganizationTreeResponse"] = Field(default_factory=list, description="子组织列表")
    created_at: datetime = Field(..., description="创建时间")

    model_config = {"from_attributes": True}


class OrganizationListResponse(BaseModel):
    """组织列表响应模型。"""

    items: List[OrganizationResponse] = Field(..., description="组织列表")
    total: int = Field(..., description="总记录数")