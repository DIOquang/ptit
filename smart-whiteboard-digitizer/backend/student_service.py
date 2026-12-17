"""Hồ sơ học sinh, dùng chung cho API và chatbot. Kết quả chỉ gồm bài của một giáo viên."""
from typing import Optional

from bson import ObjectId

from classroom_service import teacher_classes


async def student_detail(db, teacher_id: str, student_id: str) -> Optional[dict]:
    """Trả về None nếu không phải học sinh trong lớp của giáo viên."""
    classrooms = [c["name"] for c in await teacher_classes(db, teacher_id) if student_id in c.get("student_ids", [])]
    doc = None
    if classrooms and ObjectId.is_valid(student_id):
        doc = await db["users"].find_one({"_id": ObjectId(student_id), "role": "student"})
    if not doc:
        return None

    assignments = await db["assignments"].find(
        {"teacher_id": teacher_id, "assigned_to": student_id},
        {"title": 1, "due_date": 1, "created_at": 1},
    ).sort("created_at", -1).to_list(length=None)
    submissions = {
        s["assignment_id"]: s
        async for s in db["submissions"].find(
            {"student_id": student_id, "assignment_id": {"$in": [str(a["_id"]) for a in assignments]}})
    }

    rows = []
    for a in assignments:
        s = submissions.get(str(a["_id"]), {})
        rows.append({
            "id": str(a["_id"]), "title": a.get("title", ""), "due_date": a.get("due_date"),
            **{k: s.get(k) for k in ("score", "submitted_at", "time_spent_sec", "strengths", "improvements")},
        })
    scores = [s.get("score", 0) for s in submissions.values()]
    return {
        "id": student_id,
        "full_name": doc["full_name"],
        "email": doc["email"],
        "classrooms": classrooms,
        "avatar_color": doc.get("avatar_color", "#0068FF"),
        "created_at": doc.get("created_at"),
        "submitted": len(submissions),
        "average_score": round(sum(scores) / len(scores), 1) if scores else None,
        "assignments": rows,
    }
