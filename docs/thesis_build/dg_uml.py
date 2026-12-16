# -*- coding: utf-8 -*-
"""Các sơ đồ UML của đồ án: use case, hoạt động, lớp, tuần tự, trạng thái."""
from dg_core import *

DIMS = {}


def dim(name, w, h):
    def deco(fn):
        DIMS[name] = (w, h)
        fn.dims = (w, h)
        return fn
    return deco


# ============================================================ USE CASE
def _assoc(c, ax, ay, ex, ey):
    line(c, [(ax, ay), (ex, ey)], lw=0.7)


@dim("uc_overview", 460, 500)
def uc_overview(c, dw, dh):
    c.saveState()
    c.setFillColor(FILL_SYS)
    c.setLineWidth(1.0)
    c.rect(92, 8, 276, dh - 16, stroke=1, fill=1)
    c.restoreState()
    txt(c, 230, dh - 24, "Smart Whiteboard Digitizer & LMS", fs=8.6, font=FB)
    left = ["Xử lý video bảng trắng", "Số hóa ảnh bảng trắng", "Rà soát & chỉnh sửa bố cục", "Xuất tài liệu PDF",
            "Sinh Flashcard & Quiz", "Quản lý bảng đã số hóa", "Tạo bài giảng", "Giao bài tập", "Xem bảng xếp hạng lớp"]
    right = ["Xem bài giảng", "Ôn tập bằng Flashcard", "Làm bài trắc nghiệm", "Xem kết quả & nhận xét AI",
             "Xem bảng xếp hạng", "Hỏi đáp với Chatbot AI"]
    lx, rx = 160, 300
    ys_l = [dh - 108 - i * 47 for i in range(len(left))]
    ys_r = [dh - 108 - i * 62 for i in range(len(right))]
    ay_t, ay_s = 235, 270
    for y in ys_l:
        _assoc(c, 47, ay_t + 22, lx - 54, y)
    for y in ys_r:
        _assoc(c, 413, ay_s + 22, rx + 54, y)
    _assoc(c, 47, ay_t + 24, 169, dh - 58)
    _assoc(c, 413, ay_s + 24, 291, dh - 58)
    for t_, y in zip(left, ys_l):
        ell(c, lx, y, 56, 16, t_, fs=7)
    for t_, y in zip(right, ys_r):
        ell(c, rx, y, 56, 16, t_, fs=7)
    ell(c, 230, dh - 56, 62, 15, "Đăng ký / Đăng nhập", fs=7.4)
    actor(c, 38, ay_t, "Giáo viên")
    actor(c, 422, ay_s, "Học sinh")
    # include / extend
    arrow(c, [(lx, ys_l[1] - 16), (lx, ys_l[2] + 16)], head="open", dash=(3, 2), label="«include»", lfs=6.2, ldx=-24, ldy=0)
    arrow(c, [(lx, ys_l[3] + 16), (lx, ys_l[2] - 16)], head="open", dash=(3, 2), label="«extend»", lfs=6.2, ldx=24, ldy=0)
    arrow(c, [(rx, ys_r[2] - 16), (rx, ys_r[3] + 16)], head="open", dash=(3, 2), label="«include»", lfs=6.2, ldx=24, ldy=0)


RX = 58


def _uc_detail(c, dw, dh, actor_label, nodes, rels, assoc, sec=None, bx=(92, 384), actor_y=None):
    x0, x1 = bx
    c.saveState()
    c.setFillColor(FILL_SYS)
    c.setLineWidth(1.0)
    c.rect(x0, 6, x1 - x0, dh - 12, stroke=1, fill=1)
    c.restoreState()
    ay = actor_y if actor_y is not None else dh / 2 - 20
    actor(c, 40, ay, actor_label)
    for k in assoc:
        cx, cy, _ = nodes[k]
        _assoc(c, 49, ay + 22, cx - RX + 1, cy)
    if sec:
        for k in sec[1]:
            cx, cy, _ = nodes[k]
            _assoc(c, dw - 40 - 9, ay + 22, cx + RX - 1, cy)
    for k, (cx, cy, text) in nodes.items():
        ell(c, cx, cy, RX, 17, text, fs=7)
    for a, b, kind in rels:
        ax, ay2, _ = nodes[a]
        bx2, by2, _ = nodes[b]
        lbl = "«%s»" % kind
        if abs(ay2 - by2) < 4:     # ngang
            sgn = 1 if bx2 > ax else -1
            arrow(c, [(ax + sgn * RX, ay2), (bx2 - sgn * RX, by2)], head="open", dash=(3, 2), label=lbl, lfs=6.2, ldy=2)
        else:                       # dọc
            sgn = 1 if by2 > ay2 else -1
            arrow(c, [(ax, ay2 + sgn * 17), (bx2, by2 - sgn * 17)], head="open", dash=(3, 2), label=lbl, lfs=6.2, ldx=22, ldy=0)
    if sec:
        label, ids = sec
        sx = dw - 40
        actor(c, sx, ay, label)


@dim("uc_video", 460, 250)
def uc_video(c, dw, dh):
    n = {"u1": (160, 200, "Tải video bài giảng"), "u4": (318, 200, "Phát hiện & che mặt nạ người giảng"),
         "u2": (160, 145, "Theo dõi tiến độ xử lý"), "u5": (318, 145, "Lọc median khôi phục bảng"),
         "u3": (160, 90, "Chọn khung hình bảng sạch"), "u6": (318, 90, "Chuyển sang số hóa ảnh"),
         "u7": (160, 38, "Hủy / thử lại video")}
    rels = [("u1", "u4", "include"), ("u4", "u5", "include"), ("u2", "u1", "extend"), ("u6", "u3", "extend")]
    _uc_detail(c, dw, dh, "Giáo viên", n, rels, ["u1", "u2", "u3", "u7"], sec=("Mô hình\nYOLOv8-seg", ["u4", "u5"]), bx=(92, 384), actor_y=100)
    # sửa vị trí chú thích nhỏ
    DIMS["uc_video"] = (dw, dh)


@dim("uc_digitize", 460, 290)
def uc_digitize(c, dw, dh):
    n = {"u1": (160, 245, "Tải ảnh bảng trắng"), "u2": (318, 245, "Phân tích bố cục (layout)"),
         "u3": (160, 190, "Rà soát & chỉnh sửa vùng nội dung"), "u4": (318, 190, "Trích xuất nội dung (OCR, LaTeX, bảng)"),
         "u5": (160, 135, "Xuất tài liệu PDF"), "u6": (318, 135, "Sinh Flashcard & Quiz"),
         "u7": (160, 80, "Lưu bảng vào kho"), "u8": (318, 80, "Tạo embedding (chạy nền)"),
         "u9": (160, 28, "Quản lý bảng đã số hóa")}
    rels = [("u1", "u2", "include"), ("u3", "u4", "include"), ("u7", "u8", "include"), ("u5", "u3", "extend")]
    _uc_detail(c, dw, dh, "Giáo viên", n, rels, ["u1", "u3", "u5", "u6", "u7", "u9"], sec=("Dịch vụ AI\n(MinerU, OpenAI)", ["u2", "u4", "u6", "u8"]), bx=(92, 384), actor_y=110)


@dim("uc_assign", 460, 270)
def uc_assign(c, dw, dh):
    n = {"u1": (160, 225, "Tạo bài giảng"), "u2": (318, 225, "Chọn các bảng đã số hóa"),
         "u3": (160, 170, "Giao bài tập"), "u4": (318, 170, "Chọn học sinh được giao"),
         "u5": (318, 115, "Sinh Quiz & Flashcard bằng AI"), "u6": (160, 115, "Soạn / chỉnh sửa câu hỏi"),
         "u7": (160, 60, "Xem bảng xếp hạng bài tập"), "u8": (318, 60, "Xóa bài giảng / bài tập")}
    rels = [("u1", "u2", "include"), ("u3", "u4", "include"), ("u5", "u3", "extend")]
    _uc_detail(c, dw, dh, "Giáo viên", n, rels, ["u1", "u3", "u6", "u7", "u8"], bx=(92, 384), actor_y=95)


@dim("uc_quiz", 460, 270)
def uc_quiz(c, dw, dh):
    n = {"u1": (160, 230, "Xem danh sách bài tập"), "u2": (318, 230, "Ôn tập tài liệu bài học"),
         "u3": (160, 172, "Làm bài trắc nghiệm"), "u4": (318, 172, "Chấm điểm tự động"),
         "u5": (160, 114, "Nộp bài"), "u6": (318, 114, "Phân tích & nhận xét bằng AI"),
         "u7": (160, 56, "Xem kết quả & nhận xét"), "u8": (318, 56, "Xem bảng xếp hạng")}
    rels = [("u2", "u3", "extend"), ("u3", "u4", "include"), ("u5", "u6", "include")]
    _uc_detail(c, dw, dh, "Học sinh", n, rels, ["u1", "u2", "u3", "u5", "u7", "u8"], sec=("Dịch vụ AI\n(OpenAI)", ["u6"]), bx=(92, 384), actor_y=100)


@dim("uc_chat", 460, 230)
def uc_chat(c, dw, dh):
    n = {"u1": (160, 185, "Đặt câu hỏi cho chatbot"), "u2": (318, 185, "Tìm bài giảng liên quan (vector search)"),
         "u5": (160, 125, "Yêu cầu tạo quiz luyện tập"), "u4": (318, 125, "Tổng hợp câu trả lời bằng LLM"),
         "u3": (160, 65, "Xem chi tiết bài học"), "u6": (318, 65, "Xóa lịch sử hội thoại")}
    rels = [("u1", "u2", "include"), ("u1", "u4", "include"), ("u5", "u1", "extend")]
    _uc_detail(c, dw, dh, "Học sinh", n, rels, ["u1", "u3", "u5", "u6"], sec=("Dịch vụ AI\n(OpenAI)", ["u2", "u4"]), bx=(92, 384), actor_y=80)
    # đường nối u1->u4 đã vẽ như include dọc/chéo; không cần thêm


# ============================================================ ACTIVITY
def _activity(c, dw, dh, lanes, nodes, edges, lane_w=None, top=None):
    lw = lane_w or (dw - 10) / len(lanes)
    x0 = 5
    top = dh - 4 if top is None else top
    hh = 20
    for i, name in enumerate(lanes):
        rbox(c, x0 + i * lw, top - hh, lw, hh, name, fs=7.6, fill=C("#DCE9F7"), r=0, font=FB)
        c.saveState()
        c.setLineWidth(0.7)
        c.rect(x0 + i * lw, 4, lw, top - hh - 4, stroke=1, fill=0)
        c.restoreState()
    pos = {}
    for nid, (lane, y, kind, text) in nodes.items():
        cx = x0 + lane * lw + lw / 2
        w = lw - 28
        if kind == "start":
            start_node(c, cx, y)
            pos[nid] = dict(cx=cx, cy=y, t=y + 5, b=y - 5, l=cx - 5, r=cx + 5)
        elif kind == "end":
            end_node(c, cx, y)
            pos[nid] = dict(cx=cx, cy=y, t=y + 6, b=y - 6, l=cx - 6, r=cx + 6)
        elif kind == "act":
            h = 26 if len(text) > 26 else 20
            h = 32 if len(text) > 50 else h
            fill = [FILL_A, FILL_B, FILL_D, FILL_C][lane % 4]
            rbox(c, cx - w / 2, y - h / 2, w, h, text, fs=7, fill=fill, r=7)
            pos[nid] = dict(cx=cx, cy=y, t=y + h / 2, b=y - h / 2, l=cx - w / 2, r=cx + w / 2)
        elif kind == "dec":
            dwid, dh2 = min(w - 4, 96), 34
            diamond(c, cx, y, dwid, dh2, text, fs=6.6)
            pos[nid] = dict(cx=cx, cy=y, t=y + dh2 / 2, b=y - dh2 / 2, l=cx - dwid / 2, r=cx + dwid / 2)
    for e in edges:
        a, b = e[0], e[1]
        label = e[2] if len(e) > 2 else None
        o = e[3] if len(e) > 3 else {}
        A, B = pos[a], pos[b]
        sa, sb = o.get("from", "b"), o.get("to", "t")
        p1 = (A["cx"] if sa in "bt" else A[sa], A["b"] if sa == "b" else A["t"] if sa == "t" else A["cy"])
        p2 = (B["cx"] if sb in "bt" else B[sb], B["t"] if sb == "t" else B["b"] if sb == "b" else B["cy"])
        via = o.get("via")
        if via:
            pts = [p1] + via + [p2]
        elif sa == "b" and sb == "t":
            if abs(p1[0] - p2[0]) < 1:
                pts = [p1, p2]
            else:
                m = (p1[1] + p2[1]) / 2
                pts = [p1, (p1[0], m), (p2[0], m), p2]
        elif sa in ("l", "r") and sb == "t":
            pts = [p1, (p2[0], p1[1]), p2]
        elif sa in ("l", "r") and sb in ("l", "r"):
            pts = [p1, (p1[0] + o.get("dx", -22 if sa == "l" else 22), p1[1]), (p1[0] + o.get("dx", -22 if sa == "l" else 22), p2[1]), p2]
        else:
            pts = [p1, p2]
        arrow(c, pts, head="filled", label=label, lfs=6.4, ldx=o.get("ldx", 8), ldy=o.get("ldy", 1), seg=o.get("seg"))
    return pos


@dim("act_digitize", 460, 560)
def act_digitize(c, dw, dh):
    lanes = ["Giáo viên", "Hệ thống (Frontend + Backend)", "Dịch vụ AI"]
    N = {
        "s": (0, 530, "start", ""),
        "a1": (0, 500, "act", "Tải ảnh bảng trắng lên"),
        "a2": (1, 458, "act", "Gửi ảnh (step = layout)"),
        "a3": (2, 416, "act", "MinerU phát hiện vùng & nhãn"),
        "a4": (1, 374, "act", "Khử trùng IoU, vẽ hộp bao lên ảnh"),
        "a5": (0, 332, "act", "Rà soát: đổi nhãn / xóa vùng"),
        "d1": (0, 286, "dec", "Bố cục đã đúng?"),
        "a6": (1, 240, "act", "Gửi regions (step = full)"),
        "a7": (2, 198, "act", "OCR chữ (LLM Vision), LaTeX, bảng"),
        "a8": (1, 156, "act", "Dựng contentBlocks, trạng thái completed"),
        "a9": (0, 114, "act", "Xem lại kết quả, xuất PDF"),
        "a10": (1, 72, "act", "Lưu bảng vào MongoDB"),
        "a11": (2, 72, "act", "Sinh embedding (nền)"),
        "e": (1, 26, "end", ""),
    }
    E = [("s", "a1"), ("a1", "a2"), ("a2", "a3"), ("a3", "a4"), ("a4", "a5"), ("a5", "d1"),
         ("d1", "a6", "Đúng", {"from": "b"}),
         ("a6", "a7"), ("a7", "a8"), ("a8", "a9"), ("a9", "a10"), ("a10", "a11", None, {"from": "r", "to": "l", "via": []}), ("a10", "e")]
    pos = _activity(c, dw, dh, lanes, N, E)
    # nhánh "Sai": quay lại rà soát
    p = pos["d1"]
    q = pos["a5"]
    arrow(c, [(p["l"], p["cy"]), (q["l"] - 14, p["cy"]), (q["l"] - 14, q["cy"]), (q["l"], q["cy"])], head="filled", label="Sai", lfs=6.4, ldx=-9, ldy=2, seg=0)


@dim("act_quiz", 460, 520)
def act_quiz(c, dw, dh):
    lanes = ["Học sinh", "Hệ thống (Frontend + Backend)", "Dịch vụ AI (OpenAI)"]
    N = {
        "s": (0, 490, "start", ""),
        "a1": (0, 462, "act", "Chọn bài tập được giao"),
        "a2": (1, 420, "act", "Tải bài tập và bảng bài học"),
        "a3": (0, 378, "act", "Chọn đáp án (chưa biết đúng/sai)"),
        "d1": (0, 332, "dec", "Còn câu hỏi?"),
        "a4": (0, 284, "act", "Nộp bài"),
        "a5": (1, 244, "act", "POST /api/submissions (chỉ lựa chọn)"),
        "a6": (1, 154, "act", "Chấm điểm, lưu bài nộp"),
        "a7": (2, 110, "act", "Phân tích điểm mạnh / điểm yếu"),
        "d2": (1, 200, "dec", "Hợp lệ?"),
        "a8": (0, 66, "act", "Xem kết quả, nhận xét AI"),
        "a9": (0, 154, "act", "Báo lỗi 403 / 409"),
        "e": (0, 24, "end", ""),
    }
    E = [("s", "a1"), ("a1", "a2"), ("a2", "a3"), ("a3", "d1"), ("d1", "a4", "Hết câu"),
         ("a4", "a5"), ("a5", "d2"), ("d2", "a6", "Có"), ("a6", "a7"), ("a7", "a8"),
         ("d2", "a9", "Không", {"from": "l", "to": "t"}), ("a8", "e")]
    pos = _activity(c, dw, dh, lanes, N, E)
    p, q = pos["d1"], pos["a3"]
    arrow(c, [(p["l"], p["cy"]), (q["l"] - 12, p["cy"]), (q["l"] - 12, q["cy"]), (q["l"], q["cy"])], head="filled", label="Còn", lfs=6.4, ldx=-8, ldy=2, seg=0)
    r = pos["a9"]
    end = pos["e"]
    arrow(c, [(r["l"], r["cy"]), (r["l"] - 8, r["cy"]), (r["l"] - 8, end["cy"]), (end["l"], end["cy"])], head="filled")


@dim("act_video", 460, 520)
def act_video(c, dw, dh):
    lanes = ["Giáo viên", "Hệ thống (Backend)", "YOLOv8-seg"]
    N = {
        "s": (0, 490, "start", ""),
        "a1": (0, 462, "act", "Tải video bài giảng lên"),
        "a2": (1, 420, "act", "Mở video, đọc FPS, tạo cửa sổ 30 mẫu"),
        "a3": (1, 374, "act", "Lấy mẫu 1 khung hình / 2 giây"),
        "a4": (2, 332, "act", "Phân vùng người, giãn mặt nạ 8%"),
        "a5": (1, 290, "act", "Gửi khung xem trước (SSE progress)"),
        "d1": (1, 246, "dec", "Đủ 30 mẫu / hết video?"),
        "a6": (1, 200, "act", "Median có mặt nạ trên 30 mẫu"),
        "a7": (1, 158, "act", "Gửi kết quả (SSE result)"),
        "d2": (1, 114, "dec", "Hết video?"),
        "a8": (0, 70, "act", "Tích chọn các khung bảng sạch"),
        "e": (0, 28, "end", ""),
    }
    E = [("s", "a1"), ("a1", "a2"), ("a2", "a3"), ("a3", "a4"), ("a4", "a5"), ("a5", "d1"),
         ("d1", "a6", "Đủ"), ("a6", "a7"), ("a7", "d2"), ("d2", "a8", "Hết", {"from": "b", "to": "t"}), ("a8", "e")]
    pos = _activity(c, dw, dh, lanes, N, E)
    p, q = pos["d1"], pos["a3"]
    arrow(c, [(p["r"], p["cy"]), (p["r"] + 30, p["cy"]), (p["r"] + 30, q["cy"]), (q["r"], q["cy"])], head="filled", label="Chưa", lfs=6.4, ldx=14, ldy=2, seg=0)
    p2 = pos["d2"]
    arrow(c, [(p2["r"], p2["cy"]), (p["r"] + 30, p2["cy"]), (p["r"] + 30, q["cy"] - 6), (q["r"], q["cy"] - 6)], head="filled", label="Chưa", lfs=6.4, ldx=10, ldy=2, seg=0)


# ============================================================ CLASS
@dim("class_all", 460, 510)
def class_all(c, dw, dh):
    W = 132
    X = [4, 164, 324]
    top1 = dh - 4
    b = {}
    b["Lecture"] = classbox(c, X[0], top1, W, "Lecture", ["id: string", "teacher_id: string", "title: string", "description: string", "board_ids: string[]", "video_url: string", "created_at: datetime"])
    b["Board"] = classbox(c, X[1], top1, W, "DigitizedBoard", ["id: string", "owner_id: string", "timestamp: number", "title: string", "summary: string", "text: string", "math: string[]", "category: string", "aspectRatio: number", "status: BoardStatus", "layoutText: string", "originalImage: base64", "pdfData: base64", "embedding: float[1536]"])
    b["Block"] = classbox(c, X[2], top1, W, "ContentBlock", ["type: BlockType", "content: string", "imageContent: base64", "bbox: NormalizedBBox"])
    b["BBox"] = classbox(c, X[2], top1 - 108, W, "NormalizedBBox", ["x: float [0, 1]", "y: float [0, 1]", "width: float [0, 1]", "height: float [0, 1]"])
    row2 = top1 - 200
    b["User"] = classbox(c, X[0], row2, W, "User", ["id: string", "email: string", "full_name: string", "role: Role", "avatar_color: string", "password_hash: string"])
    b["Assign"] = classbox(c, X[1], row2, W, "Assignment", ["id: string", "teacher_id: string", "board_id: string", "title: string", "quiz_questions: QuizQuestion[]", "flashcards: Flashcard[]", "assigned_to: string[]", "due_date: datetime", "created_at: datetime"])
    b["Flash"] = classbox(c, X[2], row2, W, "Flashcard", ["id: string", "question: string", "answer: string"])
    b["Quiz"] = classbox(c, X[2], row2 - 66, W, "QuizQuestion", ["id: string", "question: string", "options: QuizOption[4]", "correctKey: a | b | c | d"])
    row3 = row2 - 168
    b["Sub"] = classbox(c, X[0], row3, W, "Submission", ["id: string", "assignment_id: string", "student_id: string", "answers: QuizAnswer[]", "score: float", "total_questions: int", "time_spent_sec: int", "strengths: string", "improvements: string", "submitted_at: datetime"])
    b["Role"] = classbox(c, X[2], row3 + 6, W, "Role", ["teacher", "student"], stereotype="enumeration", head_fill=C("#EFEFEF"))
    b["Stat"] = classbox(c, X[2], row3 - 56, W, "BoardStatus", ["processing", "review_layout", "extracting_content", "completed", "error"], stereotype="enumeration", head_fill=C("#EFEFEF"))

    def mid(k, side):
        x, y, w, h = b[k]
        return {"l": (x, y + h / 2), "r": (x + w, y + h / 2), "t": (x + w / 2, y + h), "b": (x + w / 2, y)}[side]

    def conn(pts, m1="1", m2="*", head=None, label=None, dash=None, seg=None):
        arrow(c, pts, head=head, dash=dash, label=label, lfs=6.2, seg=seg)
        # bội số ở hai đầu
        (x1, y1), (x2, y2) = pts[0], pts[1]
        txt(c, x1 + (5 if x2 >= x1 else -5) * (1 if abs(x2 - x1) > abs(y2 - y1) else 0), y1 + (4 if abs(x2 - x1) > abs(y2 - y1) else (-9 if y2 < y1 else 4)), m1, fs=6.6, anchor="l" if x2 >= x1 else "r")
        (x3, y3), (x4, y4) = pts[-2], pts[-1]
        txt(c, x4 + (-5 if x3 <= x4 else 5) * (1 if abs(x4 - x3) > abs(y4 - y3) else 0), y4 + (4 if abs(x4 - x3) > abs(y4 - y3) else (9 if y3 > y4 else -9)), m2, fs=6.6, anchor="r" if x3 <= x4 else "l")

    # Lecture *-* Board
    conn([mid("Lecture", "r"), (X[1], mid("Lecture", "r")[1])], "*", "*")
    # Board 1-* ContentBlock (thành phần)
    conn([mid("Board", "r"), (X[2], mid("Board", "r")[1] + 0)], "1", "*", head="diamond", label=None)
    # ContentBlock 1-1 BBox
    x, y, w, h = b["Block"]
    bx = b["BBox"]
    conn([(x + w / 2, y), (x + w / 2, bx[1] + bx[3])], "1", "1", head="filled")
    # User 1-* Lecture
    conn([mid("User", "t"), mid("Lecture", "b")], "1", "*", label="teacher_id", seg=0, )
    # User 1-* Assignment
    conn([mid("User", "r"), mid("Assign", "l")], "1", "*")
    # Assignment *-1 Board
    conn([mid("Assign", "t"), mid("Board", "b")], "*", "1", label="board_id")
    # Assignment 1-* Flashcard / Quiz
    conn([mid("Assign", "r"), (X[2], mid("Assign", "r")[1] + 0)], "1", "*", head="diamond")
    xq, yq, wq, hq = b["Quiz"]
    fx, fy, fw, fh = b["Flash"]
    arrow(c, [(X[1] + W, mid("Assign", "r")[1] - 30), (X[1] + W + 8, mid("Assign", "r")[1] - 30), (X[1] + W + 8, yq + hq / 2), (xq, yq + hq / 2)], head="diamond")
    txt(c, xq - 4, yq + hq / 2 + 4, "*", fs=6.6, anchor="r")
    # Submission
    conn([mid("User", "b"), mid("Sub", "t")], "1", "*", label="student_id", seg=0)
    sx, sy, sw, sh = b["Sub"]
    ax, ay, aw, ah = b["Assign"]
    arrow(c, [(sx + sw, sy + sh - 22), (ax + 40, sy + sh - 22), (ax + 40, ay)], head="open", label="assignment_id", lfs=6.2, seg=0, ldx=-14)
    txt(c, ax + 44, ay - 10, "1", fs=6.6, anchor="l")
    txt(c, sx + sw + 4, sy + sh - 18, "*", fs=6.6, anchor="l")



# ============================================================ SEQUENCE
@dim("seq_login", 460, 300)
def seq_login(c, dw, dh):
    parts = [("Người dùng", 48), ("Trình duyệt\n(React)", 160), ("FastAPI\nauth_routes", 270), ("MongoDB\nusers", 380)]
    S = [("msg", "Người dùng", "Trình duyệt\n(React)", "Nhập email, mật khẩu"),
         ("msg", "Trình duyệt\n(React)", "FastAPI\nauth_routes", "POST /api/auth/login"),
         ("self", "FastAPI\nauth_routes", "kiểm tra hạn mức (429)"),
         ("msg", "FastAPI\nauth_routes", "MongoDB\nusers", "find_one({email})"),
         ("ret", "MongoDB\nusers", "FastAPI\nauth_routes", "user"),
         ("self", "FastAPI\nauth_routes", "verify_password (bcrypt)"),
         ("self", "FastAPI\nauth_routes", "create_access_token"),
         ("ret", "FastAPI\nauth_routes", "Trình duyệt\n(React)", "{token, user}"),
         ("self", "Trình duyệt\n(React)", "lưu token (localStorage)"),
         ("ret", "Trình duyệt\n(React)", "Người dùng", "chuyển tới dashboard theo role")]
    sequence(c, dw, dh, parts, S, actors=("Người dùng",), step=24)


@dim("seq_video", 460, 356)
def seq_video(c, dw, dh):
    P = ["Giáo viên", "Frontend", "FastAPI", "VideoProcessor", "YOLOv8-seg"]
    parts = list(zip(P, [44, 134, 224, 322, 416]))
    S = [("msg", P[0], P[1], "Chọn video bài giảng"),
         ("msg", P[1], P[2], "POST /api/video/process"),
         ("self", P[2], "JWT, vai trò, hạn mức"),
         ("msg", P[2], P[3], "process_video_stream()"),
         ("open", "loop: mỗi 2 giây"),
         ("msg", P[3], P[4], "predict(frame)"),
         ("ret", P[4], P[3], "mặt nạ người"),
         ("async", P[3], P[1], "SSE: progress"),
         ("close",),
         ("self", P[3], "median (30 mẫu)"),
         ("async", P[3], P[1], "SSE: result (khung sạch)"),
         ("msg", P[0], P[1], "Tích chọn các khung sạch"),
         ("ret", P[1], P[0], "chuyển sang bước số hóa")]
    sequence(c, dw, dh, parts, S, actors=(P[0],), step=24)


@dim("seq_ocr", 460, 444)
def seq_ocr(c, dw, dh):
    P = ["Giáo viên", "Frontend", "FastAPI", "MinerU", "GPT-4o-mini"]
    parts = list(zip(P, [44, 134, 224, 322, 416]))
    S = [("msg", P[0], P[1], "Tải ảnh bảng trắng"),
         ("msg", P[1], P[2], "POST /api/mineru/analyze (layout)"),
         ("self", P[2], "JWT, vai trò, hạn mức"),
         ("msg", P[2], P[3], "phát hiện bố cục"),
         ("ret", P[3], P[2], "vùng + nhãn"),
         ("self", P[2], "khử trùng IoU > 0,8"),
         ("ret", P[2], P[1], "regions"),
         ("msg", P[0], P[1], "Sửa nhãn / xóa vùng"),
         ("msg", P[1], P[2], "POST analyze (full, regions)"),
         ("open", "par: tối đa 4 luồng"),
         ("msg", P[2], P[4], "OCR vùng chữ"),
         ("ret", P[4], P[2], "văn bản"),
         ("msg", P[2], P[3], "công thức, bảng"),
         ("ret", P[3], P[2], "LaTeX, HTML"),
         ("close",),
         ("ret", P[2], P[1], "contentBlocks"),
         ("ret", P[1], P[0], "hiển thị kết quả")]
    sequence(c, dw, dh, parts, S, actors=(P[0],), step=22)


@dim("seq_quiz", 460, 395)
def seq_quiz(c, dw, dh):
    P = ["Học sinh", "Frontend", "GPT-4o-mini", "FastAPI", "MongoDB"]
    parts = list(zip(P, [44, 134, 232, 326, 418]))
    S = [("msg", P[0], P[1], "Mở tab Quiz"),
         ("msg", P[1], P[3], "POST .../start"),
         ("msg", P[3], P[4], "ghi attempts.started_at"),
         ("msg", P[0], P[1], "Chọn đáp án, nộp"),
         ("msg", P[1], P[3], "POST /api/submissions"),
         ("self", P[3], "kiểm tra quyền, chấm điểm"),
         ("msg", P[3], P[4], "insert_one (chỉ mục duy nhất)"),
         ("msg", P[3], P[2], "phân tích kết quả"),
         ("ret", P[2], P[3], "nhận xét"),
         ("ret", P[3], P[1], "điểm, đáp án, nhận xét"),
         ("ret", P[1], P[0], "hiển thị kết quả")]
    sequence(c, dw, dh, parts, S, actors=(P[0],), step=25)


@dim("seq_chat", 460, 458)
def seq_chat(c, dw, dh):
    P = ["Học sinh", "ChatBot UI", "Agent GPT-4o", "Tools", "MongoDB Atlas"]
    parts = list(zip(P, [44, 134, 232, 326, 416]))
    S = [("msg", P[0], P[1], "Nhập câu hỏi"),
         ("msg", P[1], P[2], "POST /api/agent/chat"),
         ("self", P[2], "xác thực JWT, hạn mức"),
         ("self", P[2], "nạp lịch sử phiên (≤ 20 tin)"),
         ("open", "loop: tối đa 5 bước"),
         ("msg", P[2], P[3], "search_whiteboards(query)"),
         ("msg", P[3], P[4], "$vectorSearch + lọc quyền"),
         ("ret", P[4], P[3], "top 3 bảng"),
         ("ret", P[3], P[2], "tiêu đề, tóm tắt, điểm"),
         ("msg", P[2], P[3], "get_whiteboard_details(id)"),
         ("ret", P[3], P[2], "nội dung chi tiết"),
         ("close",),
         ("self", P[2], "tổng hợp câu trả lời"),
         ("ret", P[2], P[1], "{response, session_id}"),
         ("ret", P[1], P[0], "hiển thị Markdown + KaTeX")]
    sequence(c, dw, dh, parts, S, actors=(P[0],), step=23)


# ============================================================ STATE
@dim("state_board", 460, 215)
def state_board(c, dw, dh):
    w, h, y = 92, 36, 100
    xs = [14, 126, 238, 350]
    names = ["processing", "review_layout", "extracting_\ncontent", "completed"]
    for x, n in zip(xs, names):
        rbox(c, x, y, w, h, n, fs=7.6, fill=FILL_UC, r=9, font=FB)
    start_node(c, xs[0] + w / 2, 188)
    arrow(c, [(xs[0] + w / 2, 183), (xs[0] + w / 2, y + h)], head="filled")
    end_node(c, xs[3] + w / 2, 188)
    arrow(c, [(xs[3] + w / 2, y + h), (xs[3] + w / 2, 182)], head="filled")
    arrow(c, [(xs[0] + w, y + h / 2), (xs[1], y + h / 2)], head="filled", label="layout xong", lfs=6.4, ldy=3)
    arrow(c, [(xs[1] + w, y + h / 2), (xs[2], y + h / 2)], head="filled", label="xác nhận", lfs=6.4, ldy=3)
    arrow(c, [(xs[2] + w, y + h / 2), (xs[3], y + h / 2)], head="filled", label="OCR xong", lfs=6.4, ldy=3)
    # tự chuyển: sửa vùng
    cx = xs[1] + w / 2
    arrow(c, [(cx - 20, y + h), (cx - 20, y + h + 16), (cx + 20, y + h + 16), (cx + 20, y + h)], head="filled")
    txt(c, cx, y + h + 21, "sửa nhãn / xóa vùng", fs=6.4, font=FI)
    # lỗi
    rbox(c, 182, 22, 96, 32, "error", fs=7.6, fill=FILL_C, r=9, font=FB)
    arrow(c, [(xs[0] + w / 2, y), (xs[0] + w / 2, 38), (182, 38)], head="filled", label="lỗi", lfs=6.4, ldx=0, ldy=3, seg=1, dash=(3, 2))
    arrow(c, [(xs[2] + w / 2, y), (xs[2] + w / 2, 38), (278, 38)], head="filled", label="lỗi", lfs=6.4, ldx=0, ldy=3, seg=1, dash=(3, 2))


@dim("state_assign", 460, 190)
def state_assign(c, dw, dh):
    w, h, y = 100, 40, 78
    xs = [30, 180, 330]
    names = ["Được giao\n(chưa nộp)", "Đang làm bài\n(đồng hồ chạy)", "Đã nộp\n(có điểm, nhận xét)"]
    for x, n in zip(xs, names):
        rbox(c, x, y, w, h, n, fs=7.4, fill=FILL_UC, r=9, font=FB)
    start_node(c, 10, y + h / 2)
    arrow(c, [(15, y + h / 2), (xs[0], y + h / 2)], head="filled")
    arrow(c, [(xs[0] + w, y + h / 2), (xs[1], y + h / 2)], head="filled", label="mở bài tập", lfs=6.4, ldy=3)
    arrow(c, [(xs[1] + w, y + h / 2), (xs[2], y + h / 2)], head="filled", label="nộp bài (200)", lfs=6.4, ldy=3)
    cx = xs[2] + w / 2
    arrow(c, [(cx - 20, y + h), (cx - 20, y + h + 18), (cx + 20, y + h + 18), (cx + 20, y + h)], head="filled")
    txt(c, cx, y + h + 23, "nộp lại: 409 Conflict", fs=6.4, font=FI)
    end_node(c, cx, 28)
    arrow(c, [(cx, y), (cx, 34)], head="filled", label="xem kết quả", lfs=6.4, ldx=34, ldy=0)
