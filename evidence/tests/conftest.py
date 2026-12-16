"""
Chạy:  pytest smart-whiteboard-digitizer/backend/tests
Test API cần lệnh `mongod` trong PATH: một máy chủ tạm được khởi động và xóa sau khi
chạy. Không bao giờ dùng MONGODB_URI trong .env, không gọi OpenAI.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def mongo_uri():
    if not shutil.which("mongod"):
        pytest.skip("mongod is not installed")
    port, path = _free_port(), tempfile.mkdtemp(prefix="bv-mongo-")
    proc = subprocess.Popen(
        ["mongod", "--dbpath", path, "--port", str(port), "--bind_ip", "127.0.0.1", "--quiet"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    yield f"mongodb://127.0.0.1:{port}"
    proc.terminate()
    proc.wait(timeout=30)
    shutil.rmtree(path, ignore_errors=True)


@pytest.fixture(scope="session")
def app_client(mongo_uri):
    # Đặt biến môi trường TRƯỚC khi import app: load_dotenv không ghi đè.
    os.environ.update(
        MONGODB_URI=mongo_uri,
        DATABASE_NAME="bv_test",
        OPENAI_API_KEY="",
        GEMINI_API_KEYS="",
        TEACHER_INVITE_CODE="invite-for-tests",
        JWT_SECRET="test-secret-" + "x" * 40,
        RATE_LIMIT_REGISTER="1000,1000",
        RATE_LIMIT_LOGIN="1000,1000",
    )
    from fastapi.testclient import TestClient

    import main

    with TestClient(main.app) as client:
        yield client


# ── Ghi kết quả các ca có mã (dùng để lập bảng trong báo cáo) ───────────────
# Đặt TEST_REPORT=<đường dẫn .json> rồi chạy pytest.
_CASES: dict = {}


def pytest_configure(config):
    config.addinivalue_line("markers", "case(id, description, expected): ca kiểm thử đưa vào báo cáo")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    report = (yield).get_result()
    marker = item.get_closest_marker("case")
    if not marker or (report.when != "call" and report.passed):
        return
    case_id, description, expected = marker.args
    row = _CASES.setdefault(case_id, {"id": case_id, "description": description,
                                      "expected": expected, "status": "passed"})
    # Một ca có thể gồm nhiều tham số: chỉ cần một lần hỏng/bỏ qua là không tính đạt.
    if report.failed:
        row["status"] = "failed"
    elif report.skipped and row["status"] == "passed":
        row["status"] = "skipped"


def pytest_sessionfinish(session):
    path = os.getenv("TEST_REPORT")
    if path and _CASES:
        from datetime import date

        with open(path, "w", encoding="utf-8") as f:
            json.dump({"date": date.today().isoformat(), "total_tests": session.testscollected,
                       "failed_tests": session.testsfailed,
                       "cases": [_CASES[k] for k in sorted(_CASES)]}, f, ensure_ascii=False, indent=1)
