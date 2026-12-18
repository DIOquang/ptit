"""
Lớp học: giáo viên tạo lớp và quản lý thành viên; học sinh vào lớp bằng mã.
"""
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

import classroom_service as classes
from auth import get_current_user, require_role
from security import check_rate

router = APIRouter(prefix="/api/classes", tags=["classes"])

db = None


def init_db(database):
    global db
    db = database


class ClassCreate(BaseModel):
    name: str


class ClassJoin(BaseModel):
    code: str


def _teacher_view(doc: dict) -> dict:
    return {"id": str(doc["_id"]), "name": doc["name"], "code": doc["code"],
            "student_ids": doc.get("student_ids", [])}


@router.get("")
async def list_classes(user: dict = Depends(get_current_user)):
    """Giáo viên: lớp của mình kèm mã. Học sinh: lớp đã tham gia, không kèm mã và thành viên."""
    if user["role"] == "teacher":
        return [_teacher_view(c) for c in await classes.teacher_classes(db, user["user_id"])]
    joined = await db[classes.COLLECTION].find({"student_ids": user["user_id"]}).sort("name", 1).to_list(length=None)
    owners = [ObjectId(c["teacher_id"]) for c in joined if ObjectId.is_valid(c["teacher_id"])]
    names = {str(u["_id"]): u.get("full_name", "") async for u in db["users"].find({"_id": {"$in": owners}}, {"full_name": 1})}
    return [{"id": str(c["_id"]), "name": c["name"], "teacher_name": names.get(c["teacher_id"], "")} for c in joined]


@router.post("")
async def create_class(req: ClassCreate, user: dict = Depends(require_role("teacher"))):
    try:
        return _teacher_view(await classes.create_class(db, user["user_id"], req.name))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/join")
async def join_class(req: ClassJoin, user: dict = Depends(require_role("student"))):
    check_rate("join", user["user_id"])  # chống dò mã lớp
    joined = await classes.join_class(db, user["user_id"], req.code)
    if not joined:
        raise HTTPException(status_code=404, detail="Invalid class code")
    return {"id": str(joined["_id"]), "name": joined["name"]}


async def _update_own_class(class_id: str, teacher_id: str, update=None) -> None:
    """Sửa hoặc (update=None) xóa một lớp của chính giáo viên; lớp của người khác trả 404."""
    if not ObjectId.is_valid(class_id):
        raise HTTPException(status_code=404, detail="Class not found")
    query = {"_id": ObjectId(class_id), "teacher_id": teacher_id}
    collection = db[classes.COLLECTION]
    if update is None:
        found = (await collection.delete_one(query)).deleted_count
    else:
        found = (await collection.update_one(query, update)).matched_count
    if not found:
        raise HTTPException(status_code=404, detail="Class not found")


@router.delete("/{class_id}")
async def delete_class(class_id: str, user: dict = Depends(require_role("teacher"))):
    await _update_own_class(class_id, user["user_id"])
    return {"status": "success"}


@router.delete("/{class_id}/students/{student_id}")
async def remove_student(class_id: str, student_id: str, user: dict = Depends(require_role("teacher"))):
    await _update_own_class(class_id, user["user_id"], {"$pull": {"student_ids": student_id}})
    return {"status": "success"}
