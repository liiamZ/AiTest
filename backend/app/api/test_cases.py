"""
模块名：test_cases.py
功能：测试用例管理 API 路由，包括用例 CRUD、模块管理、批量导入、导航切换
依赖：app.services.test_case_service, app.core.security, app.schemas.test_case
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.test_case import (
    TestCaseBatchDelete,
    TestCaseBatchImport,
    TestCaseBatchImportResponse,
    TestCaseBatchResponse,
    TestCaseBatchUpdate,
    TestCaseCreate,
    TestCaseListResponse,
    TestCaseModuleCreate,
    TestCaseModuleResponse,
    TestCaseModuleUpdate,
    TestCaseNavigateResponse,
    TestCaseResponse,
    TestCaseUpdate,
)
from app.services.test_case_service import (
    batch_delete_test_cases,
    batch_import_test_cases,
    batch_update_test_cases,
    create_module,
    create_test_case,
    delete_module,
    delete_test_case,
    get_module_tree,
    get_navigation_info,
    get_test_case_by_id,
    get_test_cases_paginated,
    update_module,
    update_test_case,
)

router = APIRouter(prefix="/test-cases", tags=["用例管理"])


# ==================== 模块管理 ====================

@router.get(
    "/modules",
    response_model=list[TestCaseModuleResponse],
    summary="获取模块树",
)
async def list_modules(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[TestCaseModuleResponse]:
    """获取完整的用例模块树结构。"""
    tree = await get_module_tree(db)
    return [TestCaseModuleResponse(**m) for m in tree]


@router.post(
    "/modules",
    response_model=TestCaseModuleResponse,
    summary="创建模块",
)
async def create_module_api(
    module_in: TestCaseModuleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TestCaseModuleResponse:
    """创建新的用例模块。支持设置父模块建立层级关系。"""
    module = await create_module(db, module_in)
    return TestCaseModuleResponse(
        id=module.id,
        name=module.name,
        parent_id=module.parent_id,
        sort_order=module.sort_order,
        description=module.description,
        children=[],
        created_at=module.created_at,
    )


@router.put(
    "/modules/{module_id}",
    response_model=TestCaseModuleResponse,
    summary="更新模块",
)
async def update_module_api(
    module_id: UUID,
    module_in: TestCaseModuleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TestCaseModuleResponse:
    """更新用例模块。"""
    module = await update_module(db, module_id, module_in)
    return TestCaseModuleResponse(
        id=module.id,
        name=module.name,
        parent_id=module.parent_id,
        sort_order=module.sort_order,
        description=module.description,
        children=[],
        created_at=module.created_at,
    )


@router.delete(
    "/modules/{module_id}",
    summary="删除模块",
)
async def delete_module_api(
    module_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """软删除用例模块及其所有子模块。"""
    await delete_module(db, module_id)
    return {"detail": "删除成功"}


# ==================== 用例 CRUD ====================

@router.get(
    "",
    response_model=TestCaseListResponse,
    summary="获取测试用例列表",
)
async def list_test_cases(
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页大小"),
    module_id: Optional[UUID] = Query(default=None, description="按模块筛选"),
    keyword: Optional[str] = Query(default=None, description="搜索关键词"),
    priority: Optional[str] = Query(default=None, description="优先级筛选"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TestCaseListResponse:
    """分页查询测试用例列表。"""
    items, total = await get_test_cases_paginated(
        db, page, page_size, module_id, keyword, priority,
    )
    return TestCaseListResponse(
        items=[TestCaseResponse(**item) for item in items],
        total=total,
    )


@router.get(
    "/{case_id}",
    response_model=TestCaseResponse,
    summary="获取用例详情",
)
async def get_test_case(
    case_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TestCaseResponse:
    """获取指定测试用例的详细信息。"""
    item = await get_test_case_by_id(db, case_id)
    return TestCaseResponse(**item)


@router.post(
    "",
    response_model=TestCaseResponse,
    summary="创建测试用例",
)
async def create_case_api(
    case_in: TestCaseCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TestCaseResponse:
    """创建新的测试用例。"""
    item = await create_test_case(db, case_in, current_user.id)
    return TestCaseResponse(**item)


@router.put(
    "/{case_id}",
    response_model=TestCaseResponse,
    summary="更新测试用例",
)
async def update_case_api(
    case_id: UUID,
    case_in: TestCaseUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TestCaseResponse:
    """更新指定的测试用例。"""
    item = await update_test_case(db, case_id, case_in)
    return TestCaseResponse(**item)


@router.delete(
    "/{case_id}",
    summary="删除测试用例",
)
async def delete_case_api(
    case_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """软删除指定的测试用例。"""
    await delete_test_case(db, case_id)
    return {"detail": "删除成功"}


# ==================== 批量导入 ====================

@router.post(
    "/batch-import",
    response_model=TestCaseBatchImportResponse,
    summary="批量导入测试用例",
)
async def batch_import_api(
    import_in: TestCaseBatchImport,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TestCaseBatchImportResponse:
    """批量导入测试用例。由 AI 助手生成的用例可通过此接口一键导入。"""
    success_count, fail_count = await batch_import_test_cases(
        db, import_in, current_user.id,
    )
    return TestCaseBatchImportResponse(
        success_count=success_count,
        fail_count=fail_count,
    )


@router.put(
    "/batch-update",
    response_model=TestCaseBatchResponse,
    summary="批量修改测试用例",
)
async def batch_update_api(
    batch_in: TestCaseBatchUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TestCaseBatchResponse:
    """批量修改测试用例的所属模块、优先级和状态。"""
    affected = await batch_update_test_cases(
        db,
        batch_in.case_ids,
        module_id=batch_in.module_id,
        priority=batch_in.priority,
        status_val=batch_in.status,
    )
    return TestCaseBatchResponse(affected_count=affected)


@router.post(
    "/batch-delete",
    response_model=TestCaseBatchResponse,
    summary="批量删除测试用例",
)
async def batch_delete_api(
    batch_in: TestCaseBatchDelete,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TestCaseBatchResponse:
    """批量软删除测试用例。"""
    affected = await batch_delete_test_cases(db, batch_in.case_ids)
    return TestCaseBatchResponse(affected_count=affected)


# ==================== 导航切换 ====================

@router.get(
    "/{case_id}/navigate",
    response_model=TestCaseNavigateResponse,
    summary="获取用例导航信息",
)
async def navigate_case(
    case_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TestCaseNavigateResponse:
    """获取指定测试用例的前后导航信息（上下切换）。"""
    nav = await get_navigation_info(db, case_id)
    return TestCaseNavigateResponse(
        current=TestCaseResponse(**nav["current"]) if nav.get("current") else None,
        prev_id=nav.get("prev_id"),
        next_id=nav.get("next_id"),
        total=nav.get("total", 0),
    )
