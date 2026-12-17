"""
API công khai của chatbot giáo viên.

    result = await chat_with_agent("Thống kê bài tập tuần này", "user:session")
    result = await chat_with_agent("", "user:session", resume={"action": "approve"})

`result` = {"response": str, "pending": dict | None}. `pending` khác None khi graph
đang dừng chờ giáo viên xác nhận (ví dụ tạo bài tập); gửi lại `resume` để tiếp tục.
"""
import logging
import time
from typing import Optional

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from agent import observability
from agent.context import get_current_user_ctx, start_charts, start_events
from agent.graph import SKILLS, build_graph, _text

logger = logging.getLogger(__name__)

MAX_SESSIONS = 500
PENDING_REPLIES = {
    "confirm_assignment": "Mình đã chuẩn bị xong bản nháp. Vui lòng xem lại và xác nhận để tạo bài tập.",
    "confirm_save_quiz": ("Đề đã soạn xong. Bạn xem bên dưới rồi bấm lưu vào Quiz/Flashcard của bảng, "
                          "hoặc nhắn góp ý để mình sửa. Lưu vào bảng không giao bài cho học sinh."),
}
EXPIRED_REPLY = ("Yêu cầu xác nhận này đã hết hạn nên mình không thực hiện gì. "
                 "Bạn hãy yêu cầu tạo lại bài tập.")

# Checkpointer trong RAM: giữ ngữ cảnh và điểm dừng chờ xác nhận trong một tiến trình.
# Lịch sử hội thoại được lưu bền ở MongoDB (agent/sessions.py) và nạp lại vào graph khi cần;
# chỉ điểm dừng chờ xác nhận là mất khi khởi động lại.
# (langgraph-checkpoint-mongodb cần pymongo>=4.18, repo đang ghim <4.9.)
_checkpointer = InMemorySaver()
_graph = None
_sessions: dict[str, None] = {}


def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph(_checkpointer)
    return _graph


def reset_graph() -> None:
    """Dựng lại graph và xóa mọi phiên (dùng trong test)."""
    global _graph, _checkpointer
    from agent.graph import reset_agents

    reset_agents()
    _graph = None
    _checkpointer = InMemorySaver()
    _sessions.clear()


def _remember(session_id: str) -> None:
    _sessions.pop(session_id, None)
    _sessions[session_id] = None
    while len(_sessions) > MAX_SESSIONS:
        oldest = next(iter(_sessions))
        del _sessions[oldest]
        _checkpointer.delete_thread(oldest)


async def has_pending(session_id: str) -> bool:
    """Phiên còn đang dừng chờ giáo viên xác nhận hay không."""
    state = await get_graph().aget_state({"configurable": {"thread_id": session_id}})
    return any(task.interrupts for task in state.tasks)


async def chat_with_agent(user_message: str, session_id: str, resume: Optional[dict] = None,
                          history: Optional[list] = None, last_intent: str = "",
                          callbacks: Optional[list] = None) -> dict:
    """
    `history` là tin nhắn đã lưu, chỉ dùng khi graph chưa có ngữ cảnh của phiên.
    `callbacks` là callback LangChain gắn thêm cho lượt này (evals dùng để thu tool và token).
    """
    config = {"configurable": {"thread_id": session_id}}
    graph = get_graph()
    _remember(session_id)
    logger.info("[Session: %s] %s", session_id, "resume" if resume is not None else "message")

    if resume is not None:
        if not await has_pending(session_id):
            return {"response": EXPIRED_REPLY, "pending": None, "charts": [], "expired": True, "last_intent": ""}
        payload = Command(resume=resume)
    else:
        messages = []
        payload = {"messages": messages}
        if history and not (await graph.aget_state(config)).values.get("messages"):
            messages.extend(
                (HumanMessage if m["role"] == "user" else AIMessage)(content=m["content"]) for m in history
            )
            if last_intent:
                payload["last_intent"] = last_intent
        messages.append(HumanMessage(content=user_message))
    charts = start_charts()
    events = start_events()
    user = get_current_user_ctx() or {}
    trace = observability.start_turn(session_id, user.get("user_id", ""), resumed=resume is not None)
    run_config = {**config, "run_name": observability.TRACE_NAME,
                  "callbacks": [*(callbacks or []), *(trace.callbacks if trace else [])],
                  "metadata": trace.metadata if trace else {}}
    started = time.monotonic()
    result = await graph.ainvoke(payload, run_config)
    if trace:
        trace.finish({
            "intent": result.get("intent"),
            "route_by": result.get("route_by") if resume is None else None,
            "guardrail": ",".join(sorted(set(events))) or "none",
            "retries": result.get("retries", 0),
            "confirm_decision": resume.get("action", "") if resume is not None else None,
            "latency_ms": round((time.monotonic() - started) * 1000),
        })

    done = {"charts": charts, "expired": False, "last_intent": result.get("last_intent", "")}
    interrupts = result.get("__interrupt__")
    if interrupts:
        return {
            "response": PENDING_REPLIES[interrupts[0].value["type"]],
            "pending": interrupts[0].value,
            **done,
        }
    last = next((m for m in reversed(result["messages"]) if isinstance(m, AIMessage)), None)
    return {"response": _text(last) if last else "", "pending": None, **done}


def clear_session(session_id: str) -> None:
    _sessions.pop(session_id, None)
    _checkpointer.delete_thread(session_id)
    logger.info("Cleared session: %s", session_id)


def get_active_sessions_count() -> int:
    return len(_sessions)
