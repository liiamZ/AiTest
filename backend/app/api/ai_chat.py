"""
模块名：ai_chat.py
功能：AI 助手 API 路由，支持流式 SSE 响应、多模态图片识图和文件上传
依赖：app.services.ai_chat_service, app.core.security, app.schemas.ai_model
"""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.ai_model import ChatFileUploadResponse
from app.services.ai_chat_service import chat_stream, save_uploaded_file

router = APIRouter(prefix="/ai-chat", tags=["AI 助手"])


@router.post(
    "/upload",
    response_model=ChatFileUploadResponse,
    summary="上传文件",
)
async def upload_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
) -> ChatFileUploadResponse:
    """
    上传文件用于 AI 助手对话。
    支持 PDF、Word、Excel、图片、代码等文件格式。
    图片文件将使用 base64 编码发送给 AI 模型进行识图。
    文件大小限制 50MB。
    """
    file_info = await save_uploaded_file(file, current_user.id)
    return ChatFileUploadResponse(
        file_id=file_info["file_id"],
        filename=file_info["filename"],
        content_type=file_info["content_type"],
        size=file_info["size"],
        extracted_text=file_info.get("extracted_text"),
    )


@router.post(
    "/stream",
    summary="AI 流式对话（支持图片识图）",
)
async def stream_chat(
    model_config_id: UUID = Form(..., description="模型配置 ID"),
    message: str = Form(..., description="用户消息"),
    conversation_id: Optional[str] = Form(default=None, description="对话 ID"),
    file_ids: Optional[str] = Form(default=None, description="已上传文件的 file_id，多个用逗号分隔"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    AI 流式对话接口，支持多模态图片识图。

    使用 Server-Sent Events (SSE) 协议返回流式响应。
    每个数据块格式: data: {"content": "文本内容", "conversation_id": "..."}
    结束标记: data: [DONE]

    上传图片后，将 file_id 通过本接口传入，后端会将图片转为 base64
    并按照 OpenAI Vision API 格式发送给 AI 模型进行识图。
    """
    parsed_file_ids: Optional[List[str]] = None
    if file_ids:
        parsed_file_ids = [fid.strip() for fid in file_ids.split(",") if fid.strip()]

    return StreamingResponse(
        chat_stream(
            db=db,
            model_config_id=model_config_id,
            message=message,
            user_id=current_user.id,
            conversation_id=conversation_id,
            file_ids=parsed_file_ids,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
