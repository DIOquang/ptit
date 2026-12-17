"""
Lớp học: quan hệ giữa giáo viên và học sinh, dùng chung cho API, chatbot và script.

Một giáo viên chỉ xem và giao bài được cho học sinh trong các lớp của mình.
Học sinh tự vào lớp bằng mã do giáo viên cấp. Một học sinh có thể ở nhiều lớp.
"""
import secrets
from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

COLLECTION = "classes"
# Bỏ các ký tự dễ đọc nhầm: 0/O, 1/I/L.
CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
CODE_LENGTH = 8
NAME_MAX = 40


def normalize_code(code: str) -> str:
    return "".join(ch for ch in code.upper() if ch.isalnum())


async def teacher_classes(db, teacher_id: str) -> list[dict]:
    return await db[COLLECTION].find({"teacher_id": teacher_id}).sort("name", 1).to_list(length=None)


async def teacher_student_ids(db, teacher_id: str) -> set[str]:
    return {sid for c in await teacher_classes(db, teacher_id) for sid in c.get("student_ids", [])}


async def teacher_students(db, teacher_id: str) -> list[dict]:
    """Học sinh thuộc giáo viên, sắp theo tên; mỗi người kèm "classrooms" (chỉ lớp của giáo viên này)."""
    names: dict[str, list[str]] = {}
    for c in await teacher_classes(db, teacher_id):
        for sid in c.get("student_ids", []):
            names.setdefault(sid, []).append(c["name"])
    ids = [ObjectId(s) for s in names if ObjectId.is_valid(s)]
    students = await db["users"].find(
        {"_id": {"$in": ids}, "role": "student"}, {"password_hash": 0}
    ).sort("full_name", 1).to_list(length=None)
    for s in students:
        s["classrooms"] = names[str(s["_id"])]
    return students


async def create_class(db, teacher_id: str, name: str) -> dict:
    """Ném ValueError nếu tên không hợp lệ hoặc trùng với lớp khác của giáo viên."""
    name = " ".join(name.split())
    if not 1 <= len(name) <= NAME_MAX:
        raise ValueError(f"Class name must be 1 to {NAME_MAX} characters")
    if await db[COLLECTION].find_one({"teacher_id": teacher_id, "name": name}, {"_id": 1}):
        raise ValueError("You already have a class with this name")
    doc = {"teacher_id": teacher_id, "name": name, "student_ids": [],
           "created_at": datetime.now(timezone.utc).isoformat()}
    for _ in range(5):
        doc["code"] = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
        try:
            await db[COLLECTION].insert_one(doc)
            return doc
        except DuplicateKeyError:
            doc.pop("_id", None)
            if await db[COLLECTION].find_one({"teacher_id": teacher_id, "name": name}, {"_id": 1}):
                raise ValueError("You already have a class with this name")
    raise RuntimeError("Could not generate a unique class code")


async def join_class(db, student_id: str, code: str) -> Optional[dict]:
    """Trả về lớp vừa vào, hoặc None nếu mã không đúng."""
    return await db[COLLECTION].find_one_and_update(
        {"code": normalize_code(code)}, {"$addToSet": {"student_ids": student_id}})
