"""
模块名：ai_model.py
功能：AI 模型配置相关的 Pydantic 请求/响应模型
依赖：pydantic
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class AiModelCreate(BaseModel):
    """创建 AI 模型配置请求模型。"""

    name: str = Field(..., min_length=1, max_length=100, description="配置名称")
    provider: str = Field(..., min_length=1, max_length=50, description="模型供应商")
    api_key: Optional[str] = Field(default=None, max_length=500, description="API 密钥（手动输入）")
    api_base: Optional[str] = Field(default=None, max_length=500, description="API 基础地址")
    model_name: str = Field(..., min_length=1, max_length=100, description="模型标识")
    description: Optional[str] = Field(default=None, max_length=500, description="配置描述")


class AiModelUpdate(BaseModel):
    """更新 AI 模型配置请求模型。"""

    name: Optional[str] = Field(default=None, min_length=1, max_length=100, description="配置名称")
    provider: Optional[str] = Field(default=None, min_length=1, max_length=50, description="模型供应商")
    api_key: Optional[str] = Field(default=None, max_length=500, description="API 密钥（手动输入）")
    api_base: Optional[str] = Field(default=None, max_length=500, description="API 基础地址")
    model_name: Optional[str] = Field(default=None, min_length=1, max_length=100, description="模型标识")
    is_active: Optional[bool] = Field(default=None, description="启用状态")
    description: Optional[str] = Field(default=None, max_length=500, description="配置描述")


class AiModelResponse(BaseModel):
    """AI 模型配置响应模型（不返回密钥明文）。"""

    id: UUID = Field(..., description="配置 ID")
    name: str = Field(..., description="配置名称")
    provider: str = Field(..., description="模型供应商")
    has_api_key: bool = Field(default=False, description="是否已配置 API 密钥")
    api_base: Optional[str] = Field(default=None, description="API 基础地址")
    model_name: str = Field(..., description="模型标识")
    is_active: bool = Field(..., description="启用状态")
    description: Optional[str] = Field(default=None, description="配置描述")
    created_at: datetime = Field(..., description="创建时间")

    model_config = {"from_attributes": True}


class AiModelListResponse(BaseModel):
    """AI 模型配置列表响应模型。"""

    items: List[AiModelResponse] = Field(..., description="配置列表")
    total: int = Field(..., description="总记录数")


class ConnectivityCheckResponse(BaseModel):
    """连通性校验响应模型。"""

    success: bool = Field(..., description="校验是否成功")
    message: str = Field(..., description="校验结果消息")
    latency_ms: Optional[float] = Field(default=None, description="响应延迟（毫秒）")


class ChatRequest(BaseModel):
    """AI 对话请求模型。"""

    model_config_id: UUID = Field(..., description="使用的模型配置 ID")
    message: str = Field(..., min_length=1, max_length=50000, description="用户消息内容")
    conversation_id: Optional[UUID] = Field(default=None, description="对话 ID（多轮对话）")
    file_ids: Optional[List[UUID]] = Field(default=None, description="已上传文件 ID 列表")


class ChatFileUploadResponse(BaseModel):
    """文件上传响应模型。"""

    file_id: UUID = Field(..., description="文件 ID")
    filename: str = Field(..., description="原始文件名")
    content_type: str = Field(..., description="文件类型")
    size: int = Field(..., description="文件大小（字节）")
    extracted_text: Optional[str] = Field(default=None, description="提取的文本内容预览")
