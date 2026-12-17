"""Kiểm thử chức năng và tính đúng đắn của chấm điểm, gọi API thật; không gọi dịch vụ AI trả phí."""
import base64
import json
import time
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parents[2]
PASSWORD = "password-123"


def _register(c, email, role="student"):
    body = {"email": email, "password": PASSWORD, "full_name": email, "role": role,
            "invite_code": "invite-for-tests" if role == "teacher" else ""}
    r = c.post("/api/auth/register", json=body)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}, r.json()["user"]["id"]


def _questions(n):
    return [{"id": f"q{i}", "question": f"Câu {i}", "correctKey": "a",
             "options": [{"key": "a", "text": "đúng"}, {"key": "b", "text": "sai"}]} for i in range(1, n + 1)]


def _answers(keys):
    """keys: chuỗi như "ab-"; "-" là bỏ trống câu đó."""
    return [{"questionId": f"q{i}", "selectedKey": k} for i, k in enumerate(keys, 1) if k != "-"]


@pytest.fixture(scope="module")
def school(app_client):
    c = app_client
    teacher, teacher_id = _register(c, "gv-fn@x.vn", "teacher")
    board = {"id": "fn-board", "title": "Định luật II Newton", "text": "F = m.a", "status": "completed"}
    assert c.post("/api/boards", json=board, headers=teacher).status_code == 200
    code = c.post("/api/classes", headers=teacher, json={"name": "FN"}).json()["code"]
    return {"c": c, "t": teacher, "teacher_id": teacher_id, "code": code, "n": 0}


def _new_quiz(school, questions=3, students=1, start=True):
    """Tạo học sinh mới và một bài tập mới giao cho các học sinh đó."""
    c = school["c"]
    pupils = []
    for _ in range(students):
        school["n"] += 1
        pupils.append(_register(c, f"hs-fn{school['n']}@x.vn"))
        assert c.post("/api/classes/join", headers=pupils[-1][0], json={"code": school["code"]}).status_code == 200
    r = c.post("/api/assignments", headers=school["t"], json={
        "title": "Quiz", "board_id": "fn-board", "quiz_questions": _questions(questions),
        "assigned_to": [p[1] for p in pupils]})
    assert r.status_code == 200, r.text
    aid = r.json()["id"]
    if start:
        for headers, _ in pupils:
            assert c.post(f"/api/assignments/{aid}/start", headers=headers).status_code == 200
    return aid, [p[0] for p in pupils]


def _submit(school, aid, headers, answers, **extra):
    return school["c"].post("/api/submissions", headers=headers,
                            json={"assignment_id": aid, "answers": answers, **extra})


# ── Tài khoản ───────────────────────────────────────────────────────────────

@pytest.mark.case("TK01", "Đăng ký học sinh, sau đó đăng nhập và đọc hồ sơ", "200; đúng vai trò student")
def test_register_login_me(app_client):
    c = app_client
    _register(c, "tk1@x.vn")
    r = c.post("/api/auth/login", json={"email": "TK1@x.vn", "password": PASSWORD})
    assert r.status_code == 200
    me = c.get("/api/auth/me", headers={"Authorization": f"Bearer {r.json()['token']}"})
    assert me.status_code == 200 and me.json()["role"] == "student"


@pytest.mark.case("TK02", "Đăng ký email đã tồn tại", "409")
def test_duplicate_email(app_client):
    _register(app_client, "tk2@x.vn")
    r = app_client.post("/api/auth/register", json={
        "email": "tk2@x.vn", "password": PASSWORD, "full_name": "x", "role": "student"})
    assert r.status_code == 409


@pytest.mark.case("TK03", "Đăng ký mật khẩu ngắn hơn 8 ký tự", "400")
def test_short_password(app_client):
    r = app_client.post("/api/auth/register", json={
        "email": "tk3@x.vn", "password": "1234567", "full_name": "x", "role": "student"})
    assert r.status_code == 400


@pytest.mark.case("TK04", "Đăng nhập sai mật khẩu; dùng token đã bị sửa", "401")
def test_wrong_password_and_tampered_token(app_client):
    headers, _ = _register(app_client, "tk4@x.vn")
    r = app_client.post("/api/auth/login", json={"email": "tk4@x.vn", "password": "sai-mat-khau"})
    assert r.status_code == 401
    bad = {"Authorization": headers["Authorization"][:-3] + "abc"}
    assert app_client.get("/api/auth/me", headers=bad).status_code == 401


# ── Bảng, PDF, video ────────────────────────────────────────────────────────

@pytest.mark.case("BG01", "Lưu, xem, đổi môn học rồi xóa một bảng", "200; sau khi xóa trả 404")
def test_board_lifecycle(school):
    c, t = school["c"], school["t"]
    assert c.post("/api/boards", headers=t, json={"id": "tmp", "title": "Tạm"}).status_code == 200
    assert c.get("/api/boards/tmp", headers=t).json()["title"] == "Tạm"
    assert c.patch("/api/boards/tmp/category", headers=t, json={"category": "math"}).status_code == 200
    assert c.get("/api/boards/tmp/summary", headers=t).json()["category"] == "math"
    assert c.delete("/api/boards/tmp", headers=t).status_code == 200
    assert c.get("/api/boards/tmp", headers=t).status_code == 404


@pytest.mark.case("BG02", "Xuất PDF từ các khối nội dung đã rà soát", "Trả tệp PDF hợp lệ")
def test_generate_pdf(school):
    blocks = [{"type": "text", "content": "Định luật II Newton", "bbox": {"x": 0.05, "y": 0.05, "width": 0.6, "height": 0.1}}]
    r = school["c"].post("/api/generate-pdf", headers=school["t"], json={"contentBlocks": blocks, "title": "Lý"})
    assert r.status_code == 200, r.text
    assert base64.b64decode(r.json()["pdfBase64"].split(",")[-1]).startswith(b"%PDF")


@pytest.mark.case("BG03", "Tải lên tệp không phải định dạng video", "415")
def test_video_rejects_other_files(school):
    r = school["c"].post("/api/video/process", headers=school["t"], files={"file": ("a.txt", b"x")})
    assert r.status_code == 415


@pytest.mark.case("BG04", "Xử lý video ngắn tổng hợp (không có người) bằng YOLOv8-seg",
                  "Luồng SSE có progress, result, done")
def test_video_pipeline(school, tmp_path, monkeypatch):
    if not (APP_DIR / "yolov8n-seg.pt").exists():
        pytest.skip("thiếu trọng số yolov8n-seg.pt")
    cv2 = pytest.importorskip("cv2")
    import numpy as np

    monkeypatch.chdir(APP_DIR)
    path = tmp_path / "board.mp4"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 5, (640, 360))
    for _ in range(25):
        frame = np.full((360, 640, 3), 245, np.uint8)
        cv2.putText(frame, "F = m.a", (180, 200), cv2.FONT_HERSHEY_SIMPLEX, 2, (30, 30, 30), 4)
        writer.write(frame)
    writer.release()
    r = school["c"].post("/api/video/process", headers=school["t"],
                         files={"file": ("board.mp4", path.read_bytes(), "video/mp4")})
    assert r.status_code == 200, r.text
    events = [json.loads(line[6:]) for line in r.text.splitlines() if line.startswith("data: ")]
    assert {"progress", "result", "done"} <= {e.get("type") for e in events}


# ── Bài giảng và bài tập ────────────────────────────────────────────────────

@pytest.mark.case("BT01", "Tạo, xem, sửa, xóa bài giảng", "200; sau khi xóa trả 404")
def test_lecture_lifecycle(school):
    c, t = school["c"], school["t"]
    r = c.post("/api/lectures", headers=t, json={"title": "Bài 1", "board_ids": ["fn-board"]})
    assert r.status_code == 200, r.text
    url = f"/api/lectures/{r.json()['id']}"
    assert c.get(url, headers=t).status_code == 200
    assert c.put(url, headers=t, json={"title": "Bài 1b", "board_ids": ["fn-board"]}).status_code == 200
    assert c.get(url, headers=t).json()["title"] == "Bài 1b"
    assert c.delete(url, headers=t).status_code == 200
    assert c.get(url, headers=t).status_code == 404


@pytest.mark.case("BT02", "Tạo bài tập có câu hỏi thiếu đáp án hợp lệ", "400")
def test_invalid_question_is_rejected(school):
    bad = _questions(1)
    bad[0]["correctKey"] = "z"
    r = school["c"].post("/api/assignments", headers=school["t"], json={
        "title": "x", "board_id": "fn-board", "quiz_questions": bad})
    assert r.status_code == 400


@pytest.mark.case("BT03", "Học sinh được giao và không được giao xem danh sách bài tập", "Chỉ người được giao thấy bài")
def test_assignment_visibility(school):
    aid, (assigned,) = _new_quiz(school, start=False)
    other, _ = _register(school["c"], "ngoai-lop@x.vn")
    ids = lambda h: {a["id"] for a in school["c"].get("/api/assignments", headers=h).json()}
    assert aid in ids(assigned) and aid not in ids(other)


# ── Tính đúng đắn của chấm điểm ─────────────────────────────────────────────

@pytest.mark.parametrize("keys,correct,score", [
    pytest.param("aaa", 3, 100, marks=pytest.mark.case("CD01", "Trả lời đúng 3/3 câu", "100 điểm")),
    pytest.param("bbb", 0, 0, marks=pytest.mark.case("CD02", "Trả lời sai cả 3 câu", "0 điểm")),
    pytest.param("abb", 1, 33, marks=pytest.mark.case("CD03", "Đúng 1/3 câu", "33 điểm")),
    pytest.param("aab", 2, 67, marks=pytest.mark.case("CD04", "Đúng 2/3 câu", "67 điểm")),
    pytest.param("abbbbbbb", 1, 13, marks=pytest.mark.case("CD05", "Đúng 1/8 câu (12,5%)", "13 điểm, làm tròn lên")),
    pytest.param("aa-", 2, 67, marks=pytest.mark.case("CD06", "Bỏ trống một câu", "Câu bỏ trống tính sai")),
    pytest.param("---", 0, 0, marks=pytest.mark.case("CD07", "Nộp bài không chọn câu nào", "0 điểm")),
])
def test_score(school, keys, correct, score):
    aid, (s,) = _new_quiz(school, questions=len(keys))
    r = _submit(school, aid, s, _answers(keys))
    assert r.status_code == 200, r.text
    data = r.json()
    assert (data["correct_count"], data["score"], data["total_questions"]) == (correct, score, len(keys))


@pytest.mark.case("CD08", "Gửi câu trả lời cho mã câu hỏi không tồn tại", "400; không lưu bài")
def test_unknown_question(school):
    aid, (s,) = _new_quiz(school)
    assert _submit(school, aid, s, [{"questionId": "q99", "selectedKey": "a"}]).status_code == 400
    assert _submit(school, aid, s, _answers("aaa")).status_code == 200


@pytest.mark.case("CD09", "Trả lời một câu hai lần", "400")
def test_duplicate_answer(school):
    aid, (s,) = _new_quiz(school)
    assert _submit(school, aid, s, _answers("a") * 2).status_code == 400


@pytest.mark.case("CD10", "Client gửi kèm score = 100 cho bài làm sai", "Server chấm 0 điểm")
def test_client_score_ignored(school):
    aid, (s,) = _new_quiz(school)
    r = _submit(school, aid, s, _answers("bbb"), score=100, correct_count=3, total_questions=1)
    assert (r.json()["score"], r.json()["total_questions"]) == (0, 3)


@pytest.mark.case("CD11", "Nộp khi chưa bắt đầu; nộp bài không được giao", "400; 403")
def test_submit_without_start_or_assignment(school):
    aid, (s,) = _new_quiz(school, start=False)
    assert _submit(school, aid, s, _answers("aaa")).status_code == 400
    other, _ = _register(school["c"], "khong-giao@x.vn")
    assert _submit(school, aid, other, _answers("aaa")).status_code == 403


@pytest.mark.case("CD12", "Nộp lần thứ hai với đáp án tốt hơn", "409; điểm lần đầu giữ nguyên")
def test_second_submission(school):
    aid, (s,) = _new_quiz(school)
    assert _submit(school, aid, s, _answers("bbb")).json()["score"] == 0
    assert _submit(school, aid, s, _answers("aaa")).status_code == 409
    rows = school["c"].get(f"/api/assignments/{aid}/submissions", headers=school["t"]).json()
    assert [row["score"] for row in rows] == [0]


@pytest.mark.case("CD13", "Client khai thời gian làm bài bằng 0", "Thời gian tính từ mốc bắt đầu ở server")
def test_time_is_server_side(school):
    aid, (s,) = _new_quiz(school)
    time.sleep(1.1)
    # Gọi start lần nữa không được đặt lại mốc thời gian.
    assert school["c"].post(f"/api/assignments/{aid}/start", headers=s).status_code == 200
    assert _submit(school, aid, s, _answers("aaa"), time_spent_sec=0).json()["time_spent_sec"] >= 1


@pytest.mark.case("CD14", "Xếp hạng ba học sinh có điểm và thời gian khác nhau", "Điểm cao trước; bằng điểm thì nhanh hơn trước")
def test_leaderboard_order(school):
    aid, (slow, low, fast) = _new_quiz(school, students=3, start=False)
    c = school["c"]
    assert c.post(f"/api/assignments/{aid}/start", headers=slow).status_code == 200
    time.sleep(1.1)
    for h in (low, fast):
        assert c.post(f"/api/assignments/{aid}/start", headers=h).status_code == 200
    for h, keys in ((slow, "aaa"), (low, "abb"), (fast, "aaa")):
        assert _submit(school, aid, h, _answers(keys)).status_code == 200
    name = lambda h: c.get("/api/auth/me", headers=h).json()["full_name"]
    board = c.get(f"/api/assignments/{aid}/leaderboard", headers=school["t"]).json()
    assert [row["student_name"] for row in board] == [name(fast), name(slow), name(low)]
