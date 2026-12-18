"""So sánh hai bảng giảng bằng code (tất định). LLM chỉ diễn giải kết quả này."""
import re
import unicodedata
from collections import Counter

from agent.textutil import normalize, tokens

TOP_N = 12


def _content(board: dict) -> str:
    return " ".join(
        str(board.get(k, "") or "") for k in ("title", "summary", "text")
    )


def _formulas(board: dict) -> list[str]:
    return [str(f) for f in board.get("math", []) if str(f).strip()]


def _formula_key(f: str) -> str:
    return re.sub(r"\s+", "", f)


def _display_words(*boards: dict) -> dict[str, str]:
    """Từ khóa không dấu → dạng có dấu hay gặp nhất, để hiển thị cho giáo viên."""
    forms: dict[str, Counter] = {}
    for board in boards:
        text = unicodedata.normalize("NFC", _content(board)).lower()
        for word in re.findall(r"\w+", text):
            forms.setdefault(normalize(word), Counter())[word] += 1
    return {key: c.most_common(1)[0][0] for key, c in forms.items()}


def profile(board: dict) -> dict:
    freq = Counter(tokens(_content(board)))
    return {
        "id": board.get("_id") or board.get("id"),
        "title": board.get("title", ""),
        "category": board.get("category", "other"),
        "words": len(str(board.get("text", "") or "").split()),
        "formulas": len(_formulas(board)),
        "flashcards": len(board.get("flashcards", [])),
        "questions": len(board.get("quiz_questions", [])),
        "freq": freq,
    }


def compare_boards(a: dict, b: dict) -> dict:
    pa, pb = profile(a), profile(b)
    ka, kb = set(pa["freq"]), set(pb["freq"])
    shared = sorted(ka & kb, key=lambda w: -min(pa["freq"][w], pb["freq"][w]))
    only_a = sorted(ka - kb, key=lambda w: -pa["freq"][w])
    only_b = sorted(kb - ka, key=lambda w: -pb["freq"][w])
    union = ka | kb
    overlap = round(len(ka & kb) / len(union) * 100) if union else 0

    fa = {_formula_key(f): f for f in _formulas(a)}
    fb = {_formula_key(f): f for f in _formulas(b)}
    return {
        "a": {k: v for k, v in pa.items() if k != "freq"},
        "b": {k: v for k, v in pb.items() if k != "freq"},
        "same_category": normalize(pa["category"]) == normalize(pb["category"]),
        "keyword_overlap_pct": overlap,
        "shared_keywords": shared[:TOP_N],
        "only_a_keywords": only_a[:TOP_N],
        "only_b_keywords": only_b[:TOP_N],
        "display": _display_words(a, b),
        "shared_formulas": [fa[k] for k in fa if k in fb],
        "only_a_formulas": [fa[k] for k in fa if k not in fb],
        "only_b_formulas": [fb[k] for k in fb if k not in fa],
    }


def _words(cmp: dict, field: str) -> str:
    return ", ".join(cmp["display"].get(w, w) for w in cmp[field]) or "(không có)"


def to_table(cmp: dict) -> dict:
    """Bảng so sánh cho giao diện. Mỗi hàng có 2 ô (A, B) hoặc 1 ô chung cho cả hai bảng."""
    a, b = cmp["a"], cmp["b"]
    rows = [
        {"label": label, "cells": [str(a[key]), str(b[key])]}
        for label, key in (
            ("Môn/loại", "category"), ("Số từ", "words"), ("Công thức", "formulas"),
            ("Flashcard", "flashcards"), ("Câu trắc nghiệm", "questions"),
        )
    ]
    rows.append({"label": "Từ khóa chung", "cells": [_words(cmp, "shared_keywords")]})
    rows.append({"label": "Từ khóa riêng",
                 "cells": [_words(cmp, "only_a_keywords"), _words(cmp, "only_b_keywords")]})
    if cmp["shared_formulas"]:
        rows.append({"label": "Công thức chung", "math": True, "cells": [cmp["shared_formulas"]]})
    if cmp["only_a_formulas"] or cmp["only_b_formulas"]:
        rows.append({"label": "Công thức riêng", "math": True,
                     "cells": [cmp["only_a_formulas"], cmp["only_b_formulas"]]})
    return {
        "kind": "table",
        "title": f"So sánh: {a['title']} ↔ {b['title']}",
        "subtitle": f"Trùng từ khóa {cmp['keyword_overlap_pct']}%",
        "columns": [a["title"], b["title"]],
        "rows": rows,
    }


def to_text(cmp: dict) -> str:
    """Bảng so sánh dạng Markdown, đưa cho LLM và hiển thị cho giáo viên."""
    a, b = cmp["a"], cmp["b"]
    lines = [
        "| Tiêu chí | A: " + str(a["title"]) + " | B: " + str(b["title"]) + " |",
        "|---|---|---|",
        f"| ID | {a['id']} | {b['id']} |",
        f"| Category | {a['category']} | {b['category']} |",
        f"| Số từ nội dung | {a['words']} | {b['words']} |",
        f"| Số công thức | {a['formulas']} | {b['formulas']} |",
        f"| Số flashcard | {a['flashcards']} | {b['flashcards']} |",
        f"| Số câu trắc nghiệm | {a['questions']} | {b['questions']} |",
        "",
        "Cùng category: " + ("có" if cmp["same_category"] else "không"),
        f"Mức trùng từ khóa: {cmp['keyword_overlap_pct']}%",
        "Từ khóa chung: " + _words(cmp, "shared_keywords"),
        "Chỉ có ở A: " + _words(cmp, "only_a_keywords"),
        "Chỉ có ở B: " + _words(cmp, "only_b_keywords"),
        f"Công thức chung: {len(cmp['shared_formulas'])}",
    ]
    for f in cmp["only_a_formulas"]:
        lines.append(f"Công thức chỉ ở A: {f}")
    for f in cmp["only_b_formulas"]:
        lines.append(f"Công thức chỉ ở B: {f}")
    return "\n".join(lines)
