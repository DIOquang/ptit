"""
Tạo bài làm GIẢ để thử tính năng thống kê.

    python scripts/seed_fake_submissions.py --teacher <email>            # chỉ xem trước
    python scripts/seed_fake_submissions.py --teacher <email> --apply    # ghi vào DB
    python scripts/seed_fake_submissions.py --remove                     # xóa toàn bộ dữ liệu giả

Chỉ dùng học sinh mẫu (@school.edu). Bản ghi giả có `seeded: true`; bài làm thật được giữ nguyên.
Bài tập chưa có bài nộp nào và cũ nhất được để trống để thử trường hợp "chưa ai nộp".
"""
import argparse
import os
import random
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv  # noqa: E402
from pymongo import MongoClient  # noqa: E402

from grading import grade, normalize_questions  # noqa: E402

STRENGTHS = ["Nắm chắc các công thức cơ bản.", "Làm tốt câu hỏi nhận biết.", "Vận dụng công thức chính xác."]
IMPROVEMENTS = ["Cần ôn lại công thức biến đổi.", "Đọc kỹ đề hơn ở các câu vận dụng.", "Chú ý đơn vị của đại lượng."]


def parse(value):
    if not value:
        return None
    try:
        moment = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def fake_submission(rng, assignment, student_id, ability, difficulty, now):
    answers = []
    for q in normalize_questions(assignment["quiz_questions"]):
        correct = q["correctKey"]
        keys = [o["key"] for o in q["options"]]
        chance = min(0.97, max(0.05, ability - difficulty[q["id"]]))
        wrong = [k for k in keys if k != correct]
        # Phương án sai đầu tiên bị chọn nhiều hơn, để thống kê phương án nhiễu có ý nghĩa.
        chosen = correct if rng.random() < chance else rng.choices(wrong, [6] + [2] * (len(wrong) - 1))[0]
        answers.append({"questionId": q["id"], "selectedKey": chosen})
    graded, _, score = grade(assignment["quiz_questions"], answers)

    start = parse(assignment.get("created_at")) or now - timedelta(days=3)
    end = min(now, parse(assignment.get("due_date")) or now)
    submitted = start + max(end - start, timedelta(minutes=30)) * rng.random()
    return {
        "assignment_id": str(assignment["_id"]),
        "student_id": student_id,
        "answers": graded,
        "score": score,
        "total_questions": len(graded),
        "time_spent_sec": rng.randint(12, 55) * len(graded),
        "strengths": rng.choice(STRENGTHS),
        "improvements": rng.choice(IMPROVEMENTS),
        "submitted_at": min(submitted, now).isoformat(),
        "seeded": True,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--teacher")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--remove", action="store_true")
    args = parser.parse_args()

    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    load_dotenv(os.path.join(here, ".env"))
    load_dotenv(os.path.join(here, "..", ".env"))
    db = MongoClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=20000)[os.getenv("DATABASE_NAME", "boardvision")]

    if args.remove:
        print("Đã xóa", db.submissions.delete_many({"seeded": True}).deleted_count, "bài làm giả")
        return
    teacher = db.users.find_one({"email": args.teacher, "role": "teacher"}) if args.teacher else None
    teacher = teacher or (db.users.find_one({"_id": __import__("bson").ObjectId(args.teacher), "role": "teacher"})
                          if args.teacher and len(args.teacher) == 24 else None)
    if not teacher:
        sys.exit("Cần --teacher <email hoặc id giáo viên>")

    students = {str(s["_id"]): s for s in db.users.find(
        {"role": "student", "email": {"$regex": r"@school\.edu$"}}, {"full_name": 1, "classroom": 1})}
    rng = random.Random(2026)
    ability = {sid: rng.uniform(0.35, 0.97) for sid in sorted(students)}
    assignments = list(db.assignments.find({"teacher_id": str(teacher["_id"])}).sort("_id", 1))
    empty = next((a["_id"] for a in assignments
                  if not db.submissions.count_documents({"assignment_id": str(a["_id"])})), None)
    now, total = datetime.now(timezone.utc), 0

    for a in assignments:
        aid = str(a["_id"])
        done = {s["student_id"] for s in db.submissions.find({"assignment_id": aid}, {"student_id": 1})}
        docs = []
        if a["_id"] != empty:
            difficulty = {q["id"]: rng.uniform(-0.1, 0.45) for q in normalize_questions(a["quiz_questions"])}
            turnout = rng.uniform(0.55, 0.9)
            docs = [fake_submission(rng, a, sid, ability[sid], difficulty, now)
                    for sid in a.get("assigned_to", [])
                    if sid in students and sid not in done and rng.random() < turnout]
        if docs and args.apply:
            db.submissions.insert_many(docs)
        total += len(docs)
        print(f"{a['title'][:48]:50} giao {len(a.get('assigned_to', [])):3} | đã có {len(done):3} | thêm {len(docs):3}")
    print(("Đã ghi " if args.apply else "Sẽ ghi (chưa ghi) ") + f"{total} bài làm giả")


if __name__ == "__main__":
    main()
