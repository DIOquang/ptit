"""Test tích hợp: xác thực, phân quyền, chấm điểm phía server, chống nộp trùng."""
import asyncio
import json

import pytest

PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJ"
       "AAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
QUIZ = [{"id": "q1", "question": "F = ?", "correctKey": "b",
         "options": [{"key": "a", "text": "m/a"}, {"key": "b", "text": "m.a"}]}]


def _register(client, email, role, **extra):
    body = {"email": email, "password": "password-123", "full_name": email, "role": role, **extra}
    r = client.post("/api/auth/register", json=body)
    assert r.status_code == 200, r.text
    data = r.json()
    return {"Authorization": f"Bearer {data['token']}"}, data["user"]["id"]


@pytest.fixture(scope="module")
def world(app_client):
    c = app_client
    t1, t1_id = _register(c, "t1@x.vn", "teacher", invite_code="invite-for-tests")
    t2, _ = _register(c, "t2@x.vn", "teacher", invite_code="invite-for-tests")
    s1, s1_id = _register(c, "s1@x.vn", "student")
    s2, _ = _register(c, "s2@x.vn", "student")
    code = c.post("/api/classes", headers=t1, json={"name": "A"}).json()["code"]
    assert c.post("/api/classes/join", headers=s1, json={"code": code}).status_code == 200
    board = {"id": "b1", "title": "Newton", "summary": "", "text": "F = m.a", "originalImage": PNG,
             "status": "completed", "quiz_questions": QUIZ, "owner_id": "forged"}
    assert c.post("/api/boards", json=board, headers=t1).status_code == 200
    r = c.post("/api/assignments", headers=t1, json={
        "title": "A1", "board_id": "b1", "quiz_questions": QUIZ, "assigned_to": [s1_id]})
    assert r.status_code == 200, r.text
    r2 = c.post("/api/lectures", headers=t1, json={"title": "L1", "board_ids": ["b1"]})
    return dict(c=c, t1=t1, t2=t2, s1=s1, s2=s2, s1_id=s1_id, aid=r.json()["id"], lid=r2.json()["id"])


PROTECTED = [
    ("get", "/api/boards"), ("get", "/api/boards/b1"), ("get", "/api/boards/b1/summary"),
    ("post", "/api/boards"), ("delete", "/api/boards/b1"), ("patch", "/api/boards/b1/category"),
    ("post", "/api/mineru/analyze"), ("post", "/api/generate-pdf"), ("post", "/api/video/process"),
    ("post", "/api/openai/v1/chat/completions"), ("post", "/api/agent/chat"),
    ("post", "/api/agent/clear"), ("get", "/api/agent/status"),
]


@pytest.mark.case('BM01', 'Gọi API bảng, video, OCR, PDF, proxy, chatbot không có token',
                  '401')
@pytest.mark.parametrize("method,url", PROTECTED)
def test_anonymous_is_rejected(world, method, url):
    assert world["c"].request(method, url, json={}).status_code == 401


@pytest.mark.case('BM02', 'Học sinh gọi API dành cho giáo viên',
                  '403')
@pytest.mark.parametrize("method,url", PROTECTED)
def test_student_cannot_use_teacher_apis(world, method, url):
    r = world["c"].request(method, url, headers=world["s1"], json={})
    assert r.status_code in (403, 422), (url, r.status_code)
    if r.status_code == 422:  # lỗi dữ liệu vào: gửi dữ liệu hợp lệ phải ra 403
        bodies = {"/api/boards": {"id": "zz"}, "/api/boards/b1/category": {"category": "math"},
                  "/api/mineru/analyze": {"images": [PNG]}, "/api/generate-pdf": {"contentBlocks": []},
                  "/api/agent/clear": {"session_id": "x"}}
        kwargs = {"files": {"file": ("a.mp4", b"x")}} if "video" in url else {"json": bodies[url]}
        assert world["c"].request(method, url, headers=world["s1"], **kwargs).status_code == 403


@pytest.mark.case('BM03', 'Giáo viên khác xem, sửa, xóa bảng, bài giảng, bài tập',
                  '403 hoặc 404; danh sách rỗng')
def test_other_teacher_cannot_touch_resources(world):
    c, t2 = world["c"], world["t2"]
    assert c.get("/api/boards", headers=t2).json() == []
    assert c.get("/api/boards/b1", headers=t2).status_code == 404
    assert c.delete("/api/boards/b1", headers=t2).status_code == 404
    assert c.post("/api/boards", headers=t2, json={"id": "b1", "title": "hijack"}).status_code == 403
    for url in (f"/api/assignments/{world['aid']}", f"/api/lectures/{world['lid']}",
                f"/api/assignments/{world['aid']}/submissions",
                f"/api/assignments/{world['aid']}/leaderboard"):
        assert c.get(url, headers=t2).status_code == 403, url
    assert c.post("/api/lectures", headers=t2, json={"title": "x", "board_ids": ["b1"]}).status_code == 403
    assert c.post("/api/assignments", headers=t2, json={"title": "x", "board_id": "b1"}).status_code == 403


@pytest.mark.case('BM04', 'Tự đăng ký giáo viên không có mã mời',
                  '403')
def test_register_teacher_needs_invite_code(world):
    r = world["c"].post("/api/auth/register", json={
        "email": "evil@x.vn", "password": "password-123", "full_name": "e", "role": "teacher"})
    assert r.status_code == 403


@pytest.mark.case('BM05', 'Học sinh mở bài tập, bài giảng trước khi nộp',
                  'Không chứa correctKey; người ngoài 403')
def test_student_never_sees_answers_before_submit(world):
    c, s1 = world["c"], world["s1"]
    for url in (f"/api/assignments/{world['aid']}", f"/api/lectures/{world['lid']}"):
        r = c.get(url, headers=s1)
        assert r.status_code == 200
        assert "correctKey" not in r.text and "forged" not in r.text, url
    assert c.get(f"/api/assignments/{world['aid']}", headers=world["s2"]).status_code == 403


def test_grading_is_server_side_and_single_submission(world):
    c, s1, aid = world["c"], world["s1"], world["aid"]
    body = {"assignment_id": aid, "answers": [{"questionId": "q1", "selectedKey": "a"}],
            "score": 100, "total_questions": 1, "time_spent_sec": 0}
    assert c.post("/api/submissions", json=body, headers=s1).status_code == 400  # chưa start
    assert c.post(f"/api/assignments/{aid}/start", headers=world["s2"]).status_code == 403
    assert c.post(f"/api/assignments/{aid}/start", headers=s1).status_code == 200
    r = c.post("/api/submissions", json=body, headers=s1)
    assert r.status_code == 200, r.text
    assert r.json()["score"] == 0 and r.json()["questions"][0]["correctKey"] == "b"
    assert c.post("/api/submissions", json=body, headers=s1).status_code == 409
    assert "correctKey" in c.get(f"/api/assignments/{aid}", headers=s1).text


@pytest.mark.case('BM06', 'Năm lần chèn đồng thời cùng cặp bài tập, học sinh',
                  'Chỉ một bản ghi')
def test_unique_index_blocks_concurrent_duplicates(world, mongo_uri):
    from motor.motor_asyncio import AsyncIOMotorClient
    from pymongo.errors import DuplicateKeyError

    async def run():
        db = AsyncIOMotorClient(mongo_uri)["bv_test"]
        doc = {"assignment_id": "race", "student_id": "s"}
        results = await asyncio.gather(*(db["submissions"].insert_one(dict(doc)) for _ in range(5)),
                                       return_exceptions=True)
        assert sum(isinstance(r, DuplicateKeyError) for r in results) == 4

    asyncio.run(run())


@pytest.mark.case('BM07', 'Nâng cấp dữ liệu cũ có bài nộp trùng',
                  'Từ chối khởi động; sau migration giữ bài sớm nhất')
def test_migration_and_index_upgrade(mongo_uri, app_client):
    from motor.motor_asyncio import AsyncIOMotorClient

    from db_setup import ensure_indexes
    from scripts.migrate_security import migrate

    async def run():
        db = AsyncIOMotorClient(mongo_uri)["bv_legacy"]
        await db["submissions"].create_index([("assignment_id", 1), ("student_id", 1)])  # bản cũ
        for t in ("2", "1"):
            await db["submissions"].insert_one({"assignment_id": "a", "student_id": "s", "submitted_at": t})
        await db["boards"].insert_one({"_id": "old"})
        await db["lectures"].insert_one({"teacher_id": "tea", "board_ids": ["old"]})
        with pytest.raises(RuntimeError):
            await ensure_indexes(db)
        assert (await migrate(db, True, None)) == {"assigned": 1, "unassigned": 0, "moved_duplicates": 1}
        assert (await db["submissions"].find_one({}))["submitted_at"] == "1"
        assert await db["submissions_duplicates"].count_documents({}) == 1
        await ensure_indexes(db)
        info = await db["submissions"].index_information()
        assert info["assignment_id_1_student_id_1"]["unique"]

    asyncio.run(run())


@pytest.mark.case('BM08', 'Công cụ chatbot gọi bởi học sinh, giáo viên không sở hữu, người chưa đăng nhập',
                  'Học sinh và người lạ bị từ chối; giáo viên khác không thấy bảng')
def test_chatbot_tools_are_teacher_only_and_scoped(world, mongo_uri):
    from motor.motor_asyncio import AsyncIOMotorClient

    from agent import tools
    from agent.context import set_current_user

    async def run():
        real = tools._db
        db = AsyncIOMotorClient(mongo_uri)["bv_test"]
        tools.init_tools_db(db)
        owner = (await db["boards"].find_one({"_id": "b1"}))["owner_id"]
        call = lambda t, **kw: t.ainvoke(kw)
        try:
            set_current_user({"user_id": owner, "role": "teacher"})
            assert "F = m.a" in await call(tools.get_whiteboard_details, board_id="b1")
            set_current_user({"user_id": "nobody", "role": "teacher"})
            assert "Không tìm thấy" in await call(tools.get_whiteboard_details, board_id="b1")
            set_current_user({"user_id": world["s1_id"], "role": "student"})
            assert "Chỉ giáo viên" in await call(tools.get_whiteboard_details, board_id="b1")
            assert "Chỉ giáo viên" in await call(tools.find_boards, query="newton")
            set_current_user(None)
            assert "F = m.a" not in await call(tools.get_whiteboard_details, board_id="b1")
        finally:
            tools._db = real

    asyncio.run(run())


@pytest.mark.case('BM09', 'Proxy với mô hình ngoài danh sách, max_tokens rất lớn',
                  '400; cắt còn 4000')
def test_openai_proxy_payload_is_restricted():
    import main
    from fastapi import HTTPException

    with pytest.raises(HTTPException):
        main.sanitize_openai_payload({"model": "gpt-4o", "messages": []})
    clean = main.sanitize_openai_payload(
        {"model": "gpt-4o-mini", "messages": [], "max_tokens": 10**9, "n": 50, "stream": True})
    assert clean == {"model": "gpt-4o-mini", "messages": [], "max_tokens": 4000}


@pytest.mark.case('BM10', 'Gọi PDF vượt hạn mức',
                  '429')
def test_rate_limit_returns_429(world, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PDF", "2,100")
    body = {"contentBlocks": []}
    codes = [world["c"].post("/api/generate-pdf", headers=world["t2"], json=body).status_code for _ in range(3)]
    assert codes[2] == 429 and 429 not in codes[:2]


@pytest.mark.case('BM11', 'Đọc ../.env qua route phục vụ giao diện',
                  'Bị chặn')
def test_spa_route_cannot_read_outside_dist(tmp_path, app_client):
    from main import safe_dist_file

    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("ok")
    (tmp_path / ".env").write_text("SECRET")
    assert safe_dist_file(dist, "index.html")
    assert safe_dist_file(dist, "../.env") is None
    assert safe_dist_file(dist, str(tmp_path / ".env")) is None


@pytest.mark.case('BM12', 'JWT_SECRET là giá trị mặc định cũ',
                  'Từ chối chạy')
def test_weak_jwt_secret_is_refused(monkeypatch):
    import auth

    monkeypatch.setenv("JWT_SECRET", "boardvision-secret-key-change-in-production")
    with pytest.raises(RuntimeError):
        auth._load_jwt_secret()
    monkeypatch.delenv("JWT_SECRET")
    assert len(auth._load_jwt_secret()) >= 32


@pytest.mark.case('BM13', 'Giáo viên A truy cập học sinh chỉ thuộc lớp của giáo viên B (API, chatbot)',
                  'Không thấy trong danh sách; hồ sơ 404; giao bài 403; không sửa được lớp của B')
def test_students_are_scoped_to_own_classes(world, mongo_uri):
    from motor.motor_asyncio import AsyncIOMotorClient

    from agent import tools
    from agent.context import set_current_user

    c, t1 = world["c"], world["t1"]
    tb, tb_id = _register(c, "tb@x.vn", "teacher", invite_code="invite-for-tests")
    sb, sb_id = _register(c, "sb@x.vn", "student")
    cls = c.post("/api/classes", headers=tb, json={"name": "B"}).json()
    # Mã lớp: không phân biệt hoa thường, bỏ qua dấu gạch.
    assert c.post("/api/classes/join", headers=sb, json={"code": "XXXXXXXX"}).status_code == 404
    typed = f" {cls['code'][:4].lower()}-{cls['code'][4:]} "
    assert c.post("/api/classes/join", headers=sb, json={"code": typed}).status_code == 200
    assert c.post("/api/classes/join", headers=t1, json={"code": cls["code"]}).status_code == 403

    assert sb_id in [s["id"] for s in c.get("/api/students", headers=tb).json()]
    assert sb_id not in [s["id"] for s in c.get("/api/students", headers=t1).json()]
    assert c.get(f"/api/students/{sb_id}", headers=t1).status_code == 404
    r = c.post("/api/assignments", headers=t1, json={
        "title": "x", "board_id": "b1", "quiz_questions": QUIZ, "assigned_to": [sb_id]})
    assert r.status_code == 403, r.text

    assert cls["id"] not in [x["id"] for x in c.get("/api/classes", headers=t1).json()]
    assert c.delete(f"/api/classes/{cls['id']}", headers=t1).status_code == 404
    assert c.delete(f"/api/classes/{cls['id']}/students/{sb_id}", headers=t1).status_code == 404
    mine = c.get("/api/classes", headers=sb).json()
    assert [x["name"] for x in mine] == ["B"] and not {"code", "student_ids"} & set(mine[0])

    async def run():
        real = tools._db
        db = AsyncIOMotorClient(mongo_uri)["bv_test"]
        tools.init_tools_db(db)
        owner = (await db["boards"].find_one({"_id": "b1"}))["owner_id"]
        try:
            set_current_user({"user_id": owner, "role": "teacher"})
            listing = await tools.list_students.ainvoke({})
            assert sb_id not in listing and world["s1_id"] in listing
            assert (await tools.get_student_profile.ainvoke({"student_id": sb_id})).startswith("Lỗi:")
            assert "Tổng số học sinh: 1" in await tools.get_student_overview.ainvoke({})
        finally:
            tools._db = real
            set_current_user(None)

    asyncio.run(run())

    # Bị xóa khỏi lớp thì giáo viên không còn thấy và không giao bài được nữa.
    assert c.delete(f"/api/classes/{cls['id']}/students/{sb_id}", headers=tb).status_code == 200
    assert c.get(f"/api/students/{sb_id}", headers=tb).status_code == 404
    assert c.delete(f"/api/classes/{cls['id']}", headers=tb).status_code == 200


def test_migrate_classroom_field(mongo_uri):
    from motor.motor_asyncio import AsyncIOMotorClient

    from scripts.migrate_classes import migrate

    async def run():
        db = AsyncIOMotorClient(mongo_uri)["bv_migrate_classes"]
        await db["users"].insert_many(
            [{"role": "teacher", "email": "gv@x.vn"}]
            + [{"role": "student", "email": f"{i}@x.vn", "classroom": cls} for i, cls in enumerate(["A", "A", "B", None])])
        dry = await migrate(db, "gv@x.vn", apply=False)
        assert dry == {"classes": {"A": 2, "B": 1}, "without_class": 1}
        assert await db["classes"].count_documents({}) == 0
        await migrate(db, "gv@x.vn", apply=True)
        await migrate(db, "gv@x.vn", apply=True)  # chạy lại không nhân đôi
        docs = await db["classes"].find().sort("name", 1).to_list(length=None)
        assert [(d["name"], len(d["student_ids"])) for d in docs] == [("A", 2), ("B", 1)]

    asyncio.run(run())
