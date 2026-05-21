"""
模块名：ai_model_service.py
功能：AI 模型配置管理业务逻辑，包括 CRUD 和连通性校验
依赖：app.models.ai_model, app.schemas.ai_model
"""
import time
from typing import List, Optional, Tuple
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ai_model import AiModelConfig
from app.schemas.ai_model import AiModelCreate, AiModelUpdate, ConnectivityCheckResponse


async def get_ai_models_paginated(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    keyword: Optional[str] = None,
) -> Tuple[List[AiModelConfig], int]:
    """
    分页查询 AI 模型配置列表。

    Args:
        db: 异步数据库会话。
        page: 页码。
        page_size: 每页大小。
        keyword: 搜索关键词。

    Returns:
        Tuple[List[AiModelConfig], int]: (配置列表, 总记录数)。
    """
    conditions = [AiModelConfig.is_deleted == False]

    if keyword:
        conditions.append(
            (AiModelConfig.name.ilike(f"%{keyword}%"))
            | (AiModelConfig.model_name.ilike(f"%{keyword}%"))
            | (AiModelConfig.provider.ilike(f"%{keyword}%"))
        )

    count_query = select(func.count()).select_from(AiModelConfig).where(*conditions)
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = (
        select(AiModelConfig)
        .where(*conditions)
        .order_by(AiModelConfig.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    result = await db.execute(query)
    models = list(result.scalars().all())

    return models, total


async def get_all_active_models(
    db: AsyncSession,
) -> List[AiModelConfig]:
    """
    获取所有启用的 AI 模型配置，供对话页面下拉选择。

    Args:
        db: 异步数据库会话。

    Returns:
        List[AiModelConfig]: 启用的模型配置列表。
    """
    query = (
        select(AiModelConfig)
        .where(
            AiModelConfig.is_deleted == False,
            AiModelConfig.is_active == True,
        )
        .order_by(AiModelConfig.created_at.desc())
    )
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_ai_model_by_id(
    db: AsyncSession,
    model_id: UUID,
) -> AiModelConfig:
    """
    根据 ID 获取 AI 模型配置。

    Args:
        db: 异步数据库会话。
        model_id: 模型配置 ID。

    Returns:
        AiModelConfig: 模型配置对象。

    Raises:
        HTTPException 404: 配置不存在时抛出。
    """
    result = await db.execute(
        select(AiModelConfig).where(
            AiModelConfig.id == model_id,
            AiModelConfig.is_deleted == False,
        )
    )
    model = result.scalar_one_or_none()
    if model is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AI 模型配置不存在",
        )
    return model


async def create_ai_model(
    db: AsyncSession,
    model_in: AiModelCreate,
    created_by_id: UUID,
) -> AiModelConfig:
    """
    创建 AI 模型配置。

    Args:
        db: 异步数据库会话。
        model_in: 创建请求模型。
        created_by_id: 创建者用户 ID。

    Returns:
        AiModelConfig: 新创建的配置对象。
    """
    api_key_raw = model_in.api_key

    model = AiModelConfig(
        name=model_in.name,
        provider=model_in.provider,
        api_base=model_in.api_base,
        model_name=model_in.model_name,
        description=model_in.description,
        created_by_id=created_by_id,
    )
    model.set_encrypted_key(api_key_raw)
    db.add(model)
    await db.flush()
    await db.refresh(model)
    return model


async def update_ai_model(
    db: AsyncSession,
    model_id: UUID,
    model_in: AiModelUpdate,
) -> AiModelConfig:
    """
    更新 AI 模型配置。

    Args:
        db: 异步数据库会话。
        model_id: 模型配置 ID。
        model_in: 更新请求模型。

    Returns:
        AiModelConfig: 更新后的配置对象。
    """
    model = await get_ai_model_by_id(db, model_id)

    update_data = model_in.model_dump(exclude_unset=True)
    api_key_raw = update_data.pop("api_key", None)

    for key, value in update_data.items():
        setattr(model, key, value)

    if api_key_raw is not None:
        model.set_encrypted_key(api_key_raw)

    await db.flush()
    await db.refresh(model)
    return model


async def delete_ai_model(
    db: AsyncSession,
    model_id: UUID,
) -> None:
    """
    软删除 AI 模型配置。

    Args:
        db: 异步数据库会话。
        model_id: 模型配置 ID。
    """
    model = await get_ai_model_by_id(db, model_id)
    model.is_deleted = True
    await db.flush()


async def check_model_connectivity(
    db: AsyncSession,
    model_id: UUID,
) -> ConnectivityCheckResponse:
    """
    校验 AI 模型配置的连通性。

    通过调用模型的 API 发送一个简短的测试请求，验证 API 密钥和模型是否可用。

    Args:
        db: 异步数据库会话。
        model_id: 模型配置 ID。

    Returns:
        ConnectivityCheckResponse: 校验结果。
    """
    model = await get_ai_model_by_id(db, model_id)

    api_key_value = model.get_decrypted_key()

    if not api_key_value:
        return ConnectivityCheckResponse(
            success=False,
            message="未配置 API 密钥，请先填写 API 密钥",
        )

    base_url = model.api_base or _get_default_base_url(model.provider)

    try:
        import httpx

        headers = {"Content-Type": "application/json"}
        headers["Authorization"] = f"Bearer {api_key_value}"

        start_time = time.time()

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{base_url}/chat/completions",
                json={
                    "model": model.model_name,
                    "messages": [{"role": "user", "content": "Hi"}],
                    "max_tokens": 5,
                },
                headers=headers,
            )

        latency_ms = (time.time() - start_time) * 1000

        if response.status_code == 200:
            return ConnectivityCheckResponse(
                success=True,
                message=f"连通性校验成功，延迟 {latency_ms:.0f}ms",
                latency_ms=round(latency_ms, 2),
            )
        else:
            error_detail = ""
            try:
                error_data = response.json()
                error_detail = error_data.get("error", {}).get("message", "")
            except Exception:
                error_detail = response.text[:200]
            return ConnectivityCheckResponse(
                success=False,
                message=f"API 返回错误 (HTTP {response.status_code}): {error_detail}",
                latency_ms=round(latency_ms, 2),
            )

    except httpx.ConnectError:
        return ConnectivityCheckResponse(
            success=False,
            message=f"无法连接到 {base_url}，请检查 API 基础地址是否正确",
        )
    except httpx.TimeoutException:
        return ConnectivityCheckResponse(
            success=False,
            message="连接超时，请检查网络或 API 地址",
        )
    except Exception as e:
        return ConnectivityCheckResponse(
            success=False,
            message=f"校验失败: {str(e)}",
        )


def _get_default_base_url(provider: str) -> str:
    """根据供应商获取默认 API 基础地址。"""
    default_urls = {
        "openai": "https://api.openai.com/v1",
        "deepseek": "https://api.deepseek.com/v1",
        "doubao": "https://ark.cn-beijing.volces.com/api/v3",
        "moonshot": "https://api.moonshot.cn/v1",
        "zhipu": "https://open.bigmodel.cn/api/paas/v4",
        "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "anthropic": "https://api.anthropic.com/v1",
        "google": "https://generativelanguage.googleapis.com/v1beta",
    }
    return default_urls.get(provider, default_urls["openai"])
