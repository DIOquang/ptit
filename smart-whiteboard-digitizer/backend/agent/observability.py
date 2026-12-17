"""
Ghi trace chatbot lên Langfuse tự host.

Chỉ bật khi đủ LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_BASE_URL; thiếu thì
mọi hàm ở đây không làm gì. Lỗi của Langfuse không bao giờ làm hỏng lượt chat.
"""
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)

TRACE_NAME = "teacher_assistant"
_ENV = ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGFUSE_BASE_URL")

_client = None
_handler_factory = None


def enabled() -> bool:
    return all(os.getenv(name, "").strip() for name in _ENV)


def base_url() -> Optional[str]:
    return os.getenv("LANGFUSE_BASE_URL", "").strip() or None


def set_backend(client, handler_factory) -> None:
    """Thay Langfuse bằng đối tượng giả (test). Gọi set_backend(None, None) để trả lại."""
    global _client, _handler_factory
    _client, _handler_factory = client, handler_factory


def get_client():
    global _client
    if _client is None and enabled():
        from langfuse import Langfuse

        _client = Langfuse()
    return _client


def _new_handler():
    if _handler_factory is not None:
        return _handler_factory()
    from langfuse.langchain import CallbackHandler

    return CallbackHandler()


class TurnTrace:
    """Trace của một lượt chat: callback để gắn vào graph và các điểm ghi sau khi chạy."""

    def __init__(self, client, handler, session_id: str, user_id: str, resumed: bool):
        self.client = client
        self.handler = handler
        self.callbacks = [handler]
        # Chỉ gửi ID nội bộ, không gửi tên hay email giáo viên.
        self.metadata = {
            "langfuse_session_id": session_id,
            "langfuse_user_id": user_id,
            "langfuse_tags": ["chatbot", "resume" if resumed else "message"],
        }

    def finish(self, scores: dict) -> None:
        """`scores`: tên -> số hoặc chuỗi; giá trị None bị bỏ qua."""
        try:
            trace_id = self.handler.last_trace_id
            if not trace_id:
                return
            for name, value in scores.items():
                if value is None or value == "":
                    continue
                kind = "CATEGORICAL" if isinstance(value, str) else "NUMERIC"
                self.client.create_score(trace_id=trace_id, name=name, value=value, data_type=kind)
        except Exception:
            logger.warning("could not send scores to Langfuse", exc_info=True)


def start_turn(session_id: str, user_id: str, resumed: bool = False) -> Optional[TurnTrace]:
    try:
        client = get_client()
        if client is None:
            return None
        return TurnTrace(client, _new_handler(), session_id, user_id, resumed)
    except Exception:
        logger.warning("Langfuse is unavailable; this turn is not traced", exc_info=True)
        return None


def flush() -> None:
    if _client is None:
        return
    try:
        _client.flush()
    except Exception:
        logger.warning("Langfuse flush failed", exc_info=True)
