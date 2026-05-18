# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段二：用户认证与权限基础，创建 User ORM 模型
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是（模型类无 I/O 操作）
# ==============
"""
模块名：user.py
功能：User ORM 模型，定义用户表结构和关联关系
依赖：app.models.base, sqlalchemy
"""
import uuid
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, String, Table, Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.role import Role

# 用户-角色多对多关联表
user_role_association = Table(
    "user_roles",
    BaseModel.metadata,
    Column(
        "user_id",
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
        comment="用户 ID",
    ),
    Column(
        "role_id",
        UUID(as_uuid=True),
        ForeignKey("roles.id", ondelete="CASCADE"),
        primary_key=True,
        comment="角色 ID",
    ),
)


class User(BaseModel):
    """
    用户模型，存储系统用户的基本信息和认证数据。

    字段说明：
        username: 用户名，唯一索引，用于登录。
        email: 邮箱，唯一索引，用于通知和找回密码。
        hashed_password: bcrypt 哈希后的密码，不存储明文。
        is_active: 账户启用状态，禁用后无法登录。
        is_superuser: 超级管理员标记，拥有所有权限。
    """

    __tablename__ = "users"

    username: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
        comment="用户名",
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
        comment="邮箱",
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="bcrypt 哈希密码",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
        nullable=False,
        comment="账户启用状态",
    )
    is_superuser: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False,
        comment="超级管理员标记",
    )

    # 用户-角色多对多关联
    roles: Mapped[List["Role"]] = relationship(
        "Role",
        secondary=user_role_association,
        back_populates="users",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username={self.username})>"