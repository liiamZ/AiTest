"""
模块名：test_case_service.py
功能：测试用例和用例模块业务逻辑，包括 CRUD、批量导入、导航切换
依赖：app.models.test_case, app.schemas.test_case
"""
import uuid
from typing import List, Optional, Tuple
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.test_case import TestCase, TestCaseModule
from app.schemas.test_case import (
    TestCaseBatchImport,
    TestCaseCreate,
    TestCaseImportItem,
    TestCaseModuleCreate,
    TestCaseModuleUpdate,
    TestCaseUpdate,
)


async def get_module_tree(db: AsyncSession) -> List[dict]:
    """
    获取完整的模块树结构。

    Args:
        db: 异步数据库会话。

    Returns:
        List[dict]: 模块树列表（嵌套 children）。
    """
    result = await db.execute(
        select(TestCaseModule)
        .where(
            TestCaseModule.is_deleted == False,
            TestCaseModule.parent_id.is_(None),
        )
        .options(
            selectinload(TestCaseModule.children).selectinload(TestCaseModule.children),
            selectinload(TestCaseModule.children).selectinload(TestCaseModule.children),
        )
        .order_by(TestCaseModule.sort_order)
    )
    modules = result.scalars().all()

    tree = []
    for m in modules:
        tree.append(_module_to_tree(m))
    return tree


def _module_to_tree(module: TestCaseModule) -> dict:
    """递归转换模块为树形字典。"""
    return {
        "id": module.id,
        "name": module.name,
        "parent_id": module.parent_id,
        "sort_order": module.sort_order,
        "description": module.description,
        "created_at": module.created_at,
        "children": [_module_to_tree(c) for c in module.children] if module.children else [],
    }


async def create_module(
    db: AsyncSession,
    module_in: TestCaseModuleCreate,
) -> TestCaseModule:
    """创建用例模块。"""
    if module_in.parent_id:
        parent = await db.get(TestCaseModule, module_in.parent_id)
        if not parent or parent.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="父模块不存在",
            )

    module = TestCaseModule(
        id=uuid.uuid4(),
        name=module_in.name,
        parent_id=module_in.parent_id,
        description=module_in.description,
    )
    db.add(module)
    await db.flush()
    await db.refresh(module)
    return module


async def update_module(
    db: AsyncSession,
    module_id: UUID,
    module_in: TestCaseModuleUpdate,
) -> TestCaseModule:
    """更新用例模块。"""
    module = await db.get(TestCaseModule, module_id)
    if not module or module.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="模块不存在",
        )

    update_data = module_in.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(module, key, value)

    await db.flush()
    await db.refresh(module)
    return module


async def delete_module(
    db: AsyncSession,
    module_id: UUID,
) -> None:
    """软删除用例模块及其子模块。"""
    module = await db.get(TestCaseModule, module_id)
    if not module or module.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="模块不存在",
        )

    module.is_deleted = True
    await _soft_delete_children(db, module)
    await db.flush()


async def _soft_delete_children(db: AsyncSession, module: TestCaseModule) -> None:
    """递归软删除子模块。"""
    result = await db.execute(
        select(TestCaseModule).where(
            TestCaseModule.parent_id == module.id,
            TestCaseModule.is_deleted == False,
        )
    )
    children = result.scalars().all()
    for child in children:
        child.is_deleted = True
        await _soft_delete_children(db, child)


async def get_test_cases_paginated(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    module_id: Optional[UUID] = None,
    keyword: Optional[str] = None,
    priority: Optional[str] = None,
) -> Tuple[List[dict], int]:
    """分页查询测试用例列表。"""
    conditions = [TestCase.is_deleted == False]

    if module_id:
        conditions.append(TestCase.module_id == module_id)
    if keyword:
        conditions.append(
            (TestCase.title.ilike(f"%{keyword}%"))
            | (TestCase.steps.ilike(f"%{keyword}%"))
            | (TestCase.expected_result.ilike(f"%{keyword}%"))
        )
    if priority:
        conditions.append(TestCase.priority == priority)

    count_query = select(func.count()).select_from(TestCase).where(*conditions)
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = (
        select(TestCase)
        .where(*conditions)
        .options(selectinload(TestCase.module))
        .order_by(TestCase.sort_order.asc(), TestCase.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    result = await db.execute(query)
    cases = result.scalars().all()

    items = [
        {
            "id": c.id,
            "title": c.title,
            "module_id": c.module_id,
            "module_name": c.module.name if c.module else None,
            "priority": c.priority,
            "status": c.status,
            "precondition": c.precondition,
            "steps": c.steps,
            "expected_result": c.expected_result,
            "sort_order": c.sort_order,
            "created_at": c.created_at,
            "updated_at": c.updated_at,
        }
        for c in cases
    ]

    return items, total


async def get_test_case_by_id(
    db: AsyncSession,
    case_id: UUID,
) -> dict:
    """根据 ID 获取测试用例详情。"""
    result = await db.execute(
        select(TestCase)
        .where(
            TestCase.id == case_id,
            TestCase.is_deleted == False,
        )
        .options(selectinload(TestCase.module))
    )
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="测试用例不存在",
        )

    return {
        "id": case.id,
        "title": case.title,
        "module_id": case.module_id,
        "module_name": case.module.name if case.module else None,
        "priority": case.priority,
        "status": case.status,
        "precondition": case.precondition,
        "steps": case.steps,
        "expected_result": case.expected_result,
        "sort_order": case.sort_order,
        "created_at": case.created_at,
        "updated_at": case.updated_at,
    }


async def create_test_case(
    db: AsyncSession,
    case_in: TestCaseCreate,
    created_by_id: UUID,
) -> dict:
    """创建测试用例。"""
    if case_in.module_id:
        module = await db.get(TestCaseModule, case_in.module_id)
        if not module or module.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="所属模块不存在",
            )

    max_sort_result = await db.execute(
        select(func.coalesce(func.max(TestCase.sort_order), 0)).where(
            TestCase.module_id == case_in.module_id,
            TestCase.is_deleted == False,
        )
    )
    next_order = (max_sort_result.scalar() or 0) + 1

    case = TestCase(
        id=uuid.uuid4(),
        title=case_in.title,
        module_id=case_in.module_id,
        priority=case_in.priority,
        precondition=case_in.precondition,
        steps=case_in.steps,
        expected_result=case_in.expected_result,
        sort_order=next_order,
        created_by_id=created_by_id,
    )
    db.add(case)
    await db.flush()

    return await get_test_case_by_id(db, case.id)


async def update_test_case(
    db: AsyncSession,
    case_id: UUID,
    case_in: TestCaseUpdate,
) -> dict:
    """更新测试用例。"""
    result = await db.execute(
        select(TestCase).where(
            TestCase.id == case_id,
            TestCase.is_deleted == False,
        )
    )
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="测试用例不存在",
        )

    update_data = case_in.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(case, key, value)

    await db.flush()
    return await get_test_case_by_id(db, case.id)


async def delete_test_case(
    db: AsyncSession,
    case_id: UUID,
) -> None:
    """软删除测试用例。"""
    result = await db.execute(
        select(TestCase).where(
            TestCase.id == case_id,
            TestCase.is_deleted == False,
        )
    )
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="测试用例不存在",
        )

    case.is_deleted = True
    await db.flush()


async def batch_import_test_cases(
    db: AsyncSession,
    import_in: TestCaseBatchImport,
    created_by_id: UUID,
) -> Tuple[int, int]:
    """批量导入测试用例。"""
    success_count = 0
    fail_count = 0

    if import_in.module_id:
        module = await db.get(TestCaseModule, import_in.module_id)
        if not module or module.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="目标模块不存在",
            )

    for item in import_in.items:
        try:
            case = TestCase(
                id=uuid.uuid4(),
                title=item.title,
                module_id=import_in.module_id,
                priority=item.priority,
                precondition=item.precondition,
                steps=item.steps,
                expected_result=item.expected_result,
                created_by_id=created_by_id,
            )
            db.add(case)
            success_count += 1
        except Exception:
            fail_count += 1

    await db.flush()
    return success_count, fail_count


async def batch_update_test_cases(
    db: AsyncSession,
    case_ids: List[UUID],
    module_id: Optional[UUID] = None,
    priority: Optional[str] = None,
    status_val: Optional[str] = None,
) -> int:
    """批量修改测试用例的所属模块、优先级和状态。"""
    if not case_ids:
        return 0

    result = await db.execute(
        select(TestCase).where(
            TestCase.id.in_(case_ids),
            TestCase.is_deleted == False,
        )
    )
    cases = result.scalars().all()

    for case in cases:
        if module_id is not None:
            case.module_id = module_id if module_id != uuid.UUID("00000000-0000-0000-0000-000000000000") else None
        if priority is not None:
            case.priority = priority
        if status_val is not None:
            case.status = status_val

    await db.flush()
    return len(cases)


async def batch_delete_test_cases(
    db: AsyncSession,
    case_ids: List[UUID],
) -> int:
    """批量软删除测试用例。"""
    if not case_ids:
        return 0

    result = await db.execute(
        select(TestCase).where(
            TestCase.id.in_(case_ids),
            TestCase.is_deleted == False,
        )
    )
    cases = result.scalars().all()

    for case in cases:
        case.is_deleted = True

    await db.flush()
    return len(cases)


async def get_navigation_info(
    db: AsyncSession,
    case_id: UUID,
) -> dict:
    """获取测试用例的导航信息（前一条/后一条）。"""
    current = await get_test_case_by_id(db, case_id)

    conditions = [TestCase.is_deleted == False]
    if current.get("module_id"):
        conditions.append(TestCase.module_id == current["module_id"])

    result = await db.execute(
        select(TestCase.id, TestCase.sort_order, TestCase.created_at)
        .where(*conditions)
        .order_by(TestCase.sort_order.asc(), TestCase.created_at.desc())
    )
    rows = result.all()

    ids = [r[0] for r in rows]
    total = len(ids)

    try:
        current_index = ids.index(case_id)
    except ValueError:
        current_index = 0

    prev_id = ids[current_index - 1] if current_index > 0 else None
    next_id = ids[current_index + 1] if current_index < total - 1 else None

    return {
        "current": current,
        "prev_id": prev_id,
        "next_id": next_id,
        "total": total,
    }


async def get_test_cases_count(db: AsyncSession) -> int:
    """获取测试用例总数。"""
    result = await db.execute(
        select(func.count()).select_from(TestCase).where(TestCase.is_deleted == False)
    )
    return result.scalar() or 0
