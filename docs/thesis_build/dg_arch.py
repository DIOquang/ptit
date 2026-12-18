# -*- coding: utf-8 -*-
"""Sơ đồ kiến trúc, triển khai, CSDL, pipeline AI và biểu đồ thực nghiệm."""
import json
import os
from dg_core import *

DIMS = {}
HERE = os.path.dirname(os.path.abspath(__file__))


def dim(name, w, h):
    def deco(fn):
        DIMS[name] = (w, h)
        return fn
    return deco


def pkg(c, x, y, w, h, title, items=(), fill=FILL_BOX, fs=7):
    """Gói UML: tab nhỏ + thân; (x, y) góc trái-dưới."""
    c.saveState()
    c.setLineWidth(0.8)
    c.setFillColor(fill)
    c.rect(x, y, w, h, stroke=1, fill=1)
    c.rect(x, y + h, min(w * 0.55, tw(title, FB, 7.6) + 14), 12, stroke=1, fill=1)
    c.restoreState()
    txt(c, x + 5, y + h + 3.5, title, fs=7.6, font=FB, anchor="l")
    yy = y + h - 11
    for it in items:
        txt(c, x + 6, yy, it, fs=fs, anchor="l")
        yy -= fs * 1.5


def node3d(c, x, y, w, h, title, stereo=None, fill=FILL_BOX):
    d = 7
    c.saveState()
    c.setLineWidth(0.8)
    c.setFillColor(fill)
    c.rect(x, y, w, h, stroke=1, fill=1)
    p = c.beginPath()
    p.moveTo(x, y + h)
    p.lineTo(x + d, y + h + d)
    p.lineTo(x + w + d, y + h + d)
    p.lineTo(x + w + d, y + d)
    p.lineTo(x + w, y)
    c.drawPath(p, stroke=1, fill=0)
    c.line(x + w, y + h, x + w + d, y + h + d)
    c.restoreState()
    if stereo:
        txt(c, x + w / 2, y + h - 10, "«%s»" % stereo, fs=6.6, font=FI)
        txt(c, x + w / 2, y + h - 21, title, fs=8, font=FB)
    else:
        txt(c, x + w / 2, y + h - 12, title, fs=8, font=FB)


# ================================================================ kiến trúc phân tầng
@dim("arch_layers", 460, 372)
def arch_layers(c, dw, dh):
    layers = [
        ("Tầng giao diện (Presentation)", "React 19 · Vite · TypeScript · Tailwind CSS", FILL_UC,
         ["Teacher\nDashboard", "Student\nDashboard", "Quiz &\nLeaderboard", "ChatBot\nwidget", "Video\nUploader"]),
        ("Tầng dịch vụ phía khách (Client Services)", "React Context · REST client · SSE · IndexedDB", FILL_A,
         ["AuthContext", "BoardContext", "api.ts\n(cache 5 phút)", "videoProcessor.ts\n(SSE)", "gemini.ts\n(LLM client)"]),
        ("Tầng API & nghiệp vụ (FastAPI)", "Routers · JWT/RBAC · quyền sở hữu · hạn mức", FILL_B,
         ["auth_routes", "lecture_routes\nassignment_routes", "submission_\nroutes", "agent_routes", "main.py\nboards · video · OCR · PDF"]),
        ("Tầng AI & xử lý (AI Services)", "YOLOv8-seg · MinerU · ReportLab · LangGraph", FILL_D,
         ["video_service\nYOLOv8 + median", "mineru_service\nlayout · OCR", "pdf_generator\nReportLab", "agent/\nLangGraph · tools", "guardrails\nrubric · stats"]),
        ("Tầng dữ liệu & dịch vụ ngoài", "MongoDB Atlas · OpenAI API · Gemini API", FILL_C,
         ["MongoDB Atlas\n(Motor)", "OpenAI\ngpt-4o-mini", "OpenAI\ngpt-4o-mini", "Gemini\n(OCR dự phòng)"]),
    ]
    lh, gap = 64, 8
    y = dh - 6
    for title, sub, fill, boxes in layers:
        y0 = y - lh
        c.saveState()
        c.setFillColor(fill)
        c.setLineWidth(0.9)
        c.rect(6, y0, dw - 12, lh, stroke=1, fill=1)
        c.restoreState()
        txt(c, 12, y - 11, title, fs=8, font=FB, anchor="l")
        txt(c, dw - 12, y - 11, sub, fs=6.8, font=FI, anchor="r")
        n = len(boxes)
        bw = (dw - 12 - 12 - (n - 1) * 6) / n
        for i, b in enumerate(boxes):
            rbox(c, 12 + i * (bw + 6), y0 + 6, bw, lh - 24, b, fs=6.8, fill=colors.white, r=3)
        y = y0 - gap
        if layers[-1][0] != title:
            arrow(c, [(dw / 2, y0), (dw / 2, y + 1)], head="open", lw=1.1)
            arrow(c, [(dw / 2, y + 1), (dw / 2, y0)], head="open", lw=1.1)


# ================================================================ gói (package)
@dim("pkg_frontend", 460, 300)
def pkg_frontend(c, dw, dh):
    txt(c, 12, dh - 12, "smart-whiteboard-digitizer / src", fs=8.4, font=FB, anchor="l")
    pkg(c, 10, 168, 200, 100, "pages", ["LoginPage · RegisterPage", "TeacherDashboard · StudentDashboard", "CreateLecture · CreateAssignment", "TeacherAssignmentsList · StudentsPage", "AssignmentView · LeaderboardPage"], fill=FILL_UC)
    pkg(c, 250, 168, 200, 100, "components", ["Layout · Navbar · Footer", "ProtectedRoute", "ChatBot · ChatChart · VideoUploader", "HeroHeader · SubjectCategories", "AutoFitBox · Balloons · ui/"], fill=FILL_A)
    pkg(c, 10, 70, 130, 70, "contexts", ["AuthContext", "BoardContext"], fill=FILL_B)
    pkg(c, 165, 70, 130, 70, "services", ["api.ts (5 nhóm API)"], fill=FILL_B)
    pkg(c, 320, 70, 130, 70, "lib", ["http.ts · gemini.ts", "videoProcessor.ts", "chatMarkdown · mathText", "utils.ts (cn)"], fill=FILL_D)
    pkg(c, 10, 8, 130, 38, "types.ts", ["Data contracts"], fill=FILL_G)
    pkg(c, 165, 8, 130, 38, "App.tsx", ["Workspace số hóa"], fill=FILL_G)
    pkg(c, 320, 8, 130, 38, "main.tsx", ["Router + Provider"], fill=FILL_G)
    dd = (3, 2)
    arrow(c, [(210, 218), (250, 218)], dash=dd)
    arrow(c, [(60, 168), (60, 140)], dash=dd)
    arrow(c, [(300, 168), (300, 150), (230, 150), (230, 140)], dash=dd)
    arrow(c, [(140, 105), (165, 105)], dash=dd)
    arrow(c, [(380, 168), (380, 140)], dash=dd)
    arrow(c, [(230, 70), (230, 46)], dash=dd)
    arrow(c, [(75, 70), (75, 46)], dash=dd)
    txt(c, 230, 52, "", fs=6)
    txt(c, dw - 6, dh - 12, "(nét đứt: quan hệ import)", fs=6.4, font=FI, anchor="r")


@dim("pkg_backend", 460, 300)
def pkg_backend(c, dw, dh):
    txt(c, 12, dh - 12, "smart-whiteboard-digitizer / backend", fs=8.4, font=FB, anchor="l")
    pkg(c, 10, 170, 135, 100, "main.py", ["FastAPI app + lifespan", "Board CRUD", "/api/video/process", "/api/mineru/analyze", "/api/generate-pdf", "/api/openai/* (proxy)"], fill=FILL_G)
    pkg(c, 165, 170, 135, 100, "routes", ["auth_routes", "lecture_routes", "assignment_routes", "submission_routes", "agent_routes"], fill=FILL_B)
    pkg(c, 320, 170, 130, 100, "agent", ["graph · agent · prompts", "tools · guardrails", "quiz_rubric · stats", "board_compare · sync", "sessions"], fill=FILL_D)
    pkg(c, 10, 66, 135, 70, "services", ["video_service · temporal", "mineru_service", "pdf_generator"], fill=FILL_UC)
    pkg(c, 165, 66, 135, 70, "bảo mật & nghiệp vụ", ["auth · security", "grading · db_setup", "assignment_service", "student_service"], fill=FILL_A)
    pkg(c, 320, 66, 130, 70, "scripts", ["seed_users.py", "migrate_security.py", "eval_videos · eval_ai"], fill=FILL_G)
    pkg(c, 10, 6, 440, 34, "Hạ tầng", ["MongoDB Atlas (Motor)  ·  OpenAI API  ·  Gemini API  ·  trọng số YOLOv8 / MinerU"], fill=FILL_C)
    dd = (3, 2)
    arrow(c, [(145, 235), (165, 235)], dash=dd)
    arrow(c, [(75, 170), (75, 136)], dash=dd)
    arrow(c, [(282, 170), (282, 136)], dash=dd)
    arrow(c, [(300, 235), (320, 235)], dash=dd)
    arrow(c, [(75, 66), (75, 40)], dash=dd)
    arrow(c, [(232, 66), (232, 40)], dash=dd)
    arrow(c, [(385, 170), (385, 150), (310, 150), (310, 40)], dash=dd)


# ================================================================ triển khai
@dim("deploy", 460, 350)
def deploy(c, dw, dh):
    node3d(c, 8, 232, 120, 92, "Máy người dùng", "device", fill=FILL_UC)
    for i, t in enumerate(["Trình duyệt web", "React SPA (Vite build)", "localStorage · IndexedDB"]):
        txt(c, 68, 262 - i * 13, t, fs=7)
    node3d(c, 170, 148, 160, 176, "Railway · Docker container", "execution environment", fill=FILL_B)
    rbox(c, 180, 252, 140, 22, "FastAPI + Uvicorn (1 worker)", fs=6.8, r=3)
    rbox(c, 180, 224, 140, 22, "Static: backend/dist (React)", fs=6.8, r=3)
    rbox(c, 180, 196, 140, 22, "YOLOv8-seg · MinerU (CPU)", fs=6.8, r=3)
    rbox(c, 180, 168, 140, 22, "PyTorch CPU · OpenCV", fs=6.8, r=3)
    node3d(c, 330, 20, 120, 76, "MongoDB Atlas", "cloud", fill=FILL_C)
    txt(c, 390, 52, "users · boards · lectures", fs=6.8)
    txt(c, 390, 41, "assignments · submissions · attempts", fs=6.2)
    txt(c, 390, 30, "agent_sessions · agent_drafts", fs=6.2)
    node3d(c, 170, 20, 120, 76, "OpenAI API", "cloud", fill=FILL_D)
    txt(c, 230, 52, "gpt-4o-mini (trợ lý)", fs=6.8)
    txt(c, 230, 41, "gpt-4o-mini (OCR, học liệu)", fs=6.8)
    node3d(c, 8, 20, 120, 76, "Google Gemini API", "cloud", fill=FILL_A)
    txt(c, 68, 48, "OCR dự phòng", fs=6.8)
    txt(c, 68, 37, "(xoay vòng API key)", fs=6.8)
    node3d(c, 358, 200, 92, 66, "Hugging Face", "cloud", fill=FILL_G)
    txt(c, 404, 226, "trọng số MinerU", fs=6.4)
    txt(c, 404, 215, "(huggingface_hub)", fs=6.4)
    arrow(c, [(135, 285), (170, 285)], head="open", label="HTTPS: REST, SSE", lfs=6.2, ldy=3)
    arrow(c, [(170, 276), (135, 276)], head="open")
    arrow(c, [(358, 230), (330, 230)], head="open", label="HTTPS", lfs=6.2, ldy=3, dash=(3, 2))
    arrow(c, [(280, 148), (280, 108), (400, 108), (400, 103)], head="open", label="TLS (Motor)", lfs=6.2, seg=1, ldy=3)
    arrow(c, [(230, 148), (230, 103)], head="open", label="HTTPS", lfs=6.2, ldx=-18, ldy=0)
    arrow(c, [(190, 148), (190, 128), (68, 128), (68, 103)], head="open", label="HTTPS", lfs=6.2, seg=1, ldy=3)
    # trình duyệt gọi proxy
    txt(c, 68, 224, "Gọi /api/openai/* qua proxy", fs=6.4, font=FI)
    txt(c, 68, 215, "(khóa API giữ ở server)", fs=6.4, font=FI)


# ================================================================ CSDL
@dim("erd", 460, 458)
def erd(c, dw, dh):
    W = 136
    X = [4, 162, 320]
    top = dh - 4
    b = {}
    st = "collection"
    hf = C("#DDEEDD")
    b["users"] = classbox(c, X[0], top, W, "users", ["_id: ObjectId", "email: string (unique)", "password_hash: string", "full_name: string", "role: teacher | student", "classroom: string", "avatar_color: string", "created_at: datetime"], stereotype=st, head_fill=hf)
    b["lectures"] = classbox(c, X[1], top, W, "lectures", ["_id: ObjectId", "teacher_id: string (index)", "title: string", "description: string", "board_ids: string[]", "video_url: string", "created_at: datetime"], stereotype=st, head_fill=hf)
    b["boards"] = classbox(c, X[2], top, W, "boards", ["_id / id: string", "owner_id: string (index)", "timestamp: number (index)", "title, summary, text", "math: string[]", "diagrams: object[]", "contentBlocks: object[]", "status, category", "aspectRatio, layoutText", "originalImage, pdfData", "flashcards, quiz_questions"], stereotype=st, head_fill=hf)
    r2 = top - 160
    b["subs"] = classbox(c, X[1], r2, W, "submissions", ["_id: ObjectId", "assignment_id: string", "student_id: string", "answers: object[]", "score: float", "total_questions: int", "time_spent_sec: int", "strengths, improvements", "submitted_at: datetime"], stereotype=st, head_fill=hf)
    b["attempts"] = classbox(c, X[1], r2 - 172, W, "attempts", ["assignment_id: string", "student_id: string", "started_at: datetime"], stereotype=st, head_fill=hf)
    b["assign"] = classbox(c, X[2], r2, W, "assignments", ["_id: ObjectId", "teacher_id (index)", "board_id: string", "title: string", "quiz_questions: object[]", "flashcards: object[]", "assigned_to: string[] (index)", "due_date, created_at"], stereotype=st, head_fill=hf)
    classbox(c, X[0], r2 - 172, W, "agent_sessions", ["user_id: string", "session_id: string", "title: string", "messages: object[]", "last_intent: string", "updated_at: datetime"], stereotype=st, head_fill=hf)
    classbox(c, X[2], r2 - 172, W, "agent_drafts", ["teacher_id: string", "board_id: string", "questions: object[]", "status: string", "assignment_id: string"], stereotype=st, head_fill=hf)
    ux, uy, uw, uh = b["users"]
    lx, ly, lw, lh = b["lectures"]
    bx, by, bw, bh = b["boards"]
    sx, sy, sw, sh = b["subs"]
    ax, ay, aw, ah = b["assign"]
    arrow(c, [(ux + uw, top - 40), (lx, top - 40)], head=None, label="1 - N", lfs=6.2, ldy=3)
    arrow(c, [(lx + lw, top - 40), (bx, top - 40)], head=None, label="N - N", lfs=6.2, ldy=3)
    arrow(c, [(ax + aw / 2, ay + ah), (bx + bw / 2, by)], head="open", label="board_id (N - 1)", lfs=6.2, ldx=-2, ldy=0)
    arrow(c, [(sx + sw, ay + ah - 40), (ax, ay + ah - 40)], head=None, label="1 - N", lfs=6.2, ldy=3)
    # users - submissions
    arrow(c, [(ux + uw / 2 - 20, uy), (ux + uw / 2 - 20, sy + sh - 40), (sx, sy + sh - 40)], head=None, label="student_id (1 - N)", lfs=6.2, seg=1, ldy=3, ldx=-4)
    # users - assignments
    yb = min(sy, ay) - 14
    arrow(c, [(ux + uw / 2 + 20, uy), (ux + uw / 2 + 20, yb), (ax + aw / 2, yb), (ax + aw / 2, ay)], head=None, label="teacher_id, assigned_to", lfs=6.2, seg=1, ldy=3)
    txt(c, 6, 6, "Chỉ mục tạo khi khởi động; cặp (assignment_id, student_id) là DUY NHẤT ở submissions và attempts.", fs=6, font=FI, anchor="l")


# ================================================================ pipeline
def flow_box(c, cx, cy, w, h, t, fill=FILL_UC, fs=7.2):
    rbox(c, cx - w / 2, cy - h / 2, w, h, t, fs=fs, fill=fill, r=5)
    return dict(cx=cx, cy=cy, l=cx - w / 2, r=cx + w / 2, t=cy + h / 2, b=cy - h / 2)


@dim("pipe_video", 460, 250)
def pipe_video(c, dw, dh):
    w, h = 96, 44
    xs = [60, 175, 290, 405]
    y1, y2 = 195, 85
    a = flow_box(c, xs[0], y1, w, h, "Video bài giảng\n(.mp4)", FILL_A)
    b = flow_box(c, xs[1], y1, w, h, "Lấy mẫu\n1 khung / 2 giây", FILL_UC)
    cc = flow_box(c, xs[2], y1, w, h, "YOLOv8-seg\nlớp person (conf 0,4)", FILL_D)
    d = flow_box(c, xs[3], y1, w, h, "Giãn mặt nạ\n(dilation 8%)", FILL_D)
    e = flow_box(c, xs[3], y2, w, h, "Cửa sổ 60 giây\n(30 mẫu)", FILL_UC)
    f = flow_box(c, xs[2], y2, w, h, "Median có mặt nạ\nnp.ma.median", FILL_B)
    g = flow_box(c, xs[1], y2, w, h, "Khung bảng sạch\n(JPEG, 85)", FILL_B)
    hh = flow_box(c, xs[0], y2, w, h, "SSE về client\nprogress / result", FILL_A)
    for p, q in [(a, b), (b, cc), (cc, d)]:
        arrow(c, [(p["r"], p["cy"]), (q["l"], q["cy"])], head="filled")
    arrow(c, [(d["cx"], d["b"]), (e["cx"], e["t"])], head="filled")
    for p, q in [(e, f), (f, g), (g, hh)]:
        arrow(c, [(p["l"], p["cy"]), (q["r"], q["cy"])], head="filled")
    arrow(c, [(cc["cx"], cc["t"] + 0), (cc["cx"], cc["t"] + 12)], head=None, dash=(3, 2))
    txt(c, cc["cx"], cc["t"] + 16, "mỗi mẫu: gửi khung xem trước (SSE progress)", fs=6.4, font=FI)
    txt(c, dw / 2, 20, "Cứ đủ 30 mẫu (60 giây), median có mặt nạ được tính trên cả 30 mẫu rồi đẩy kết quả về trình duyệt ngay (streaming).", fs=6.8, font=FI)


@dim("pipe_ocr", 460, 330)
def pipe_ocr(c, dw, dh):
    a = flow_box(c, 80, 300, 120, 36, "Ảnh bảng trắng", FILL_A)
    b = flow_box(c, 230, 300, 130, 36, "MinerU PPDocLayoutV2\nvùng + nhãn + tọa độ", FILL_D)
    cc = flow_box(c, 380, 300, 120, 36, "Khử trùng IoU > 0,8\nưu tiên nhãn", FILL_D)
    arrow(c, [(a["r"], a["cy"]), (b["l"], b["cy"])], head="filled")
    arrow(c, [(b["r"], b["cy"]), (cc["l"], cc["cy"])], head="filled")
    d = flow_box(c, 380, 238, 120, 36, "Giáo viên rà soát\n(đổi nhãn / xóa vùng)", FILL_A)
    arrow(c, [(cc["cx"], cc["b"]), (d["cx"], d["t"])], head="filled")
    t1 = flow_box(c, 90, 160, 124, 46, "Vùng chữ\ngpt-4o-mini Vision\n(ThreadPool ≤ 4)", FILL_B)
    t2 = flow_box(c, 230, 160, 124, 46, "Vùng công thức\nUnimerNet\n→ LaTeX", FILL_B)
    t3 = flow_box(c, 370, 160, 124, 46, "Vùng bảng\nMinerU table\n→ HTML", FILL_B)
    for t in (t1, t2, t3):
        arrow(c, [(d["cx"], d["b"]), (d["cx"], 205), (t["cx"], 205), (t["cx"], t["t"])], head="filled")
    fb = flow_box(c, 90, 100, 124, 30, "Dự phòng: Gemini Flash\n→ MinerU local OCR", FILL_C, fs=6.6)
    arrow(c, [(t1["cx"], t1["b"]), (fb["cx"], fb["t"])], head="filled", dash=(3, 2), label="lỗi", lfs=6.2, ldx=10, ldy=0)
    e = flow_box(c, 230, 70, 160, 34, "Dựng contentBlocks\n(thứ tự đọc, tọa độ chuẩn hóa)", FILL_UC)
    for t in (t2, t3):
        arrow(c, [(t["cx"], t["b"]), (t["cx"], 112), (e["cx"] + (-30 if t is t2 else 30), 112), (e["cx"] + (-30 if t is t2 else 30), e["t"])], head="filled")
    arrow(c, [(fb["cx"], fb["b"]), (fb["cx"], e["cy"]), (e["l"], e["cy"])], head="filled")
    f = flow_box(c, 80, 20, 120, 28, "PDF (ReportLab)", FILL_A)
    g = flow_box(c, 230, 20, 120, 28, "Flashcard / Quiz (LLM)", FILL_A)
    h = flow_box(c, 380, 20, 120, 28, "MongoDB Atlas", FILL_A)
    for t in (f, g, h):
        arrow(c, [(e["cx"], e["b"]), (e["cx"], 40), (t["cx"], 40), (t["cx"], t["t"])], head="filled")


@dim("pipe_agent", 460, 300)
def pipe_agent(c, dw, dh):
    top = flow_box(c, 80, 270, 110, 34, "Tin nhắn\ncủa giáo viên", FILL_A)
    gin = flow_box(c, 230, 270, 110, 34, "guard_in\nkiểm tra đầu vào", FILL_C)
    rt = flow_box(c, 380, 270, 110, 34, "route\nđịnh tuyến", FILL_UC)
    arrow(c, [(top["r"], top["cy"]), (gin["l"], gin["cy"])], head="filled")
    arrow(c, [(gin["r"], gin["cy"]), (rt["l"], rt["cy"])], head="filled")
    ref = flow_box(c, 80, 205, 110, 34, "refuse\nchào / từ chối", FILL_G)
    arrow(c, [(gin["cx"], gin["b"]), (gin["cx"], ref["cy"]), (ref["r"], ref["cy"])], head="filled", dash=(3, 2), label="bị chặn", lfs=6.2, seg=1, ldy=3)
    c.saveState()
    c.setFillColor(FILL_SYS)
    c.setLineWidth(0.8)
    c.rect(8, 98, 444, 74, stroke=1, fill=1)
    c.restoreState()
    txt(c, 14, 161, "Tác tử con (chỉ chạy một kỹ năng mỗi lượt)", fs=7.2, font=FB, anchor="l")
    names = ["library", "compose_\nquiz", "create_\nassignment", "students", "class_\nstats", "compare_\nboards", "quiz_\nadvisor"]
    for i, n in enumerate(names):
        flow_box(c, 41 + i * 63, 130, 58, 34, n, FILL_B, fs=6.8)
    txt(c, 230, 102.5, "mỗi tác tử: gpt-4o-mini + công cụ riêng  ⇄  MongoDB", fs=6.4, font=FI)
    arrow(c, [(rt["cx"], rt["b"]), (rt["cx"], 172)], head="filled", label="kỹ năng", lfs=6.2, ldx=20, ldy=0)
    go = flow_box(c, 230, 62, 120, 34, "guard_out\nkiểm tra đầu ra", FILL_C)
    arrow(c, [(230, 98), (go["cx"], go["t"])], head="filled")
    save = flow_box(c, 394, 62, 112, 34, "offer_save\nhỏi lưu đề (interrupt)", FILL_A, fs=6.8)
    arrow(c, [(go["r"], go["cy"]), (save["l"], save["cy"])], head="filled", label="vừa soạn đề", lfs=6.0, ldy=3)
    end = flow_box(c, 230, 14, 120, 24, "Trả lời giáo viên", FILL_A)
    arrow(c, [(go["cx"], go["b"]), (end["cx"], end["t"])], head="filled")
    arrow(c, [(save["cx"], save["b"]), (save["cx"], end["cy"]), (end["r"], end["cy"])], head="filled")
    arrow(c, [(ref["l"], ref["cy"]), (4, ref["cy"]), (4, end["cy"]), (end["l"], end["cy"])], head="filled")
    arrow(c, [(go["l"], go["cy"]), (60, go["cy"]), (60, 98)], head="filled", dash=(3, 2), label="số lạ: trả lời lại", lfs=6.2, seg=0, ldy=3)


@dim("pipe_obs", 460, 250)
def pipe_obs(c, dw, dh):
    txt(c, 8, 238, "Vận hành (mỗi lượt chat)", fs=7.4, font=FB, anchor="l")
    a = flow_box(c, 62, 208, 100, 36, "Lượt chat\ncủa giáo viên", FILL_A)
    g = flow_box(c, 200, 208, 112, 36, "Đồ thị LangGraph\n+ callback", FILL_UC)
    lf = flow_box(c, 376, 208, 150, 44, "Langfuse tự host\ntrace: node, LLM, công cụ\ntoken, chi phí, độ trễ", FILL_B)
    arrow(c, [(a["r"], a["cy"]), (g["l"], g["cy"])], head="filled")
    arrow(c, [(g["r"], g["cy"]), (lf["l"], lf["cy"])], head="filled", label="trace, điểm", lfs=6.2, ldy=4)
    adm = flow_box(c, 376, 146, 150, 30, "Quản trị viên xem\ntrên trình duyệt", FILL_A, fs=6.8)
    arrow(c, [(lf["cx"], lf["b"]), (adm["cx"], adm["t"])], head="filled")

    txt(c, 8, 112, "Đánh giá (chạy theo yêu cầu)", fs=7.4, font=FB, anchor="l")
    ds = flow_box(c, 62, 80, 100, 40, "dataset.jsonl\n58 ca", FILL_D)
    run = flow_box(c, 200, 80, 112, 40, "evals/run.py\nMongoDB tạm,\ndữ liệu mẫu", FILL_UC, fs=6.8)
    sc = flow_box(c, 330, 80, 100, 40, "scorers.py\nchấm theo luật", FILL_C)
    out = flow_box(c, 424, 30, 66, 34, "Tệp JSON\nmã thoát", FILL_B, fs=6.8)
    for p, q in [(ds, run), (run, sc)]:
        arrow(c, [(p["r"], p["cy"]), (q["l"], q["cy"])], head="filled")
    arrow(c, [(sc["cx"], sc["b"]), (sc["cx"], out["cy"]), (out["l"], out["cy"])], head="filled")
    arrow(c, [(run["cx"], run["t"]), (g["cx"], g["b"])], head="filled", dash=(3, 2), label="gọi cùng đồ thị", lfs=6.2, ldx=34, ldy=0)


# ================================================================ biểu đồ thực nghiệm
def _bars(c, x, y, w, h, labels, series, ymin, ymax, legend, title=None, colors_=None, fs=6.6, ytick=None):
    """Biểu đồ cột nhóm. series: list[list[float]] (mỗi series một màu)."""
    cols = colors_ or [C("#9AA5B1"), C("#2F6FB5"), C("#E0892B")]
    c.saveState()
    c.setLineWidth(0.6)
    c.line(x, y, x, y + h)
    c.line(x, y, x + w, y)
    ticks = ytick or 5
    for i in range(ticks + 1):
        v = ymin + (ymax - ymin) * i / ticks
        yy = y + h * i / ticks
        c.setStrokeColor(C("#DDDDDD"))
        c.line(x, yy, x + w, yy)
        c.setStrokeColor(BLK)
        txt(c, x - 3, yy - 2.2, "%g" % round(v, 1), fs=6.2, anchor="r")
    c.restoreState()
    n, ns = len(labels), len(series)
    gw = w / n
    bw = gw * 0.78 / ns
    for i, lab in enumerate(labels):
        for s in range(ns):
            v = series[s][i]
            bh = h * (max(v, ymin) - ymin) / (ymax - ymin)
            bx = x + i * gw + gw * 0.11 + s * bw
            c.setFillColor(cols[s % len(cols)])
            c.rect(bx, y, bw, bh, stroke=0, fill=1)
            txt(c, bx + bw / 2, y + bh + 2, "%.1f" % v, fs=5.8)
        mtxt(c, x + i * gw + gw / 2, y - 12, lab, gw - 2, fs=fs)
    if title:
        txt(c, x + w / 2, y + h + 10, title, fs=7.6, font=FB)
    lx = x
    for s, name in enumerate(legend):
        c.setFillColor(cols[s % len(cols)])
        c.rect(lx, y - 36, 7, 7, stroke=0, fill=1)
        txt(c, lx + 10, y - 35, name, fs=6.6, anchor="l")
        lx += tw(name, F, 6.6) + 24


def _results():
    with open(os.path.join(HERE, "assets", "exp_results.json"), encoding="utf-8") as f:
        return json.load(f)


@dim("chart_methods", 460, 200)
def chart_methods(c, dw, dh):
    r = _results()["exp1_methods"]
    names = ["Một khung\nhình", "Trung bình\nthời gian", "Median\n(không mặt nạ)", "Trung bình\ncó mặt nạ", "Median có\nmặt nạ"]
    keys = list(r.keys())
    _bars(c, 40, 52, 400, 118, names, [[r[k]["psnr_ink"] for k in keys]], 0, 80, ["PSNR vùng nét chữ (dB)"], colors_=[C("#2F6FB5")], ytick=4)


@dim("chart_window", 460, 200)
def chart_window(c, dw, dh):
    r = _results()["exp3_window"]
    ns = list(r.keys())
    _bars(c, 40, 52, 400, 118, ["%s khung" % n for n in ns], [[r[n]["plain_ink"] for n in ns], [r[n]["masked_ink"] for n in ns]], 0, 80,
          ["Median không mặt nạ", "Median có mặt nạ"], ytick=4, colors_=[C("#9AA5B1"), C("#2F6FB5")])


@dim("chart_speed", 460, 200)
def chart_speed(c, dw, dh):
    r = _results()["exp4_dwell"]
    ns = list(r.keys())
    _bars(c, 40, 52, 400, 118, ["đứng %s" % n for n in ns], [[r[n]["plain_ink"] for n in ns], [r[n]["masked_ink"] for n in ns]], 0, 80,
          ["Median không mặt nạ", "Median có mặt nạ"], ytick=4, colors_=[C("#9AA5B1"), C("#2F6FB5")])
