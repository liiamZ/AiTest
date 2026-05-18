# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段三：系统设置模块，组织管理 API 接口
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是
# ==============
"""
模块名：organizations.py
功能：组织管理 API 路由，包括 CRUD、树形查询
依赖：app.services.organization_service, app.core.security, app.schemas.organization
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_superuser, get_current_user
from app.models.user import User
from app.schemas.organization import (
    OrganizationCreate,
    OrganizationListResponse,
    OrganizationResponse,
    OrganizationTreeResponse,
    OrganizationUpdate,
)
from app.services.organization_service import (
    create_organization,
    delete_organization,
    get_all_organizations,
    get_organization_by_id,
    get_organization_tree,
    get_organizations_paginated,
    update_organization,
)

router = APIRouter(prefix="/organizations", tags=["组织管理"])


@router.get(
    "/tree",
    response_model=list[OrganizationTreeResponse],
    summary="获取组织树",
)
async def get_org_tree(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[OrganizationTreeResponse]:
    """获取完整组织树形结构（从根节点开始递归）。"""
    orgs = await get_organization_tree(db)
    return [OrganizationTreeResponse.model_validate(o) for o in orgs]


@router.get(
    "",
    response_model=OrganizationListResponse,
    summary="获取组织列表",
)
async def list_organizations(
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页大小"),
    keyword: Optional[str] = Query(default=None, description="搜索关键词"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> OrganizationListResponse:
    """分页查询组织列表。"""
    orgs, total = await get_organizations_paginated(db, page, page_size, keyword)
    return OrganizationListResponse(
        items=[OrganizationResponse.model_validate(o) for o in orgs],
        total=total,
    )


@router.get(
    "/all",
    response_model=list[OrganizationResponse],
    summary="获取所有组织",
)
async def list_all_organizations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[OrganizationResponse]:
    """获取所有组织列表（不分页，用于下拉选择）。"""
    orgs = await get_all_organizations(db)
    return [OrganizationResponse.model_validate(o) for o in orgs]


@router.get(
    "/{org_id}",
    response_model=OrganizationResponse,
    summary="获取组织详情",
)
async def get_organization(
    org_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> OrganizationResponse:
    """根据 ID 获取组织详情。"""
    org = await get_organization_by_id(db, org_id)
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="组织不存在")
    return OrganizationResponse.model_validate(org)


@router.post(
    "",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建组织",
)
async def create_org_api(
    org_in: OrganizationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> OrganizationResponse:
    """创建新组织，需要超级管理员权限。"""
    org = await create_organization(db, org_in)
    return OrganizationResponse.model_validate(org)


@router.put(
    "/{org_id}",
    response_model=OrganizationResponse,
    summary="更新组织",
)
async def update_org_api(
    org_id: UUID,
    org_in: OrganizationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> OrganizationResponse:
    """更新组织信息，需要超级管理员权限。"""
    org = await update_organization(db, org_id, org_in)
    return OrganizationResponse.model_validate(org)


@router.delete(
    "/{org_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除组织",
)
async def delete_org_api(
    org_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_superuser),
) -> None:
    """软删除组织及其所有子组织，需要超级管理员权限。"""
    await delete_organization(db, org_id)