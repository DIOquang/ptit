"""Tiện ích văn bản thuần: chuẩn hóa không dấu, tách từ, độ tương đồng."""
import re
import unicodedata

_STOPWORDS = frozenset(
    """
    la va cua cho voi cac mot nhung duoc trong khi thi ma neu do nay no co khong
    tu den tren duoi nhu the ve de se da dang bi boi hay hoac cung rat lai ra vao
    the and for are was with this that from have has not but you your its
    """.split()
)


def normalize(text: str) -> str:
    """Chữ thường, bỏ dấu tiếng Việt, gộp khoảng trắng."""
    text = unicodedata.normalize("NFD", str(text or "").replace("đ", "d").replace("Đ", "D"))
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", text.lower()).strip()


def tokens(text: str, drop_stopwords: bool = True) -> list[str]:
    words = re.findall(r"[a-z0-9]+", normalize(text))
    if drop_stopwords:
        words = [w for w in words if len(w) >= 2 and w not in _STOPWORDS]
    return words


def raw_tokens(text: str) -> list[str]:
    """Tách từ giữ nguyên dấu (so khớp chính xác: "hóa" khác "hòa")."""
    words = re.findall(r"\w+", str(text or "").lower())
    return [w for w in words if len(w) >= 2 and normalize(w) not in _STOPWORDS]


def has_diacritics(text: str) -> bool:
    return normalize(text) != re.sub(r"\s+", " ", str(text or "").lower().replace("đ", "d")).strip()


def jaccard(a: str, b: str) -> float:
    """Độ giống nhau theo tập từ (0..1)."""
    sa, sb = set(tokens(a, drop_stopwords=False)), set(tokens(b, drop_stopwords=False))
    if not sa and not sb:
        return 1.0
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def option_text(option: dict) -> str:
    """Nội dung phương án; dữ liệu cũ có thể dùng `value` thay cho `text`."""
    return str(option.get("text", option.get("value", "")) or "")
