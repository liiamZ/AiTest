# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段三：系统设置模块，Organization 树形组织模型
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是（模型类无 I/O）
# ==============
"""
模块名：organization.py
功能：Organization ORM 模型，支持树形组织结构（自关联 parent_id）
依赖：app.models.base, sqlalchemy
"""
import uuid
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    pass


class Organization(BaseModel):
    """
    组织模型，支持树形层级结构（通过 parent_id 自关联）。

    字段说明：
        name: 组织名称。
        code: 组织编码，唯一标识。
        parent_id: 父组织 ID，NULL 表示根组织。
        description: 组织描述。
        sort_order: 排序序号，同级组织按此排序。
    """

    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="组织名称",
    )
    code: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
        comment="组织编码",
    )
    parent_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="父组织 ID",
    )
    description: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="组织描述",
    )
    sort_order: Mapped[int] = mapped_column(
        default=0,
        server_default="0",
        nullable=False,
        comment="排序序号",
    )

    # 自关联：父组织
    parent: Mapped[Optional["Organization"]] = relationship(
        "Organization",
        back_populates="children",
        remote_side="Organization.id",
        lazy="selectin",
    )

    # 自关联：子组织列表
    children: Mapped[List["Organization"]] = relationship(
        "Organization",
        back_populates="parent",
        lazy="raise",
        order_by="Organization.sort_order",
    )

    def __repr__(self) -> str:
        return f"<Organization(id={self.id}, name={self.name})>"