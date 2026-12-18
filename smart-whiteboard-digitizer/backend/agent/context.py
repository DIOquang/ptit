"""Người dùng hiện tại của yêu cầu chat, để công cụ của tác tử giới hạn dữ liệu."""
from contextvars import ContextVar
from typing import Optional

_current_user: ContextVar[Optional[dict]] = ContextVar("current_user", default=None)


def set_current_user(user: Optional[dict]) -> None:
    _current_user.set(user)


def get_current_user_ctx() -> Optional[dict]:
    return _current_user.get()


# Biểu đồ do tool thống kê tạo trong lượt chat hiện tại. Số liệu đi thẳng từ code ra giao diện.
_charts: ContextVar[Optional[list]] = ContextVar("charts", default=None)
MAX_CHARTS = 4


def start_charts() -> list:
    charts: list = []
    _charts.set(charts)
    return charts


def add_chart(spec: dict) -> None:
    charts = _charts.get()
    if charts is None:
        return
    # Guardrail đầu ra có thể khiến tool chạy lại: thay biểu đồ cùng tiêu đề thay vì thêm trùng.
    charts[:] = [c for c in charts if c["title"] != spec["title"]][: MAX_CHARTS - 1] + [spec]


# Sự kiện guardrail của lượt chat hiện tại, để gắn vào trace.
_events: ContextVar[Optional[list]] = ContextVar("guardrail_events", default=None)


def start_events() -> list:
    events: list = []
    _events.set(events)
    return events


def add_event(layer: str, reason: str) -> None:
    events = _events.get()
    if events is not None:
        events.append(f"{layer}:{reason}")
