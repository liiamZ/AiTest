"""
模块名：ai_chat_service.py
功能：AI 对话服务，支持流式 SSE 响应、多模态文件处理（图片识图）和对话历史
依赖：openai, httpx, app.models.ai_model
"""
import base64
import json
import os
import uuid
from typing import Any, AsyncGenerator, Dict, List, Optional
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ai_model import AiModelConfig

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "uploads", "chat_files")

_conversations: Dict[str, List[Dict[str, Any]]] = {}

ALLOWED_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp",
    ".txt", ".csv", ".md", ".json", ".xml", ".yaml", ".yml",
    ".py", ".js", ".ts", ".java", ".go", ".rs", ".cpp", ".c", ".h",
}

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}


def _get_extension(filename: str) -> str:
    return os.path.splitext(filename)[1].lower()


def _find_uploaded_file(file_id: str) -> Optional[Dict[str, Any]]:
    """从磁盘上查找已上传的文件信息。"""
    meta_path = os.path.join(UPLOAD_DIR, f"{file_id}.meta.json")
    if not os.path.exists(meta_path):
        return None
    try:
        with open(meta_path, "r", encoding="utf-8") as f:
            meta = json.load(f)
        save_path = os.path.join(UPLOAD_DIR, f"{file_id}{meta['ext']}")
        if not os.path.exists(save_path):
            return None
        return {
            "_save_path": save_path,
            "_is_image": meta.get("is_image", False),
            "_ext": meta.get("ext", ""),
            "_full_text": meta.get("full_text"),
            "filename": meta.get("filename", ""),
            "content_type": meta.get("content_type", ""),
            "size": meta.get("size", 0),
        }
    except Exception:
        return None


def _image_to_base64(file_path: str) -> Optional[str]:
    """将图片文件转换为 base64 data URL。"""
    try:
        ext = _get_extension(file_path).lstrip(".")
        mime_map = {
            "png": "image/png",
            "jpg": "image/jpeg",
            "jpeg": "image/jpeg",
            "gif": "image/gif",
            "webp": "image/webp",
            "bmp": "image/bmp",
        }
        mime = mime_map.get(ext, "image/png")
        with open(file_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        return f"data:{mime};base64,{b64}"
    except Exception:
        return None


async def save_uploaded_file(
    file: UploadFile,
    user_id: UUID,
) -> Dict[str, Any]:
    """
    保存上传文件并提取文本内容。图片文件额外记录元数据供识图使用。
    """
    ext = _get_extension(file.filename or "unknown")
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件类型：{ext}。支持的类型：{', '.join(ALLOWED_EXTENSIONS)}",
        )

    content = await file.read()
    size = len(content)

    if size > 50 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文件大小不能超过 50MB",
        )

    file_id = uuid.uuid4()
    file_id_str = str(file_id)

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    save_path = os.path.join(UPLOAD_DIR, f"{file_id_str}{ext}")
    with open(save_path, "wb") as f:
        f.write(content)

    is_image = ext in IMAGE_EXTENSIONS
    extracted_text = await _extract_text(save_path, ext)

    meta = {
        "ext": ext,
        "is_image": is_image,
        "filename": file.filename,
        "content_type": file.content_type or "application/octet-stream",
        "size": size,
        "full_text": extracted_text if not is_image else None,
    }
    meta_path = os.path.join(UPLOAD_DIR, f"{file_id_str}.meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False)

    return {
        "file_id": file_id_str,
        "filename": file.filename,
        "content_type": file.content_type or "application/octet-stream",
        "size": size,
        "extracted_text": extracted_text[:1000] if extracted_text else None,
        "_full_text": extracted_text,
        "_save_path": save_path,
        "_is_image": is_image,
        "_ext": ext,
    }


async def _extract_text(file_path: str, ext: str) -> Optional[str]:
    """从文件中提取文本内容。图片文件不提取文字（由视觉模型处理）。"""
    if ext in IMAGE_EXTENSIONS:
        return None

    try:
        if ext == ".pdf":
            try:
                from PyPDF2 import PdfReader
                reader = PdfReader(file_path)
                text = ""
                for page in reader.pages[:20]:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                return text.strip()
            except ImportError:
                pass

        if ext in (".txt", ".csv", ".md", ".json", ".xml", ".yaml", ".yml",
                   ".py", ".js", ".ts", ".java", ".go", ".rs", ".cpp", ".c", ".h"):
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()[:50000]

        if ext in (".docx", ".doc"):
            try:
                from docx import Document
                doc = Document(file_path)
                text = "\n".join([p.text for p in doc.paragraphs[:100]])
                return text[:30000]
            except ImportError:
                pass

        if ext in (".xlsx", ".xls"):
            try:
                import openpyxl
                wb = openpyxl.load_workbook(file_path, read_only=True)
                text = ""
                for sheet_name in wb.sheetnames[:3]:
                    ws = wb[sheet_name]
                    text += f"[Sheet: {sheet_name}]\n"
                    for row in ws.iter_rows(values_only=True, max_row=200):
                        text += "\t".join(str(c) if c is not None else "" for c in row) + "\n"
                wb.close()
                return text[:30000]
            except ImportError:
                pass

        return None
    except Exception:
        return None


async def get_model_api_key(
    db: AsyncSession,
    model_config_id: UUID,
) -> tuple[AiModelConfig, Optional[str]]:
    """
    获取模型配置和对应的 API 密钥。
    """
    result = await db.execute(
        select(AiModelConfig).where(
            AiModelConfig.id == model_config_id,
            AiModelConfig.is_deleted == False,
            AiModelConfig.is_active == True,
        )
    )
    model = result.scalar_one_or_none()
    if model is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AI 模型配置不存在或已被禁用",
        )

    api_key_value = model.get_decrypted_key()

    return model, api_key_value


async def chat_stream(
    db: AsyncSession,
    model_config_id: UUID,
    message: str,
    user_id: UUID,
    conversation_id: Optional[str] = None,
    file_ids: Optional[List[str]] = None,
) -> AsyncGenerator[str, None]:
    """
    AI 对话流式响应生成器。支持多模态图片识图。
    """
    model, api_key_value = await get_model_api_key(db, model_config_id)

    if not api_key_value:
        yield f"data: {json.dumps({'error': '模型配置未关联有效的 API 密钥，请在 AI 配置管理中配置密钥'})}\n\n"
        yield "data: [DONE]\n\n"
        return

    image_base64_list: List[str] = []
    doc_texts: List[str] = []
    processed_count = 0

    if file_ids:
        for fid in file_ids:
            if not fid:
                continue
            finfo = _find_uploaded_file(fid)
            if not finfo:
                continue
            if finfo.get("_is_image"):
                b64 = _image_to_base64(finfo["_save_path"])
                if b64:
                    image_base64_list.append(b64)
                    processed_count += 1
            elif finfo.get("_full_text"):
                doc_texts.append(finfo["_full_text"])
                processed_count += 1

    messages = _build_messages(
        message=message,
        conversation_id=conversation_id,
        doc_texts=doc_texts if doc_texts else None,
        image_base64_list=image_base64_list if image_base64_list else None,
        file_count=processed_count,
    )

    base_url = model.api_base or _get_default_base_url(model.provider)

    try:
        import httpx

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key_value}",
        }

        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                f"{base_url}/chat/completions",
                json={
                    "model": model.model_name,
                    "messages": messages,
                    "stream": True,
                    "temperature": 0.7,
                    "max_tokens": 8192,
                },
                headers=headers,
            ) as response:
                if response.status_code != 200:
                    error_text = ""
                    async for chunk in response.aiter_text():
                        error_text += chunk
                    try:
                        error_data = json.loads(error_text)
                        error_msg = error_data.get("error", {}).get("message", error_text[:500])
                    except Exception:
                        error_msg = error_text[:500]
                    yield f"data: {json.dumps({'error': f'API 返回错误 ({response.status_code}): {error_msg}'})}\n\n"
                    yield "data: [DONE]\n\n"
                    return

                full_response = ""
                full_reasoning = ""
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        chunk_data = line[6:]
                        if chunk_data == "[DONE]":
                            _save_conversation(conversation_id or str(uuid.uuid4()), message, full_response)
                            if full_reasoning:
                                yield f"data: {json.dumps({'reasoning_done': True})}\n\n"
                            yield "data: [DONE]\n\n"
                            return
                        try:
                            chunk_json = json.loads(chunk_data)
                            delta = chunk_json.get("choices", [{}])[0].get("delta", {})
                            reasoning = delta.get("reasoning_content", "")
                            content = delta.get("content", "")
                            if reasoning:
                                full_reasoning += reasoning
                                yield f"data: {json.dumps({'reasoning': reasoning, 'conversation_id': conversation_id or ''})}\n\n"
                            if content:
                                full_response += content
                                yield f"data: {json.dumps({'content': content, 'conversation_id': conversation_id or ''})}\n\n"
                        except json.JSONDecodeError:
                            continue

    except httpx.ConnectError:
        yield f"data: {json.dumps({'error': f'无法连接到 {base_url}，请检查 API 地址和网络'})}\n\n"
        yield "data: [DONE]\n\n"
    except httpx.TimeoutException:
        yield f"data: {json.dumps({'error': '请求超时，请稍后重试'})}\n\n"
        yield "data: [DONE]\n\n"
    except Exception as e:
        yield f"data: {json.dumps({'error': f'对话服务异常: {str(e)}'})}\n\n"
        yield "data: [DONE]\n\n"


def _build_messages(
    message: str,
    conversation_id: Optional[str] = None,
    doc_texts: Optional[List[str]] = None,
    image_base64_list: Optional[List[str]] = None,
    file_count: int = 0,
) -> List[Dict[str, Any]]:
    """构建对话消息列表，支持多模态图片内容。"""
    messages: List[Dict[str, Any]] = []

    if conversation_id and conversation_id in _conversations:
        messages = _conversations[conversation_id][-20:]

    has_images = bool(image_base64_list)
    has_docs = bool(doc_texts)

    if has_images:
        content_parts: List[Dict[str, Any]] = [{"type": "text", "text": message or "请识别图片内容"}]
        for b64_url in image_base64_list:
            content_parts.append({
                "type": "image_url",
                "image_url": {"url": b64_url},
            })
        messages.append({"role": "user", "content": content_parts})
    elif has_docs:
        file_context = "\n\n--- 文件内容 ---\n"
        for i, text in enumerate(doc_texts, 1):
            file_context += f"\n[文件 {i}]:\n{text[:5000]}\n"
        file_context += "--- 文件内容结束 ---\n"
        messages.append({"role": "user", "content": file_context + "\n\n" + message})
    else:
        user_text = message
        if file_count > 0 and not has_images and not has_docs:
            user_text = message + "\n\n[系统提示：上传了文件但未能提取内容，请告知用户]"
        messages.append({"role": "user", "content": user_text})

    if not messages or messages[0].get("role") != "system":
        messages.insert(0, {
            "role": "system",
            "content": (
                "你是一个专业的 AI 测试平台助手，可以回答各种技术问题，帮助用户进行软件测试相关的工作。"
                "请用中文回答。"
                "如果用户发送了图片，请仔细识别图片内容并给出详细分析。"
                "如果用户发送了文档（PDF/Word/Excel/文本等），请仔细分析文档内容。"
            ),
        })

    return messages


def _save_conversation(
    conversation_id: str,
    user_message: str,
    assistant_message: str,
) -> None:
    """保存对话历史。"""
    if conversation_id not in _conversations:
        _conversations[conversation_id] = []

    conv = _conversations[conversation_id]

    if not any(m.get("role") == "system" for m in conv):
        conv.insert(0, {
            "role": "system",
            "content": "你是一个专业的 AI 测试平台助手。请用中文回答。",
        })

    conv.append({"role": "user", "content": user_message})
    conv.append({"role": "assistant", "content": assistant_message})

    if len(conv) > 40:
        _conversations[conversation_id] = conv[-40:]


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
