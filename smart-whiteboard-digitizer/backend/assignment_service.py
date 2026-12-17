"""
Tạo bài tập: logic dùng chung cho route HTTP và công cụ của chatbot,
để hai nơi áp dụng cùng một bộ kiểm tra.
"""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from bson import ObjectId
from fastapi import HTTPException

from classroom_service import teacher_student_ids
from grading import validate_questions
from security import require_owned_boards


class ServiceError(Exception):
    """Lỗi nghiệp vụ kèm mã HTTP gợi ý; route đổi sang HTTPException."""

    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status = status
        self.detail = detail


async def create_assignment_doc(
    db,
    teacher_id: str,
    *,
    title: str,
    board_id: str,
    quiz_questions: List[Dict[str, Any]],
    flashcards: Optional[List[Dict[str, Any]]] = None,
    assigned_to: List[str],
    due_date: Optional[str] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> str:
    """Kiểm tra rồi ghi bài tập. Trả về id bài tập mới."""
    try:
        await require_owned_boards(db, teacher_id, [board_id])
    except HTTPException as e:
        raise ServiceError(e.status_code, str(e.detail))

    try:
        questions = validate_questions(quiz_questions)
    except ValueError as e:
        raise ServiceError(400, str(e))

    student_ids = set(assigned_to)
    if not all(ObjectId.is_valid(s) for s in student_ids) or await db["users"].count_documents(
        {"_id": {"$in": [ObjectId(s) for s in student_ids]}, "role": "student"}
    ) != len(student_ids):
        raise ServiceError(400, "assigned_to must contain student IDs only")
    if not student_ids <= await teacher_student_ids(db, teacher_id):
        raise ServiceError(403, "You can only assign to students in your classes")

    doc = {
        "teacher_id": teacher_id,
        "board_id": board_id,
        "title": title,
        "quiz_questions": questions,
        "flashcards": flashcards or [],
        "assigned_to": list(student_ids),
        "due_date": due_date,
        "created_at": datetime.now(timezone.utc).isoformat(),
        **(extra or {}),
    }
    result = await db["assignments"].insert_one(doc)
    return str(result.inserted_id)
