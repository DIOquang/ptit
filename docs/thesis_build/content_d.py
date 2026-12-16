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
    b.p("Bộ kiểm thử tự động (thư mục backend/tests, chạy bằng pytest) khởi động một máy chủ MongoDB tạm, gọi API thật của ứng dụng và không gọi dịch vụ AI trả phí, nên kết quả đạt chỉ chứng tỏ chức năng phần mềm hoạt động đúng, **không** phải bằng chứng về độ chính xác của mô hình AI. Lần chạy ngày %s: %d/%d kiểm thử đạt. Các bảng dưới đây liệt kê những ca có mã; cột kết quả được lấy trực tiếp từ tệp do pytest ghi ra. Một ca có thể gồm nhiều phép kiểm tra, và các kiểm thử đơn vị của bộ chấm điểm, bộ gộp khung và script đánh giá không được liệt kê riêng." % (day, passed, data["total_tests"]))
    b.sub("Kiểm thử chức năng")
    b.p("{tab:t_func} kiểm tra các chức năng tài khoản (TK), bảng, PDF và video (BG), bài giảng và bài tập (BT). Ca BG04 dùng video tổng hợp ngắn không có người, chỉ xác nhận quy trình chạy thông suốt; chất lượng khôi phục được đánh giá riêng ở Chương 3.")
    table("t_func", "Ca kiểm thử chức năng", ["TK", "BG", "BT"])
    b.p("Ngoài ra, nhóm chạy luồng đăng ký, làm bài và nộp bài trên trình duyệt không giao diện (headless Chrome) với backend thật: biểu mẫu giáo viên có ô mã mời, giáo viên thấy bảng của mình, đáp án không xuất hiện trước khi nộp, điểm do máy chủ chấm hiển thị đúng và còn nguyên sau khi tải lại trang.")
    b.sub("Kiểm thử tính chính xác của việc chấm điểm")
    b.p("Điểm là tỉ lệ phần trăm số câu đúng trên tổng số câu, làm tròn đến số nguyên (0,5 làm tròn lên). {tab:t_grade} gồm các trường hợp biên của công thức (CD01–CD07), dữ liệu bài làm không hợp lệ (CD08–CD09), các cách client có thể can thiệp vào kết quả (CD10–CD13) và thứ tự bảng xếp hạng (CD14).")
    table("t_grade", "Ca kiểm thử chấm điểm trắc nghiệm", ["CD"])
    b.sub("Kiểm thử bảo mật")
    table("t_security", "Ca kiểm thử bảo mật", ["BM"])
    b.sub("Phạm vi chưa kiểm thử")
    b.p("Các chức năng phụ thuộc mô hình bên ngoài chưa có trong bộ kiểm thử trên nên không được ghi là đạt ({tab:t_untested}).")
    b.table("t_untested", "Chức năng chưa được kiểm thử tự động", ["Chức năng", "Lý do", "Cách đánh giá dự kiến"],
            [["Phân tích bố cục và OCR", "Cần MinerU và gọi mô hình thị giác", "scripts/eval_ai.py, người chấm"],
             ["Sinh flashcard, câu hỏi; nhận xét bài làm", "Gọi mô hình ngôn ngữ trả phí", "scripts/eval_ai.py, người chấm"],
             ["Câu trả lời của chatbot", "Gọi mô hình và cần Atlas Vector Search", "scripts/eval_ai.py; phân quyền công cụ đã kiểm tra ở BM08"],
             ["Khôi phục bảng trên video thật", "Đã đo trên 3/5 video bài giảng với ảnh tham chiếu đã được nhóm kiểm tra", "scripts/eval_videos_longref.py; quay thêm video có đoạn bảng sạch để dùng eval_videos.py"],
             ["Bản Docker và triển khai Railway", "Máy phát triển không có Docker; chưa build image và chưa triển khai lại sau chỉnh sửa", "Build image, triển khai và chạy lại luồng chính (mục 4.1)"]],
            widths=[3.0, 2.8, 3.2], fs=9)
    b.sub("Giới hạn tần suất")


def ch4(b):
    b.chapter("Cài đặt hệ thống và giao diện", "Cài đặt hệ thống và giao diện")
    b.sec("Cài đặt hệ thống")
    b.sub("Môi trường và cấu hình triển khai")
    b.p("Hệ thống yêu cầu Node.js 18 trở lên cho phần giao diện, Python 3.10 trở lên cho backend và một cơ sở dữ liệu MongoDB (cục bộ hoặc Atlas; Atlas cần thiết nếu dùng chatbot vì cần Vector Search). Mã nguồn đặt trong thư mục smart-whiteboard-digitizer gồm hai phần: giao diện ở thư mục src và backend ở thư mục backend. Cấu hình bí mật và tham số được đọc từ biến môi trường (tệp .env); {tab:env} liệt kê các biến chính.")
    b.table("env", "Các biến môi trường chính", ["Biến", "Ví dụ / mặc định", "Ý nghĩa"],
            [["OPENAI_API_KEY", "sk-...", "Khóa OpenAI cho tác tử, embedding, OCR và proxy."],
             ["MONGODB_URI, DATABASE_NAME", "mongodb+srv://..., whiteboard_digitizer", "Chuỗi kết nối và tên cơ sở dữ liệu."],
             ["GEMINI_API_KEYS", "key1,key2,key3", "Các khóa Gemini xoay vòng cho OCR dự phòng."],
             ["AGENT_MODEL", "gpt-4o", "Mô hình của tác tử hỏi đáp."],
             ["EMBEDDING_MODEL", "text-embedding-3-small", "Mô hình nhúng văn bản."],
             ["VECTOR_INDEX_NAME", "vector_index", "Tên chỉ mục Atlas Vector Search."],
             ["JWT_SECRET", "chuỗi ngẫu nhiên ≥ 32 ký tự", "Khóa ký JWT; thiếu thì sinh tạm khi chạy, yếu thì từ chối chạy."],
             ["TEACHER_INVITE_CODE", "(bí mật)", "Mã mời đăng ký giáo viên; để trống là khóa đăng ký giáo viên."],
             ["ALLOWED_ORIGINS, TRUST_PROXY_HEADERS", "http://localhost:3000, 1", "Nguồn CORS; tin IP do reverse proxy cung cấp."],
             ["WINDOW_SECONDS, SAMPLE_INTERVAL_SECONDS, MEDIAN_MAX_FRAMES, MEDIAN_TAIL_SAMPLES", "60, 2, 30, 0", "Độ dài cửa sổ (giây), nhịp lấy mẫu (giây), trần số khung median, chế độ đuôi ổn định."],
             ["TORCH_THREADS, OMP_NUM_THREADS", "2", "Giới hạn số luồng tính toán."],
             ["MAX_FRAME_DIM, STREAM_JPEG_QUALITY, OUTPUT_JPEG_QUALITY", "1280, 70, 85", "Tham số xử lý video."],
             ["PORT, HOST, WEB_CONCURRENCY", "8000, 0.0.0.0, 1", "Cấu hình chạy máy chủ."]],
            widths=[3.0, 2.8, 3.2], fs=9)
    b.p("Chạy ở môi trường phát triển: cài thư viện (pip install -r requirements.txt, npm install) rồi chạy npm run dev để khởi động đồng thời giao diện (cổng 3000) và backend (cổng 8000). Vite chuyển tiếp mọi đường dẫn /api, gồm cả /api/openai, tới backend; khóa API không xuất hiện trong mã giao diện. Dữ liệu cũ cần chạy scripts/migrate_security.py một lần để gán chủ sở hữu bảng và xử lý bài nộp trùng.")
    b.p("Để đóng gói, nhóm dùng Dockerfile nhiều giai đoạn ({code:docker}). Giai đoạn đầu build giao diện bằng Node 20; giai đoạn sau dựa trên python:3.10-slim, cài PyTorch bản CPU, cài các thư viện backend, sao chép bản build vào backend/dist và tải sẵn trọng số YOLOv8-seg. Railway build bằng Dockerfile, kiểm tra sức khỏe tại /api/health với thời gian chờ 300 giây và tự khởi động lại khi lỗi tối đa 10 lần.")
    b.p("**Mức độ đã kiểm chứng của phần đóng gói.** Sau các chỉnh sửa cuối, nhóm kiểm tra lại được các thành phần sau trên máy phát triển, không dùng Docker: build giao diện bằng npm run build thành công; bộ pytest 95/95 đạt; backend khởi động, kết nối MongoDB, tạo chỉ mục, trả về trạng thái healthy tại /api/health và phục vụ bản build giao diện tại đường dẫn gốc. **Chưa kiểm chứng:** build image từ Dockerfile (máy phát triển không có Docker) và triển khai lại lên Railway sau các chỉnh sửa; cấu hình này chỉ được suy ra là chạy được từ các lần triển khai trước trong lịch sử commit. Ngoài ra requirements.txt chưa ghim phiên bản MinerU, nên image build mới có thể lấy bản khác với bản đã chạy thử. Vì vậy đồ án **không tuyên bố** sản phẩm đã triển khai hoàn chỉnh trên môi trường đám mây ở trạng thái hiện tại; Dockerfile và railway.json là cấu hình đã chuẩn bị, cần build và chạy lại luồng chính (đăng nhập, số hóa ảnh, xử lý video, bài tập) trước khi công bố.")
    b.code("docker", "Rút gọn Dockerfile nhiều giai đoạn", """# STAGE 1: build frontend
FROM node:20-alpine AS frontend-builder
WORKDIR /app
COPY package*.json ./
RUN npm ci --prefer-offline
COPY . .
RUN npm run build

# STAGE 2: backend + bản build frontend
FROM python:3.10-slim AS final
RUN pip install --no-cache-dir torch torchvision \\
    --extra-index-url https://download.pytorch.org/whl/cpu
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ ./backend/
COPY --from=frontend-builder /app/dist ./backend/dist
ENV TORCH_THREADS=2 OMP_NUM_THREADS=2 WEB_CONCURRENCY=1 PORT=8000""")
    b.sec("Triển khai code")
    b.p("Phần này tóm tắt quy mô mã nguồn và trình bày một số đoạn mã tiêu biểu. {tab:loc} thống kê số tệp và số dòng mã (Python, TypeScript, TSX) của từng nhóm module, được đếm trực tiếp từ kho mã.")
    groups = [
        ("Giao diện: trang (pages)", ["src/pages"]),
        ("Giao diện: thành phần (components)", ["src/components"]),
        ("Giao diện: App.tsx, main.tsx, types.ts", ["src/App.tsx", "src/main.tsx", "src/types.ts", "src/vite-env.d.ts"]),
        ("Giao diện: contexts, services, lib", ["src/contexts", "src/services", "src/lib"]),
        ("Backend: main.py, xác thực, chấm điểm", ["backend/main.py", "backend/auth.py", "backend/security.py", "backend/grading.py", "backend/db_setup.py"]),
        ("Backend: routes", ["backend/routes"]),
        ("Backend: dịch vụ AI (video, MinerU, PDF)", ["backend/video_service.py", "backend/temporal.py", "backend/mineru_service.py", "backend/pdf_generator.py"]),
        ("Backend: tác tử hỏi đáp (agent)", ["backend/agent"]),
        ("Backend: scripts và tiện ích", ["backend/scripts", "backend/seed_users.py", "backend/download_models.py"]),
        ("Backend: kiểm thử tự động", ["backend/tests"]),
    ]
    rows, tf, tl = [], 0, 0
    for name, parts in groups:
        f, l = _loc(parts)
        tf += f
        tl += l
        rows.append([name, str(f), "{:,}".format(l).replace(",", ".")])
    rows.append(["**Tổng cộng**", "**%d**" % tf, "**%s**" % "{:,}".format(tl).replace(",", ".")])
    b.table("loc", "Thống kê mã nguồn theo nhóm module", ["Nhóm module", "Số tệp", "Số dòng"], rows, widths=[5.0, 1.2, 1.4])
    b.p("Tệp lớn nhất là App.tsx (khoảng %s dòng) điều phối toàn bộ workspace số hóa; trong phần backend là mineru_service.py (khoảng %s dòng)." % tuple("{:,}".format(_loc([f])[1]).replace(",", ".") for f in ("src/App.tsx", "backend/mineru_service.py")) + " Các đoạn mã dưới đây minh họa các quyết định thiết kế quan trọng.")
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
    b.table("limits", "Giới hạn tần suất mặc định", ["Nhóm lời gọi", "Mỗi phút", "Mỗi ngày", "Tính theo"],
            [["Chatbot", "10", "200", "người dùng"], ["OCR / phân tích ảnh", "10", "100", "giáo viên"],
             ["Proxy LLM", "20", "300", "giáo viên"], ["Video", "3", "20", "giáo viên"], ["PDF", "20", "300", "giáo viên"],
             ["Nhận xét bài làm", "10", "100", "học sinh"], ["Đăng nhập", "10", "200", "IP và email"], ["Đăng ký", "5", "50", "IP"]],
            widths=[3.2, 1.4, 1.4, 2.2])

    # ---------------------------------------------------------- 4.3
    b.sec("Giao diện hệ thống")
    b.p("Các hình dưới đây là ảnh chụp giao diện thật của ứng dụng (thương hiệu hiển thị là BoardVision). Ảnh được chụp với dữ liệu mẫu (một bảng vật lý về Định luật II Newton) để lặp lại được; do đó các màn hình phụ thuộc AI hiển thị dữ liệu mẫu chứ không phải kết quả xử lý thực tế.")
    b.demo("Video trình diễn toàn bộ chức năng của hệ thống (giáo viên và học sinh) có tại:")
    b.sub("Giao diện đăng nhập và đăng ký")
    b.p("Trang đăng nhập gồm biểu mẫu email và mật khẩu, có liên kết sang trang đăng ký. Khi đăng ký, người dùng chọn vai trò giáo viên (kèm mã mời) hoặc học sinh; sau khi đăng nhập hệ thống chuyển tới trang chủ tương ứng với vai trò.")
    b.fig("ui_login", "Giao diện đăng nhập", "ui_login.jpg", width=330)
    b.sub("Giao diện giáo viên")
    b.p("Trang chủ giáo viên có hai nút chính **Upload Image** và **Upload Video** để bắt đầu số hóa, danh sách môn học để lọc và kho **Digitized Boards** gồm các bảng đã số hóa kèm thẻ môn học. Thanh điều hướng có ba mục: Home, Assigned Lessons và Assign.")
    b.fig("ui_teacher_home", "Trang chủ giáo viên: tải ảnh hoặc video để số hóa", "ui_teacher_home.jpg", width=400)
    b.fig("ui_teacher_boards", "Kho bảng đã số hóa theo môn học", "ui_teacher_boards.jpg", width=400)
    b.p("Mục **Assigned Lessons** hiển thị tổng quan: số bảng, số bài tập đã giao, số học sinh, số bài nộp, cùng danh sách bài tập gần đây và khu vực quản lý bài tập. Việc giao bài được thực hiện qua quy trình bốn bước: chọn bảng, sinh và chỉnh câu hỏi, chọn học sinh, xác nhận.")
    b.fig("ui_teacher_lessons", "Tổng quan bài tập đã giao", "ui_teacher_lessons.jpg", width=400)
    b.fig("ui_assign_new", "Tạo bài tập mới (bước 1: chọn bảng nội dung)", "ui_assign_new.jpg", width=400)
    b.fig("ui_leaderboard", "Bảng xếp hạng của một bài tập", "ui_leaderboard.jpg", width=400)
    b.sub("Giao diện học sinh")
    b.p("Trang chủ học sinh hiển thị số bài chờ làm, số bài đã hoàn thành và điểm trung bình, cùng danh sách bài tập kèm hạn nộp. Khi mở một bài tập, học sinh thấy ba tab: **Lesson** (nội dung bảng và tóm tắt), **Flashcards** (thẻ ghi nhớ, có nút Mastered và Need review) và **Quiz** (từng câu hỏi bốn lựa chọn; điểm và đáp án chỉ hiện sau khi nộp).")
    b.fig("ui_student_home", "Trang chủ học sinh: bài tập chờ làm và đã hoàn thành", "ui_student_home.jpg", width=400)
    b.fig("ui_flash", "Ôn tập bằng flashcard", "ui_flash.jpg", width=400)
    b.fig("ui_quizq", "Làm bài trắc nghiệm (không hiện đúng/sai trước khi nộp)", "ui_quizq.jpg", width=400)
    b.fig("ui_quiz", "Kết quả do máy chủ chấm, hiển thị sau khi nộp", "ui_quiz.jpg", width=400)
    b.fig("ui_register", "Đăng ký giáo viên cần mã mời", "ui_register.jpg", width=330)
    b.p("Ở mọi trang, một nút chat nổi ở góc phải mở trợ lý học tập. Giao diện chat có lời chào, ba gợi ý nhanh (Find lesson, Create quiz, Explain), ô nhập tự giãn và hiển thị câu trả lời dạng Markdown với công thức KaTeX.")
    b.fig("ui_chat", "Trợ lý học tập (chatbot) trên trang học sinh", "ui_chat.jpg", width=400)
    b.sub("Giao diện trên thiết bị di động")
    b.p("Bố cục co giãn theo kích thước màn hình nên học sinh có thể sử dụng trên điện thoại. {fig:ui_mobile} cho thấy trang chủ, màn hình làm bài và trợ lý học tập trên khung hiển thị 390 × 844.")
    b.figrow("ui_mobile", "Giao diện học sinh trên điện thoại", ["ui_m_student.jpg", "ui_m_quiz.jpg", "ui_m_chat.jpg"],
             ["Trang chủ", "Làm bài", "Chatbot"], width=330)
    b.sec("Kết luận")
    b.p("Chương này đã trình bày môi trường, cấu hình và quy trình triển khai bằng Docker trên Railway, quy mô mã nguồn và các đoạn mã tiêu biểu, cùng giao diện của hệ thống cho giáo viên, học sinh và thiết bị di động.")


def conclusion(b):
    b.uchapter("Kết luận và hướng phát triển", "Kết luận và hướng phát triển")
    b.sec("Kết luận")
    b.p("Đồ án đã xây dựng hệ thống số hóa bảng trắng và quản lý học tập thông minh ứng dụng trí tuệ nhân tạo. Các kết quả đạt được gồm:")
    b.bullets([
        "Khảo sát bốn nhóm giải pháp hiện có (quét tài liệu, OCR công thức, ghi chú viết tay, LMS) và xác định các khoảng trống về video có người che bảng, chữ viết tay tiếng Việt, liên thông giữa số hóa và LMS, và trợ lý bám sát nội dung lớp học.",
        "Phân tích và thiết kế hệ thống với các mô hình UML (use case, hoạt động, lớp, tuần tự, trạng thái), kiến trúc năm tầng, hợp đồng API, cơ sở dữ liệu MongoDB gồm sáu collection và giao diện cho hai vai trò.",
        "Cài đặt quy trình xử lý video: phân vùng người bằng YOLOv8-seg, lọc median có mặt nạ (cửa sổ 60 giây, cứ mỗi 2 giây lấy một mẫu) và truyền kết quả theo luồng SSE.",
        "Cài đặt quy trình số hóa hai bước có giáo viên rà soát (human-in-the-loop): bố cục bằng MinerU, khử trùng lặp bằng IoU, OCR chữ viết tay song song (tối đa 4 luồng) với chuỗi dự phòng, công thức sang LaTeX, bảng sang HTML, xuất PDF giữ bố cục.",
        "Tự động sinh flashcard, câu hỏi trắc nghiệm và nhận xét học tập bằng lược đồ JSON nghiêm ngặt; xây dựng LMS với giao bài, nộp bài một lần, bảng xếp hạng theo điểm và thời gian.",
        "Xây dựng chatbot RAG dùng LangChain Agent với ba công cụ và Atlas Vector Search, embedding sinh ở nền khi lưu bảng.",
        "Bảo vệ ở backend: xác thực và phân quyền cho mọi API nghiệp vụ, chấm điểm phía máy chủ, không lộ đáp án trước khi nộp, chỉ mục duy nhất cho bài nộp, giới hạn tần suất; có kiểm thử tự động.",
        "Xây dựng bộ kiểm thử tự động cho chức năng, chấm điểm và bảo mật, đạt toàn bộ ở lần chạy gần nhất (mục 4.3).",
        "Chuẩn bị Dockerfile nhiều giai đoạn và cấu hình triển khai trên Railway (chưa build lại và triển khai lại sau các chỉnh sửa cuối); phép đo trên video bài giảng thật cho thấy median có mặt nạ vượt rõ một khung đơn.",
    ])
    b.p("**Hạn chế của đồ án:**", indent=False)
    b.bullets([
        "**Đánh giá trên dữ liệu thật còn hạn chế:** khôi phục bảng đã được đo trên 5 đoạn của 3 video bài giảng, dùng ảnh tham chiếu đã được nhóm kiểm tra và xác nhận đạt yêu cầu; nhận dạng chữ, công thức và sinh câu hỏi chỉ được đo trên 20 mục từ 3 ảnh bảng (chạy ba lần, 45 câu hỏi của bản đầu và 30 câu của bản cải tiến được chấm, đầu vào là nội dung đã rà soát lý tưởng, bản cải tiến đã được tinh chỉnh trên chính tập đo), với đáp án chuẩn chưa được giáo viên kiểm tra và người chấm là người thực hiện; CER/WER của OCR được đo thêm một lần trên 246 hộp chữ và công thức của bộ WhiteBoard với đáp án do trợ lý AI phiên âm; flashcard được chấm thủ công 15 thẻ; chatbot và RAG (Recall@k, MRR, prompt injection) chưa được đo.",
        "**Nội dung viết hoặc xóa muộn trong cửa sổ:** trung vị loại nội dung xuất hiện dưới một nửa số khung nhìn thấy được; phương án đuôi ổn định có rủi ro khi phân vùng bỏ sót nên chưa bật.",
        "**Bảo mật còn lại:** token lưu ở localStorage có nguy cơ khi có lỗ hổng XSS; chưa có cơ chế thu hồi token và xác minh email; giới hạn tần suất nằm trong RAM của từng tiến trình; chatbot vẫn có thể tự giải một câu hỏi nếu học sinh dán đề vào.",
        "**Trạng thái trong bộ nhớ:** lịch sử chatbot, hạn mức và bộ nhớ đệm phía client mất khi khởi động lại và không dùng chung giữa nhiều instance.",
        "**Phụ thuộc dịch vụ bên ngoài và tài nguyên:** chi phí, độ trễ và giới hạn tốc độ của OpenAI và Gemini; xử lý video bằng CPU chậm với video dài; chưa có quy trình CI/CD.",
        "**Giả định về video:** camera cố định, mỗi điểm ảnh của bảng được nhìn thấy ở ít nhất một trong 30 mẫu của cửa sổ (người giảng không che cùng một vị trí suốt 60 giây); lấy mẫu thưa 2 giây làm giảm cơ hội này so với 1 giây; chưa xử lý camera di chuyển. Trong các video đã đo, hai trong năm video viết gần như liên tục nên không có đoạn ổn định để đánh giá.",
    ])
    b.bullets([
        "**Phạm vi kiểm thử:** bộ kiểm thử tự động (pytest) không gọi dịch vụ AI trả phí nên chưa gồm OCR, sinh học liệu và câu trả lời của chatbot (OCR và sinh câu hỏi chỉ được đo ba lần trên tập nhỏ bằng scripts/eval_ai.py; chatbot chưa đo); giao diện chưa có bộ kiểm thử tự động. Phiên bản sau chỉnh sửa mới được kiểm thử trên máy phát triển, chưa build lại Docker và triển khai lại. Kết quả 95/95 chỉ chứng minh các chức năng backend (tài khoản, phân quyền, chấm điểm, luồng xử lý) chạy đúng; nó **không** là bằng chứng về độ chính xác của OCR, bố cục, sinh câu hỏi hay chatbot, vốn được đánh giá riêng ở mục 3.4 với những giới hạn đã nêu.",
    ])
    b.p("**Hướng phát triển:**", indent=False)
    b.bullets([
        "Chuyển token sang cookie httpOnly kèm refresh token và cơ chế thu hồi; chuyển hạn mức sang Redis; chuyển việc sinh học liệu hoàn toàn về backend để bỏ proxy.",
        "Nâng bộ đáp án OCR từ 246 hộp do trợ lý AI phiên âm lên tập do giáo viên kiểm tra, đo mAP cho bố cục, đo Recall@k, MRR và prompt injection cho chatbot, bổ sung cơ chế gắn cờ kết quả OCR đáng ngờ và ghi lại vùng bị loại khi khử trùng lặp; quay video có đoạn bảng sạch để đo với ảnh chuẩn thật và so sánh với các phương pháp ước lượng nền khác.",
        "Tinh chỉnh hoặc thay thế OCR bằng mô hình cục bộ cho chữ viết tay tiếng Việt để giảm chi phí và phụ thuộc đám mây.",
        "Dùng hàng đợi công việc (Celery hoặc tương đương với Redis) và GPU cho video; chuyển lịch sử chatbot và bộ nhớ đệm sang kho dùng chung để mở rộng ngang.",
        "Tách App.tsx thành các thành phần và hook nhỏ hơn; mở rộng kiểm thử và thêm CI/CD với GitHub Actions.",
        "Mở rộng chức năng: chấm bài tự luận bằng AI, thống kê học tập theo từng học sinh, ôn tập lặp lại ngắt quãng theo lịch, hỗ trợ đa ngôn ngữ.",
    ])
