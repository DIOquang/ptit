"""Tạo chỉ mục khi khởi động."""
import logging

logger = logging.getLogger(__name__)

PAIR = [("assignment_id", 1), ("student_id", 1)]
PAIR_NAME = "assignment_id_1_student_id_1"


async def find_duplicate_submissions(db) -> list[dict]:
    pipeline = [
        {"$group": {
            "_id": {"a": "$assignment_id", "s": "$student_id"},
            "ids": {"$push": "$_id"},
            "n": {"$sum": 1},
        }},
        {"$match": {"n": {"$gt": 1}}},
    ]
    return [d async for d in db["submissions"].aggregate(pipeline)]


async def _ensure_unique_pair(db, collection: str) -> None:
    existing = (await db[collection].index_information()).get(PAIR_NAME) \
        if collection in await db.list_collection_names() else None
    if existing and not existing.get("unique"):
        # Bản cũ tạo chỉ mục thường cùng khóa: phải xóa trước khi tạo chỉ mục duy nhất.
        await db[collection].drop_index(PAIR_NAME)
    await db[collection].create_index(PAIR, unique=True)


async def ensure_indexes(db) -> None:
    """Ném RuntimeError nếu không thể bảo đảm ràng buộc duy nhất."""
    duplicates = await find_duplicate_submissions(db)
    if duplicates:
        raise RuntimeError(
            f"{len(duplicates)} (assignment_id, student_id) pairs have duplicate submissions. "
            "Run: python backend/scripts/migrate_security.py --apply"
        )
    await _ensure_unique_pair(db, "submissions")
    await _ensure_unique_pair(db, "attempts")

    await db["boards"].create_index([("timestamp", -1)])
    await db["boards"].create_index([("owner_id", 1)])
    await db["users"].create_index([("email", 1)], unique=True)
    await db["assignments"].create_index([("teacher_id", 1)])
    await db["assignments"].create_index([("assigned_to", 1)])
    await db["lectures"].create_index([("teacher_id", 1)])
    await db["classes"].create_index([("code", 1)], unique=True)
    await db["classes"].create_index([("teacher_id", 1), ("name", 1)], unique=True)
    await db["classes"].create_index([("student_ids", 1)])
    await db["agent_sessions"].create_index([("user_id", 1), ("session_id", 1)], unique=True)
    await db["agent_sessions"].create_index([("user_id", 1), ("updated_at", -1)])

    orphans = await db["boards"].count_documents({"owner_id": {"$exists": False}})
    if orphans:
        logger.warning(
            "%d boards have no owner and are hidden. "
            "Run: python backend/scripts/migrate_security.py --apply --owner <teacher email>",
            orphans,
        )
