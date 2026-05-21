"""
模块名：test_case.py
功能：测试用例相关的 Pydantic 请求/响应模型
依赖：pydantic
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class TestCaseModuleCreate(BaseModel):
    """创建用例模块请求模型。"""

    name: str = Field(..., min_length=1, max_length=200, description="模块名称")
    parent_id: Optional[UUID] = Field(default=None, description="父模块 ID")
    description: Optional[str] = Field(default=None, max_length=500, description="模块描述")


class TestCaseModuleUpdate(BaseModel):
    """更新用例模块请求模型。"""

    name: Optional[str] = Field(default=None, min_length=1, max_length=200, description="模块名称")
    parent_id: Optional[UUID] = Field(default=None, description="父模块 ID")
    sort_order: Optional[int] = Field(default=None, ge=0, description="排序序号")
    description: Optional[str] = Field(default=None, max_length=500, description="模块描述")


class TestCaseModuleResponse(BaseModel):
    """用例模块响应模型。"""

    id: UUID
    name: str
    parent_id: Optional[UUID] = None
    sort_order: int = 0
    description: Optional[str] = None
    children: List["TestCaseModuleResponse"] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class TestCaseCreate(BaseModel):
    """创建测试用例请求模型。"""

    title: str = Field(..., min_length=1, max_length=500, description="用例标题")
    module_id: Optional[UUID] = Field(default=None, description="所属模块 ID")
    priority: str = Field(default="P2", max_length=20, description="优先级: P0/P1/P2/P3")
    precondition: Optional[str] = Field(default=None, max_length=5000, description="前置条件")
    steps: Optional[str] = Field(default=None, max_length=10000, description="测试步骤")
    expected_result: Optional[str] = Field(default=None, max_length=5000, description="预期结果")


class TestCaseUpdate(BaseModel):
    """更新测试用例请求模型。"""

    title: Optional[str] = Field(default=None, min_length=1, max_length=500, description="用例标题")
    module_id: Optional[UUID] = Field(default=None, description="所属模块 ID")
    priority: Optional[str] = Field(default=None, max_length=20, description="优先级")
    status: Optional[str] = Field(default=None, max_length=20, description="状态")
    precondition: Optional[str] = Field(default=None, max_length=5000, description="前置条件")
    steps: Optional[str] = Field(default=None, max_length=10000, description="测试步骤")
    expected_result: Optional[str] = Field(default=None, max_length=5000, description="预期结果")
    sort_order: Optional[int] = Field(default=None, ge=0, description="排序序号")


class TestCaseResponse(BaseModel):
    """测试用例响应模型。"""

    id: UUID
    title: str
    module_id: Optional[UUID] = None
    module_name: Optional[str] = None
    priority: str
    status: str
    precondition: Optional[str] = None
    steps: Optional[str] = None
    expected_result: Optional[str] = None
    sort_order: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TestCaseListResponse(BaseModel):
    """测试用例列表响应模型。"""

    items: List[TestCaseResponse] = Field(..., description="用例列表")
    total: int = Field(..., description="总记录数")


class TestCaseImportItem(BaseModel):
    """批量导入单条用例。"""

    title: str = Field(..., min_length=1, max_length=500, description="用例标题")
    module_id: Optional[UUID] = Field(default=None, description="所属模块 ID")
    priority: str = Field(default="P2", max_length=20, description="优先级")
    precondition: Optional[str] = Field(default=None, max_length=5000, description="前置条件")
    steps: Optional[str] = Field(default=None, max_length=10000, description="测试步骤")
    expected_result: Optional[str] = Field(default=None, max_length=5000, description="预期结果")


class TestCaseBatchImport(BaseModel):
    """批量导入测试用例请求模型。"""

    module_id: Optional[UUID] = Field(default=None, description="目标模块 ID")
    items: List[TestCaseImportItem] = Field(..., min_length=1, max_length=500, description="用例列表")


class TestCaseBatchImportResponse(BaseModel):
    """批量导入响应模型。"""

    success_count: int = Field(..., description="成功导入数量")
    fail_count: int = Field(..., description="失败数量")


class TestCaseNavigateResponse(BaseModel):
    """用例导航响应模型（前后切换）。"""

    current: Optional[TestCaseResponse] = None
    prev_id: Optional[UUID] = None
    next_id: Optional[UUID] = None
    total: int = 0


class TestCaseBatchUpdate(BaseModel):
    """批量修改测试用例请求模型。"""

    case_ids: List[UUID] = Field(..., min_length=1, max_length=500, description="用例 ID 列表")
    module_id: Optional[UUID] = Field(default=None, description="批量修改所属模块")
    priority: Optional[str] = Field(default=None, max_length=20, description="批量修改优先级")
    status: Optional[str] = Field(default=None, max_length=20, description="批量修改状态")


class TestCaseBatchDelete(BaseModel):
    """批量删除测试用例请求模型。"""

    case_ids: List[UUID] = Field(..., min_length=1, max_length=500, description="用例 ID 列表")


class TestCaseBatchResponse(BaseModel):
    """批量操作响应模型。"""

    affected_count: int = Field(..., description="影响的记录数")
