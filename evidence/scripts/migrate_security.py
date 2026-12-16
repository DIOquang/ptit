"""
Chuyển dữ liệu cũ sang mô hình phân quyền mới. Mặc định chỉ xem trước.

  python backend/scripts/migrate_security.py                          # xem trước
  python backend/scripts/migrate_security.py --apply --owner gv@x.vn  # thực hiện

1. Gán owner_id cho bảng cũ: theo bài tập/bài giảng đang dùng bảng đó; nếu không
   có thì gán cho giáo viên chỉ định bằng --owner.
2. Bài nộp trùng (assignment_id, student_id): giữ bài nộp SỚM NHẤT, chuyển các
   bài còn lại sang collection submissions_duplicates (không xóa mất dữ liệu).
"""
import argparse
import asyncio
import os
import sys

BACKEND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, BACKEND)

from dotenv import load_dotenv  # noqa: E402
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

from db_setup import find_duplicate_submissions  # noqa: E402


async def migrate(db, apply: bool, owner_email: str | None) -> dict:
    fallback = None
    if owner_email:
        user = await db["users"].find_one({"email": owner_email.lower(), "role": "teacher"})
        if not user:
            raise SystemExit(f"No teacher with email {owner_email}")
        fallback = str(user["_id"])

    used_by: dict[str, str] = {}
    async for a in db["assignments"].find({}, {"board_id": 1, "teacher_id": 1}):
        used_by.setdefault(a["board_id"], a["teacher_id"])
    async for lec in db["lectures"].find({}, {"board_ids": 1, "teacher_id": 1}):
        for bid in lec.get("board_ids", []):
            used_by.setdefault(bid, lec["teacher_id"])

    report = {"assigned": 0, "unassigned": 0, "moved_duplicates": 0}
    orphans = [d["_id"] async for d in db["boards"].find({"owner_id": {"$exists": False}}, {"_id": 1})]
    for bid in orphans:
        owner = used_by.get(bid, fallback)
        if owner is None:
            report["unassigned"] += 1
            continue
        report["assigned"] += 1
        if apply:
            await db["boards"].update_one({"_id": bid}, {"$set": {"owner_id": owner}})

    for group in await find_duplicate_submissions(db):
        docs = await db["submissions"].find({"_id": {"$in": group["ids"]}}).sort("submitted_at", 1).to_list(None)
        for extra in docs[1:]:
            report["moved_duplicates"] += 1
            if apply:
                await db["submissions_duplicates"].replace_one({"_id": extra["_id"]}, extra, upsert=True)
                await db["submissions"].delete_one({"_id": extra["_id"]})
    return report


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="ghi thay đổi vào CSDL")
    parser.add_argument("--owner", help="email giáo viên nhận các bảng không xác định được chủ")
    args = parser.parse_args()

    load_dotenv(os.path.join(BACKEND, ".env"))
    client = AsyncIOMotorClient(os.getenv("MONGODB_URI", "mongodb://localhost:27017"))
    db = client[os.getenv("DATABASE_NAME", "whiteboard_digitizer")]
    report = await migrate(db, args.apply, args.owner)
    print(("APPLIED" if args.apply else "DRY RUN"), report)
    client.close()


if __name__ == "__main__":
    asyncio.run(main())
