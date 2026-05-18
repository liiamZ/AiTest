# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段三：系统设置模块，ApiKey Pydantic Schema
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是（Schema 无 I/O）
# ==============
"""
模块名：api_key.py
功能：API 密钥相关的 Pydantic 请求/响应模型
依赖：pydantic
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ApiKeyCreate(BaseModel):
    """创建 API 密钥请求模型。"""

    name: str = Field(..., min_length=1, max_length=100, description="密钥名称")
    user_id: Optional[UUID] = Field(default=None, description="绑定用户 ID")
    expires_in_days: Optional[int] = Field(default=None, ge=1, description="过期天数")


class ApiKeyToggle(BaseModel):
    """API 密钥启用/禁用请求模型。"""

    is_active: bool = Field(..., description="目标启用状态")


class ApiKeyResponse(BaseModel):
    """API 密钥响应模型（不包含完整密钥，仅创建时返回一次）。"""

    id: UUID = Field(..., description="密钥 ID")
    name: str = Field(..., description="密钥名称")
    key_prefix: str = Field(..., description="密钥前缀")
    is_active: bool = Field(..., description="启用状态")
    expires_at: Optional[datetime] = Field(default=None, description="过期时间")
    last_used_at: Optional[datetime] = Field(default=None, description="最后使用时间")
    created_at: datetime = Field(..., description="创建时间")

    model_config = {"from_attributes": True}


class ApiKeyCreateResponse(BaseModel):
    """API 密钥创建响应模型（仅在创建时返回完整密钥）。"""

    id: UUID = Field(..., description="密钥 ID")
    name: str = Field(..., description="密钥名称")
    full_key: str = Field(..., description="完整密钥（仅此一次展示，请妥善保管）")
    key_prefix: str = Field(..., description="密钥前缀")
    is_active: bool = Field(..., description="启用状态")
    expires_at: Optional[datetime] = Field(default=None, description="过期时间")
    created_at: datetime = Field(..., description="创建时间")

    model_config = {"from_attributes": True}


class ApiKeyListResponse(BaseModel):
    """API 密钥列表响应模型。"""

    items: List[ApiKeyResponse] = Field(..., description="密钥列表")
    total: int = Field(..., description="总记录数")