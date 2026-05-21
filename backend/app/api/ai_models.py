"""
模块名：ai_models.py
功能：AI 模型配置 API 路由，包括 CRUD 和连通性校验
依赖：app.services.ai_model_service, app.core.security, app.schemas.ai_model
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.ai_model import (
    AiModelCreate,
    AiModelListResponse,
    AiModelResponse,
    AiModelUpdate,
    ConnectivityCheckResponse,
)
from app.services.ai_model_service import (
    check_model_connectivity,
    create_ai_model,
    delete_ai_model,
    get_ai_model_by_id,
    get_ai_models_paginated,
    get_all_active_models,
    update_ai_model,
)

router = APIRouter(prefix="/ai-models", tags=["AI 模型配置"])


def _to_response(model) -> AiModelResponse:
    return AiModelResponse(
        id=model.id,
        name=model.name,
        provider=model.provider,
        has_api_key=bool(model.api_key_value),
        api_base=model.api_base,
        model_name=model.model_name,
        is_active=model.is_active,
        description=model.description,
        created_at=model.created_at,
    )


@router.get(
    "",
    response_model=AiModelListResponse,
    summary="获取 AI 模型配置列表",
)
async def list_ai_models(
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页大小"),
    keyword: Optional[str] = Query(default=None, description="搜索关键词"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AiModelListResponse:
    """分页查询 AI 模型配置列表。"""
    models, total = await get_ai_models_paginated(db, page, page_size, keyword)
    return AiModelListResponse(
        items=[_to_response(m) for m in models],
        total=total,
    )


@router.get(
    "/active",
    response_model=list[AiModelResponse],
    summary="获取所有启用的模型配置",
)
async def list_active_models(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[AiModelResponse]:
    """获取所有启用的 AI 模型配置，供对话页面下拉选择。"""
    models = await get_all_active_models(db)
    return [_to_response(m) for m in models]


@router.get(
    "/{model_id}",
    response_model=AiModelResponse,
    summary="获取 AI 模型配置详情",
)
async def get_ai_model(
    model_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AiModelResponse:
    """获取指定 AI 模型配置的详细信息。"""
    model = await get_ai_model_by_id(db, model_id)
    return _to_response(model)


@router.post(
    "",
    response_model=AiModelResponse,
    summary="创建 AI 模型配置",
)
async def create_ai_model_api(
    model_in: AiModelCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AiModelResponse:
    """创建新的 AI 模型配置。"""
    model = await create_ai_model(db, model_in, current_user.id)
    return _to_response(model)


@router.put(
    "/{model_id}",
    response_model=AiModelResponse,
    summary="更新 AI 模型配置",
)
async def update_ai_model_api(
    model_id: UUID,
    model_in: AiModelUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AiModelResponse:
    """更新指定的 AI 模型配置。"""
    model = await update_ai_model(db, model_id, model_in)
    return _to_response(model)


@router.delete(
    "/{model_id}",
    summary="删除 AI 模型配置",
)
async def delete_ai_model_api(
    model_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """软删除指定的 AI 模型配置。"""
    await delete_ai_model(db, model_id)
    return {"detail": "删除成功"}


@router.post(
    "/{model_id}/check",
    response_model=ConnectivityCheckResponse,
    summary="校验模型连通性",
)
async def check_connectivity(
    model_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConnectivityCheckResponse:
    """
    校验指定模型配置的连通性。
    发送一个简短的测试请求来验证 API 密钥和模型是否可用。
    """
    return await check_model_connectivity(db, model_id)
