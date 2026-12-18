"""Tạo tài khoản cho test: học sinh đăng ký qua API, giáo viên được cấp thẳng vào CSDL."""
import os

from pymongo import MongoClient

from scripts.create_teacher import teacher_doc


def make_account(client, email, role="student", password="password-123"):
    """Trả về dữ liệu phản hồi {token, user} của tài khoản vừa tạo."""
    if role == "teacher":
        with MongoClient(os.environ["MONGODB_URI"]) as mongo:
            mongo[os.environ["DATABASE_NAME"]]["users"].insert_one(teacher_doc(email, email, password))
        r = client.post("/api/auth/login", json={"email": email, "password": password})
    else:
        r = client.post("/api/auth/register", json={
            "email": email, "password": password, "full_name": email, "role": role})
    assert r.status_code == 200, r.text
    return r.json()
