# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段一：项目脚手架与基础框架，ORM 模型基类
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是（模型类无 I/O 操作）
# ==============
"""
模块名：base.py
功能：SQLAlchemy ORM 模型基类，提供通用字段（UUID 主键、时间戳、软删除）
依赖：sqlalchemy, uuid, datetime
"""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class BaseModel(Base):
    """
    ORM 模型抽象基类，提供所有模型的通用字段。

    字段说明：
        id: UUID 主键，由数据库自动生成。
        created_at: 创建时间，插入时自动设置。
        updated_at: 更新时间，更新时自动设置。
        is_deleted: 软删除标记，True 表示已删除。
    """

    __abstract__ = True

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="UUID 主键",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="创建时间",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="更新时间",
    )
    is_deleted: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False,
        comment="软删除标记",
    )