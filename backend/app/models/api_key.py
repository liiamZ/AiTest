# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段三：系统设置模块，ApiKey 模型
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是（模型类无 I/O）
# ==============
"""
模块名：api_key.py
功能：ApiKey ORM 模型，用于 API 密钥管理
依赖：app.models.base, sqlalchemy
"""
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class ApiKey(BaseModel):
    """
    API 密钥模型，用于第三方系统接入认证。

    字段说明：
        name: 密钥名称，用于标识用途。
        key_prefix: 密钥前缀（存储前 8 位明文，用于列表展示）。
        hashed_key: 完整密钥的哈希值（SHA256），不存储明文。
        created_by_id: 创建者用户 ID。
        is_active: 密钥启用状态。
        expires_at: 过期时间，NULL 表示永不过期。
        last_used_at: 最后使用时间。
    """

    __tablename__ = "api_keys"

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="密钥名称",
    )
    key_prefix: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        comment="密钥前缀（明文展示用）",
    )
    hashed_key: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="密钥哈希值（SHA256）",
    )
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        comment="创建者 ID",
    )
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        comment="绑定用户 ID",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
        nullable=False,
        comment="启用状态",
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="过期时间",
    )
    last_used_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="最后使用时间",
    )

    def __repr__(self) -> str:
        return f"<ApiKey(id={self.id}, name={self.name})>"