"""
Assignment routes: Create assignments, list for teacher/student.
"""
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from bson import ObjectId
from auth import get_current_user, require_role
from grading import public_questions, validate_questions, normalize_questions
from security import require_owned_boards, sanitize_board_for_student

router = APIRouter(prefix="/api/assignments", tags=["assignments"])

db = None


def init_db(database):
    global db
    db = database


class AssignmentCreate(BaseModel):
    title: str
    board_id: str
    quiz_questions: List[Dict[str, Any]] = []
    flashcards: List[Dict[str, Any]] = []
    assigned_to: List[str] = []  # list of student user IDs
    due_date: Optional[str] = None


@router.post("")
async def create_assignment(
    assignment: AssignmentCreate,
    current_user: dict = Depends(require_role("teacher")),
):
    await require_owned_boards(db, current_user["user_id"], [assignment.board_id])

    try:
        questions = validate_questions(assignment.quiz_questions)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    student_ids = set(assignment.assigned_to)
    if not all(ObjectId.is_valid(s) for s in student_ids) or await db["users"].count_documents(
        {"_id": {"$in": [ObjectId(s) for s in student_ids]}, "role": "student"}
    ) != len(student_ids):
        raise HTTPException(status_code=400, detail="assigned_to must contain student IDs only")

    try:
        doc = {
            "teacher_id": current_user["user_id"],
            "board_id": assignment.board_id,
            "title": assignment.title,
            "quiz_questions": questions,
            "flashcards": assignment.flashcards,
            "assigned_to": list(student_ids),
            "due_date": assignment.due_date,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        result = await db["assignments"].insert_one(doc)
        return {"id": str(result.inserted_id), "status": "success"}
    except Exception as e:
        import logging
        logging.error(f"Error creating assignment: {str(e)}")
        raise HTTPException(status_code=500, detail="Database error")


@router.get("")
async def list_assignments(current_user: dict = Depends(get_current_user)):
    if current_user["role"] == "teacher":
        query = {"teacher_id": current_user["user_id"]}
    else:
        query = {"assigned_to": current_user["user_id"]}

    # Projection to exclude heavy flashcards/quiz_questions from the list
    cursor = db["assignments"].find(query, {"flashcards": 0, "quiz_questions": 0}).sort("created_at", -1)
    assignments = []
    async for doc in cursor:
        doc["id"] = str(doc.pop("_id"))
        assignments.append(doc)
    
    if not assignments:
        return []

    # Batch fetch all required board titles to avoid N+1 queries
    board_ids = list(set(a["board_id"] for a in assignments))
    boards_cursor = db["boards"].find(
        {"_id": {"$in": board_ids}}, 
        {"title": 1} # Only fetch titles
    )
    boards_map = {str(b["_id"]): b["title"] for b in await boards_cursor.to_list(length=None)}

    # Batch fetch submission counts
    # (Optional: for simplicity, we keep individual count for now, 
    # but $in query for submissions could also be used)

    for a in assignments:
        a["board_title"] = boards_map.get(a["board_id"], "Unknown Board")
        
        # Get submission count
        submission_count = await db["submissions"].count_documents(
            {"assignment_id": a["id"]}
        )
        a["submission_count"] = submission_count
        a["student_count"] = len(a.get("assigned_to", []))

        if current_user["role"] == "student":
            existing_submission = await db["submissions"].find_one({
                "assignment_id": a["id"],
                "student_id": current_user["user_id"],
            }, {"score": 1, "submitted_at": 1}) # Projection
            a["has_submitted"] = existing_submission is not None
            if existing_submission:
                a["my_score"] = existing_submission.get("score", 0)

    return assignments


@router.get("/{assignment_id}")
async def get_assignment(
    assignment_id: str,
    current_user: dict = Depends(get_current_user),
):
    try:
        doc = await db["assignments"].find_one({"_id": ObjectId(assignment_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid assignment ID")

    if not doc:
        raise HTTPException(status_code=404, detail="Assignment not found")

    # Học sinh chỉ xem bài được giao; giáo viên chỉ xem bài của mình.
    is_student = current_user["role"] == "student"
    if is_student:
        if current_user["user_id"] not in doc.get("assigned_to", []):
            raise HTTPException(status_code=403, detail="You are not assigned to this")
    elif doc.get("teacher_id") != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not your assignment")

    doc["id"] = str(doc.pop("_id"))
    questions = normalize_questions(doc.get("quiz_questions", []))
    doc["quiz_questions"] = questions

    # Fetch board content
    board = await db["boards"].find_one({"_id": doc["board_id"]}, {"embedding": 0})
    if board:
        if is_student:
            board = sanitize_board_for_student(board)
        board["id"] = board.pop("_id")
    doc["board"] = board

    if is_student:
        doc.pop("assigned_to", None)  # không lộ danh sách bạn cùng lớp
        existing_submission = await db["submissions"].find_one({
            "assignment_id": doc["id"],
            "student_id": current_user["user_id"],
        })
        doc["has_submitted"] = existing_submission is not None
        if existing_submission:
            doc["submission"] = {
                key: existing_submission.get(key, default)
                for key, default in (
                    ("score", 0), ("total_questions", 0), ("answers", []),
                    ("time_spent_sec", 0), ("submitted_at", ""),
                    ("strengths", ""), ("improvements", ""),
                )
            }
        else:
            # Chưa nộp: tuyệt đối không gửi đáp án đúng và giải thích.
            doc["quiz_questions"] = public_questions(questions)

    return doc


@router.post("/{assignment_id}/start")
async def start_attempt(
    assignment_id: str,
    current_user: dict = Depends(require_role("student")),
):
    """Ghi mốc bắt đầu làm bài để server tự tính thời gian (dùng xếp hạng)."""
    if not ObjectId.is_valid(assignment_id):
        raise HTTPException(status_code=400, detail="Invalid assignment ID")
    assignment = await db["assignments"].find_one({"_id": ObjectId(assignment_id)}, {"assigned_to": 1})
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if current_user["user_id"] not in assignment.get("assigned_to", []):
        raise HTTPException(status_code=403, detail="You are not assigned to this")

    key = {"assignment_id": assignment_id, "student_id": current_user["user_id"]}
    await db["attempts"].update_one(
        key, {"$setOnInsert": {"started_at": datetime.now(timezone.utc).isoformat()}}, upsert=True
    )
    return {"status": "success"}


@router.delete("/{assignment_id}")
async def delete_assignment(
    assignment_id: str,
    current_user: dict = Depends(require_role("teacher")),
):
    try:
        existing = await db["assignments"].find_one({"_id": ObjectId(assignment_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid assignment ID")

    if not existing:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if existing["teacher_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not your assignment")

    await db["assignments"].delete_one({"_id": ObjectId(assignment_id)})
    # Also delete related submissions
    await db["submissions"].delete_many({"assignment_id": assignment_id})
    await db["attempts"].delete_many({"assignment_id": assignment_id})
    return {"status": "success"}
