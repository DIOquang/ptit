"""
Chuyển trường users.classroom (dữ liệu cũ) thành lớp học của một giáo viên.

    python backend/scripts/migrate_classes.py --teacher <email>           # chạy thử, không ghi
    python backend/scripts/migrate_classes.py --teacher <email> --apply

Chạy lại nhiều lần được: lớp đã có thì chỉ thêm thành viên còn thiếu.
"""
import argparse
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import classroom_service as classes


async def migrate(db, teacher_email: str, apply: bool) -> dict:
    """Trả về {"classes": {tên lớp: số học sinh}, "without_class": số học sinh không có lớp}."""
    teacher = await db["users"].find_one({"email": teacher_email.lower(), "role": "teacher"}, {"_id": 1})
    if not teacher:
        raise LookupError(f"Không có giáo viên với email {teacher_email}")
    teacher_id = str(teacher["_id"])

    groups: dict[str, list[str]] = {}
    without = 0
    async for s in db["users"].find({"role": "student"}, {"classroom": 1}):
        name = " ".join(str(s.get("classroom") or "").split())[:classes.NAME_MAX]
        if name:
            groups.setdefault(name, []).append(str(s["_id"]))
        else:
            without += 1

    if apply:
        for name, ids in sorted(groups.items()):
            query = {"teacher_id": teacher_id, "name": name}
            if not await db[classes.COLLECTION].find_one(query, {"_id": 1}):
                await classes.create_class(db, teacher_id, name)
            await db[classes.COLLECTION].update_one(query, {"$addToSet": {"student_ids": {"$each": ids}}})
    return {"classes": {n: len(i) for n, i in sorted(groups.items())}, "without_class": without}


def main() -> None:
    from dotenv import load_dotenv
    from motor.motor_asyncio import AsyncIOMotorClient

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--teacher", required=True, help="email giáo viên nhận các lớp")
    parser.add_argument("--apply", action="store_true", help="ghi vào cơ sở dữ liệu")
    args = parser.parse_args()
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    load_dotenv(os.path.join(here, ".env"))
    load_dotenv(os.path.join(here, "..", ".env"))

    async def run():
        client = AsyncIOMotorClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=20000)
        report = await migrate(client[os.getenv("DATABASE_NAME", "whiteboard_digitizer")], args.teacher, args.apply)
        for name, count in report["classes"].items():
            print(f"Lớp {name}: {count} học sinh")
        print(f"Học sinh không có lớp (phải tự vào bằng mã): {report['without_class']}")
        print("Đã ghi." if args.apply else "Chạy thử, chưa ghi gì. Thêm --apply để ghi.")

    asyncio.run(run())


if __name__ == "__main__":
    main()
