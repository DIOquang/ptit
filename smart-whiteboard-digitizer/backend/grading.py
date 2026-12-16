"""
Chấm điểm trắc nghiệm phía server. Hàm thuần, không phụ thuộc cơ sở dữ liệu.
"""


def normalize_questions(questions: list[dict]) -> list[dict]:
    """Bảo đảm mỗi câu có id duy nhất trong đề (LLM đôi khi sinh id trùng)."""
    seen: set[str] = set()
    result = []
    for index, q in enumerate(questions):
        qid = str(q.get("id") or f"q{index + 1}")
        if qid in seen:
            qid = f"{qid}-{index + 1}"
        seen.add(qid)
        result.append({**q, "id": qid})
    return result


def validate_questions(questions: list[dict]) -> list[dict]:
    """Kiểm tra đề trước khi lưu. Ném ValueError nếu sai cấu trúc."""
    for i, q in enumerate(questions, 1):
        options = q.get("options")
        if not str(q.get("question", "")).strip() or not isinstance(options, list):
            raise ValueError(f"Question {i} needs a text and a list of options")
        keys = [o.get("key") for o in options if isinstance(o, dict)]
        if len(keys) < 2 or len(keys) != len(options) or len(set(keys)) != len(keys):
            raise ValueError(f"Question {i} needs at least two options with distinct keys")
        if q.get("correctKey") not in keys:
            raise ValueError(f"Question {i} has no valid correctKey")
    return normalize_questions(questions)


def public_questions(questions: list[dict]) -> list[dict]:
    """Phần đề được phép gửi cho học sinh TRƯỚC khi nộp bài (không có đáp án)."""
    return [
        {
            "id": q["id"],
            "question": q.get("question", ""),
            "options": [
                {"key": o.get("key"), "text": o.get("text", "")}
                for o in q.get("options", [])
            ],
        }
        for q in normalize_questions(questions)
    ]


def grade(questions: list[dict], answers: list[dict]) -> tuple[list[dict], int, int]:
    """
    Trả về (bài làm đã chấm theo thứ tự câu hỏi, số câu đúng, điểm phần trăm).
    Câu không trả lời tính là sai. Ném ValueError nếu bài làm không khớp đề.
    """
    questions = normalize_questions(questions)
    if not questions:
        raise ValueError("Assignment has no questions")

    known = {q["id"] for q in questions}
    selected: dict[str, str] = {}
    for a in answers:
        qid = a.get("questionId")
        if qid not in known:
            raise ValueError("Answer refers to an unknown question")
        if qid in selected:
            raise ValueError("A question was answered twice")
        selected[qid] = a.get("selectedKey")

    graded = []
    for q in questions:
        key = selected.get(q["id"])
        graded.append(
            {
                "questionId": q["id"],
                "selectedKey": key,
                "isCorrect": key is not None and key == q.get("correctKey"),
            }
        )
    correct = sum(a["isCorrect"] for a in graded)
    score = (correct * 200 + len(questions)) // (2 * len(questions))  # làm tròn 0,5 lên
    return graded, correct, score
