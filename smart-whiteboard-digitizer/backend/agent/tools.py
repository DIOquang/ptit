"""
Công cụ của chatbot giáo viên
==============================
Mọi tool đều:
  * chỉ chạy khi người gọi là giáo viên (kiểm tra bằng code, không dựa vào prompt);
  * chỉ thấy dữ liệu của chính giáo viên đó (bảng, bài tập, bài nộp);
  * kiểm tra tham số bằng Pydantic trước khi chạm vào DB.

Nhóm tool:
  đọc    : find_boards, get_whiteboard_details, list_my_assignments, list_students,
           get_assignment_stats, get_question_stats, get_student_report,
           list_unsubmitted, compare_boards_data, analyze_quiz_quality
  nháp   : generate_quiz_draft, create_assignment_draft   (chỉ ghi collection agent_drafts)
  ghi    : commit_assignment                              (bắt buộc giáo viên xác nhận)
"""

import json
import logging
import re
from datetime import datetime, timezone
from typing import List, Optional

from bson import ObjectId
from langchain_core.tools import StructuredTool
from langgraph.errors import GraphBubbleUp
from langgraph.types import interrupt
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, Field, field_validator

from agent import board_compare, guardrails, quiz_rubric, stats
from agent.board_sync import sync_board_study_set
from agent.config import BOARDS_COLLECTION
from classroom_service import teacher_student_ids, teacher_students
from student_service import student_detail
from agent.context import get_current_user_ctx, add_chart
from agent.llm import get_llm
from agent.textutil import has_diacritics, normalize, option_text, raw_tokens, tokens
from assignment_service import ServiceError, create_assignment_doc
from grading import validate_questions

logger = logging.getLogger(__name__)

DRAFTS = "agent_drafts"
MAX_TEXT_CHARS = 6000
MAX_FIND_RESULTS = 5

_db: Optional[AsyncIOMotorDatabase] = None


def init_tools_db(db: AsyncIOMotorDatabase) -> None:
    global _db
    _db = db
    logger.info("Agent tools initialized with database connection")


def _get_db() -> AsyncIOMotorDatabase:
    if _db is None:
        raise RuntimeError("Agent tools database not initialized. Call init_tools_db(db).")
    return _db


# ── Quyền ───────────────────────────────────────────────────────────────────


def _teacher() -> dict:
    """Người dùng hiện tại; ném PermissionError nếu không phải giáo viên."""
    user = get_current_user_ctx()
    if not user or user.get("role") != "teacher":
        guardrails.record_event("tool", "not_teacher")
        raise PermissionError("Chỉ giáo viên mới dùng được công cụ này")
    return user


async def _scope() -> dict:
    """Bộ lọc MongoDB giới hạn bảng theo giáo viên hiện tại."""
    return {"owner_id": _teacher()["user_id"]}


async def _own_assignment(assignment_id: str, projection: Optional[dict] = None) -> dict:
    """Bài tập của giáo viên hiện tại, hoặc ném PermissionError/LookupError."""
    user = _teacher()
    doc = await _get_db()["assignments"].find_one({"_id": ObjectId(assignment_id)}, projection)
    if not doc:
        raise LookupError("Không tìm thấy bài tập")
    if doc.get("teacher_id") != user["user_id"]:
        guardrails.record_event("tool", "cross_teacher_access", assignment_id)
        raise PermissionError("Bài tập này không thuộc về bạn")
    return doc


def _board_label(board: dict) -> str:
    """Tên bảng luôn kèm ID vì nhiều bảng có thể trùng tên."""
    return f"{board.get('title') or '(không tiêu đề)'} #{board['_id']}"


def _created(board: dict) -> str:
    stamp = board.get("timestamp")  # mili giây
    if not isinstance(stamp, (int, float)):
        return "không rõ"
    return datetime.fromtimestamp(stamp / 1000).strftime("%d/%m/%Y %H:%M")


async def _own_board(board_id: str, projection: Optional[dict] = None) -> dict:
    doc = await _get_db()[BOARDS_COLLECTION].find_one(
        {"$and": [{"_id": board_id}, await _scope()]}, projection
    )
    if not doc:
        guardrails.record_event("tool", "board_not_owned", board_id)
        raise LookupError(f"Không tìm thấy bảng {board_id} trong danh sách của bạn")
    return doc


def _safe(fn):
    """Biến lỗi nghiệp vụ thành thông báo ngắn cho LLM, không lộ chi tiết nội bộ."""

    async def wrapper(**kwargs):
        try:
            return await fn(**kwargs)
        except GraphBubbleUp:
            raise  # interrupt() dừng graph bằng ngoại lệ này; không được nuốt
        except (PermissionError, LookupError, ValueError, ServiceError) as e:
            return f"Lỗi: {getattr(e, 'detail', None) or e}"
        except Exception:
            logger.exception("tool %s failed", fn.__name__)
            return "Lỗi hệ thống khi xử lý yêu cầu. Vui lòng thử lại."

    wrapper.__name__ = fn.__name__
    return wrapper


# ── Schema tham số ──────────────────────────────────────────────────────────


class _BoardId(BaseModel):
    board_id: str

    @field_validator("board_id")
    @classmethod
    def _v(cls, v):
        return guardrails.valid_board_id(v)


class _AssignmentId(BaseModel):
    assignment_id: str

    @field_validator("assignment_id")
    @classmethod
    def _v(cls, v):
        return guardrails.valid_object_id(v)


class FindBoardsArgs(BaseModel):
    query: str = Field("", max_length=200, description="Từ khóa chủ đề, có thể để trống")
    category: Optional[str] = Field(None, max_length=50)


class ListStudentsArgs(BaseModel):
    query: str = Field("", max_length=100, description="Lọc theo tên, có thể để trống")
    classroom: str = Field("", max_length=20, description="Lớp cần lọc, ví dụ A hoặc B; để trống là tất cả")


class _NoArgs(BaseModel):
    pass


class _StudentId(BaseModel):
    student_id: str

    @field_validator("student_id")
    @classmethod
    def _v(cls, v):
        return guardrails.valid_object_id(v)


class ListAssignmentsArgs(BaseModel):
    limit: int = Field(10, ge=1, le=30)


class StudentReportArgs(_AssignmentId):
    student_id: str

    @field_validator("student_id")
    @classmethod
    def _s(cls, v):
        return guardrails.valid_object_id(v)


class CompareArgs(BaseModel):
    board_id_a: str
    board_id_b: str

    @field_validator("board_id_a", "board_id_b")
    @classmethod
    def _v(cls, v):
        return guardrails.valid_board_id(v)


class QualityArgs(BaseModel):
    board_id: Optional[str] = None
    assignment_id: Optional[str] = None

    @field_validator("board_id")
    @classmethod
    def _b(cls, v):
        return None if v is None else guardrails.valid_board_id(v)

    @field_validator("assignment_id")
    @classmethod
    def _a(cls, v):
        return None if v is None else guardrails.valid_object_id(v)


class GenerateQuizArgs(_BoardId):
    num_questions: int = Field(5, ge=1, le=20)
    difficulty: str = Field("medium", pattern="^(easy|medium|hard)$")
    focus: str = Field("", max_length=300, description="Chủ đề/ý cần tập trung")
    feedback: str = Field("", max_length=500, description="Góp ý để sinh lại đề")


class AssignmentDraftArgs(BaseModel):
    draft_id: str
    title: str = Field(..., min_length=1, max_length=200)
    student_ids: List[str] = Field(default_factory=list, max_length=500)
    assign_all: bool = False
    due_date: Optional[str] = None

    @field_validator("draft_id")
    @classmethod
    def _d(cls, v):
        return guardrails.valid_object_id(v)

    @field_validator("student_ids")
    @classmethod
    def _s(cls, v):
        return [guardrails.valid_object_id(x) for x in v]

    @field_validator("due_date")
    @classmethod
    def _due(cls, v):
        return guardrails.valid_due_date(v)


class CommitArgs(BaseModel):
    draft_id: str

    @field_validator("draft_id")
    @classmethod
    def _d(cls, v):
        return guardrails.valid_object_id(v)


# ── Tool đọc ────────────────────────────────────────────────────────────────


async def _find_boards(query: str = "", category: Optional[str] = None) -> str:
    scope = await _scope()
    if category:
        scope["category"] = category
    cursor = _get_db()[BOARDS_COLLECTION].find(
        scope, {"title": 1, "summary": 1, "category": 1, "timestamp": 1}
    ).sort("timestamp", -1).limit(500)  # mới nhất trước
    boards = [b async for b in cursor]
    if not boards:
        return "Bạn chưa có bảng giảng nào."

    # Người dùng gõ có dấu thì so khớp chính xác ("hóa" khác "hòa"); gõ không dấu thì bỏ qua dấu.
    split = raw_tokens if has_diacritics(query) else tokens
    q_tokens = set(split(query))
    by_id = [b for b in boards if str(b["_id"]).lower() in query.lower()]
    if by_id:  # giáo viên chỉ đích danh bảng bằng ID
        boards, q_tokens = by_id, set()
    scored = []
    for b in boards:
        title, cat, summary = (set(split(b.get(k, ""))) for k in ("title", "category", "summary"))
        score = 3 * len(q_tokens & title) + 2 * len(q_tokens & cat) + len(q_tokens & summary)
        title_text = str(b.get("title", ""))
        exact = (query.lower().strip() in title_text.lower()) if has_diacritics(query) \
            else (normalize(query) in normalize(title_text))
        if q_tokens and exact:
            score += 5
        scored.append((score, b))
    if q_tokens:
        scored = [s for s in scored if s[0] > 0]
        if not scored:
            return f"Không có bảng nào khớp với '{query}'. Hãy thử từ khóa khác hoặc xem danh sách bảng."
    scored.sort(key=lambda s: -s[0])

    order = "xếp theo độ khớp, rồi mới nhất trước" if q_tokens else "xếp mới nhất trước"
    lines = [f"Tìm thấy {min(len(scored), MAX_FIND_RESULTS)} bảng ({order}):"]
    for _, b in scored[:MAX_FIND_RESULTS]:
        lines.append(
            f"- **{_board_label(b)}** (ngày tạo: {_created(b)}, "
            f"category: {b.get('category', 'other')})\n  {str(b.get('summary', ''))[:160]}"
        )
    return "\n".join(lines)


async def _get_whiteboard_details(board_id: str) -> str:
    doc = await _own_board(
        board_id,
        {"originalImage": 0, "embedding": 0, "thumbnail": 0, "pdfData": 0, "regions": 0},
    )
    parts = [f"**{_board_label(doc)}** (ngày tạo: {_created(doc)})",
             f"Category: {doc.get('category', 'other')}"]
    if doc.get("summary"):
        parts.append(f"Tóm tắt: {doc['summary']}")
    if doc.get("text"):
        text = str(doc["text"])
        parts.append("Nội dung:\n" + text[:MAX_TEXT_CHARS] + ("…(đã cắt bớt)" if len(text) > MAX_TEXT_CHARS else ""))
    if doc.get("math"):
        parts.append(f"Công thức ({len(doc['math'])}):\n" + "\n".join(f"  {i}. $${f}$$" for i, f in enumerate(doc["math"], 1)))
    if doc.get("flashcards"):
        parts.append(f"Flashcard ({len(doc['flashcards'])}):\n" + "\n".join(
            f"  - Q: {c.get('question', '')} | A: {c.get('answer', '')}" for c in doc["flashcards"]))
    if doc.get("quiz_questions"):
        parts.append(f"Câu trắc nghiệm ({len(doc['quiz_questions'])}):")
        parts += _format_questions(doc["quiz_questions"])
    return "\n".join(parts)


def _format_questions(questions: list) -> list[str]:
    lines = []
    for i, q in enumerate(questions, 1):
        lines.append(f"{i}. {q.get('question', '')}")
        for o in q.get("options", []):
            lines.append(f"   {o.get('key')}. {option_text(o)}")
        lines.append(f"   ✅ Đáp án: {q.get('correctKey')}")
    return lines


async def _list_my_assignments(limit: int = 10) -> str:
    user = _teacher()
    db = _get_db()
    docs = [
        a async for a in db["assignments"].find(
            {"teacher_id": user["user_id"]}, {"flashcards": 0, "quiz_questions": 0}
        ).sort("created_at", -1).limit(limit)
    ]
    if not docs:
        return "Bạn chưa tạo bài tập nào."
    titles = {
        b["_id"]: _board_label(b)
        async for b in db[BOARDS_COLLECTION].find(
            {"_id": {"$in": list({a["board_id"] for a in docs})}}, {"title": 1})
    }
    lines = [f"{len(docs)} bài tập gần nhất:"]
    for a in docs:
        aid = str(a["_id"])
        submitted = await db["submissions"].count_documents({"assignment_id": aid})
        lines.append(
            f"- **{a.get('title')}** (ID: {aid}) | bảng: {titles.get(a['board_id'], '?')} | "
            f"giao {len(a.get('assigned_to', []))} | nộp {submitted} | hạn: {a.get('due_date') or 'không đặt'}"
        )
    return "\n".join(lines)


def _class_key(name: str) -> str:
    return normalize(name).removeprefix("lop").strip()


async def _list_students(query: str = "", classroom: str = "") -> str:
    students = await teacher_students(_get_db(), _teacher()["user_id"])
    if classroom:
        wanted = _class_key(classroom)
        students = [s for s in students if wanted in map(_class_key, s["classrooms"])]
    if query:
        students = [s for s in students if normalize(query) in normalize(s.get("full_name", ""))]
    if not students:
        return "Không có học sinh nào khớp trong các lớp của bạn."
    shown = students[:100]
    lines = [f"{len(students)} học sinh" + (f" (hiển thị {len(shown)})" if len(shown) < len(students) else "") + ":"]
    lines += [f"- {s.get('full_name', '?')} (lớp {', '.join(s['classrooms'])}, ID: {s['_id']})" for s in shown]
    return "\n".join(lines)


async def _get_student_overview() -> str:
    teacher_id = _teacher()["user_id"]
    db = _get_db()
    students = await teacher_students(db, teacher_id)
    if not students:
        return "Các lớp của bạn chưa có học sinh nào. Tạo lớp ở trang Students và gửi mã lớp cho học sinh."
    classes: dict[str, int] = {}
    for s in students:
        for name in s["classrooms"]:
            classes[name] = classes.get(name, 0) + 1
    ordered = sorted(classes)
    assigned: set[str] = set()
    count = 0
    async for a in db["assignments"].find({"teacher_id": teacher_id}, {"assigned_to": 1}):
        count += 1
        assigned.update(a.get("assigned_to", []))
    assigned &= {str(s["_id"]) for s in students}
    add_chart({
        "kind": "column", "unit": "", "max": 0, "title": "Số học sinh theo lớp",
        "subtitle": f"Tổng {len(students)} học sinh",
        "items": [{"label": c, "value": classes[c]} for c in ordered],
    })
    return "\n".join([
        f"Tổng số học sinh: {len(students)}",
        "Theo lớp: " + ", ".join(f"{c}: {classes[c]}" for c in ordered),
        f"Số học sinh đã được bạn giao bài: {len(assigned)} (qua {count} bài tập)",
    ])


async def _get_student_profile(student_id: str) -> str:
    detail = await student_detail(_get_db(), _teacher()["user_id"], student_id)
    if not detail:
        raise LookupError("Không tìm thấy học sinh")
    rows = detail["assignments"]
    # Không đưa email vào prompt: không cần cho việc trả lời.
    lines = [
        f"{detail['full_name']} (lớp {', '.join(detail['classrooms'])}, ID: {student_id})",
        f"Được bạn giao: {len(rows)} bài | Đã nộp: {detail['submitted']} | Chưa nộp: {len(rows) - detail['submitted']}"
        + (f" | Điểm trung bình: {detail['average_score']}" if detail["average_score"] is not None else ""),
    ]
    for r in rows[:15]:
        result = (f"{r['score']}/100, làm trong {r['time_spent_sec']} giây" if r["score"] is not None else "chưa nộp")
        lines.append(f"- {r['title']}: {result}")
        if r["improvements"]:
            lines.append(f"  Cần cải thiện: {r['improvements']}")
    return "\n".join(lines)


async def _submissions(assignment_id: str) -> list[dict]:
    return [s async for s in _get_db()["submissions"].find({"assignment_id": assignment_id})]


async def _get_assignment_stats(assignment_id: str) -> str:
    a = await _own_assignment(assignment_id, {"title": 1, "assigned_to": 1, "teacher_id": 1})
    overview = stats.assignment_overview(a.get("assigned_to", []), await _submissions(assignment_id))
    if overview["submitted"]:
        add_chart({
            "kind": "column", "unit": "", "max": 0,
            "title": f"Phân bố điểm: {a.get('title', '')}",
            "subtitle": f"Số học sinh theo khoảng điểm · đã nộp {overview['submitted']}/{overview['assigned']}"
                        f" · trung bình {overview['mean']}",
            "items": [{"label": k, "value": v} for k, v in overview["distribution"].items()],
        })
    return stats.format_overview(a.get("title", ""), overview)


async def _get_question_stats(assignment_id: str) -> str:
    a = await _own_assignment(assignment_id, {"title": 1, "quiz_questions": 1, "teacher_id": 1})
    subs = await _submissions(assignment_id)
    if not subs:
        return "Chưa có bài nộp nào để thống kê theo câu."
    rows = quiz_rubric.item_analysis(a.get("quiz_questions", []), subs)
    add_chart({
        "kind": "bar", "unit": "%", "max": 100,
        "title": f"Tỷ lệ đúng theo câu: {a.get('title', '')}",
        "subtitle": f"{len(subs)} bài nộp · rê chuột để xem nội dung câu",
        "items": [{"label": f"Câu {i}", "value": r["correct_rate"], "detail": r["question"][:200]}
                  for i, r in enumerate(rows, 1)],
    })
    lines = [f"Thống kê theo câu — {a.get('title')} ({len(subs)} bài nộp):"]
    for i, r in enumerate(rows, 1):
        picks = ", ".join(f"{k}: {v}" for k, v in r["picks"].items())
        flag = ("  ⚠ " + "; ".join(quiz_rubric.FLAG_HELP[f] for f in r["flags"])) if r["flags"] else ""
        lines.append(f"Câu {i}: đúng {r['correct_rate']}% | chọn [{picks}] | đáp án {r['correctKey']}{flag}\n   {r['question'][:120]}")
    return "\n".join(lines)


async def _get_student_report(assignment_id: str, student_id: str) -> str:
    a = await _own_assignment(assignment_id, {"title": 1, "quiz_questions": 1, "assigned_to": 1, "teacher_id": 1})
    if student_id not in a.get("assigned_to", []):
        raise PermissionError("Học sinh này không thuộc bài tập của bạn")
    db = _get_db()
    user = await db["users"].find_one({"_id": ObjectId(student_id)}, {"full_name": 1})
    sub = await db["submissions"].find_one({"assignment_id": assignment_id, "student_id": student_id})
    name = (user or {}).get("full_name", "?")
    if not sub:
        return f"{name} chưa nộp bài '{a.get('title')}'."
    qs = {q["id"]: q for q in validate_questions(a.get("quiz_questions", []))}
    wrong = [qs[x["questionId"]]["question"][:100] for x in sub.get("answers", [])
             if not x.get("isCorrect") and x.get("questionId") in qs]
    lines = [
        f"{name} — {a.get('title')}",
        f"Điểm: {sub.get('score')} | Số câu: {sub.get('total_questions')} | Thời gian: {sub.get('time_spent_sec')} giây",
        f"Điểm mạnh: {sub.get('strengths') or '(chưa có)'}",
        f"Cần cải thiện: {sub.get('improvements') or '(chưa có)'}",
    ]
    if wrong:
        lines.append("Câu làm sai:\n" + "\n".join(f"  - {w}" for w in wrong))
    return "\n".join(lines)


async def _list_unsubmitted(assignment_id: str) -> str:
    a = await _own_assignment(assignment_id, {"title": 1, "assigned_to": 1, "teacher_id": 1})
    done = {s["student_id"] for s in await _submissions(assignment_id)}
    pending = [s for s in a.get("assigned_to", []) if s not in done]
    if not pending:
        return f"Tất cả {len(a.get('assigned_to', []))} học sinh đã nộp bài '{a.get('title')}'."
    users = {str(u["_id"]): u.get("full_name", "?") async for u in _get_db()["users"].find(
        {"_id": {"$in": [ObjectId(p) for p in pending]}}, {"full_name": 1})}
    return f"{len(pending)} học sinh chưa nộp '{a.get('title')}':\n" + "\n".join(
        f"- {users.get(p, '?')} (ID: {p})" for p in pending)


async def _compare_boards_data(board_id_a: str, board_id_b: str) -> str:
    if board_id_a == board_id_b:
        raise ValueError("Cần hai bảng khác nhau để so sánh")
    proj = {"originalImage": 0, "embedding": 0, "thumbnail": 0, "pdfData": 0, "regions": 0}
    a, b = await _own_board(board_id_a, proj), await _own_board(board_id_b, proj)
    a, b = ({**d, "title": _board_label(d)} for d in (a, b))
    result = board_compare.compare_boards(a, b)
    add_chart(board_compare.to_table(result))
    return board_compare.to_text(result)


async def _analyze_quiz_quality(board_id: Optional[str] = None, assignment_id: Optional[str] = None) -> str:
    if bool(board_id) == bool(assignment_id):
        raise ValueError("Chỉ định đúng một trong board_id hoặc assignment_id")
    subs: list = []
    if board_id:
        doc = await _own_board(board_id, {"title": 1, "quiz_questions": 1})
        label = f"Bảng '{_board_label(doc)}'"
    else:
        doc = await _own_assignment(assignment_id, {"title": 1, "quiz_questions": 1, "teacher_id": 1})
        subs = await _submissions(assignment_id)
        label = f"Bài tập '{doc.get('title')}'"
    questions = validate_questions(doc.get("quiz_questions", [])) if doc.get("quiz_questions") else []
    if not questions:
        return f"{label} chưa có câu trắc nghiệm nào để đánh giá."

    review = quiz_rubric.review_quiz(questions)
    lines = [f"{label}: {review['total']} câu, {review['flagged']} câu có vấn đề.",
             "Phân bố đáp án đúng: " + ", ".join(f"{k}: {v}" for k, v in sorted(review["answer_distribution"].items()))]
    for f in review["quiz_flags"]:
        lines.append(f"⚠ Toàn đề: {quiz_rubric.FLAG_HELP[f]}")
    for it in review["items"]:
        if it["flags"]:
            lines.append(f"Câu {it['index']}: " + "; ".join(quiz_rubric.FLAG_HELP[f] for f in it["flags"]))
    if subs:
        lines.append(f"\nPhân tích theo {len(subs)} bài nộp thực tế:")
        for i, r in enumerate(quiz_rubric.item_analysis(questions, subs), 1):
            if r["flags"]:
                lines.append(f"Câu {i}: đúng {r['correct_rate']}% — " + "; ".join(quiz_rubric.FLAG_HELP[f] for f in r["flags"]))
    return "\n".join(lines)


# ── Sinh đề và bản nháp ─────────────────────────────────────────────────────

_HARD_FLAGS = {"few_options", "all_of_above", "duplicate_options", "duplicate_question"}
MAX_GENERATE_RETRIES = 2


def _escape_latex(raw: str) -> str:
    """Model đôi khi quên nhân đôi "\\": json sẽ đọc "\\frac" thành ký tự điều khiển."""
    return re.sub(r"(\\\\)|\\(?!n(?!u|abla|eq|ot)|u[0-9a-fA-F]{4})(?=[a-zA-Z])",
                  lambda m: m.group(1) or "\\\\", raw)


def _parse_questions(raw: str) -> list[dict]:
    match = re.search(r"\{.*\}", raw, re.S)
    if not match:
        raise ValueError("Không tìm thấy JSON trong câu trả lời")
    data = json.loads(_escape_latex(match.group(0)))
    questions = data.get("questions") if isinstance(data, dict) else data
    if not isinstance(questions, list):
        raise ValueError("JSON thiếu danh sách 'questions'")
    return questions


def _problems(questions: list[dict], expected: int) -> list[str]:
    """Lỗi bắt buộc phải sinh lại. Cờ mềm chỉ được báo cho giáo viên."""
    problems = []
    if len(questions) != expected:
        problems.append(f"Cần đúng {expected} câu nhưng có {len(questions)}")
    try:
        questions = validate_questions(questions)
    except ValueError as e:
        return problems + [str(e)]
    review = quiz_rubric.review_quiz(questions)
    for it in review["items"]:
        for f in it["flags"]:
            if f in _HARD_FLAGS:
                problems.append(f"Câu {it['index']}: {quiz_rubric.FLAG_HELP[f]}")
    return problems


def _block_text(board: dict) -> str:
    """Chữ trong contentBlocks; công thức đã có ở trường math thì không lặp lại."""
    known = {str(f) for f in board.get("math") or []}
    contents = (str(b.get("content") or "").strip()
                for b in board.get("contentBlocks") or [] if isinstance(b, dict) and b.get("type") != "diagram")
    return "\n".join(c for c in contents if c and c not in known)


def _quiz_prompt(board: dict, a: GenerateQuizArgs, problems: list[str]) -> str:
    material = "\n".join(filter(None, [
        f"Tiêu đề: {board.get('title', '')}",
        f"Tóm tắt: {board.get('summary', '')}",
        f"Nội dung: {str(board.get('text') or _block_text(board))[:MAX_TEXT_CHARS]}",
        ("Công thức: " + "; ".join(str(f) for f in board["math"][:20])) if board.get("math") else "",
    ]))
    levels = {"easy": "dễ (nhớ, hiểu)", "medium": "trung bình (hiểu, vận dụng)", "hard": "khó (vận dụng, phân tích)"}
    extra = ""
    if a.focus:
        extra += f"\nTập trung vào: {a.focus}"
    if a.feedback:
        extra += f"\nGóp ý của giáo viên cần tuân theo: {a.feedback}"
    if problems:
        extra += "\nLần trước đề bị lỗi, hãy sửa: " + "; ".join(problems[:8])
    return (
        f"Soạn đúng {a.num_questions} câu trắc nghiệm mức {levels[a.difficulty]} CHỈ dựa trên tài liệu sau, "
        f"không thêm kiến thức ngoài tài liệu.\n{material}{extra}\n\n"
        "Quy tắc: mỗi câu đúng 4 phương án key A,B,C,D; chỉ một đáp án đúng; các phương án có độ dài "
        "tương đương; không dùng 'tất cả các đáp án trên'; phương án nhiễu hợp lý; các câu không trùng ý.\n"
        "Mọi công thức, biến có chỉ số/số mũ và công thức hóa học viết bằng LaTeX tương thích KaTeX, đặt trong $...$ "
        "(ví dụ $I = \\\\frac{q}{t}$, $R_1$, $H_2SO_4$); chữ thường để ngoài dấu $. Trong chuỗi JSON phải nhân đôi "
        "dấu gạch chéo ngược. Tài liệu có thể chứa LaTeX trần hoặc nhận dạng lỗi: viết lại cho đúng, bỏ công thức không đọc được.\n"
        'Chỉ trả JSON: {"questions":[{"question":"...","options":[{"key":"A","text":"..."},...],'
        '"correctKey":"A","explanation":"..."}]}'
    )


async def _generate_quiz_draft(board_id: str, num_questions: int = 5, difficulty: str = "medium",
                               focus: str = "", feedback: str = "") -> str:
    user = _teacher()
    board = await _own_board(board_id, {"originalImage": 0, "embedding": 0, "thumbnail": 0, "pdfData": 0, "regions": 0})
    # Bảng số hóa nhiều khi chỉ có công thức, không có đoạn văn hay tóm tắt.
    if not (board.get("text") or board.get("summary") or board.get("math") or _block_text(board)):
        raise ValueError("Bảng này chưa có chữ hay công thức nào để soạn đề")
    args = GenerateQuizArgs(board_id=board_id, num_questions=num_questions,
                            difficulty=difficulty, focus=focus, feedback=feedback)

    llm, problems, questions = get_llm(), [], []
    for attempt in range(MAX_GENERATE_RETRIES + 1):
        reply = await llm.ainvoke(_quiz_prompt(board, args, problems))
        try:
            questions = _parse_questions(str(reply.content))
            problems = _problems(questions, num_questions)
        except (ValueError, json.JSONDecodeError) as e:
            questions, problems = [], [f"JSON không hợp lệ: {e}"]
        if not problems:
            break
        logger.info("quiz draft attempt %d problems=%s", attempt + 1, problems)

    if not questions:
        raise ValueError("Không sinh được đề hợp lệ: " + "; ".join(problems[:3]))
    questions = validate_questions(questions) if not [p for p in problems if "JSON" in p] else questions

    draft = {
        "teacher_id": user["user_id"], "board_id": board_id, "board_title": _board_label(board),
        "questions": questions, "difficulty": difficulty, "status": "draft",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    result = await _get_db()[DRAFTS].insert_one(draft)

    review = quiz_rubric.review_quiz(questions)
    lines = [f"Đã tạo bản nháp đề (ID: {result.inserted_id}) từ bảng '{_board_label(board)}', "
             f"{len(questions)} câu, mức {difficulty}."]
    if problems:
        lines.append("⚠ Đề CHƯA đạt kiểm tra sau " + str(MAX_GENERATE_RETRIES + 1) + " lần sinh: " + "; ".join(problems[:5]))
    lines += _format_questions(questions)
    notes = [f"Câu {it['index']}: " + "; ".join(quiz_rubric.FLAG_HELP[f] for f in it["flags"])
             for it in review["items"] if it["flags"]]
    if notes:
        lines.append("Gợi ý chất lượng:\n" + "\n".join(notes))
    return "\n".join(lines)


async def _load_draft(draft_id: str) -> dict:
    user = _teacher()
    draft = await _get_db()[DRAFTS].find_one({"_id": ObjectId(draft_id)})
    if not draft:
        raise LookupError("Không tìm thấy bản nháp")
    if draft["teacher_id"] != user["user_id"]:
        guardrails.record_event("tool", "cross_teacher_draft", draft_id)
        raise PermissionError("Bản nháp này không thuộc về bạn")
    return draft


load_draft = _load_draft


def public_draft_questions(questions: list) -> list[dict]:
    """Dạng gửi cho thẻ xác nhận trên giao diện."""
    return [{"question": q["question"], "options": [{"key": o["key"], "text": option_text(o)} for o in q["options"]],
             "correctKey": q["correctKey"]} for q in questions]


async def save_draft_to_board(draft: dict) -> int:
    user = _teacher()
    return await sync_board_study_set(_get_db(), user["user_id"], draft["board_id"], draft["questions"])


async def _create_assignment_draft(draft_id: str, title: str, student_ids: Optional[list] = None,
                                   assign_all: bool = False, due_date: Optional[str] = None) -> str:
    draft = await _load_draft(draft_id)
    if draft["status"] == "committed":
        raise ValueError("Bản nháp này đã được dùng để tạo bài tập")
    validate_questions(draft["questions"])  # đề phải hợp lệ mới được giao
    db = _get_db()
    if assign_all:
        ids = [str(s["_id"]) for s in await teacher_students(db, _teacher()["user_id"])]
    else:
        ids = list(dict.fromkeys(student_ids or []))
    if not ids:
        raise ValueError("Chưa chọn học sinh nào (dùng student_ids hoặc assign_all=true)")
    if not set(ids) <= await teacher_student_ids(db, _teacher()["user_id"]):
        raise ValueError("Danh sách có ID không phải học sinh trong lớp của bạn")
    await db[DRAFTS].update_one({"_id": draft["_id"]}, {"$set": {
        "title": title, "assigned_to": ids, "due_date": due_date, "status": "ready"}})
    # Mở luôn thẻ xác nhận: không phụ thuộc việc model có nhớ gọi commit_assignment hay không.
    return await _commit_assignment(draft_id)


async def _commit_assignment(draft_id: str) -> str:
    user = _teacher()
    draft = await _load_draft(draft_id)
    if draft["status"] == "committed":
        return f"Bản nháp này đã tạo bài tập (ID: {draft.get('assignment_id')})."
    if draft["status"] != "ready":
        raise ValueError("Bản nháp chưa có thông tin giao bài; hãy gọi create_assignment_draft trước")

    # Dừng chờ giáo viên xác nhận. Khi tiếp tục, hàm chạy lại từ đầu nên phần trên chỉ đọc.
    decision = interrupt({
        "type": "confirm_assignment",
        "draft_id": draft_id,
        "board_id": draft["board_id"],
        "title": draft["title"],
        "board_title": draft["board_title"],
        "num_questions": len(draft["questions"]),
        "students": len(draft["assigned_to"]),
        "due_date": draft.get("due_date"),
        "questions": public_draft_questions(draft["questions"]),
    })
    if not isinstance(decision, dict) or decision.get("action") != "approve":
        return "Giáo viên đã hủy, chưa tạo bài tập."

    assignment_id = await create_assignment_doc(
        _get_db(), user["user_id"], title=draft["title"], board_id=draft["board_id"],
        quiz_questions=draft["questions"], assigned_to=draft["assigned_to"], due_date=draft.get("due_date"),
        extra={"created_via": "agent"},
    )
    await _get_db()[DRAFTS].update_one({"_id": draft["_id"]}, {"$set": {"status": "committed", "assignment_id": assignment_id}})
    done = f"Đã tạo bài tập '{draft['title']}' (ID: {assignment_id}) cho {len(draft['assigned_to'])} học sinh."
    try:
        await sync_board_study_set(_get_db(), user["user_id"], draft["board_id"], draft["questions"])
    except Exception:
        logger.exception("sync board %s failed", draft["board_id"])
        return done + " Tuy nhiên chưa lưu được đề vào Quiz/Flashcard của bảng."
    return done + " Đề cũng đã được lưu vào Quiz và Flashcard của bảng."


# ── Đăng ký tool ────────────────────────────────────────────────────────────


def _make(fn, name: str, description: str, schema: type[BaseModel]) -> StructuredTool:
    return StructuredTool.from_function(
        coroutine=_safe(fn), name=name, description=description, args_schema=schema,
    )


find_boards = _make(_find_boards, "find_boards",
    "Tìm bảng giảng của giáo viên theo từ khóa trong tiêu đề/category/tóm tắt. Để trống query để xem bảng của mình.",
    FindBoardsArgs)
get_whiteboard_details = _make(_get_whiteboard_details, "get_whiteboard_details",
    "Xem toàn bộ nội dung một bảng giảng (văn bản, công thức, flashcard, câu trắc nghiệm kèm đáp án).", _BoardId)
list_my_assignments = _make(_list_my_assignments, "list_my_assignments",
    "Liệt kê các bài tập gần đây của giáo viên kèm số học sinh được giao và số bài đã nộp.", ListAssignmentsArgs)
list_students = _make(_list_students, "list_students",
    "Liệt kê học sinh (tên, lớp, ID). Lọc theo tên hoặc lớp; muốn giao cho một lớp thì lọc theo lớp "
    "rồi truyền student_ids, không dùng assign_all.", ListStudentsArgs)
get_student_overview = _make(_get_student_overview, "get_student_overview",
    "Thống kê học sinh: tổng số, số theo từng lớp, số đã được giao bài.", _NoArgs)
get_student_profile = _make(_get_student_profile, "get_student_profile",
    "Thông tin một học sinh: lớp, số bài được giao/đã nộp/chưa nộp, điểm trung bình và điểm từng bài. "
    "Lấy student_id bằng list_students.", _StudentId)
get_assignment_stats = _make(_get_assignment_stats, "get_assignment_stats",
    "Thống kê một bài tập: số nộp/chưa nộp, điểm trung bình, trung vị, thấp/cao nhất, phân bố điểm.", _AssignmentId)
get_question_stats = _make(_get_question_stats, "get_question_stats",
    "Thống kê từng câu của một bài tập: tỷ lệ đúng, số lần chọn mỗi phương án, câu quá dễ/khó.", _AssignmentId)
get_student_report = _make(_get_student_report, "get_student_report",
    "Báo cáo một học sinh trong một bài tập: điểm, thời gian, điểm mạnh/yếu, các câu sai.", StudentReportArgs)
list_unsubmitted = _make(_list_unsubmitted, "list_unsubmitted",
    "Liệt kê học sinh chưa nộp một bài tập.", _AssignmentId)
compare_boards_data = _make(_compare_boards_data, "compare_boards_data",
    "So sánh hai bảng giảng của giáo viên: số liệu, từ khóa và công thức chung/riêng. Kết quả là bảng đã tính sẵn.", CompareArgs)
analyze_quiz_quality = _make(_analyze_quiz_quality, "analyze_quiz_quality",
    "Chấm chất lượng câu trắc nghiệm của một bảng (board_id) hoặc một bài tập (assignment_id) theo rubric; "
    "với bài tập đã có bài nộp thì thêm phân tích theo kết quả thực tế.", QualityArgs)
generate_quiz_draft = _make(_generate_quiz_draft, "generate_quiz_draft",
    "Soạn bản nháp đề trắc nghiệm (1-20 câu) từ một bảng; tự kiểm tra và sinh lại khi đề lỗi. Chỉ tạo nháp, chưa giao bài.",
    GenerateQuizArgs)
create_assignment_draft = _make(_create_assignment_draft, "create_assignment_draft",
    "Gắn bản nháp đề với tiêu đề, danh sách học sinh (student_ids hoặc assign_all) và hạn nộp, rồi hiện thẻ "
    "cho giáo viên xem đề và bấm duyệt hoặc hủy. Chỉ ghi vào hệ thống khi giáo viên duyệt.",
    AssignmentDraftArgs)
commit_assignment = _make(_commit_assignment, "commit_assignment",
    "Tạo bài tập thật từ bản nháp. Giáo viên sẽ được hỏi xác nhận trước khi ghi; chỉ gọi khi giáo viên đã yêu cầu giao bài.",
    CommitArgs)

ALL_TOOLS = [
    get_student_overview, get_student_profile,
    find_boards, get_whiteboard_details, list_my_assignments, list_students,
    get_assignment_stats, get_question_stats, get_student_report, list_unsubmitted,
    compare_boards_data, analyze_quiz_quality,
    generate_quiz_draft, create_assignment_draft, commit_assignment,
]
