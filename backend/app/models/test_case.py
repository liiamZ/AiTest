"""
模块名：test_case.py
功能：测试用例和用例模块 ORM 模型
依赖：app.models.base, sqlalchemy
"""
import uuid
from typing import Optional

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel


class TestCaseModule(BaseModel):
    """用例模块树节点模型。"""

    __tablename__ = "test_case_modules"

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment="模块名称",
    )
    parent_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("test_case_modules.id", ondelete="CASCADE"),
        nullable=True,
        comment="父模块 ID",
    )
    sort_order: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
        comment="排序序号",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="模块描述",
    )

    parent = relationship("TestCaseModule", remote_side="TestCaseModule.id", back_populates="children")
    children = relationship(
        "TestCaseModule",
        back_populates="parent",
        cascade="all, delete-orphan",
        order_by="TestCaseModule.sort_order",
    )
    test_cases = relationship("TestCase", back_populates="module", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<TestCaseModule(id={self.id}, name={self.name})>"


class TestCase(BaseModel):
    """测试用例模型。"""

    __tablename__ = "test_cases"

    title: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="用例标题",
    )
    module_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("test_case_modules.id", ondelete="SET NULL"),
        nullable=True,
        comment="所属模块 ID",
    )
    priority: Mapped[str] = mapped_column(
        String(20),
        default="P2",
        server_default="'P2'",
        nullable=False,
        comment="优先级: P0/P1/P2/P3",
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="draft",
        server_default="'draft'",
        nullable=False,
        comment="状态: draft/pending/review/pass",
    )
    precondition: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="前置条件",
    )
    steps: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="测试步骤",
    )
    expected_result: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="预期结果",
    )
    sort_order: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
        comment="排序序号",
    )
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        comment="创建者 ID",
    )

    module = relationship("TestCaseModule", back_populates="test_cases")

    def __repr__(self) -> str:
        return f"<TestCase(id={self.id}, title={self.title})>"
