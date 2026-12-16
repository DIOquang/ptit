"""
Lecture routes: CRUD for teacher lectures.
"""
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from bson import ObjectId
from auth import get_current_user, require_role
from security import require_owned_boards, sanitize_board_for_student

router = APIRouter(prefix="/api/lectures", tags=["lectures"])

db = None


def init_db(database):
    global db
    db = database


class LectureCreate(BaseModel):
    title: str
    description: str = ""
    board_ids: List[str] = []
    video_url: str = ""


class LectureUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    board_ids: Optional[List[str]] = None
    video_url: Optional[str] = None


@router.post("")
async def create_lecture(
    lecture: LectureCreate,
    current_user: dict = Depends(require_role("teacher")),
):
    await require_owned_boards(db, current_user["user_id"], lecture.board_ids)
    doc = {
        "teacher_id": current_user["user_id"],
        "title": lecture.title,
        "description": lecture.description,
        "board_ids": lecture.board_ids,
        "video_url": lecture.video_url,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    result = await db["lectures"].insert_one(doc)
    return {"id": str(result.inserted_id), "status": "success"}


@router.get("")
async def list_lectures(current_user: dict = Depends(get_current_user)):
    query = {}
    if current_user["role"] == "teacher":
        query["teacher_id"] = current_user["user_id"]

    cursor = db["lectures"].find(query).sort("created_at", -1)
    lectures = []
    async for doc in cursor:
        doc["id"] = str(doc.pop("_id"))
        # Fetch teacher name
        teacher = await db["users"].find_one({"_id": ObjectId(doc["teacher_id"])})
        doc["teacher_name"] = teacher["full_name"] if teacher else "Unknown"
        lectures.append(doc)
    return lectures


@router.get("/{lecture_id}")
async def get_lecture(lecture_id: str, current_user: dict = Depends(get_current_user)):
    try:
        doc = await db["lectures"].find_one({"_id": ObjectId(lecture_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid lecture ID")

    if not doc:
        raise HTTPException(status_code=404, detail="Lecture not found")

    if current_user["role"] == "teacher" and doc["teacher_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not your lecture")

    doc["id"] = str(doc.pop("_id"))

    # Fetch boards content
    boards = []
    for board_id in doc.get("board_ids", []):
        board = await db["boards"].find_one({"_id": board_id}, {"embedding": 0})
        if board:
            if current_user["role"] == "student":
                board = sanitize_board_for_student(board)
            board["id"] = board.pop("_id")
            boards.append(board)
    doc["boards"] = boards

    return doc


@router.put("/{lecture_id}")
async def update_lecture(
    lecture_id: str,
    lecture: LectureUpdate,
    current_user: dict = Depends(require_role("teacher")),
):
    try:
        existing = await db["lectures"].find_one({"_id": ObjectId(lecture_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid lecture ID")

    if not existing:
        raise HTTPException(status_code=404, detail="Lecture not found")
    if existing["teacher_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not your lecture")

    if lecture.board_ids is not None:
        await require_owned_boards(db, current_user["user_id"], lecture.board_ids)

    update_data = {k: v for k, v in lecture.model_dump().items() if v is not None}
    if update_data:
        await db["lectures"].update_one(
            {"_id": ObjectId(lecture_id)}, {"$set": update_data}
        )

    return {"status": "success"}


@router.delete("/{lecture_id}")
async def delete_lecture(
    lecture_id: str,
    current_user: dict = Depends(require_role("teacher")),
):
    try:
        existing = await db["lectures"].find_one({"_id": ObjectId(lecture_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid lecture ID")

    if not existing:
        raise HTTPException(status_code=404, detail="Lecture not found")
    if existing["teacher_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not your lecture")

    await db["lectures"].delete_one({"_id": ObjectId(lecture_id)})
    return {"status": "success"}
