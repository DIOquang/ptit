"""
Phân quyền theo tài nguyên, giới hạn tần suất gọi và làm sạch dữ liệu gửi cho học sinh.
"""
import os
import time
from collections import defaultdict, deque

from fastapi import Depends, HTTPException, Request

from auth import get_current_user, require_role

require_teacher = require_role("teacher")


# ── Giới hạn tần suất ────────────────────────────────────────────────────────
# Cửa sổ trượt lưu trong RAM của từng tiến trình: đủ cho 1 worker/1 instance.
# Chạy nhiều instance thì cần chuyển sang kho dùng chung (ví dụ Redis).

_hits: dict[str, deque] = defaultdict(deque)

# scope -> (số lần/phút, số lần/ngày). Ghi đè bằng biến RATE_LIMIT_<SCOPE>="10,200".
DEFAULT_LIMITS = {
    "chat": (10, 200),
    "ocr": (10, 100),
    "openai": (20, 300),
    "video": (3, 20),
    "pdf": (20, 300),
    "login": (10, 200),
    "register": (5, 50),
    "join": (10, 50),
    "analysis": (10, 100),
}


def _limits(scope: str) -> tuple[int, int]:
    raw = os.getenv(f"RATE_LIMIT_{scope.upper()}")
    if raw:
        per_min, per_day = (int(x) for x in raw.split(","))
        return per_min, per_day
    return DEFAULT_LIMITS[scope]


def check_rate(scope: str, key: str) -> None:
    """Ghi nhận một lượt gọi; ném 429 nếu vượt hạn mức phút hoặc ngày."""
    per_min, per_day = _limits(scope)
    now = time.monotonic()
    q = _hits[f"{scope}:{key}"]
    while q and now - q[0] >= 86400:
        q.popleft()

    recent = [t for t in q if now - t < 60]
    if len(recent) >= per_min:
        retry = int(60 - (now - recent[0])) + 1
    elif len(q) >= per_day:
        retry = int(86400 - (now - q[0])) + 1
    else:
        q.append(now)
        return
    raise HTTPException(
        status_code=429,
        detail="Too many requests. Please try again later.",
        headers={"Retry-After": str(retry)},
    )


def reset_rate_limits() -> None:
    _hits.clear()


def client_ip(request: Request) -> str:
    # Sau reverse proxy (Railway), IP thật là phần tử cuối do proxy thêm vào.
    if os.getenv("TRUST_PROXY_HEADERS") == "1":
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


def limited_teacher(scope: str):
    """Dependency: bắt buộc là giáo viên và còn hạn mức."""

    async def dep(user: dict = Depends(require_teacher)) -> dict:
        check_rate(scope, user["user_id"])
        return user

    return dep


def limited_user(scope: str):
    """Dependency: bắt buộc đăng nhập và còn hạn mức."""

    async def dep(user: dict = Depends(get_current_user)) -> dict:
        check_rate(scope, user["user_id"])
        return user

    return dep


# ── Quyền truy cập học liệu ──────────────────────────────────────────────────


async def require_owned_boards(db, teacher_id: str, board_ids: list[str]) -> None:
    """Giáo viên chỉ được gắn bảng của chính mình vào bài giảng/bài tập."""
    wanted = set(board_ids)
    if not wanted:
        return
    count = await db["boards"].count_documents(
        {"_id": {"$in": list(wanted)}, "owner_id": teacher_id}
    )
    if count != len(wanted):
        raise HTTPException(status_code=403, detail="You do not own one of these boards")


async def student_board_ids(db, student_id: str) -> set[str]:
    """
    Bảng mà học sinh được xem: bảng của bài tập được giao, cộng bảng nằm trong
    bài giảng (bài giảng được công bố cho mọi học sinh).
    """
    ids: set[str] = set()
    async for a in db["assignments"].find({"assigned_to": student_id}, {"board_id": 1}):
        ids.add(a["board_id"])
    async for lec in db["lectures"].find({}, {"board_ids": 1}):
        ids.update(lec.get("board_ids", []))
    return ids


async def pending_board_ids(db, student_id: str) -> set[str]:
    """Bảng đang gắn với bài tập học sinh chưa nộp."""
    ids: set[str] = set()
    async for a in db["assignments"].find({"assigned_to": student_id}, {"board_id": 1}):
        done = await db["submissions"].find_one(
            {"assignment_id": str(a["_id"]), "student_id": student_id}, {"_id": 1}
        )
        if not done:
            ids.add(a["board_id"])
    return ids


def sanitize_board_for_student(board: dict) -> dict:
    """Bỏ các trường chứa đáp án hoặc dữ liệu nội bộ."""
    hidden = {"quiz_questions", "embedding", "owner_id"}
    return {k: v for k, v in board.items() if k not in hidden}
