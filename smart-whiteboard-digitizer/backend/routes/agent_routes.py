"""
Agent API Routes
=================
Provides the HTTP endpoint for chatting with the AI Learning Assistant.

Endpoints:
    POST /api/agent/chat — Send a message and receive the agent's response
    POST /api/agent/clear — Clear a session's conversation history
    GET  /api/agent/status — Check agent health and active sessions
"""

import uuid
import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

from auth import get_current_user
from security import limited_user, require_teacher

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
        ...,
        min_length=1,
        max_length=5000,
        description="The user's message to send to the agent",
    )
    session_id: Optional[str] = Field(
        None,
        max_length=100,
        description="Session ID for conversation continuity. "
        "If not provided, a new session will be created.",
    )


class ChatResponse(BaseModel):
    """Response body from the chat endpoint."""
    response: str = Field(..., description="The agent's response message")
    session_id: str = Field(..., description="Session ID for future messages")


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
async def chat(request: ChatRequest, user: dict = Depends(limited_user("chat"))):
    """
    Send a message to the AI Learning Assistant and receive a response.

    The agent can:
    - Search for relevant whiteboard lessons (semantic search)
    - Retrieve and explain whiteboard content and formulas
    - Generate quiz questions for practice

    If no session_id is provided, a new session is created automatically.
    Use the returned session_id in subsequent requests to maintain
    conversation context.
    """
    from agent.agent import chat_with_agent
    from agent.context import set_current_user

    # Generate a session ID if not provided
    session_id = request.session_id or str(uuid.uuid4())

    try:
        # Công cụ của tác tử chỉ được thấy dữ liệu người dùng này có quyền xem;
        # lịch sử hội thoại được tách theo người dùng.
        set_current_user(user)
        response = await chat_with_agent(request.message, f"{user['user_id']}:{session_id}")

        return ChatResponse(
            response=response,
            session_id=session_id,
        )

    except Exception as e:
        logger.error(f"Chat endpoint error: {e}")
        raise HTTPException(
            status_code=500,
            detail="Message processing error. Please try again or start a new session.",
        )


@router.post("/clear")
async def clear_session(request: ClearSessionRequest, user: dict = Depends(get_current_user)):
    """
    Clear the conversation history for a specific session.
    Use this when the user wants to start a fresh conversation.
    """
    from agent.agent import clear_session as agent_clear_session

    try:
        agent_clear_session(f"{user['user_id']}:{request.session_id}")
        return {"status": "success", "message": f"Session {request.session_id} cleared"}
    except Exception as e:
        logger.error(f"Clear session error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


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
