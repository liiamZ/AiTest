# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段二：用户认证与权限基础，创建 Role 和 Permission ORM 模型
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是（模型类无 I/O 操作）
# ==============
"""
模块名：role.py
功能：Role 和 Permission ORM 模型，实现 RBAC 权限控制
依赖：app.models.base, sqlalchemy
"""
import uuid
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import String, Table, Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.user import User

# 角色-权限多对多关联表
role_permission_association = Table(
    "role_permissions",
    BaseModel.metadata,
    Column(
        "role_id",
        UUID(as_uuid=True),
        ForeignKey("roles.id", ondelete="CASCADE"),
        primary_key=True,
        comment="角色 ID",
    ),
    Column(
        "permission_id",
        UUID(as_uuid=True),
        ForeignKey("permissions.id", ondelete="CASCADE"),
        primary_key=True,
        comment="权限 ID",
    ),
)


class Permission(BaseModel):
    """
    权限模型，定义系统中的原子权限项。

    字段说明：
        name: 权限名称，如 "user:create"、"user:delete"。
        code: 权限编码，唯一标识，用于代码中校验。
        resource: 资源类型，如 "user"、"role"、"project"。
        action: 操作类型，如 "create"、"read"、"update"、"delete"。
        description: 权限描述，说明该权限的用途。
    """

    __tablename__ = "permissions"

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="权限名称",
    )
    code: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
        comment="权限编码",
    )
    resource: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="资源类型",
    )
    action: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="操作类型（create/read/update/delete）",
    )
    description: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="权限描述",
    )

    # 角色-权限多对多关联
    roles: Mapped[List["Role"]] = relationship(
        "Role",
        secondary=role_permission_association,
        back_populates="permissions",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Permission(id={self.id}, code={self.code})>"


class Role(BaseModel):
    """
    角色模型，定义系统中的角色及其关联的权限。

    字段说明：
        name: 角色名称，如 "管理员"、"测试工程师"。
        code: 角色编码，唯一标识。
        description: 角色描述。
        is_system: 是否为系统内置角色，内置角色不可删除。
    """

    __tablename__ = "roles"

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="角色名称",
    )
    code: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
        comment="角色编码",
    )
    description: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="角色描述",
    )
    is_system: Mapped[bool] = mapped_column(
        default=False,
        server_default="false",
        nullable=False,
        comment="系统内置角色标记",
    )

    # 角色-用户多对多关联
    users: Mapped[List["User"]] = relationship(
        "User",
        secondary="user_roles",
        back_populates="roles",
        lazy="selectin",
    )

    # 角色-权限多对多关联
    permissions: Mapped[List["Permission"]] = relationship(
        "Permission",
        secondary=role_permission_association,
        back_populates="roles",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Role(id={self.id}, name={self.name})>"