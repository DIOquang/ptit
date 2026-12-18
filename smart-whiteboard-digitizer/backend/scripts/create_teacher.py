"""
Cấp tài khoản giáo viên (chỉ nhà phát triển chạy; API không cho tự đăng ký giáo viên).
Chạy: python backend/scripts/create_teacher.py gv@truong.vn "Nguyễn Văn A"
Mật khẩu được hỏi khi chạy, không truyền qua dòng lệnh.
"""
import argparse
import asyncio
import os
import sys
from datetime import datetime, timezone
from getpass import getpass

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def teacher_doc(email: str, full_name: str, password: str) -> dict:
    from auth import hash_password

    if len(password) < 8 or len(password.encode()) > 72:
        raise ValueError("Mật khẩu phải dài 8 đến 72 ký tự.")
    return {
        "email": email.strip().lower(),
        "password_hash": hash_password(password),
        "full_name": full_name.strip(),
        "role": "teacher",
        "avatar_color": "#0068FF",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


async def create(doc: dict) -> None:
    from motor.motor_asyncio import AsyncIOMotorClient

    client = AsyncIOMotorClient(os.getenv("MONGODB_URI", "mongodb://localhost:27017"))
    users = client[os.getenv("DATABASE_NAME", "whiteboard_digitizer")]["users"]
    try:
        if await users.find_one({"email": doc["email"]}):
            sys.exit(f"Email đã tồn tại: {doc['email']}")
        await users.insert_one(doc)
        print(f"Đã cấp tài khoản giáo viên: {doc['email']}")
    finally:
        client.close()


def main() -> None:
    from dotenv import load_dotenv

    load_dotenv()
    parser = argparse.ArgumentParser(description="Cấp tài khoản giáo viên.")
    parser.add_argument("email")
    parser.add_argument("full_name")
    args = parser.parse_args()
    password = getpass("Mật khẩu: ")
    if password != getpass("Nhập lại mật khẩu: "):
        sys.exit("Mật khẩu nhập lại không khớp.")
    try:
        doc = teacher_doc(args.email, args.full_name, password)
    except ValueError as e:
        sys.exit(str(e))
    asyncio.run(create(doc))


if __name__ == "__main__":
    main()
