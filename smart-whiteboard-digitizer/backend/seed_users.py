"""
Seed script: Tạo 1 giáo viên + 20 học sinh (10 lớp A, 10 lớp B) vào MongoDB.
Chạy: python3 backend/seed_users.py
"""
import asyncio
import os
import sys
import random
from datetime import datetime, timezone

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from dotenv import load_dotenv
load_dotenv()

from motor.motor_asyncio import AsyncIOMotorClient
from auth import hash_password
from scripts.migrate_classes import migrate

SEED_PASSWORD = os.getenv("SEED_PASSWORD", "")
if len(SEED_PASSWORD) < 8:
    sys.exit("Đặt SEED_PASSWORD (tối thiểu 8 ký tự) trước khi tạo tài khoản mẫu.")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "whiteboard_digitizer")

AVATAR_COLORS = ["#0068FF", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#EC4899", "#06B6D4", "#F97316", "#14B8A6", "#6366F1"]

# ── Data ──────────────────────────────────────────────────────────────────

TEACHER = {
    "email": "giaovien@school.edu",
    "password": SEED_PASSWORD,
    "full_name": "Nguyễn Văn Minh",
    "role": "teacher",
    "classroom": None,
}

STUDENTS_CLASS_A = [
    {"full_name": "Trần Thị Hương", "email": "huong.tt@school.edu"},
    {"full_name": "Lê Văn Đức", "email": "duc.lv@school.edu"},
    {"full_name": "Phạm Minh Tuấn", "email": "tuan.pm@school.edu"},
    {"full_name": "Nguyễn Thị Lan", "email": "lan.nt@school.edu"},
    {"full_name": "Hoàng Văn Nam", "email": "nam.hv@school.edu"},
    {"full_name": "Vũ Thị Mai", "email": "mai.vt@school.edu"},
    {"full_name": "Đặng Quốc Bảo", "email": "bao.dq@school.edu"},
    {"full_name": "Bùi Thị Ngọc", "email": "ngoc.bt@school.edu"},
    {"full_name": "Trương Văn Hải", "email": "hai.tv@school.edu"},
    {"full_name": "Lý Thị Phương", "email": "phuong.lt@school.edu"},
]

STUDENTS_CLASS_B = [
    {"full_name": "Ngô Văn Thắng", "email": "thang.nv@school.edu"},
    {"full_name": "Đinh Thị Thuỷ", "email": "thuy.dt@school.edu"},
    {"full_name": "Phan Văn Long", "email": "long.pv@school.edu"},
    {"full_name": "Dương Thị Hạnh", "email": "hanh.dt@school.edu"},
    {"full_name": "Tô Minh Khôi", "email": "khoi.tm@school.edu"},
    {"full_name": "Lương Thị Yến", "email": "yen.lt@school.edu"},
    {"full_name": "Hồ Văn Sơn", "email": "son.hv@school.edu"},
    {"full_name": "Mai Thị Linh", "email": "linh.mt@school.edu"},
    {"full_name": "Cao Văn Phúc", "email": "phuc.cv@school.edu"},
    {"full_name": "Đỗ Thị Trang", "email": "trang.dt@school.edu"},
]


async def seed():
    client = AsyncIOMotorClient(MONGODB_URI)
    db = client[DATABASE_NAME]
    users = db["users"]

    created = 0
    skipped = 0

    # ── Teacher ───────────────────────────────────────────────────────
    existing = await users.find_one({"email": TEACHER["email"]})
    if existing:
        print(f"  ⏭  Giáo viên đã tồn tại: {TEACHER['email']}")
        skipped += 1
    else:
        doc = {
            "email": TEACHER["email"],
            "password_hash": hash_password(TEACHER["password"]),
            "full_name": TEACHER["full_name"],
            "role": "teacher",
            "classroom": None,
            "avatar_color": "#0068FF",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        await users.insert_one(doc)
        print(f"  ✅ Giáo viên: {TEACHER['full_name']} ({TEACHER['email']})")
        created += 1

    # ── Students Class A ──────────────────────────────────────────────
    print("\n📚 Lớp A:")
    for i, s in enumerate(STUDENTS_CLASS_A):
        existing = await users.find_one({"email": s["email"]})
        if existing:
            print(f"  ⏭  Đã tồn tại: {s['email']}")
            skipped += 1
            continue
        doc = {
            "email": s["email"],
            "password_hash": hash_password(SEED_PASSWORD),
            "full_name": s["full_name"],
            "role": "student",
            "classroom": "A",
            "avatar_color": AVATAR_COLORS[i % len(AVATAR_COLORS)],
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        await users.insert_one(doc)
        print(f"  ✅ {s['full_name']} ({s['email']}) — Lớp A")
        created += 1

    # ── Students Class B ──────────────────────────────────────────────
    print("\n📚 Lớp B:")
    for i, s in enumerate(STUDENTS_CLASS_B):
        existing = await users.find_one({"email": s["email"]})
        if existing:
            print(f"  ⏭  Đã tồn tại: {s['email']}")
            skipped += 1
            continue
        doc = {
            "email": s["email"],
            "password_hash": hash_password(SEED_PASSWORD),
            "full_name": s["full_name"],
            "role": "student",
            "classroom": "B",
            "avatar_color": AVATAR_COLORS[(i + 5) % len(AVATAR_COLORS)],
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        await users.insert_one(doc)
        print(f"  ✅ {s['full_name']} ({s['email']}) — Lớp B")
        created += 1

    # ── Summary ───────────────────────────────────────────────────────
    await migrate(db, TEACHER["email"], apply=True)  # tạo lớp A, B cho giáo viên mẫu
    total = await users.count_documents({})
    print(f"\n{'='*50}")
    print(f"✨ Tạo mới: {created} | Bỏ qua: {skipped} | Tổng users trong DB: {total}")
    print(f"{'='*50}")
    print("\n🔑 Mật khẩu: giá trị của SEED_PASSWORD")
    print(f"👨‍🏫 Giáo viên: {TEACHER['email']}")
    print(f"👩‍🎓 Học sinh lớp A: 10 tài khoản")
    print(f"👩‍🎓 Học sinh lớp B: 10 tài khoản")

    client.close()


if __name__ == "__main__":
    print("🚀 Seeding users vào MongoDB...\n")
    print("👨‍🏫 Giáo viên:")
    asyncio.run(seed())
