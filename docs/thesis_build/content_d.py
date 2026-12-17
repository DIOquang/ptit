# -*- coding: utf-8 -*-
"""Chương 4, kết luận."""
import json
import os
from figs import F

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "smart-whiteboard-digitizer"))


def _loc(path_parts, exts=(".py", ".ts", ".tsx")):
    total, files = 0, 0
    for base in path_parts:
        full = os.path.join(ROOT, base)
        if os.path.isfile(full):
            lst = [full]
        else:
            lst = []
            for dp, dn, fn in os.walk(full):
                dn[:] = [d for d in dn if d not in ("node_modules", "models", "dist", "__pycache__", "venv", ".venv", "ui")]
                lst += [os.path.join(dp, f) for f in fn if f.endswith(exts)]
        for f in lst:
            try:
                with open(f, encoding="utf-8") as fh:
                    total += sum(1 for _ in fh)
                files += 1
            except Exception:
                pass
    return files, total


def _test_counts():
    """(số đạt, tổng số) của lần chạy pytest gần nhất."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "func_tests.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    return data["total_tests"] - data["failed_tests"], data["total_tests"]


def testing(b):
    """Mục kiểm thử; bảng kết quả đọc từ assets/func_tests.json do pytest ghi ra."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "func_tests.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    status = {"passed": "Đạt", "failed": "**Không đạt**", "skipped": "Bỏ qua"}
    day = "/".join(reversed(data["date"].split("-")))
    passed = data["total_tests"] - data["failed_tests"]

    def table(label, caption, prefixes):
        rows = [[c["id"], c["description"], c["expected"], status[c["status"]]]
                for p in prefixes for c in data["cases"] if c["id"].startswith(p)]
        b.table(label, caption, ["Mã", "Ca kiểm thử", "Kết quả mong đợi", "Kết quả"], rows,
                widths=[0.8, 4.2, 3.1, 0.9], fs=9, keep=False)

    b.sec("Kiểm thử chức năng và bảo mật")
    b.sub("Phương pháp")
    b.p("Bộ kiểm thử tự động (thư mục backend/tests, chạy bằng pytest) khởi động một máy chủ MongoDB tạm, gọi API thật của ứng dụng và không gọi dịch vụ AI trả phí (trợ lý dùng mô hình giả), nên kết quả đạt chỉ chứng tỏ chức năng phần mềm hoạt động đúng, **không** phải bằng chứng về độ chính xác của mô hình AI. Lần chạy ngày %s: %d/%d kiểm thử đạt. Các ca có mã được tổng hợp ở {tab:t_summary} và liệt kê đầy đủ ở Phụ lục B; cột kết quả được lấy trực tiếp từ tệp do pytest ghi ra. Một ca có thể gồm nhiều phép kiểm tra, và các kiểm thử đơn vị của bộ chấm điểm, bộ gộp khung và script đánh giá không được liệt kê riêng; kiểm thử trợ lý giảng dạy và bộ đánh giá được trình bày ở mục 3.4.11 và 3.4.12." % (day, passed, data["total_tests"]))
    b.sub("Kết quả theo nhóm ca kiểm thử")

    def count(prefixes):
        cs = [c for c in data["cases"] if any(c["id"].startswith(p) for p in prefixes)]
        return ["%d" % len(cs), "%d/%d" % (sum(c["status"] == "passed" for c in cs), len(cs))]

    b.table("t_summary", "Tổng hợp ca kiểm thử chức năng, chấm điểm và bảo mật", ["Nhóm", "Nội dung", "Số ca", "Đạt", "Chi tiết"],
            [["Chức năng (TK, BG, BT)", "Tài khoản; bảng, PDF và video; bài giảng và bài tập"] + count(["TK", "BG", "BT"]) + ["{tab:t_func}"],
             ["Chấm điểm (CD)", "Biên công thức, dữ liệu không hợp lệ, can thiệp từ client, thứ tự xếp hạng"] + count(["CD"]) + ["{tab:t_grade}"],
             ["Bảo mật (BM)", "Xác thực, phân quyền và chống truy cập chéo"] + count(["BM"]) + ["{tab:t_security}"]],
            widths=[2.2, 4.2, 0.8, 0.8, 1.2], fs=9.5)
    b.p("Ca BG04 dùng video tổng hợp ngắn không có người, chỉ xác nhận quy trình chạy thông suốt; chất lượng khôi phục được đánh giá riêng ở Chương 3. Điểm trắc nghiệm là tỉ lệ phần trăm số câu đúng trên tổng số câu, làm tròn đến số nguyên (0,5 làm tròn lên). Ngoài ra, nhóm chạy luồng đăng ký, làm bài và nộp bài trên trình duyệt không giao diện (headless Chrome) với backend thật: biểu mẫu giáo viên có ô mã mời, giáo viên thấy bảng của mình, đáp án không xuất hiện trước khi nộp, điểm do máy chủ chấm hiển thị đúng và còn nguyên sau khi tải lại trang. Giới hạn tần suất mặc định của các nhóm lời gọi nêu ở {tab:limits}.")
    with b.appendix("B", "Ca kiểm thử chức năng, chấm điểm và bảo mật"):
        table("t_func", "Ca kiểm thử chức năng", ["TK", "BG", "BT"])
        b.p("{tab:t_grade} gồm các trường hợp biên của công thức (CD01–CD07), dữ liệu bài làm không hợp lệ (CD08–CD09), các cách client có thể can thiệp vào kết quả (CD10–CD13) và thứ tự bảng xếp hạng (CD14).")
        table("t_grade", "Ca kiểm thử chấm điểm trắc nghiệm", ["CD"])
        table("t_security", "Ca kiểm thử bảo mật", ["BM"])
    b.sub("Phạm vi chưa kiểm thử")
    b.p("Các chức năng phụ thuộc mô hình bên ngoài chưa có trong bộ kiểm thử trên nên **không được ghi là đạt**: phân tích bố cục và OCR, sinh flashcard và câu hỏi, nhận xét bài làm, trợ lý với mô hình thật, trace trên máy chủ Langfuse thật, khôi phục bảng trên đủ video thật, triển khai Railway. Lý do và cách đánh giá dự kiến nêu ở {tab:t_untested}.")
    with b.appendix("B", "Chức năng chưa được kiểm thử tự động"):
        b.table("t_untested", "Chức năng chưa được kiểm thử tự động", ["Chức năng", "Lý do", "Cách đánh giá dự kiến"],
                [["Phân tích bố cục và OCR", "Cần MinerU và gọi mô hình thị giác", "scripts/eval_ai.py, người chấm"],
                 ["Sinh flashcard, câu hỏi; nhận xét bài làm", "Gọi mô hình ngôn ngữ trả phí", "scripts/eval_ai.py, người chấm"],
                 ["Trợ lý giảng dạy với mô hình thật", "Gọi mô hình trả phí; mới chạy thử 5 ca (mục 3.4.12)", "Chạy đủ 58 ca evals --real và 105 ca thủ công"],
                 ["Trace trên máy chủ Langfuse thật", "Máy phát triển không có Docker", "Chạy observability/docker-compose.yml và gửi vài lượt chat"],
                 ["Khôi phục bảng trên video thật", "Đã đo trên 3/5 video bài giảng với ảnh tham chiếu đã được nhóm kiểm tra", "scripts/eval_videos_longref.py; quay thêm video có đoạn bảng sạch để dùng eval_videos.py"],
                 ["Triển khai Railway", "Image đã build và chạy thử trên CI; chưa triển khai lại sau chỉnh sửa", "Triển khai và chạy lại luồng chính (mục 4.1)"]],
                widths=[3.0, 2.8, 3.2], fs=9)


def ch4(b):
    b.chapter("Cài đặt hệ thống và giao diện", "Cài đặt hệ thống và giao diện")
    b.sec("Cài đặt hệ thống")
    b.sub("Môi trường và cấu hình triển khai")
    b.p("Hệ thống yêu cầu Node.js 18 trở lên cho phần giao diện, Python 3.10 trở lên cho backend và một cơ sở dữ liệu MongoDB (cục bộ hoặc Atlas). Mã nguồn đặt trong thư mục smart-whiteboard-digitizer gồm hai phần: giao diện ở thư mục src và backend ở thư mục backend. Cấu hình bí mật và tham số được đọc từ biến môi trường (tệp .env); {tab:env} liệt kê các biến chính.")
    with b.appendix("C", "Biến môi trường và Dockerfile"):
        b.table("env", "Các biến môi trường chính", ["Biến", "Ví dụ / mặc định", "Ý nghĩa"],
                [["OPENAI_API_KEY", "sk-...", "Khóa OpenAI cho trợ lý giảng dạy, OCR và proxy."],
                 ["MONGODB_URI, DATABASE_NAME", "mongodb+srv://..., whiteboard_digitizer", "Chuỗi kết nối và tên cơ sở dữ liệu."],
                 ["GEMINI_API_KEYS", "key1,key2,key3", "Các khóa Gemini xoay vòng cho OCR dự phòng."],
                 ["AGENT_MODEL", "gpt-4o", "Mô hình của trợ lý giảng dạy."],


                 ["LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_BASE_URL", "pk-lf-..., sk-lf-..., http://localhost:3100", "Tùy chọn: ghi trace trợ lý lên Langfuse tự host (cần Python 3.11 trở lên)."],
                 ["ADMIN_EMAILS", "(email giáo viên quản trị)", "Ai thấy liên kết Observability."],
                 ["JWT_SECRET", "chuỗi ngẫu nhiên ≥ 32 ký tự", "Khóa ký JWT; thiếu thì sinh tạm khi chạy, yếu thì từ chối chạy."],
                 ["TEACHER_INVITE_CODE", "(bí mật)", "Mã mời đăng ký giáo viên; để trống là khóa đăng ký giáo viên."],
                 ["ALLOWED_ORIGINS, TRUST_PROXY_HEADERS", "http://localhost:3000, 1", "Nguồn CORS; tin IP do reverse proxy cung cấp."],
                 ["WINDOW_SECONDS, SAMPLE_INTERVAL_SECONDS, MEDIAN_MAX_FRAMES, MEDIAN_TAIL_SAMPLES", "60, 2, 30, 0", "Độ dài cửa sổ (giây), nhịp lấy mẫu (giây), trần số khung median, chế độ đuôi ổn định."],
                 ["TORCH_THREADS, OMP_NUM_THREADS", "2", "Giới hạn số luồng tính toán."],
                 ["MAX_FRAME_DIM, STREAM_JPEG_QUALITY, OUTPUT_JPEG_QUALITY", "1280, 70, 85", "Tham số xử lý video."],
                 ["PORT, HOST, WEB_CONCURRENCY", "8000, 0.0.0.0, 1", "Cấu hình chạy máy chủ."]],
                widths=[3.0, 2.8, 3.2], fs=9)
    b.p("Chạy ở môi trường phát triển: cài thư viện (pip install -r requirements.txt, npm install) rồi chạy npm run dev để khởi động đồng thời giao diện (cổng 3000) và backend (cổng 8000). Vite chuyển tiếp mọi đường dẫn /api, gồm cả /api/openai, tới backend; khóa API không xuất hiện trong mã giao diện. Dữ liệu cũ cần chạy scripts/migrate_security.py một lần để gán chủ sở hữu bảng và xử lý bài nộp trùng, và scripts/migrate_classes.py để chuyển trường classroom thành lớp học của một giáo viên.")
    b.p("Để đóng gói, nhóm dùng Dockerfile nhiều giai đoạn ({code:docker}). Giai đoạn đầu build giao diện bằng Node 20; giai đoạn sau dựa trên python:3.10-slim, cài PyTorch bản CPU, cài các thư viện backend, sao chép bản build vào backend/dist và tải sẵn trọng số YOLOv8-seg. Railway build bằng Dockerfile, kiểm tra sức khỏe tại /api/health với thời gian chờ 300 giây và tự khởi động lại khi lỗi tối đa 10 lần.")
    b.p("**Mức độ đã kiểm chứng của phần đóng gói.** Máy phát triển không có Docker nên nhóm build image bằng GitHub Actions (.github/workflows/docker-build.yml). Lần chạy ngày 17/12/2026 build thành công, container trả trạng thái healthy tại /api/health, và một kịch bản chạy thử (scripts/smoke_image.py) nạp được YOLOv8-seg và MinerU 3.0.9 rồi suy luận trên một ảnh tổng hợp; phép thử này chỉ xác nhận các mô hình chạy được, không đo độ chính xác. Phiên bản thư viện của image được khóa trong backend/constraints.txt (MinerU 3.0.9, PyTorch 2.12.1 bản CPU). Image dùng Python 3.10 nên không ghi trace Langfuse. Lần build này thực hiện **trước** khi thêm chức năng lớp học và sửa bộ định tuyến; hai thay đổi đó mới được kiểm thử trên máy phát triển (pytest %d/%d đạt, build giao diện thành công, chạy thử luồng lớp học trên trình duyệt). **Chưa kiểm chứng:** triển khai lên Railway sau các chỉnh sửa, cùng thời gian và bộ nhớ khi tải trọng số MinerU ở lần phân tích đầu tiên. Vì vậy đồ án **không tuyên bố** sản phẩm đã triển khai hoàn chỉnh trên môi trường đám mây ở trạng thái hiện tại." % _test_counts())
    with b.appendix("C", "Biến môi trường và Dockerfile"):
        b.code("docker", "Rút gọn Dockerfile nhiều giai đoạn", """# STAGE 1: build frontend
FROM node:20-alpine AS frontend-builder
WORKDIR /app
COPY package*.json ./
RUN npm ci --prefer-offline
COPY . .
RUN npm run build

# STAGE 2: backend + bản build frontend
FROM python:3.10-slim AS final
RUN pip install --no-cache-dir torch==2.12.1 torchvision==0.27.1 \\
    --index-url https://download.pytorch.org/whl/cpu
COPY backend/requirements.txt backend/constraints.txt ./backend/
RUN pip install --no-cache-dir -r backend/requirements.txt \\
    -c backend/constraints.txt
COPY backend/ ./backend/
COPY --from=frontend-builder /app/dist ./backend/dist
ENV TORCH_THREADS=2 OMP_NUM_THREADS=2 WEB_CONCURRENCY=1 PORT=8000""")
    b.sec("Triển khai code")
    b.p("Phần này tóm tắt quy mô mã nguồn; một số đoạn mã tiêu biểu được đặt ở Phụ lục C. {tab:loc} thống kê số tệp và số dòng mã (Python, TypeScript, TSX) của từng nhóm module, được đếm trực tiếp từ kho mã.")
    groups = [
        ("Giao diện: trang (pages)", ["src/pages"]),
        ("Giao diện: thành phần (components)", ["src/components"]),
        ("Giao diện: App.tsx, main.tsx, types.ts", ["src/App.tsx", "src/main.tsx", "src/types.ts", "src/vite-env.d.ts"]),
        ("Giao diện: contexts, services, lib", ["src/contexts", "src/services", "src/lib"]),
        ("Backend: main.py, xác thực, nghiệp vụ", ["backend/main.py", "backend/auth.py", "backend/security.py", "backend/grading.py", "backend/db_setup.py", "backend/assignment_service.py", "backend/student_service.py"]),
        ("Backend: routes", ["backend/routes"]),
        ("Backend: dịch vụ AI (video, MinerU, PDF)", ["backend/video_service.py", "backend/temporal.py", "backend/mineru_service.py", "backend/pdf_generator.py"]),
        ("Backend: trợ lý giảng dạy (agent)", ["backend/agent"]),
        ("Backend: scripts và tiện ích", ["backend/scripts", "backend/seed_users.py", "backend/download_models.py"]),
        ("Backend: kiểm thử tự động", ["backend/tests"]),
        ("Backend: bộ đánh giá trợ lý (evals)", ["backend/evals"]),
    ]
    rows, tf, tl = [], 0, 0
    for name, parts in groups:
        f, l = _loc(parts)
        tf += f
        tl += l
        rows.append([name, str(f), "{:,}".format(l).replace(",", ".")])
    rows.append(["**Tổng cộng**", "**%d**" % tf, "**%s**" % "{:,}".format(tl).replace(",", ".")])
    b.table("loc", "Thống kê mã nguồn theo nhóm module", ["Nhóm module", "Số tệp", "Số dòng"], rows, widths=[5.0, 1.2, 1.4])
    b.p("Tệp lớn nhất là App.tsx (khoảng %s dòng) điều phối toàn bộ workspace số hóa; trong phần backend là agent/tools.py (khoảng %s dòng)." % tuple("{:,}".format(_loc([f])[1]).replace(",", ".") for f in ("src/App.tsx", "backend/agent/tools.py")) + " Các đoạn mã minh họa quyết định thiết kế quan trọng gồm: băm mật khẩu và kiểm tra vai trò ({code:auth}), tạo chỉ mục duy nhất khi khởi động ({code:lifespan}), chấm điểm phía máy chủ và chống nộp trùng ({code:submit}), và chỉ cho ghi bảng của chính mình ({code:owner}).")
    with b.appendix("C", "Đoạn mã xác thực, chấm điểm và phân quyền"):
        b.code("auth", "Băm mật khẩu, cấp token và kiểm tra vai trò (rút gọn từ auth.py)", """def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def create_access_token(user_id: str, role: str) -> str:
    payload = {"sub": user_id, "role": role,
               "exp": datetime.now(timezone.utc) + timedelta(hours=24),
               "iat": datetime.now(timezone.utc)}
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def require_role(required_role: str):
    async def role_checker(current_user: dict = Depends(get_current_user)):
        if current_user["role"] != required_role:
            raise HTTPException(status_code=403,
                detail=f"Access denied. Required role: {required_role}")
        return current_user
    return role_checker""")
        b.code("lifespan", "Ràng buộc duy nhất khi khởi động (rút gọn từ db_setup.py)", """async def ensure_indexes(db):
    if await find_duplicate_submissions(db):
        raise RuntimeError("... Run: python backend/scripts/migrate_security.py --apply")
    for name in ("submissions", "attempts"):
        # xóa chỉ mục thường cũ cùng khóa (nếu có) rồi tạo chỉ mục duy nhất
        await db[name].create_index([("assignment_id", 1), ("student_id", 1)], unique=True)""")
        b.code("submit", "Chấm điểm phía máy chủ và chống nộp trùng (rút gọn từ submission_routes.py)", """@router.post("/api/submissions")
async def submit_quiz(submission: SubmissionCreate,          # chỉ gồm lựa chọn
                      current_user = Depends(require_role("student"))):
    ...  # 404 nếu không có bài, 403 nếu không được giao, 400 nếu chưa bắt đầu
    graded, correct, score = grade(questions, answers)
    doc = {..., "score": score, "time_spent_sec": now - started_at}
    try:
        await db["submissions"].insert_one(doc)
    except DuplicateKeyError:                                  # hai yêu cầu đồng thời
        raise HTTPException(status_code=409, detail="Already submitted")""")
        b.code("owner", "Chỉ cho phép ghi bảng của chính mình (rút gọn từ main.py)", """data = {k: v for k, v in board.items() if k in BOARD_FIELDS}   # bỏ owner_id
try:
    await boards_collection.update_one(
        {"_id": board_id, "owner_id": user["user_id"]}, {"$set": data}, upsert=True)
except DuplicateKeyError:     # id đã thuộc giáo viên khác
    raise HTTPException(status_code=403, detail="You do not own this board")""")
    testing(b)
    with b.appendix("B", "Giới hạn tần suất"):
        b.table("limits", "Giới hạn tần suất mặc định", ["Nhóm lời gọi", "Mỗi phút", "Mỗi ngày", "Tính theo"],
                [["Trợ lý giảng dạy", "10", "200", "giáo viên"], ["OCR / phân tích ảnh", "10", "100", "giáo viên"],
                 ["Proxy LLM", "20", "300", "giáo viên"], ["Video", "3", "20", "giáo viên"], ["PDF", "20", "300", "giáo viên"],
                 ["Nhận xét bài làm", "10", "100", "học sinh"], ["Đăng nhập", "10", "200", "IP và email"], ["Đăng ký", "5", "50", "IP"]],
                widths=[3.2, 1.4, 1.4, 2.2])
    # ---------------------------------------------------------- 4.3
    b.sec("Giao diện hệ thống")
    b.p("Các hình trong mục này và ở Phụ lục D là ảnh chụp giao diện thật của ứng dụng (thương hiệu hiển thị là BoardVision). Ảnh được chụp với dữ liệu mẫu (một bảng vật lý về Định luật II Newton) để lặp lại được; và một API giả lập; do đó các màn hình phụ thuộc AI, kể cả câu trả lời của trợ lý, hiển thị dữ liệu mẫu chứ không phải kết quả xử lý thực tế.")
    b.demo("Video trình diễn toàn bộ chức năng của hệ thống (giáo viên và học sinh) có tại:")
    b.sub("Giao diện đăng nhập và đăng ký")
    b.p("Trang đăng nhập gồm biểu mẫu email và mật khẩu, có liên kết sang trang đăng ký. Khi đăng ký, người dùng chọn vai trò giáo viên (kèm mã mời) hoặc học sinh; sau khi đăng nhập hệ thống chuyển tới trang chủ tương ứng với vai trò ({fig:ui_login}, {fig:ui_register}).")
    with b.appendix("D", "Đăng nhập và đăng ký"):
        b.fig("ui_login", "Giao diện đăng nhập", "ui_login.jpg", width=330)
        b.fig("ui_register", "Đăng ký giáo viên cần mã mời", "ui_register.jpg", width=330)
    b.sub("Giao diện giáo viên")
    b.p("Trang chủ giáo viên có hai nút chính **Upload Image** và **Upload Video** để bắt đầu số hóa, danh sách môn học để lọc và kho **Digitized Boards** gồm các bảng đã số hóa kèm thẻ môn học. Thanh điều hướng có bốn mục: Home, Assigned Lessons, Assign và Students. Mỗi bảng hiển thị kèm mã (#id) để phân biệt các bảng trùng tên. Kho bảng theo môn học ở {fig:ui_teacher_boards}.")
    b.fig("ui_teacher_home", "Trang chủ giáo viên: tải ảnh hoặc video để số hóa", "ui_teacher_home.jpg", width=400)
    with b.appendix("D", "Giao diện giáo viên"):
        b.fig("ui_teacher_boards", "Kho bảng đã số hóa theo môn học", "ui_teacher_boards.jpg", width=400)
    b.p("Mục **Assigned Lessons** hiển thị tổng quan: số bảng, số bài tập đã giao, số học sinh, số bài nộp, cùng danh sách bài tập gần đây và khu vực quản lý bài tập. Việc giao bài được thực hiện qua quy trình bốn bước: chọn bảng, sinh và chỉnh câu hỏi, chọn học sinh, xác nhận ({fig:ui_teacher_lessons}, {fig:ui_assign_new}, {fig:ui_leaderboard}).")
    with b.appendix("D", "Giao diện giáo viên"):
        b.fig("ui_teacher_lessons", "Tổng quan bài tập đã giao", "ui_teacher_lessons.jpg", width=400)
        b.fig("ui_assign_new", "Tạo bài tập mới (bước 1: chọn bảng nội dung)", "ui_assign_new.jpg", width=400)
        b.fig("ui_leaderboard", "Bảng xếp hạng của một bài tập", "ui_leaderboard.jpg", width=400)
    b.p("Trang **Students** cho giáo viên tạo lớp, xem mã lớp và xóa thành viên; học sinh nhập mã ở trang chủ để vào lớp. Trang này liệt kê học sinh theo lớp, cho phép lọc và tìm theo tên hoặc email; chọn một học sinh sẽ mở hồ sơ gồm số bài được giao, đã nộp, điểm trung bình và kết quả từng bài do chính giáo viên giao ({fig:ui_students}). Từ bảng xếp hạng, giáo viên bấm vào tên để mở thẳng hồ sơ này.")
    with b.appendix("D", "Giao diện giáo viên"):
        b.fig("ui_students", "Quản lý học sinh theo lớp và hồ sơ học sinh", "ui_students.jpg", width=400)
    b.sub("Giao diện trợ lý giảng dạy")
    b.p("Với tài khoản giáo viên, mọi trang có một nút chat nổi ở góc phải. Khung chat có lời chào, năm gợi ý nhanh (soạn đề, thống kê, so sánh hai bảng, quản lý học sinh, tư vấn ra câu hỏi), nút tạo phiên mới, xem lịch sử và phóng to khung. Câu trả lời hiển thị dạng Markdown với công thức KaTeX ({fig:ui_chat}).")
    with b.appendix("D", "Giao diện trợ lý giảng dạy"):
        b.fig("ui_chat", "Trợ lý giảng dạy: màn hình chào và gợi ý nhanh", "ui_chat.jpg", width=230)
    b.p("Trước khi ghi dữ liệu, trợ lý hiện thẻ xác nhận với đầy đủ thông tin và đề kèm đáp án; bài tập chỉ được tạo khi giáo viên bấm duyệt. Câu trả lời thống kê kèm biểu đồ dựng từ số liệu của máy chủ ({fig:ui_chat_stats}). Các phiên cũ được mở lại hoặc xóa trong mục lịch sử ({fig:ui_chat_history}).")
    b.fig("ui_chat_confirm", "Thẻ xác nhận trước khi tạo bài tập", "ui_chat_confirm.jpg", width=390)
    with b.appendix("D", "Giao diện trợ lý giảng dạy"):
        b.fig("ui_chat_stats", "Câu trả lời thống kê kèm biểu đồ phân bố điểm", "ui_chat_stats.jpg", width=390)
    with b.appendix("D", "Giao diện trợ lý giảng dạy"):
        b.fig("ui_chat_history", "Lịch sử các phiên trò chuyện", "ui_chat_history.jpg", width=330)
    b.sub("Giao diện học sinh")
    b.p("Trang chủ học sinh hiển thị số bài chờ làm, số bài đã hoàn thành và điểm trung bình, cùng danh sách bài tập kèm hạn nộp ({fig:ui_student_home}). Khi mở một bài tập, học sinh thấy ba tab: **Lesson** (nội dung bảng và tóm tắt), **Flashcards** (thẻ ghi nhớ, có nút Mastered và Need review) và **Quiz** (từng câu hỏi bốn lựa chọn; điểm và đáp án chỉ hiện sau khi nộp; xem {fig:ui_flash}, {fig:ui_quizq}).")
    with b.appendix("D", "Giao diện học sinh"):
        b.fig("ui_student_home", "Trang chủ học sinh: bài tập chờ làm và đã hoàn thành", "ui_student_home.jpg", width=400)
    with b.appendix("D", "Giao diện học sinh"):
        b.fig("ui_flash", "Ôn tập bằng flashcard", "ui_flash.jpg", width=400)
        b.fig("ui_quizq", "Làm bài trắc nghiệm (không hiện đúng/sai trước khi nộp)", "ui_quizq.jpg", width=400)
    b.fig("ui_quiz", "Kết quả do máy chủ chấm, hiển thị sau khi nộp", "ui_quiz.jpg", width=400)
    b.sub("Giao diện trên thiết bị di động")
    b.p("Bố cục co giãn theo kích thước màn hình nên có thể sử dụng trên điện thoại. {fig:ui_mobile} ở Phụ lục D cho thấy trang chủ, màn hình làm bài của học sinh và trợ lý giảng dạy của giáo viên trên khung hiển thị 390 × 844.")
    with b.appendix("D", "Giao diện trên thiết bị di động"):
        b.figrow("ui_mobile", "Giao diện trên điện thoại", ["ui_m_student.jpg", "ui_m_quiz.jpg", "ui_m_chat.jpg"],
                 ["Học sinh: trang chủ", "Học sinh: làm bài", "Giáo viên: trợ lý"], width=330)
    b.sec("Kết luận")
    b.p("Chương này đã trình bày môi trường, cấu hình, cách đóng gói bằng Docker (đã build và chạy thử trên CI) và cấu hình triển khai trên Railway (chưa triển khai lại), quy mô mã nguồn và các đoạn mã tiêu biểu, cùng giao diện của hệ thống cho giáo viên, học sinh và thiết bị di động.")


def conclusion(b):
    b.uchapter("Kết luận và hướng phát triển", "Kết luận và hướng phát triển")
    b.sec("Kết luận")
    b.p("Đồ án đã xây dựng hệ thống số hóa bảng trắng và quản lý học tập thông minh ứng dụng trí tuệ nhân tạo. Các kết quả đạt được gồm:")
    b.bullets([
        "Khảo sát bốn nhóm giải pháp hiện có (quét tài liệu, OCR công thức, ghi chú viết tay, LMS) và xác định các khoảng trống về video có người che bảng, chữ viết tay tiếng Việt, liên thông giữa số hóa và LMS, và trợ lý làm việc trên dữ liệu lớp học.",
        "Phân tích và thiết kế hệ thống với các mô hình UML (use case, hoạt động, lớp, tuần tự, trạng thái), kiến trúc năm tầng, hợp đồng API, cơ sở dữ liệu MongoDB gồm chín collection và giao diện cho hai vai trò.",
        "Cài đặt quy trình xử lý video: phân vùng người bằng YOLOv8-seg, lọc median có mặt nạ (cửa sổ 60 giây, cứ mỗi 2 giây lấy một mẫu) và truyền kết quả theo luồng SSE.",
        "Cài đặt quy trình số hóa hai bước có giáo viên rà soát (human-in-the-loop): bố cục bằng MinerU, khử trùng lặp bằng IoU, OCR chữ viết tay song song (tối đa 4 luồng) với chuỗi dự phòng, công thức sang LaTeX, bảng sang HTML, xuất PDF giữ bố cục.",
        "Tự động sinh flashcard, câu hỏi trắc nghiệm và nhận xét học tập bằng lược đồ JSON nghiêm ngặt; xây dựng LMS với giao bài, nộp bài một lần, bảng xếp hạng theo điểm và thời gian.",
        "Xây dựng trợ lý giảng dạy cho giáo viên trên đồ thị LangGraph: bảy kỹ năng, công cụ giới hạn theo quyền sở hữu và lớp học, ba lớp guardrail, xác nhận trước khi ghi, lưu lịch sử phiên và trang quản lý lớp, học sinh.",
        "Bổ sung giám sát vận hành cho trợ lý (trace lên Langfuse tự host, chưa chạy với máy chủ thật) và bộ đánh giá theo luật gồm 58 ca, hiện chạy đủ ở chế độ không gọi mô hình và thử 5 ca với mô hình thật.",
        "Bảo vệ ở backend: xác thực và phân quyền cho mọi API nghiệp vụ, giới hạn giáo viên trong học sinh của lớp mình, chấm điểm phía máy chủ, không lộ đáp án trước khi nộp, chỉ mục duy nhất cho bài nộp, giới hạn tần suất; có kiểm thử tự động.",
        "Xây dựng bộ kiểm thử tự động cho chức năng, chấm điểm và bảo mật, đạt toàn bộ ở lần chạy gần nhất (mục 4.3).",
        "Đóng gói bằng Dockerfile nhiều giai đoạn, khóa phiên bản thư viện, build và chạy thử tự động trên GitHub Actions, chuẩn bị cấu hình Railway (chưa triển khai lại sau các chỉnh sửa cuối); phép đo trên video bài giảng thật cho thấy median có mặt nạ vượt rõ một khung đơn.",
    ])
    b.p("**Hạn chế của đồ án:**", indent=False)
    b.bullets([
        "**Đánh giá trên dữ liệu thật còn hạn chế:** khôi phục bảng đã được đo trên 5 đoạn của 3 video bài giảng, dùng ảnh tham chiếu đã được nhóm kiểm tra và xác nhận đạt yêu cầu; nhận dạng chữ, công thức và sinh câu hỏi chỉ được đo trên 20 mục từ 3 ảnh bảng (chạy ba lần, 45 câu hỏi của bản đầu và 30 câu của bản cải tiến được chấm, đầu vào là nội dung đã rà soát lý tưởng, bản cải tiến đã được tinh chỉnh trên chính tập đo), với đáp án chuẩn chưa được giáo viên kiểm tra và người chấm là người thực hiện; CER/WER của OCR được đo thêm một lần trên 246 hộp chữ và công thức của bộ WhiteBoard với đáp án do trợ lý AI phiên âm; flashcard được chấm thủ công 15 thẻ; trợ lý giảng dạy mới chạy thử 5 ca với mô hình thật và bộ 105 ca kiểm thử thủ công chưa ghi nhận kết quả.",
        "**Nội dung viết hoặc xóa muộn trong cửa sổ:** trung vị loại nội dung xuất hiện dưới một nửa số khung nhìn thấy được; phương án đuôi ổn định có rủi ro khi phân vùng bỏ sót nên chưa bật.",
        "**Bảo mật còn lại:** token lưu ở localStorage có nguy cơ khi có lỗ hổng XSS; chưa có cơ chế thu hồi token và xác minh email; giới hạn tần suất nằm trong RAM của từng tiến trình; guardrail đầu vào dựa trên mẫu câu nên có thể bị né hoặc chặn nhầm.",
        "**Giới hạn của trợ lý giảng dạy:** mới chạy thử 5 ca với mô hình thật nên chưa có tỷ lệ chọn đúng công cụ; dấu hiệu nhận biết câu nối tiếp của bộ định tuyến là danh sách mẫu câu nên có thể sót; đề do trợ lý soạn chưa được đo chất lượng; chỉ kiểm tra số liệu ở mức số có xuất hiện trong kết quả công cụ.",
        "**Giới hạn của lớp học:** ai có mã lớp đều vào được, chưa có bước giáo viên duyệt hay đổi mã; bài giảng vẫn được công bố cho mọi học sinh, chưa giới hạn theo lớp.",
        "**Trạng thái trong bộ nhớ:** thẻ đang chờ xác nhận, hạn mức và bộ nhớ đệm phía client mất khi khởi động lại và không dùng chung giữa nhiều instance (lịch sử trò chuyện đã lưu ở MongoDB).",
        "**Phụ thuộc dịch vụ bên ngoài và tài nguyên:** chi phí, độ trễ và giới hạn tốc độ của OpenAI và Gemini; xử lý video bằng CPU chậm với video dài; CI mới build và chạy thử image, chưa chạy kiểm thử và chưa triển khai tự động.",
        "**Giả định về video:** camera cố định, mỗi điểm ảnh của bảng được nhìn thấy ở ít nhất một trong 30 mẫu của cửa sổ (người giảng không che cùng một vị trí suốt 60 giây); lấy mẫu thưa 2 giây làm giảm cơ hội này so với 1 giây; chưa xử lý camera di chuyển. Trong các video đã đo, hai trong năm video viết gần như liên tục nên không có đoạn ổn định để đánh giá.",
    ])
    b.bullets([
        "**Phạm vi kiểm thử:** bộ kiểm thử tự động (pytest) không gọi dịch vụ AI trả phí nên chưa gồm chất lượng OCR, sinh học liệu và câu trả lời của trợ lý (OCR và sinh câu hỏi chỉ được đo ba lần trên tập nhỏ bằng scripts/eval_ai.py; trợ lý chỉ được kiểm thử bằng mô hình giả); giao diện chưa có bộ kiểm thử tự động. Phiên bản sau chỉnh sửa chưa được triển khai lại lên đám mây. Kết quả %d/%d chỉ chứng minh các chức năng backend (tài khoản, phân quyền, chấm điểm, luồng xử lý) chạy đúng; nó **không** là bằng chứng về độ chính xác của OCR, bố cục, sinh câu hỏi hay trợ lý giảng dạy." % _test_counts(),
    ])
    b.p("**Hướng phát triển:**", indent=False)
    b.bullets([
        "Chuyển token sang cookie httpOnly kèm refresh token và cơ chế thu hồi; chuyển hạn mức sang Redis; chuyển việc sinh học liệu hoàn toàn về backend để bỏ proxy.",
        "Nâng bộ đáp án OCR từ 246 hộp do trợ lý AI phiên âm lên tập do giáo viên kiểm tra, đo mAP cho bố cục, chạy đủ bộ đánh giá với mô hình thật và bộ 105 ca thủ công, đo tỉ lệ định tuyến đúng, chất lượng đề, prompt injection cho trợ lý giảng dạy, bổ sung cơ chế gắn cờ kết quả OCR đáng ngờ và ghi lại vùng bị loại khi khử trùng lặp; quay video có đoạn bảng sạch để đo với ảnh chuẩn thật và so sánh với các phương pháp ước lượng nền khác.",
        "Tinh chỉnh hoặc thay thế OCR bằng mô hình cục bộ cho chữ viết tay tiếng Việt để giảm chi phí và phụ thuộc đám mây.",
        "Dùng hàng đợi công việc (Celery hoặc tương đương với Redis) và GPU cho video; chuyển điểm dừng chờ xác nhận và bộ nhớ đệm sang kho dùng chung để mở rộng ngang.",
        "Tách App.tsx thành các thành phần và hook nhỏ hơn; mở rộng kiểm thử, đưa pytest và triển khai tự động vào GitHub Actions.",
        "Cho giáo viên đổi mã lớp và duyệt thành viên, giới hạn bài giảng theo lớp; bổ sung trợ lý ôn tập cho học sinh có giới hạn theo quyền xem và không lộ đáp án.",
        "Mở rộng chức năng: chấm bài tự luận bằng AI, thống kê học tập theo từng học sinh, ôn tập lặp lại ngắt quãng theo lịch, hỗ trợ đa ngôn ngữ.",
    ])
