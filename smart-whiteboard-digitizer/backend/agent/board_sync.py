"""
Đưa đề đã được giáo viên duyệt vào phần Quiz và Flashcard của bảng.

Chỉ thêm, không ghi đè: nội dung có sẵn được giữ, câu trùng được bỏ qua.
"""
import uuid

from agent.textutil import normalize, option_text


def _same(text) -> str:
    return " ".join(normalize(str(text or "")).split())


async def sync_board_study_set(db, teacher_id: str, board_id: str, questions: list[dict]) -> int:
    """Trả về số câu hỏi mới được thêm vào bảng."""
    query = {"_id": board_id, "owner_id": teacher_id}
    board = await db["boards"].find_one(query, {"quiz_questions": 1, "flashcards": 1})
    if not board:
        return 0
    quiz = list(board.get("quiz_questions") or [])
    cards = list(board.get("flashcards") or [])
    seen_quiz = {_same(q.get("question")) for q in quiz}
    seen_cards = {_same(c.get("question")) for c in cards}

    added = 0
    for q in questions:
        key = _same(q.get("question"))
        options = q.get("options") or []
        correct = str(q.get("correctKey", "")).lower()
        answer = next((option_text(o) for o in options if str(o.get("key", "")).lower() == correct), "")
        if key not in seen_quiz:
            # Giao diện bảng dùng key chữ thường (a–d).
            quiz.append({**q, "id": uuid.uuid4().hex[:9], "correctKey": correct,
                         "options": [{"key": str(o.get("key", "")).lower(), "text": option_text(o)} for o in options]})
            seen_quiz.add(key)
            added += 1
        if answer and key not in seen_cards:
            explanation = str(q.get("explanation") or "").strip()
            cards.append({"id": uuid.uuid4().hex[:9], "question": q.get("question", ""),
                          "answer": f"{answer}\n{explanation}".strip()})
            seen_cards.add(key)

    await db["boards"].update_one(query, {"$set": {"quiz_questions": quiz, "flashcards": cards}})
    return added
