"""Người dùng hiện tại của yêu cầu chat, để công cụ của tác tử giới hạn dữ liệu."""
from contextvars import ContextVar
from typing import Optional

_current_user: ContextVar[Optional[dict]] = ContextVar("current_user", default=None)


def set_current_user(user: Optional[dict]) -> None:
    _current_user.set(user)


def get_current_user_ctx() -> Optional[dict]:
    return _current_user.get()
