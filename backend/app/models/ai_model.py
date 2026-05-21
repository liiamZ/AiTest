"""
模块名：ai_model.py
功能：AI 模型配置 ORM 模型，用于管理用户配置的大模型连接信息
依赖：app.models.base, sqlalchemy
"""
import hashlib
import base64
import uuid
from typing import Optional

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class AiModelConfig(BaseModel):
    """
    AI 大模型配置模型。

    字段说明：
        name: 配置名称，用户自定义（如"我的GPT-4o"）。
        provider: 模型供应商（openai, deepseek, moonshot, zhipu 等）。
        api_key_value: 加密存储的 API 密钥值。
        api_base: API 基础地址，可选（自定义代理地址）。
        model_name: 实际模型标识（如 gpt-4o, deepseek-chat）。
        is_active: 配置启用状态。
        created_by_id: 创建者用户 ID。
        description: 配置描述。
    """

    __tablename__ = "ai_model_configs"

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="配置名称",
    )
    provider: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="模型供应商",
    )
    api_key_value: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="加密存储的 API 密钥",
    )
    api_base: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="API 基础地址",
    )
    model_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="模型标识",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
        nullable=False,
        comment="启用状态",
    )
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        comment="创建者 ID",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="配置描述",
    )

    def _get_fernet(self):
        from cryptography.fernet import Fernet
        from app.core.config import settings
        key_bytes = hashlib.sha256(settings.JWT_SECRET_KEY.encode()).digest()
        fernet_key = base64.urlsafe_b64encode(key_bytes)
        return Fernet(fernet_key)

    def get_decrypted_key(self) -> Optional[str]:
        """解密并返回 API 密钥。"""
        if not self.api_key_value:
            return None
        try:
            f = self._get_fernet()
            return f.decrypt(self.api_key_value.encode()).decode()
        except Exception:
            return None

    def set_encrypted_key(self, raw_key: Optional[str]) -> None:
        """加密并设置 API 密钥。"""
        if raw_key is None:
            self.api_key_value = None
            return
        try:
            f = self._get_fernet()
            self.api_key_value = f.encrypt(raw_key.encode()).decode()
        except Exception:
            self.api_key_value = None

    def __repr__(self) -> str:
        return f"<AiModelConfig(id={self.id}, name={self.name}, model={self.model_name})>"
