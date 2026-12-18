"""
Lưu lịch sử các phiên trò chuyện vào MongoDB (collection agent_sessions).

Mỗi phiên thuộc đúng một giáo viên; mọi truy vấn đều lọc theo user_id.
"""
import uuid
from datetime import datetime, timezone
from typing import Optional

COLLECTION = "agent_sessions"
MAX_STORED_MESSAGES = 200
MAX_LISTED = 50
TITLE_CHARS = 60


def _key(user_id: str, session_id: str) -> dict:
    return {"user_id": user_id, "session_id": session_id}


def _iso(value: datetime) -> str:
    # MongoDB trả về giờ UTC không kèm múi giờ.
    return value.replace(tzinfo=timezone.utc).isoformat()


def make_message(role: str, content: str, pending: Optional[dict] = None,
                 charts: Optional[list] = None) -> dict:
    msg = {"id": uuid.uuid4().hex, "role": role, "content": content, "at": datetime.now(timezone.utc)}
    if pending:
        msg["pending"] = pending
    if charts:
        msg["charts"] = charts
    return msg


def make_title(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= TITLE_CHARS else text[: TITLE_CHARS - 1] + "…"


async def append(db, user_id: str, session_id: str, messages: list[dict], last_intent: str = "") -> None:
    """Thêm tin nhắn; tạo phiên mới nếu chưa có (tiêu đề lấy từ câu đầu của giáo viên)."""
    now = datetime.now(timezone.utc)
    first = next((m["content"] for m in messages if m["role"] == "user"), "")
    update = {
        "$push": {"messages": {"$each": messages, "$slice": -MAX_STORED_MESSAGES}},
        "$set": {"updated_at": now},
        "$setOnInsert": {"created_at": now, "title": make_title(first) or "Cuộc trò chuyện"},
    }
    if last_intent:
        update["$set"]["last_intent"] = last_intent
    await db[COLLECTION].update_one(_key(user_id, session_id), update, upsert=True)


async def get_session(db, user_id: str, session_id: str) -> Optional[dict]:
    return await db[COLLECTION].find_one(_key(user_id, session_id), {"_id": 0})


async def list_sessions(db, user_id: str) -> list[dict]:
    cursor = (db[COLLECTION]
              .find({"user_id": user_id}, {"_id": 0, "session_id": 1, "title": 1, "updated_at": 1})
              .sort("updated_at", -1)
              .limit(MAX_LISTED))
    return [{"session_id": d["session_id"], "title": d["title"], "updated_at": _iso(d["updated_at"])}
            async for d in cursor]


async def resolve_pending(db, user_id: str, session_id: str, status: str) -> None:
    """Đánh dấu mọi thẻ xác nhận còn mở: approved | rejected | expired."""
    await db[COLLECTION].update_one(
        _key(user_id, session_id),
        {"$set": {"messages.$[m].resolved": status}},
        array_filters=[{"m.pending": {"$exists": True}, "m.resolved": {"$exists": False}}],
    )


async def delete_session(db, user_id: str, session_id: str) -> None:
    await db[COLLECTION].delete_one(_key(user_id, session_id))


def public_messages(doc: dict) -> list[dict]:
    return [{**m, "at": _iso(m["at"])} for m in doc.get("messages", [])]
