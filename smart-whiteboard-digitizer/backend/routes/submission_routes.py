"""
Submission routes: Submit quiz answers, view leaderboard, list students.
"""
import json
import logging
import os
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from bson import ObjectId
from pymongo.errors import DuplicateKeyError
from auth import get_current_user, require_role
from student_service import student_detail as load_student_detail
from grading import grade, normalize_questions
from security import check_rate

logger = logging.getLogger(__name__)

router = APIRouter(tags=["submissions"])

db = None


def init_db(database):
    global db
    db = database


class AnswerIn(BaseModel):
    questionId: str
    selectedKey: str


class SubmissionCreate(BaseModel):
    # Điểm, số câu và thời gian do server tính; trường thừa từ client bị bỏ qua.
    assignment_id: str
    answers: List[AnswerIn]


async def analyze_results(questions: list, graded: list) -> dict:
    """Nhận xét điểm mạnh/yếu bằng LLM. Lỗi hoặc thiếu khóa thì trả chuỗi rỗng."""
    empty = {"strengths": "", "improvements": ""}
    api_key = os.getenv("OPENAI_API_KEY", "")
    if not api_key:
        return empty

    lines = []
    for q, a in zip(questions, graded):
        texts = {o.get("key"): o.get("text", "") for o in q.get("options", [])}
        status = "CORRECT" if a["isCorrect"] else (
            f"WRONG (chose: {texts.get(a['selectedKey'], 'nothing')}; correct: {texts.get(q.get('correctKey'))})"
        )
        lines.append(f"- {q.get('question', '')} => {status}")
    prompt = (
        "Analyze these quiz results. Reply as JSON with keys \"strengths\" and \"improvements\" "
        "(2-3 sentences each, in the same language as the questions).\n" + "\n".join(lines)
    )
    try:
        import httpx

        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": "gpt-4o-mini",
                    "temperature": 0.3,
                    "max_tokens": 500,
                    "messages": [{"role": "user", "content": prompt}],
                    "response_format": {"type": "json_object"},
                },
            )
        resp.raise_for_status()
        data = json.loads(resp.json()["choices"][0]["message"]["content"])
        return {k: str(data.get(k, "")) for k in empty}
    except Exception as e:
        logger.warning(f"Quiz analysis failed: {e}")
        return empty


@router.post("/api/submissions")
async def submit_quiz(
    submission: SubmissionCreate,
    current_user: dict = Depends(require_role("student")),
):
    # Verify assignment exists and student is assigned
    try:
        assignment = await db["assignments"].find_one(
            {"_id": ObjectId(submission.assignment_id)}
        )
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid assignment ID")

    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    if current_user["user_id"] not in assignment.get("assigned_to", []):
        raise HTTPException(status_code=403, detail="You are not assigned to this")

    key = {
        "assignment_id": submission.assignment_id,
        "student_id": current_user["user_id"],
    }
    if await db["submissions"].find_one(key, {"_id": 1}):
        raise HTTPException(status_code=409, detail="Already submitted")

    attempt = await db["attempts"].find_one(key)
    if not attempt:
        raise HTTPException(status_code=400, detail="Start the quiz before submitting")

    questions = normalize_questions(assignment.get("quiz_questions", []))
    try:
        graded, correct, score = grade(questions, [a.model_dump() for a in submission.answers])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    now = datetime.now(timezone.utc)
    doc = {
        **key,
        "answers": graded,
        "score": score,
        "total_questions": len(questions),
        "time_spent_sec": max(0, int((now - datetime.fromisoformat(attempt["started_at"])).total_seconds())),
        "strengths": "",
        "improvements": "",
        "submitted_at": now.isoformat(),
    }
    try:
        # Chỉ mục duy nhất chặn hai yêu cầu nộp đồng thời cùng vượt qua kiểm tra ở trên.
        result = await db["submissions"].insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Already submitted")

    try:
        check_rate("analysis", current_user["user_id"])
        analysis = await analyze_results(questions, graded)
    except HTTPException:
        analysis = {"strengths": "", "improvements": ""}
    if any(analysis.values()):
        await db["submissions"].update_one({"_id": result.inserted_id}, {"$set": analysis})

    return {
        "id": str(result.inserted_id),
        "status": "success",
        "score": score,
        "correct_count": correct,
        "total_questions": len(questions),
        "answers": graded,
        "questions": questions,  # có đáp án: chỉ trả về sau khi đã nộp
        "time_spent_sec": doc["time_spent_sec"],
        **analysis,
    }


async def _require_assignment_access(assignment_id: str, current_user: dict) -> None:
    if not ObjectId.is_valid(assignment_id):
        raise HTTPException(status_code=400, detail="Invalid assignment ID")
    assignment = await db["assignments"].find_one(
        {"_id": ObjectId(assignment_id)}, {"teacher_id": 1, "assigned_to": 1}
    )
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    uid = current_user["user_id"]
    allowed = (
        assignment.get("teacher_id") == uid
        if current_user["role"] == "teacher"
        else uid in assignment.get("assigned_to", [])
    )
    if not allowed:
        raise HTTPException(status_code=403, detail="Access denied")


@router.get("/api/assignments/{assignment_id}/submissions")
async def list_submissions(
    assignment_id: str,
    current_user: dict = Depends(require_role("teacher")),
):
    await _require_assignment_access(assignment_id, current_user)
    cursor = db["submissions"].find({"assignment_id": assignment_id}).sort(
        "submitted_at", -1
    )
    submissions = []
    async for doc in cursor:
        doc["id"] = str(doc.pop("_id"))
        submissions.append(doc)
    
    if not submissions:
        return []

    # Batch fetch student info
    student_ids = list(set(ObjectId(s["student_id"]) for s in submissions))
    students_cursor = db["users"].find(
        {"_id": {"$in": student_ids}},
        {"full_name": 1, "email": 1, "avatar_color": 1}
    )
    students_map = {str(s["_id"]): s for s in await students_cursor.to_list(length=None)}

    for s in submissions:
        student = students_map.get(s["student_id"], {})
        s["student_name"] = student.get("full_name", "Unknown")
        s["student_email"] = student.get("email", "")
        s["avatar_color"] = student.get("avatar_color", "#0068FF")
    
    return submissions


@router.get("/api/assignments/{assignment_id}/leaderboard")
async def get_leaderboard(
    assignment_id: str,
    current_user: dict = Depends(get_current_user),
):
    await _require_assignment_access(assignment_id, current_user)
    # Sort by score desc, then time_spent asc
    cursor = db["submissions"].find({"assignment_id": assignment_id}).sort(
        [("score", -1), ("time_spent_sec", 1)]
    )

    leaderboard = []
    async for doc in cursor:
        leaderboard.append({
            "student_id": doc["student_id"],
            "score": doc["score"],
            "total_questions": doc["total_questions"],
            "time_spent_sec": doc.get("time_spent_sec", 0),
            "submitted_at": doc.get("submitted_at", ""),
        })

    if not leaderboard:
        return []

    # Batch fetch student names and avatar colors
    student_ids = list(set(ObjectId(entry["student_id"]) for entry in leaderboard))
    students_cursor = db["users"].find(
        {"_id": {"$in": student_ids}},
        {"full_name": 1, "avatar_color": 1}
    )
    students_map = {str(s["_id"]): s for s in await students_cursor.to_list(length=None)}

    # Map student info back to leaderboard and add rank
    for i, entry in enumerate(leaderboard):
        student = students_map.get(entry["student_id"], {})
        entry["rank"] = i + 1
        entry["student_name"] = student.get("full_name", "Unknown")
        entry["avatar_color"] = student.get("avatar_color", "#0068FF")

    return leaderboard


@router.get("/api/students")
async def list_students(current_user: dict = Depends(require_role("teacher"))):
    """List all students for assignment targeting."""
    cursor = db["users"].find({"role": "student"}).sort("full_name", 1)
    students = []
    async for doc in cursor:
        students.append({
            "id": str(doc["_id"]),
            "email": doc["email"],
            "full_name": doc["full_name"],
            "avatar_color": doc.get("avatar_color", "#0068FF"),
            "classroom": doc.get("classroom"),
        })
    return students


@router.get("/api/students/{student_id}")
async def student_detail(student_id: str, current_user: dict = Depends(require_role("teacher"))):
    """Hồ sơ một học sinh và kết quả các bài do CHÍNH giáo viên này giao."""
    detail = await load_student_detail(db, current_user["user_id"], student_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Student not found")
    return detail
