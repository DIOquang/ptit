"""
Agent API Routes
=================
HTTP endpoint của chatbot giáo viên (chỉ giáo viên được dùng).

Endpoints:
    POST /api/agent/chat   — Gửi tin nhắn, hoặc gửi `resume` để xác nhận/hủy thao tác đang chờ
    GET  /api/agent/sessions       — Danh sách phiên đã lưu
    GET  /api/agent/sessions/{id}  — Tin nhắn của một phiên
    POST /api/agent/clear  — Xóa một phiên và lịch sử của nó
    GET  /api/agent/status — Tình trạng agent
"""

import os
import uuid
import logging
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

from security import limited_teacher, require_teacher

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/agent", tags=["agent"])

# Database reference (set during startup)
db = None


def init_db(database) -> None:
    """Initialize database for agent tools."""
    global db
    db = database

    # Initialize the tools with the database connection
    from agent.tools import init_tools_db
    init_tools_db(database)
    logger.info("Agent routes initialized with database connection")


# ── Request/Response Models ─────────────────────────────────────────────────


class ChatRequest(BaseModel):
    """Request body for the chat endpoint."""
    message: str = Field(
        "",
        max_length=5000,
        description="Tin nhắn gửi cho agent (bỏ trống khi gửi `resume`)",
    )
    resume: Optional[dict] = Field(
        None,
        description='Trả lời cho thao tác đang chờ xác nhận, ví dụ {"action": "approve"} hoặc {"action": "reject"}',
    )
    session_id: Optional[str] = Field(
        None,
        max_length=100,
        description="Session ID for conversation continuity. "
        "If not provided, a new session will be created.",
    )


class ChatResponse(BaseModel):
    """Response body from the chat endpoint."""
    charts: list = Field(default_factory=list, description="Biểu đồ kèm câu trả lời thống kê")
    expired: bool = Field(False, description="Thao tác chờ xác nhận không còn hiệu lực")
    response: str = Field(..., description="The agent's response message")
    session_id: str = Field(..., description="Session ID for future messages")
    pending: Optional[dict] = Field(
        None, description="Có giá trị khi agent đang chờ giáo viên xác nhận (ví dụ tạo bài tập)"
    )


class ClearSessionRequest(BaseModel):
    """Request body for clearing a session."""
    session_id: str = Field(..., max_length=100, description="Session ID to clear")


class AgentStatus(BaseModel):
    """Response body for agent health check."""
    status: str
    active_sessions: int
    model: str
    tools: list


# ── Endpoints ───────────────────────────────────────────────────────────────


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, user: dict = Depends(limited_teacher("chat"))):
    """
    Gửi tin nhắn cho trợ lý giảng dạy và nhận câu trả lời.

    Khi agent cần xác nhận trước khi ghi dữ liệu, `pending` chứa nội dung cần duyệt;
    gọi lại endpoint này với cùng session_id và `resume` để tiếp tục.
    """
    from agent import sessions
    from agent.agent import chat_with_agent
    from agent.context import set_current_user

    if request.resume is None and not request.message.strip():
        raise HTTPException(status_code=422, detail="message is required")
    if request.resume is not None and not request.session_id:
        raise HTTPException(status_code=422, detail="session_id is required to resume")

    session_id = request.session_id or str(uuid.uuid4())

    try:
        # Tool chỉ thấy dữ liệu của giáo viên này; phiên được tách theo người dùng.
        set_current_user(user)
        uid = user["user_id"]
        stored = await sessions.get_session(db, uid, session_id) or {}
        result = await chat_with_agent(
            request.message, f"{uid}:{session_id}", resume=request.resume,
            history=stored.get("messages"), last_intent=stored.get("last_intent", ""),
        )

        new_messages = []
        if request.resume is None:
            # Nhắn tiếp mà chưa duyệt thì thẻ cũ không còn hiệu lực.
            await sessions.resolve_pending(db, uid, session_id, "expired")
            new_messages.append(sessions.make_message("user", request.message))
        else:
            approved = request.resume.get("action") == "approve"
            status = "expired" if result["expired"] else "approved" if approved else "rejected"
            await sessions.resolve_pending(db, uid, session_id, status)
        new_messages.append(sessions.make_message("assistant", result["response"], result["pending"], result["charts"]))
        await sessions.append(db, uid, session_id, new_messages, result["last_intent"])

        return ChatResponse(response=result["response"], session_id=session_id,
                            pending=result["pending"], expired=result["expired"], charts=result["charts"])

    except Exception as e:
        logger.error(f"Chat endpoint error: {e}")
        raise HTTPException(
            status_code=500,
            detail="Message processing error. Please try again or start a new session.",
        )


@router.get("/sessions")
async def list_chat_sessions(user: dict = Depends(require_teacher)):
    """Các phiên trò chuyện của giáo viên, mới nhất trước."""
    from agent import sessions

    return {"sessions": await sessions.list_sessions(db, user["user_id"])}


@router.get("/sessions/{session_id}")
async def get_chat_session(session_id: str, user: dict = Depends(require_teacher)):
    from agent import sessions
    from agent.agent import has_pending

    uid = user["user_id"]
    doc = await sessions.get_session(db, uid, session_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiên trò chuyện")
    if any("pending" in m and "resolved" not in m for m in doc["messages"]) \
            and not await has_pending(f"{uid}:{session_id}"):
        await sessions.resolve_pending(db, uid, session_id, "expired")
        doc = await sessions.get_session(db, uid, session_id)
    return {"session_id": session_id, "title": doc["title"], "messages": sessions.public_messages(doc)}


@router.post("/clear")
async def clear_session(request: ClearSessionRequest, user: dict = Depends(require_teacher)):
    """
    Xóa một phiên trò chuyện: ngữ cảnh trong RAM và lịch sử trong MongoDB.
    """
    from agent import sessions
    from agent.agent import clear_session as agent_clear_session

    try:
        agent_clear_session(f"{user['user_id']}:{request.session_id}")
        await sessions.delete_session(db, user["user_id"], request.session_id)
        return {"status": "success", "message": f"Session {request.session_id} cleared"}
    except Exception as e:
        logger.error(f"Clear session error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/observability")
async def observability_link(user: dict = Depends(require_teacher)):
    """
    Địa chỉ Langfuse, chỉ trả cho giáo viên có email trong ADMIN_EMAILS.
    Đây chỉ quyết định ai thấy liên kết; quyền xem dữ liệu do đăng nhập Langfuse kiểm soát.
    """
    from agent import observability

    admins = {e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()}
    doc = await db["users"].find_one({"_id": ObjectId(user["user_id"])}, {"email": 1})
    if not doc or doc.get("email", "").lower() not in admins:
        raise HTTPException(status_code=403, detail="Chỉ quản trị viên mới xem được")
    return {"url": observability.base_url() if observability.enabled() else None}


@router.get("/status", response_model=AgentStatus)
async def agent_status(user: dict = Depends(require_teacher)):
    """
    Check the agent's health status, active sessions, and configuration.
    Useful for monitoring and debugging.
    """
    from agent.agent import get_active_sessions_count
    from agent.config import AGENT_MODEL
    from agent.tools import ALL_TOOLS

    return AgentStatus(
        status="healthy",
        active_sessions=get_active_sessions_count(),
        model=AGENT_MODEL,
        tools=[t.name for t in ALL_TOOLS],
    )
