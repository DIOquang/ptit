"""
Rubric chất lượng câu hỏi trắc nghiệm. Hàm thuần: không dùng DB hay LLM,
nên kiểm thử được bằng dữ liệu dựng sẵn.
"""
import re
from collections import Counter
from difflib import SequenceMatcher

from agent.textutil import jaccard, normalize, option_text

_ALL_OF_ABOVE = re.compile(
    r"\b(tat ca cac dap an|tat ca cac y|ca a va b|ca b va c|khong co dap an nao|"
    r"khong dap an nao|all of the above|none of the above)\b"
)
_NEGATIVE_STEM = re.compile(
    r"\b(khong phai|ngoai tru|khong dung|la sai|nao sai|phat bieu sai|nhan dinh sai|cau sai|"
    r"except|not true|is not|incorrect)\b|\bsai\s*[?.:]*$"
)

# Mô tả ngắn cho từng cờ, dùng khi hiển thị cho giáo viên.
FLAG_HELP = {
    "few_options": "Có ít hơn 4 phương án, dễ đoán đúng",
    "all_of_above": "Dùng 'tất cả các đáp án trên' / 'không đáp án nào'",
    "correct_longest": "Đáp án đúng dài hơn hẳn các phương án còn lại (lộ đáp án)",
    "uneven_length": "Độ dài các phương án chênh lệch quá lớn",
    "similar_options": "Hai phương án gần như giống nhau",
    "duplicate_options": "Có phương án trùng nội dung",
    "negative_stem": "Câu hỏi phát biểu phủ định, dễ gây nhầm đọc",
    "short_stem": "Câu dẫn quá ngắn, thiếu ngữ cảnh",
    "duplicate_question": "Câu hỏi trùng ý với một câu khác",
    "skewed_answer_key": "Phân bố đáp án đúng bị lệch",
    "too_easy": "Quá dễ (hầu hết học sinh làm đúng)",
    "too_hard": "Quá khó hoặc có thể sai đáp án",
    "dead_distractor": "Có phương án nhiễu không ai chọn",
}


def _stem(q: dict) -> str:
    return str(q.get("question", "") or "")


def _near_identical(a: str, b: str) -> bool:
    """
    Hai phương án gần như trùng chữ. Chỉ xét phương án đủ dài: công thức ngắn như
    "F = m.a" và "F = m/a" khác nhau về nghĩa dù chỉ khác một ký tự.
    """
    return min(len(a), len(b)) >= 12 and SequenceMatcher(None, a, b).ratio() >= 0.92


def check_question(q: dict) -> list[str]:
    """Các cờ chất lượng của một câu (không xét quan hệ với câu khác)."""
    flags: list[str] = []
    options = [o for o in q.get("options", []) if isinstance(o, dict)]
    texts = [option_text(o) for o in options]
    norm = [normalize(t) for t in texts]

    if len(options) < 4:
        flags.append("few_options")
    if any(_ALL_OF_ABOVE.search(t) for t in norm):
        flags.append("all_of_above")
    if len(set(norm)) < len(norm):
        flags.append("duplicate_options")
    elif any(
        _near_identical(norm[i], norm[j])
        for i in range(len(norm))
        for j in range(i + 1, len(norm))
    ):
        flags.append("similar_options")

    lengths = [len(t) for t in texts]
    if lengths and min(lengths) > 0 and max(lengths) > 3 * min(lengths):
        flags.append("uneven_length")

    correct = next((o for o in options if o.get("key") == q.get("correctKey")), None)
    if correct is not None and len(options) >= 3:
        c_len = len(option_text(correct))
        others = [len(option_text(o)) for o in options if o is not correct]
        mean_others = sum(others) / len(others)
        if mean_others > 0 and c_len > max(others) and c_len >= 1.25 * mean_others:
            flags.append("correct_longest")

    if _NEGATIVE_STEM.search(normalize(_stem(q))):
        flags.append("negative_stem")
    if len(normalize(_stem(q)).split()) < 5:
        flags.append("short_stem")
    return flags


def find_duplicate_questions(questions: list[dict], threshold: float = 0.8) -> list[tuple[int, int]]:
    """Cặp chỉ số (i, j) của các câu có câu dẫn trùng ý."""
    pairs = []
    for i in range(len(questions)):
        for j in range(i + 1, len(questions)):
            if jaccard(_stem(questions[i]), _stem(questions[j])) >= threshold:
                pairs.append((i, j))
    return pairs


def answer_distribution(questions: list[dict]) -> dict[str, int]:
    return dict(Counter(q.get("correctKey") for q in questions if q.get("correctKey")))


def review_quiz(questions: list[dict]) -> dict:
    """Chấm cả đề. Trả về cờ theo từng câu, cờ toàn đề và phân bố đáp án đúng."""
    items = []
    for index, q in enumerate(questions):
        items.append({"index": index + 1, "id": q.get("id", f"q{index + 1}"), "flags": check_question(q)})
    for i, j in find_duplicate_questions(questions):
        items[i]["flags"].append("duplicate_question")
        items[j]["flags"].append("duplicate_question")

    distribution = answer_distribution(questions)
    quiz_flags = []
    if len(questions) >= 5 and distribution and max(distribution.values()) / len(questions) >= 0.6:
        quiz_flags.append("skewed_answer_key")

    flagged = sum(1 for it in items if it["flags"])
    return {
        "total": len(questions),
        "flagged": flagged,
        "items": items,
        "quiz_flags": quiz_flags,
        "answer_distribution": distribution,
    }


def item_analysis(questions: list[dict], submissions: list[dict]) -> list[dict]:
    """
    Phân tích từng câu theo bài làm thực tế: tỷ lệ đúng và số lần chọn từng phương án.
    `submissions[i]["answers"]` có dạng [{questionId, selectedKey, isCorrect}].
    """
    n = len(submissions)
    result = []
    for q in questions:
        qid = q.get("id")
        picks: Counter = Counter()
        correct = 0
        for sub in submissions:
            ans = next((a for a in sub.get("answers", []) if a.get("questionId") == qid), None)
            if ans is None:
                continue
            picks[ans.get("selectedKey")] += 1
            correct += bool(ans.get("isCorrect"))
        rate = correct / n if n else None
        flags = []
        if n >= 5 and rate is not None:
            if rate >= 0.9:
                flags.append("too_easy")
            if rate <= 0.2:
                flags.append("too_hard")
            for o in q.get("options", []):
                if o.get("key") != q.get("correctKey") and picks.get(o.get("key"), 0) == 0:
                    flags.append("dead_distractor")
                    break
        result.append(
            {
                "id": qid,
                "question": _stem(q),
                "correct_rate": None if rate is None else round(rate * 100),
                "answered": sum(picks.values()),
                "picks": {o.get("key"): picks.get(o.get("key"), 0) for o in q.get("options", [])},
                "correctKey": q.get("correctKey"),
                "flags": flags,
            }
        )
    return result
