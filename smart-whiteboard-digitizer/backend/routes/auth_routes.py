"""
Authentication routes: Register, Login, Get current user.
"""
import hmac
import os
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Depends, Request
from pymongo.errors import DuplicateKeyError
from pydantic import BaseModel, EmailStr
from auth import hash_password, verify_password, create_access_token, get_current_user
from security import check_rate, client_ip

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str
    role: str  # "teacher" | "student"
    invite_code: str = ""


class LoginRequest(BaseModel):
    email: str
    password: str


# Will be set from main.py
db = None


def init_db(database):
    global db
    db = database


@router.post("/register")
async def register(req: RegisterRequest, request: Request):
    check_rate("register", client_ip(request))
    if req.role not in ("teacher", "student"):
        raise HTTPException(status_code=400, detail="Role must be 'teacher' or 'student'")

    # Tự đăng ký vai trò giáo viên chỉ khi có mã mời do quản trị cấp.
    if req.role == "teacher":
        expected = os.getenv("TEACHER_INVITE_CODE", "")
        if not expected or not hmac.compare_digest(req.invite_code.encode(), expected.encode()):
            raise HTTPException(status_code=403, detail="A valid teacher invite code is required")

    if len(req.password) < 8 or len(req.password.encode()) > 72:
        raise HTTPException(status_code=400, detail="Password must be 8 to 72 characters")

    # Check if email already exists
    existing = await db["users"].find_one({"email": req.email.lower()})
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    # Hash password and create user
    import random
    colors = ["#0068FF", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#EC4899", "#06B6D4"]

    user_doc = {
        "email": req.email.lower(),
        "password_hash": hash_password(req.password),
        "full_name": req.full_name,
        "role": req.role,
        "avatar_color": random.choice(colors),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        result = await db["users"].insert_one(user_doc)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Email already registered")
    user_id = str(result.inserted_id)

    token = create_access_token(user_id, req.role)

    return {
        "token": token,
        "user": {
            "id": user_id,
            "email": user_doc["email"],
            "full_name": user_doc["full_name"],
            "role": user_doc["role"],
            "avatar_color": user_doc["avatar_color"],
        },
    }


@router.post("/login")
async def login(req: LoginRequest, request: Request):
    check_rate("login", f"{client_ip(request)}:{req.email.lower()}")
    user = await db["users"].find_one({"email": req.email.lower()})
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if len(req.password.encode()) > 72 or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    user_id = str(user["_id"])
    token = create_access_token(user_id, user["role"])

    return {
        "token": token,
        "user": {
            "id": user_id,
            "email": user["email"],
            "full_name": user["full_name"],
            "role": user["role"],
            "avatar_color": user.get("avatar_color", "#0068FF"),
        },
    }


@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    from bson import ObjectId

    user = await db["users"].find_one({"_id": ObjectId(current_user["user_id"])})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "id": str(user["_id"]),
        "email": user["email"],
        "full_name": user["full_name"],
        "role": user["role"],
        "avatar_color": user.get("avatar_color", "#0068FF"),
    }
