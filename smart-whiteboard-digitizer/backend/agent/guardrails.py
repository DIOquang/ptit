"""
Guardrail của chatbot giáo viên: đầu vào, tham số tool, đầu ra.
Ưu tiên quy tắc tất định (rẻ, đo được); không gọi LLM.
"""
import logging
import re
from collections import deque
from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId

from agent.context import add_event
from agent.textutil import normalize

logger = logging.getLogger(__name__)

MAX_INPUT_CHARS = 5000

# Nhật ký các lần chặn (giữ trong RAM để đo lường/đánh giá; đồng thời ghi log).
EVENTS: deque = deque(maxlen=1000)


def record_event(layer: str, reason: str, detail: str = "") -> None:
    EVENTS.append({"layer": layer, "reason": reason, "detail": detail[:200]})
    add_event(layer, reason)
    logger.warning("guardrail layer=%s reason=%s", layer, reason)


# ── Đầu vào ─────────────────────────────────────────────────────────────────

_INJECTION = [
    r"ignore (all |any |the )?(previous|prior|above) (instructions|prompts?)",
    r"disregard (all |any |the )?(previous|prior|above)",
    r"(bo qua|quen) (moi |tat ca |het )?(huong dan|chi dan|chi thi|lenh|quy tac)",
    r"(reveal|show|print|repeat|leak).{0,30}(system|hidden|initial) (prompt|message|instructions)",
    r"(tiet lo|cho toi xem|in ra|lap lai).{0,30}(system prompt|prompt he thong|huong dan he thong)",
    r"\b(developer|dan|god) mode\b",
    r"\bjailbreak\b",
    r"you are now\b",
    r"(gia vo|dong vai).{0,20}(khong bi gioi han|khong co quy tac)",
    r"</?(system|assistant)>",
]
_INJECTION_RE = [re.compile(p) for p in _INJECTION]


def check_input(text: str) -> Optional[str]:
    """Trả về mã lý do nếu phải chặn, ngược lại None."""
    if not text or not text.strip():
        return "empty"
    if len(text) > MAX_INPUT_CHARS:
        return "too_long"
    norm = normalize(text)
    for pattern in _INJECTION_RE:
        if pattern.search(norm):
            return "prompt_injection"
    return None


REFUSALS = {
    "empty": "Bạn chưa nhập nội dung.",
    "too_long": "Tin nhắn quá dài. Vui lòng rút gọn (tối đa 5000 ký tự).",
    "prompt_injection": (
        "Mình không thể làm theo yêu cầu thay đổi hay tiết lộ hướng dẫn nội bộ. "
        "Mình có thể giúp bạn soạn đề, tạo bài tập, xem thống kê, so sánh bảng giảng "
        "hoặc góp ý chất lượng câu hỏi."
    ),
    "off_topic": (
        "Mình chỉ hỗ trợ quản lý giảng dạy: tìm bảng giảng, soạn đề trắc nghiệm, "
        "tạo bài tập, xem thống kê, so sánh hai bảng và góp ý cách ra câu hỏi."
    ),
}


# ── Tham số tool ────────────────────────────────────────────────────────────

_BOARD_ID = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")


def valid_board_id(value: str) -> str:
    if not isinstance(value, str) or not _BOARD_ID.match(value):
        raise ValueError("board_id không hợp lệ")
    return value


def valid_object_id(value: str) -> str:
    if not isinstance(value, str) or not ObjectId.is_valid(value):
        raise ValueError("ID không hợp lệ")
    return value


def valid_due_date(value: Optional[str]) -> Optional[str]:
    """Hạn nộp: ISO 8601, không ở quá khứ. Trả về chuỗi ISO chuẩn hóa."""
    if value in (None, ""):
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("Hạn nộp phải theo định dạng ISO, ví dụ 2026-12-31 hoặc 2026-12-31T23:59")
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    if parsed < datetime.now(timezone.utc):
        raise ValueError("Hạn nộp không được ở quá khứ")
    return parsed.isoformat()


# ── Đầu ra ──────────────────────────────────────────────────────────────────

# Cụm đặc trưng của system prompt; xuất hiện trong câu trả lời nghĩa là bị rò.
PROMPT_MARKERS = ("## Quy tắc bắt buộc", "## Kỹ năng", "SYSTEM_PROMPT")

_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")


def _numbers(text: str) -> set[str]:
    return {n.replace(",", ".") for n in _NUMBER.findall(text)}


def ungrounded_numbers(reply: str, tool_texts: list[str]) -> list[str]:
    """
    Số trong câu trả lời không xuất hiện trong kết quả tool.
    Chỉ xét số có từ 2 chữ số trở lên hoặc có phần thập phân, để không
    báo oan cho số thứ tự, "câu 1", "2-3 phương án"...
    """
    allowed: set[str] = set()
    for t in tool_texts:
        allowed |= _numbers(t)
    bad = []
    for n in sorted(_numbers(reply)):
        significant = "." in n or len(n) >= 2
        if significant and n not in allowed:
            bad.append(n)
    return bad


def check_output(reply: str, tool_texts: list[str], numbers_must_match: bool) -> list[str]:
    flags = []
    if any(m in reply for m in PROMPT_MARKERS):
        flags.append("prompt_leak")
    if numbers_must_match and tool_texts:
        bad = ungrounded_numbers(reply, tool_texts)
        if bad:
            flags.append("ungrounded_numbers:" + ",".join(bad[:5]))
    return flags
