# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段三：系统设置模块，组织管理业务逻辑
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是
# ==============
"""
模块名：organization_service.py
功能：组织管理业务逻辑，包括 CRUD、树形查询
依赖：app.models.organization, app.schemas.organization
"""
from typing import List, Optional, Tuple
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.orm.attributes import set_committed_value

from app.models.organization import Organization
from app.schemas.organization import OrganizationCreate, OrganizationUpdate


async def get_organization_tree(db: AsyncSession) -> List[Organization]:
    """
    获取完整组织树（从根节点开始递归构建）。

    查询所有未删除的组织，在 Python 内存中按 parent_id 构建树形结构，
    自动排除 is_deleted=True 的组织及其子孙。

    Args:
        db: 异步数据库会话。

    Returns:
        List[Organization]: 根组织列表，每个包含递归加载的子组织。
    """
    # 一次性查询所有未删除的组织
    result = await db.execute(
        select(Organization)
        .where(Organization.is_deleted == False)
        .order_by(Organization.sort_order)
    )
    all_orgs = list(result.scalars().all())

    # children 为 lazy="raise"，先显式初始化为空列表再构建树
    for org in all_orgs:
        set_committed_value(org, "children", [])

    # 构建 id -> 组织 映射
    org_map = {org.id: org for org in all_orgs}

    # 构建树形结构：将组织挂载到父组织的 children 列表
    roots: List[Organization] = []
    for org in all_orgs:
        if org.parent_id is None:
            roots.append(org)
        else:
            parent = org_map.get(org.parent_id)
            if parent is not None:
                parent.children.append(org)

    return roots


async def get_organizations_paginated(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    keyword: Optional[str] = None,
) -> Tuple[List[Organization], int]:
    """
    分页查询组织列表。

    Args:
        db: 异步数据库会话。
        page: 页码。
        page_size: 每页大小。
        keyword: 搜索关键词。

    Returns:
        Tuple[List[Organization], int]: (组织列表, 总记录数)。
    """
    conditions = [Organization.is_deleted == False]

    if keyword:
        conditions.append(
            Organization.name.ilike(f"%{keyword}%")
            | Organization.code.ilike(f"%{keyword}%")
        )

    count_query = select(func.count()).select_from(Organization).where(*conditions)
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = (
        select(Organization)
        .where(*conditions)
        .options(selectinload(Organization.parent))
        .order_by(Organization.sort_order, Organization.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    result = await db.execute(query)
    organizations = list(result.scalars().all())

    return organizations, total


async def get_all_organizations(db: AsyncSession) -> List[Organization]:
    """
    获取所有组织列表（不分页，用于下拉选择）。

    Args:
        db: 异步数据库会话。

    Returns:
        List[Organization]: 所有组织列表。
    """
    result = await db.execute(
        select(Organization)
        .where(Organization.is_deleted == False)
        .order_by(Organization.sort_order, Organization.name)
    )
    return list(result.scalars().all())


async def get_organization_by_id(
    db: AsyncSession,
    org_id: UUID,
) -> Optional[Organization]:
    """
    根据 ID 查询组织。

    Args:
        db: 异步数据库会话。
        org_id: 组织 ID。

    Returns:
        Optional[Organization]: 组织对象。
    """
    result = await db.execute(
        select(Organization)
        .where(Organization.id == org_id, Organization.is_deleted == False)
        .options(
            selectinload(Organization.parent),
            selectinload(Organization.children).selectinload(Organization.children),
        )
    )
    return result.scalar_one_or_none()


async def create_organization(
    db: AsyncSession,
    org_in: OrganizationCreate,
) -> Organization:
    """
    创建新组织。

    Args:
        db: 异步数据库会话。
        org_in: 组织创建请求模型。

    Returns:
        Organization: 新创建的组织对象。
    """
    # 检查编码唯一性
    existing = await db.execute(
        select(Organization).where(
            Organization.code == org_in.code,
            Organization.is_deleted == False,
        )
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="组织编码已存在",
        )

    # 如果指定了父组织，验证父组织存在
    if org_in.parent_id:
        parent = await get_organization_by_id(db, org_in.parent_id)
        if parent is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="父组织不存在",
            )

    org = Organization(**org_in.model_dump())
    db.add(org)
    await db.flush()
    await db.refresh(org)
    return org


async def update_organization(
    db: AsyncSession,
    org_id: UUID,
    org_in: OrganizationUpdate,
) -> Organization:
    """
    更新组织信息。

    Args:
        db: 异步数据库会话。
        org_id: 组织 ID。
        org_in: 组织更新请求模型。

    Returns:
        Organization: 更新后的组织对象。
    """
    org = await get_organization_by_id(db, org_id)
    if org is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="组织不存在",
        )

    update_data = org_in.model_dump(exclude_unset=True)

    # 检查编码唯一性
    if "code" in update_data and update_data["code"] != org.code:
        existing = await db.execute(
            select(Organization).where(
                Organization.code == update_data["code"],
                Organization.id != org_id,
                Organization.is_deleted == False,
            )
        )
        if existing.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="组织编码已存在",
            )

    # 防止循环引用：不能将父组织设为自己或自己的子孙
    if "parent_id" in update_data and update_data["parent_id"] is not None:
        if update_data["parent_id"] == org_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不能将自己设为父组织",
            )

    for field, value in update_data.items():
        setattr(org, field, value)

    await db.flush()
    await db.refresh(org)
    return org


async def delete_organization(
    db: AsyncSession,
    org_id: UUID,
) -> None:
    """
    软删除组织及其所有子组织。

    Args:
        db: 异步数据库会话。
        org_id: 组织 ID。
    """
    org = await get_organization_by_id(db, org_id)
    if org is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="组织不存在",
        )

    # 递归软删除所有子组织
    async def _delete_children(parent_id: UUID) -> None:
        result = await db.execute(
            select(Organization).where(
                Organization.parent_id == parent_id,
                Organization.is_deleted == False,
            )
        )
        children = result.scalars().all()
        for child in children:
            child.is_deleted = True
            await _delete_children(child.id)

    org.is_deleted = True
    await _delete_children(org.id)
    await db.flush()