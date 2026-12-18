# -*- coding: utf-8 -*-
"""
Sơ đồ chương 2 (use case, hoạt động, lớp, tuần tự, trạng thái, phân tầng, package,
CSDL, triển khai) theo phong cách công cụ CASE: nền xanh, riêng CSDL nền cam.
figs.F() ưu tiên module này.
"""
import math
from dg_core import *
from reportlab.lib import colors

DIMS = {}

BLUE = C("#7ACFF5")
ORANGE = C("#F5B67A")
WHITE = colors.white
LW = 0.7


def dim(name, w, h):
    def deco(fn):
        DIMS[name] = (w, h)
        return fn
    return deco


def _rect(c, x, y, w, h, fill=BLUE, lw=LW, r=0, dash=None):
    c.saveState()
    c.setLineWidth(lw)
    c.setFillColor(fill)
    c.setStrokeColor(BLK)
    if dash:
        c.setDash(*dash)
    if r:
        c.roundRect(x, y, w, h, r, stroke=1, fill=1)
    else:
        c.rect(x, y, w, h, stroke=1, fill=1)
    c.restoreState()


def _lab(c, x, y, s, fs=6.4, bg=None, anchor="c", font=F):
    """Nhãn trên đường nối; bg che phần đường chạy qua chữ."""
    if bg is not None:
        w = tw(s, font, fs) + 3
        left = {"c": x - w / 2, "l": x - 1.5, "r": x - w + 1.5}[anchor]
        c.saveState()
        c.setFillColor(bg)
        c.rect(left, y - 1.8, w, fs + 1.8, stroke=0, fill=1)
        c.restoreState()
    txt(c, x, y, s, fs=fs, anchor=anchor, font=font)


def _ln(c, pts, head=None, dash=None, lw=LW):
    arrow(c, pts, head=head, dash=dash, lw=lw)


# ============================================================ USE CASE
def _actor(c, x, y, label):
    """(x, y) là chân người que."""
    c.saveState()
    c.setLineWidth(0.8)
    c.setFillColor(BLUE)
    c.circle(x, y + 33, 5.5, stroke=1, fill=1)
    c.line(x, y + 27.5, x, y + 13)
    c.line(x - 10, y + 23, x + 10, y + 23)
    c.line(x, y + 13, x - 8, y)
    c.line(x, y + 13, x + 8, y)
    c.restoreState()
    mtxt(c, x, y - 10, label, 62, fs=7)


def _uc(c, node):
    cx, cy, rx, ry, text, ext = node
    c.saveState()
    c.setLineWidth(LW)
    c.setFillColor(BLUE)
    c.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, stroke=1, fill=1)
    c.restoreState()
    if ext:     # ngăn "extension points" như công cụ CASE
        half = rx * math.sqrt(1 - (3 / ry) ** 2)
        c.saveState()
        c.setLineWidth(0.5)
        c.line(cx - half, cy + 3, cx + half, cy + 3)
        c.restoreState()
        txt(c, cx, cy + 7, text, fs=6.8)
        txt(c, cx, cy - 5, "extension points", fs=6, font=FB)
        txt(c, cx, cy - 12.5, ext, fs=6)
    else:
        mtxt(c, cx, cy, text, rx * 1.6, fs=6.8)


def _edge_point(node, tx, ty):
    """Giao điểm của elip với đoạn từ tâm tới (tx, ty)."""
    cx, cy, rx, ry = node[:4]
    dx, dy = tx - cx, ty - cy
    k = 1 / math.sqrt((dx / rx) ** 2 + (dy / ry) ** 2)
    return cx + dx * k, cy + dy * k


def _rel(c, a, b, kind, pos=0.5):
    p = _edge_point(a, b[0], b[1])
    q = _edge_point(b, a[0], a[1])
    _ln(c, [p, q], head="open", dash=(3, 2))
    _lab(c, p[0] + (q[0] - p[0]) * pos, p[1] + (q[1] - p[1]) * pos - 2, "<<%s>>" % kind, fs=6, bg=BLUE)


L_X, R_X = 160, 312


def _uc_figure(c, dw, dh, actor_label, left, right, rels, second=None, ry=19):
    """left/right: [(id, hàng, chữ, extension point)]; second = (nhãn, [id])."""
    _rect(c, 82, 4, 296, dh - 8)
    txt(c, 230, dh - 16, "Smart Whiteboard Digitizer & LMS", fs=7.4)
    row = lambda i: dh - 48 - i * 46
    nodes = {}
    for nid, i, text, ext in left:
        nodes[nid] = (L_X, row(i), 62, ry if not ext else 21, text, ext)
    for nid, i, text, ext in right:
        nodes[nid] = (R_X, row(i), 60, ry if not ext else 21, text, ext)
    ay = dh / 2 - 18
    _actor(c, 34, ay, actor_label)
    for nid, *_ in left:
        n = nodes[nid]
        _ln(c, [(45, ay + 23), (n[0] - n[2], n[1])])
    if second:
        _actor(c, 426, ay, second[0])
        for nid in second[1]:
            n = nodes[nid]
            _ln(c, [(415, ay + 23), (n[0] + n[2], n[1])])
    for n in nodes.values():
        _uc(c, n)
    for r in rels:
        _rel(c, nodes[r[0]], nodes[r[1]], r[2], *r[3:])


@dim("uc_overview", 460, 500)
def uc_overview(c, dw, dh):
    _rect(c, 82, 4, 296, dh - 8)
    txt(c, 230, dh - 16, "Smart Whiteboard Digitizer & LMS", fs=7.6)
    left = ["Xử lý video bảng trắng", "Số hóa ảnh bảng trắng", "Rà soát, chỉnh sửa bố cục", "Xuất tài liệu PDF",
            "Sinh Flashcard & Quiz", "Quản lý bảng đã số hóa", "Tạo bài giảng", "Giao bài tập", "Xem bảng xếp hạng lớp",
            "Quản lý học sinh", "Dùng trợ lý giảng dạy"]
    right = ["Xem bài tập được giao", "Xem bài học, ôn Flashcard", "Làm bài trắc nghiệm",
             "Xem kết quả & nhận xét AI", "Xem bảng xếp hạng"]
    lx, rx = 160, 302
    top = dh - 42
    login = (230, top, 64, 15, "Đăng ký / Đăng nhập", None)
    L = [(lx, top - 40 - i * 37.5, 60, 15.5, t, None) for i, t in enumerate(left)]
    R = [(rx, top - 66 - i * 70, 62, 16, t, None) for i, t in enumerate(right)]
    ay = dh - 80
    _actor(c, 34, ay, "Giáo viên")
    _actor(c, 426, ay, "Học sinh")
    _ln(c, [(45, ay + 23), (login[0] - login[2], login[1])])
    _ln(c, [(415, ay + 23), (login[0] + login[2], login[1])])
    for n in L:
        _ln(c, [(45, ay + 23), (n[0] - n[2], n[1])])
    for n in R:
        _ln(c, [(415, ay + 23), (n[0] + n[2], n[1])])
    for n in [login] + L + R:
        _uc(c, n)
    p, q = (lx, L[2][1] + 15.5), (lx, L[1][1] - 15.5)
    _ln(c, [p, q], head="open", dash=(3, 2))
    _lab(c, lx + 30, (p[1] + q[1]) / 2 - 2, "<<extend>>", fs=6, bg=BLUE)


@dim("uc_video", 460, 250)
def uc_video(c, dw, dh):
    _uc_figure(c, dw, dh, "Giáo viên",
               [("up", 0, "Tải video bài giảng", "Theo dõi"), ("prog", 1, "Theo dõi tiến độ", None),
                ("pick", 2, "Chọn khung hình sạch", "Số hóa"), ("drop", 3, "Bỏ kết quả video", None)],
               [("mask", 0, "Phát hiện, che người giảng", None), ("med", 1, "Lọc median khôi phục bảng", None),
                ("dig", 2, "Số hóa khung cuối được chọn", None)],
               [("up", "mask", "include"), ("mask", "med", "include"), ("prog", "up", "extend"), ("dig", "pick", "extend")],
               second=("Mô hình\nYOLOv8-seg", ["mask"]))


@dim("uc_digitize", 460, 320)
def uc_digitize(c, dw, dh):
    _uc_figure(c, dw, dh, "Giáo viên",
               [("up", 0, "Tải ảnh bảng trắng", None), ("rev", 1, "Rà soát, sửa vùng nội dung", None),
                ("ok", 2, "Xác nhận trích xuất", "Rà soát"), ("gen", 3, "Sinh Flashcard & Quiz", None),
                ("pdf", 4, "Xuất tài liệu PDF", None), ("mng", 5, "Xem, xóa bảng đã lưu", None)],
               [("lay", 0, "Phân tích bố cục", None), ("save", 1, "Tự động lưu bảng", None),
                ("ocr", 2, "Nhận dạng chữ, công thức, bảng", None)],
               [("up", "lay", "include"), ("up", "save", "include", 0.62), ("rev", "ok", "extend"), ("ok", "ocr", "include")],
               second=("Dịch vụ AI\n(MinerU, OpenAI,\nGemini)", ["lay", "ocr", "gen"]))


@dim("uc_assign", 460, 250)
def uc_assign(c, dw, dh):
    _uc_figure(c, dw, dh, "Giáo viên",
               [("lec", 0, "Tạo bài giảng", None), ("asg", 1, "Giao bài tập", None),
                ("rank", 2, "Xem bảng xếp hạng bài tập", None), ("del", 3, "Xóa bài tập", None)],
               [("boards", 0, "Chọn các bảng đã số hóa", None), ("stu", 1, "Chọn học sinh được giao", None),
                ("edit", 2, "Soạn, chỉnh sửa câu hỏi", "Sinh bằng AI"), ("ai", 3, "Sinh Quiz & Flashcard bằng AI", None)],
               [("lec", "boards", "include"), ("asg", "stu", "include"), ("asg", "edit", "include", 0.6), ("ai", "edit", "extend")],
               second=("Dịch vụ AI\n(OpenAI)", ["ai"]))


@dim("uc_quiz", 460, 320)
def uc_quiz(c, dw, dh):
    _uc_figure(c, dw, dh, "Học sinh",
               [("list", 0, "Xem danh sách bài tập", None), ("study", 1, "Ôn bài học, Flashcard", None),
                ("do", 2, "Làm bài trắc nghiệm", "Ôn bài"), ("sub", 3, "Nộp bài", "Nhận xét"),
                ("res", 4, "Xem kết quả & nhận xét", None), ("rank", 5, "Xem bảng xếp hạng", None)],
               [("start", 2, "Ghi mốc bắt đầu", None), ("grade", 3, "Chấm điểm phía máy chủ", None),
                ("ai", 4, "Phân tích & nhận xét bằng AI", None)],
               [("study", "do", "extend"), ("do", "start", "include"), ("sub", "grade", "include"), ("ai", "sub", "extend", 0.45)],
               second=("Dịch vụ AI\n(OpenAI)", ["ai"]))


@dim("uc_chat", 460, 320)
def uc_chat(c, dw, dh):
    _uc_figure(c, dw, dh, "Giáo viên",
               [("find", 0, "Tra cứu, so sánh bảng giảng", None), ("eval", 1, "Đánh giá chất lượng đề", None),
                ("make", 2, "Soạn đề trắc nghiệm", None), ("asg", 3, "Giao bài qua trợ lý", None),
                ("stat", 4, "Xem thống kê, học sinh", None), ("hist", 5, "Xem, xóa lịch sử chat", None)],
               [("conf", 3, "Xác nhận trước khi ghi", None)],
               [("make", "conf", "include"), ("asg", "conf", "include")],
               second=("Dịch vụ AI\n(gpt-4o-mini)", ["find", "eval", "make"]))


# ============================================================ HOẠT ĐỘNG
class Act:
    """Phân làn; y của nút đo từ đỉnh hình xuống."""

    def __init__(self, c, dw, dh, lanes):
        self.c, self.dh, self.n = c, dh, len(lanes)
        self.lw = (dw - 8) / len(lanes)
        self.N = {}
        _rect(c, 4, 4, dw - 8, dh - 8, fill=WHITE, lw=1.3)
        _rect(c, 4, dh - 20, dw - 8, 16, fill=WHITE, lw=1.3)
        for i, name in enumerate(lanes):
            x = 4 + i * self.lw
            if i:
                _ln(c, [(x, 4), (x, dh - 4)], lw=1.3)
            txt(c, x + self.lw / 2, dh - 15, name, fs=7.4)

    def cx(self, lane, off=0):
        return 4 + lane * self.lw + self.lw / 2 + off

    def add(self, nid, lane, top, kind, text="", off=0, w=None):
        x, y = self.cx(lane, off), self.dh - top
        c = self.c
        if kind == "start":
            start_node(c, x, y, r=6)
            hw, hh = 6, 6
        elif kind == "end":
            end_node(c, x, y, r=7)
            hw, hh = 7, 7
        elif kind == "dec":
            hw, hh = 7, 9
            c.saveState()
            c.setLineWidth(LW)
            c.setFillColor(BLUE)
            p = c.beginPath()
            p.moveTo(x - hw, y)
            p.lineTo(x, y + hh)
            p.lineTo(x + hw, y)
            p.lineTo(x, y - hh)
            p.close()
            c.drawPath(p, stroke=1, fill=1)
            c.restoreState()
            txt(c, x + 9, y - 14, text, fs=6.6, anchor="l")
        else:
            wmax = w or self.lw - 22
            width = min(wmax, max(56, max(tw(t, F, 6.8) for t in text.split("\n")) + 18))
            h = 10 + 9 * len(text.split("\n"))
            _rect(c, x - width / 2, y - h / 2, width, h, r=7)
            mtxt(c, x, y, text, width - 6, fs=6.8, lead=8.6)
            hw, hh = width / 2, h / 2
        self.N[nid] = (x, y, hw, hh)

    def pt(self, nid, side, shift=0):
        x, y, hw, hh = self.N[nid]
        return {"t": (x + shift, y + hh), "b": (x + shift, y - hh),
                "l": (x - hw, y + shift), "r": (x + hw, y + shift)}[side]

    def flow(self, a, b, how="v", label=None, at=None, via=None):
        """v: dọc; h: ngang; vh: xuống rồi vào cạnh bên; hv: ra cạnh bên rồi xuống đỉnh; z: gập giữa."""
        A, B = self.N[a], self.N[b]
        right = B[0] >= A[0]
        if via:
            sa, sb, mid = via
            pts = [self.pt(a, sa)] + mid + [self.pt(b, sb)]
        elif how == "v":
            pts = [self.pt(a, "b"), self.pt(b, "t")]
        elif how == "h":
            pts = [self.pt(a, "r" if right else "l"), self.pt(b, "l" if right else "r")]
        elif how == "vh":
            p, q = self.pt(a, "b"), self.pt(b, "l" if right else "r")
            pts = [p, (p[0], q[1]), q]
        elif how == "hv":
            p, q = self.pt(a, "r" if right else "l"), self.pt(b, "t")
            pts = [p, (q[0], p[1]), q]
        else:
            p, q = self.pt(a, "b"), self.pt(b, "t")
            m = q[1] + 9
            pts = [p, (p[0], m), (q[0], m), q]
        _ln(self.c, pts, head="open")
        if label:
            _lab(self.c, at[0], self.dh - at[1], label, fs=6.6)


@dim("act_video", 460, 520)
def act_video(c, dw, dh):
    a = Act(c, dw, dh, ["Giáo viên", "Hệ thống (Backend)", "YOLOv8-seg"])
    a.add("s", 0, 34, "start")
    a.add("up", 0, 62, "act", "Tải video bài giảng")
    a.add("open", 1, 62, "act", "Mở video, đọc FPS")
    a.add("samp", 1, 108, "act", "Lấy 1 khung hình / 2 giây")
    a.add("yolo", 2, 146, "act", "Phân vùng người")
    a.add("prev", 1, 188, "act", "Giãn mặt nạ, gửi khung\nxem trước (SSE progress)")
    a.add("d1", 1, 232, "dec", "Đủ mẫu / hết video?")
    a.add("med", 1, 280, "act", "Median có mặt nạ\ntrên cửa sổ mẫu")
    a.add("res", 1, 322, "act", "Gửi khung bảng sạch\n(SSE result)")
    a.add("d2", 1, 364, "dec", "Hết video?")
    a.add("pick", 0, 408, "act", "Tích chọn khung bảng sạch")
    a.add("last", 1, 452, "act", "Số hóa khung cuối\nđược chọn")
    a.add("e", 1, 496, "end")
    a.flow("s", "up")
    a.flow("up", "open", "h")
    a.flow("open", "samp")
    a.flow("samp", "yolo", "hv")
    a.flow("yolo", "prev", "vh")
    a.flow("prev", "d1")
    a.flow("d1", "med", label="Đủ", at=(a.cx(1) - 12, 250))
    a.flow("med", "res")
    a.flow("res", "d2")
    xl = a.cx(1) - 68
    a.flow("d1", "samp", via=("l", "l", [(xl, dh - 232), (xl, dh - 108)]), label="Chưa", at=(xl + 14, 229))
    a.flow("d2", "samp", via=("l", "l", [(xl, dh - 364), (xl, dh - 108)]), label="Chưa", at=(xl + 14, 361))
    a.flow("d2", "pick", via=("b", "t", [(a.cx(1), dh - 386), (a.cx(0), dh - 386)]), label="Hết", at=(a.cx(1) - 90, 383))
    a.flow("pick", "last", "vh")
    a.flow("last", "e")


@dim("act_digitize", 460, 600)
def act_digitize(c, dw, dh):
    a = Act(c, dw, dh, ["Giáo viên", "Hệ thống", "Dịch vụ AI"])
    a.add("s", 0, 34, "start")
    a.add("up", 0, 62, "act", "Tải ảnh bảng trắng")
    a.add("new", 1, 62, "act", "Lưu bảng (processing),\ngửi ảnh step = layout")
    a.add("lay", 2, 108, "act", "MinerU phát hiện\nvùng và nhãn")
    a.add("d0", 2, 150, "dec", "MinerU lỗi?")
    a.add("gpt", 2, 196, "act", "gpt-4o-mini phân tích\ndự phòng")
    a.add("show", 1, 240, "act", "Vẽ hộp bao, lưu bảng\n(review_layout)")
    a.add("d1", 0, 282, "dec", "Cần sửa vùng?")
    a.add("edit", 0, 326, "act", "Đổi nhãn / xóa vùng")
    a.add("conf", 0, 374, "act", "Xác nhận trích xuất")
    a.add("full", 1, 374, "act", "Gửi regions (step = full)")
    a.add("ocr", 2, 418, "act", "Công thức, bảng (MinerU);\nchữ (gpt-4o-mini, Gemini)")
    a.add("build", 1, 466, "act", "Dựng contentBlocks,\nlưu bảng (completed)")
    a.add("view", 0, 512, "act", "Xem lại, sửa nội dung,\nxuất PDF")
    a.add("e", 0, 560, "end")
    a.flow("s", "up")
    a.flow("up", "new", "h")
    a.flow("new", "lay", "hv")
    a.flow("lay", "d0")
    a.flow("d0", "gpt", label="Có", at=(a.cx(2) - 10, 170))
    a.flow("d0", "show", via=("l", "t", [(a.cx(1), dh - 150)]), label="Không", at=(a.cx(2) - 30, 147))
    a.flow("gpt", "show", via=("b", "r", [(a.cx(2), dh - 240)]))
    a.flow("show", "d1", via=("l", "t", [(a.cx(0), dh - 240)]))
    xl, xr = a.cx(0, -64), a.cx(0, 64)
    a.flow("d1", "edit", label="Có", at=(a.cx(0) - 11, 302))
    a.flow("edit", "d1", via=("l", "l", [(xl, dh - 326), (xl, dh - 282)]))
    a.flow("d1", "conf", via=("r", "t", [(xr, dh - 282), (xr, dh - 352), (a.cx(0), dh - 352)]), label="Không", at=(a.cx(0) + 36, 279))
    a.flow("conf", "full", "h")
    a.flow("full", "ocr", "hv")
    a.flow("ocr", "build", "vh")
    a.flow("build", "view", "hv")
    a.flow("view", "e")


@dim("act_quiz", 460, 600)
def act_quiz(c, dw, dh):
    a = Act(c, dw, dh, ["Học sinh", "Hệ thống", "Dịch vụ AI (OpenAI)"])
    a.add("s", 0, 34, "start")
    a.add("pick", 0, 60, "act", "Chọn bài tập được giao")
    a.add("load", 1, 60, "act", "Tải bài tập và bảng bài học")
    a.add("tab", 0, 104, "act", "Mở tab Quiz")
    a.add("start", 1, 104, "act", "Ghi mốc bắt đầu\n(POST .../start)")
    a.add("ans", 0, 150, "act", "Chọn đáp án")
    a.add("d1", 0, 188, "dec", "Còn câu hỏi?")
    a.add("sub", 0, 232, "act", "Nộp bài")
    a.add("post", 1, 232, "act", "POST /api/submissions\n(chỉ lựa chọn)")
    a.add("d2", 1, 280, "dec", "Hợp lệ?")
    a.add("err", 0, 330, "act", "Nhận lỗi\n400 / 403 / 409")
    a.add("grade", 1, 330, "act", "Chấm điểm, lưu bài nộp")
    a.add("ai", 2, 376, "act", "Phân tích điểm mạnh,\nđiểm cần cải thiện")
    a.add("ret", 1, 424, "act", "Lưu nhận xét,\ntrả điểm và đáp án")
    a.add("view", 0, 472, "act", "Xem kết quả, nhận xét AI")
    a.add("e", 0, 530, "end")
    a.flow("s", "pick")
    a.flow("pick", "load", "h")
    a.flow("load", "tab", via=("b", "t", [(a.cx(1), dh - 82), (a.cx(0), dh - 82)]))
    a.flow("tab", "start", "h")
    a.flow("start", "ans", via=("b", "r", [(a.cx(1), dh - 150)]))
    a.flow("ans", "d1")
    x = a.cx(0, -52)
    a.flow("d1", "ans", via=("l", "l", [(x, dh - 188), (x, dh - 150)]), label="Còn", at=(x + 14, 185))
    a.flow("d1", "sub", label="Hết", at=(a.cx(0) - 12, 207))
    a.flow("sub", "post", "h")
    a.flow("post", "d2")
    a.flow("d2", "err", "hv", label="Không", at=(a.cx(1) - 34, 277))
    a.flow("d2", "grade", label="Có", at=(a.cx(1) - 10, 300))
    a.flow("grade", "ai", "hv")
    a.flow("ai", "ret", "vh")
    a.flow("ret", "view", "hv")
    a.flow("view", "e")
    a.flow("err", "e", via=("l", "l", [(x - 8, dh - 330), (x - 8, dh - 530)]))


# ============================================================ LỚP
def _cls(c, x, ytop, w, name, attrs, stereo=None):
    lh = 8.6
    hh = 14 + (8 if stereo else 0)
    h = hh + lh * len(attrs) + 5
    _rect(c, x, ytop - h, w, h)
    _ln(c, [(x, ytop - hh), (x + w, ytop - hh)])
    if stereo:
        txt(c, x + w / 2, ytop - 8, "<<%s>>" % stereo, fs=6.2)
    txt(c, x + w / 2, ytop - hh + 4, name, fs=7.4, font=FB)
    for i, a in enumerate(attrs):
        txt(c, x + 3, ytop - hh - 8 - i * lh, a, fs=6.4, anchor="l")
    return (x, ytop - h, w, h)


def _diamond_at(c, x, y, dx, dy):
    """Hình thoi hợp thành, mũi chạm (x, y); (dx, dy) là hướng đi ra khỏi lớp chứa."""
    px, py = -dy, dx
    p = c.beginPath()
    p.moveTo(x, y)
    p.lineTo(x + dx * 5 + px * 3, y + dy * 5 + py * 3)
    p.lineTo(x + dx * 10, y + dy * 10)
    p.lineTo(x + dx * 5 - px * 3, y + dy * 5 - py * 3)
    p.close()
    c.saveState()
    c.setFillColor(BLK)
    c.drawPath(p, stroke=1, fill=1)
    c.restoreState()


@dim("class_all", 460, 545)
def class_all(c, dw, dh):
    W = 124
    X = [4, 168, 332]
    top = dh - 4
    lec = _cls(c, X[0], top, W, "Lecture", ["-id : String", "-teacher_id : String", "-title : String", "-description : String", "-board_ids : String[]", "-video_url : String", "-created_at : String"])
    brd = _cls(c, X[1], top, W, "DigitizedBoard", ["-id : String", "-owner_id : String", "-timestamp : Number", "-title : String", "-summary : String", "-text : String", "-math : String[]", "-category : String", "-aspectRatio : Number", "-status : BoardStatus", "-layoutText : String", "-originalImage : Base64", "-pdfData : Base64", "-flashcards : Flashcard[]", "-quiz_questions : QuizQuestion[]"])
    blk = _cls(c, X[2], top, W, "ContentBlock", ["-type : String", "-content : String", "-imageContent : Base64"])
    box = _cls(c, X[2], top - 86, W, "NormalizedBBox", ["-x : Float", "-y : Float", "-width : Float", "-height : Float"])
    y2 = top - 186
    usr = _cls(c, X[0], y2, W, "User", ["-id : String", "-email : String", "-full_name : String", "-role : Role", "-avatar_color : String", "-password_hash : String"])
    asg = _cls(c, X[1], y2, W, "Assignment", ["-id : String", "-teacher_id : String", "-board_id : String", "-title : String", "-assigned_to : String[]", "-due_date : String", "-created_at : String"])
    fla = _cls(c, X[2], y2, W, "Flashcard", ["-id : String", "-question : String", "-answer : String"])
    qz = _cls(c, X[2], y2 - 58, W, "QuizQuestion", ["-id : String", "-question : String", "-options : QuizOption[4]", "-correctKey : Char"])
    y3 = y2 - 126
    sub = _cls(c, X[0], y3, W, "Submission", ["-id : String", "-assignment_id : String", "-student_id : String", "-answers : QuizAnswer[]", "-score : Float", "-total_questions : Int", "-time_spent_sec : Int", "-strengths : String", "-improvements : String", "-submitted_at : String"])
    cls = _cls(c, X[0], sub[1] - 14, W, "Classroom", ["-id : String", "-teacher_id : String", "-name : String", "-code : String", "-student_ids : String[]", "-created_at : String"])
    drf = _cls(c, X[1], y3, W, "AgentDraft", ["-teacher_id : String", "-board_id : String", "-questions : QuizQuestion[]", "-difficulty : String", "-status : String", "-assignment_id : String"])
    ses = _cls(c, X[1], y3 - 92, W, "AgentSession", ["-user_id : String", "-session_id : String", "-title : String", "-messages : Object[]", "-last_intent : String", "-updated_at : String"])
    _cls(c, X[2], y3, W, "Role", ["teacher", "student"], stereo="enumeration")
    _cls(c, X[2], y3 - 54, W, "BoardStatus", ["processing", "review_layout", "extracting_content", "completed", "error"], stereo="enumeration")

    def m(x, y, s, anchor="c"):
        txt(c, x, y, s, fs=6.2, anchor=anchor)

    # Lecture — DigitizedBoard
    y = lec[1] + lec[3] - 30
    _ln(c, [(X[0] + W, y), (X[1], y)])
    m(X[0] + W + 3, y + 3, "0..*", "l")
    m(X[1] - 3, y + 3, "0..*", "r")
    # DigitizedBoard ◆— ContentBlock
    y = blk[1] + blk[3] - 30
    _ln(c, [(X[1] + W, y), (X[2], y)])
    _diamond_at(c, X[1] + W, y, 1, 0)
    m(X[1] + W + 13, y + 3, "1", "l")
    m(X[2] - 3, y + 3, "0..*", "r")
    # ContentBlock ◆— NormalizedBBox
    x = X[2] + W / 2
    _ln(c, [(x, blk[1]), (x, box[1] + box[3])])
    _diamond_at(c, x, blk[1], 0, -1)
    m(x + 6, box[1] + box[3] + 3, "1", "l")
    # User — Lecture
    x = X[0] + W / 2
    _ln(c, [(x, y2), (x, lec[1])])
    m(x + 4, y2 + 3, "1", "l")
    m(x + 4, lec[1] - 9, "0..*", "l")
    _lab(c, x - 4, (y2 + lec[1]) / 2, "teacher_id", anchor="r")
    # User — Assignment
    y = y2 - 30
    _ln(c, [(X[0] + W, y), (X[1], y)])
    m(X[0] + W + 3, y + 3, "1", "l")
    m(X[1] - 3, y + 3, "0..*", "r")
    # DigitizedBoard — Assignment
    x = X[1] + W / 2
    _ln(c, [(x, y2), (x, brd[1])])
    m(x + 4, brd[1] - 9, "1", "l")
    m(x + 4, y2 + 3, "0..*", "l")
    # Assignment ◆— Flashcard / QuizQuestion
    y = fla[1] + 18
    _ln(c, [(X[1] + W, y), (X[2], y)])
    _diamond_at(c, X[1] + W, y, 1, 0)
    m(X[2] - 3, y + 3, "0..*", "r")
    ya, yq, xm = asg[1] + 10, qz[1] + qz[3] / 2, X[1] + W + 20
    _ln(c, [(X[1] + W, ya), (xm, ya), (xm, yq), (X[2], yq)])
    _diamond_at(c, X[1] + W, ya, 1, 0)
    m(X[2] - 3, yq + 3, "0..*", "r")
    # User — Submission
    x = X[0] + W / 2
    _ln(c, [(x, sub[1] + sub[3]), (x, usr[1])])
    m(x + 4, usr[1] - 9, "1", "l")
    m(x + 4, sub[1] + sub[3] + 3, "0..*", "l")
    _lab(c, x - 4, (usr[1] + sub[1] + sub[3]) / 2 - 3, "student_id", anchor="r")
    # Submission — Assignment
    ys, xa = sub[1] + sub[3] - 40, X[1] + 18
    ym = (asg[1] + drf[1] + drf[3]) / 2
    xg = X[0] + W + 26
    _ln(c, [(X[0] + W, ys), (xg, ys), (xg, ym), (xa, ym), (xa, asg[1])])
    m(X[0] + W + 3, ys + 3, "0..*", "l")
    m(xa + 4, asg[1] - 9, "1", "l")
    # AgentDraft — Assignment
    x = X[1] + 96
    _ln(c, [(x, drf[1] + drf[3]), (x, asg[1])], head="open")
    m(x + 4, asg[1] - 9, "0..1", "l")
    # User — AgentSession
    yu, yse, xs = usr[1] + 12, ses[1] + ses[3] / 2, X[0] + W + 14
    _ln(c, [(X[0] + W, yu), (xs, yu), (xs, yse), (X[1], yse)])
    m(X[0] + W + 3, yu + 3, "1", "l")
    m(X[1] - 3, yse + 3, "0..*", "r")
    # User — Classroom (sở hữu qua teacher_id, tham gia qua student_ids)
    yu2, xs2, yc = usr[1] + 24, X[0] + W + 8, cls[1] + cls[3] / 2
    _ln(c, [(X[0] + W, yu2), (xs2, yu2), (xs2, yc), (X[0] + W, yc)])
    m(X[0] + W + 3, yu2 + 3, "*", "l")
    m(X[0] + W + 3, yc + 3, "*", "l")


# ============================================================ TUẦN TỰ
def _participant(c, x, top, name, kind):
    cy = top - 12
    c.saveState()
    c.setLineWidth(0.8)
    c.setFillColor(BLUE)
    if kind == "actor":
        c.circle(x, cy + 7, 3.6, stroke=1, fill=1)
        c.line(x, cy + 3.4, x, cy - 4)
        c.line(x - 7, cy + 1, x + 7, cy + 1)
        c.line(x, cy - 4, x - 5.5, cy - 11)
        c.line(x, cy - 4, x + 5.5, cy - 11)
    elif kind == "boundary":
        c.line(x - 17, cy - 9, x - 17, cy + 9)
        c.line(x - 17, cy, x - 6, cy)
        c.circle(x + 3, cy, 9.5, stroke=1, fill=1)
    elif kind == "control":
        c.circle(x, cy - 1, 9.5, stroke=1, fill=1)
        c.line(x - 1, cy + 8.5, x + 4, cy + 11.5)
        c.line(x - 1, cy + 8.5, x + 4, cy + 6)
    else:   # entity
        c.circle(x, cy, 9.5, stroke=1, fill=1)
        c.line(x - 12, cy - 9.8, x + 12, cy - 9.8)
    c.restoreState()
    mtxt(c, x, top - 31, name, 80, fs=6.8)


class Seq:
    """
    Ghi lần lượt thông điệp rồi vẽ. y tính từ đỉnh xuống; chiều cao hình khai báo ở @dim
    được co lại đúng theo nội dung bằng tham số step.
    """

    def __init__(self, parts):
        self.parts = parts          # [(khóa, tên, loại, x)]
        self.x = {k: x for k, _, _, x in parts}
        self.items = []
        self.y = 50

    def _add(self, kind, *args, dy):
        self.y += dy
        self.items.append((kind, self.y) + args)

    def msg(self, a, b, text, dy=18):
        self._add("msg", a, b, text, dy=dy + 8 * text.count("\n"))

    def ret(self, a, b, text, dy=17):
        self._add("ret", a, b, text, dy=dy + 8 * text.count("\n"))

    def asy(self, a, b, text, dy=18):
        self._add("asy", a, b, text, dy=dy + 8 * text.count("\n"))

    def self_(self, a, text, dy=18):
        self._add("self", a, text, dy=dy + 8 * text.count("\n"))
        self.y += 9

    def open(self, kind, guard):
        self._add("open", kind, guard, dy=10)
        self.y += 9

    def orelse(self, guard):
        self._add("else", guard, dy=10)
        self.y += 9

    def close(self):
        self._add("close", dy=10)

    def height(self):
        return self.y + 16

    def draw(self, c, dh):
        Y = lambda y: dh - y
        xs = self.x
        actor_key = self.parts[0][0]
        for k, name, kind, x in self.parts:
            _participant(c, x, dh - 2, name, kind)
            c.saveState()
            c.setDash(4, 3)
            c.setLineWidth(0.6)
            c.line(x, dh - 43, x, 6)
            c.restoreState()
        # thanh kích hoạt: mở khi nhận thông điệp, đóng khi trả về
        active, bars, last = {}, [], {}
        for it in self.items:
            kind, y = it[0], it[1]
            if kind in ("msg", "asy", "ret", "self"):
                a = it[2]
                b = it[3] if kind != "self" else a
                last[a] = y
                last[b] = y + (10 if kind == "self" else 0)
                if kind in ("msg", "asy") and b != actor_key:
                    active.setdefault(b, y)
                if kind in ("msg", "asy") and a != actor_key:
                    active.setdefault(a, y - 4)
        for k in active:
            bars.append((k, active[k], last[k] + 4))
        first = next(it[1] for it in self.items if it[0] == "msg")
        bars.append((actor_key, first - 8, last[actor_key] + 4))
        for k, y0, y1 in bars:
            _rect(c, xs[k] - 2.8, Y(y1), 5.6, y1 - y0, lw=0.6)
        # khung alt / loop / opt
        x0, x1 = 8, max(xs.values()) + 34
        x1 = min(x1, 456)
        stack = []
        for it in self.items:
            if it[0] == "open":
                stack.append((it[1], it[2], it[3], []))
            elif it[0] == "else":
                stack[-1][3].append((it[1], it[2]))
            elif it[0] == "close":
                y0, kind, guard, elses = stack.pop()
                pad = 4 * len(stack)
                c.saveState()
                c.setLineWidth(0.7)
                c.rect(x0 + pad, Y(it[1]), x1 - x0 - 2 * pad, it[1] - y0, stroke=1, fill=0)
                p = c.beginPath()
                xx, yy = x0 + pad, Y(y0)
                p.moveTo(xx, yy)
                p.lineTo(xx + 24, yy)
                p.lineTo(xx + 24, yy - 7)
                p.lineTo(xx + 19, yy - 12)
                p.lineTo(xx, yy - 12)
                p.close()
                c.setFillColor(WHITE)
                c.drawPath(p, stroke=1, fill=1)
                c.restoreState()
                txt(c, x0 + pad + 11, Y(y0) - 8.5, kind, fs=6.6, font=FB)
                _lab(c, x0 + pad + 28, Y(y0) - 8.5, "[%s]" % guard, fs=6.2, anchor="l", bg=WHITE)
                for ye, g in elses:
                    _ln(c, [(x0 + pad, Y(ye)), (x1 - pad, Y(ye))], dash=(4, 3))
                    _lab(c, x0 + pad + 6, Y(ye) - 8.5, "[%s]" % g, fs=6.2, anchor="l", bg=WHITE)
        for it in self.items:
            kind, y = it[0], it[1]
            if kind in ("msg", "asy", "ret"):
                a, b, text = it[2], it[3], it[4]
                s = 1 if xs[b] > xs[a] else -1
                p, q = (xs[a] + 2.8 * s, Y(y)), (xs[b] - 2.8 * s, Y(y))
                _ln(c, [p, q], head="filled" if kind == "msg" else "open", dash=(4, 3) if kind == "ret" else None)
                lines = text.split("\n")
                for i, ln in enumerate(lines):
                    w = tw(ln, F, 6.3)
                    cx = min(max((p[0] + q[0]) / 2, w / 2 + 2), 458 - w / 2)
                    _lab(c, cx, Y(y) + 2.6 + 7.6 * (len(lines) - 1 - i), ln, fs=6.3, bg=WHITE)
            elif kind == "self":
                a, text = it[2], it[3]
                x = xs[a] + 2.8
                _ln(c, [(x, Y(y)), (x + 16, Y(y)), (x + 16, Y(y + 10)), (x, Y(y + 10))], head="filled")
                lines = text.split("\n")
                w = max(tw(ln, F, 6.3) for ln in lines)
                for i, ln in enumerate(lines):
                    if x + 19 + w < 458:
                        _lab(c, x + 19, Y(y + 7) - 7.6 * i + 3.8 * (len(lines) - 1), ln, fs=6.3, anchor="l", bg=WHITE)
                    else:
                        _lab(c, x - 9, Y(y + 7) - 7.6 * i + 3.8 * (len(lines) - 1), ln, fs=6.3, anchor="r", bg=WHITE)


def _seq_figure(name, build):
    """Chạy thử để đo chiều cao rồi đăng ký hình."""
    h = build().height()

    def fn(c, dw, dh):
        build().draw(c, dh)

    DIMS[name] = (460, h)
    fn.__name__ = name
    return fn


def _login():
    s = Seq([("u", "Người dùng", "actor", 36), ("w", "Giao diện web", "boundary", 150),
             ("api", "auth_routes", "control", 284), ("db", "users", "entity", 420)])
    s.msg("u", "w", "1: Nhập email, mật khẩu", dy=10)
    s.msg("w", "api", "1.1: POST /api/auth/login")
    s.self_("api", "1.1.1: check_rate (429)")
    s.msg("api", "db", "1.1.2: find_one({email})")
    s.ret("db", "api", "1.1.3: tài khoản")
    s.self_("api", "1.1.4: verify_password (bcrypt)")
    s.open("alt", "sai email hoặc mật khẩu")
    s.ret("api", "w", "1.1.5: 401")
    s.ret("w", "u", "1.1.6: Hiển thị lỗi")
    s.orelse("hợp lệ")
    s.self_("api", "1.1.5: create_access_token")
    s.ret("api", "w", "1.1.6: {token, user}")
    s.self_("w", "1.1.7: lưu token (localStorage)")
    s.ret("w", "u", "1.1.8: Chuyển trang theo role")
    s.close()
    return s


def _video():
    s = Seq([("u", "Giáo viên", "actor", 36), ("w", "Giao diện web", "boundary", 130),
             ("api", "FastAPI", "control", 224), ("vp", "VideoProcessor", "control", 320), ("y", "YOLOv8-seg", "control", 418)])
    s.msg("u", "w", "1: Chọn video", dy=10)
    s.msg("w", "api", "1.1: POST /api/video/process")
    s.self_("api", "1.1.1: JWT, vai trò,\nhạn mức")
    s.msg("api", "vp", "1.1.2: process_video_stream()")
    s.open("loop", "mỗi 2 giây, đến hết video")
    s.msg("vp", "y", "1.1.3: predict(frame)")
    s.ret("y", "vp", "1.1.4: mặt nạ người")
    s.asy("vp", "w", "1.1.5: SSE progress")
    s.open("opt", "đủ 30 mẫu")
    s.self_("vp", "1.1.6: median có mặt nạ")
    s.asy("vp", "w", "1.1.7: SSE result (khung sạch)")
    s.close()
    s.close()
    s.open("opt", "còn mẫu lẻ ở cuối video")
    s.asy("vp", "w", "1.1.8: SSE result (cửa sổ cuối)")
    s.close()
    s.asy("vp", "w", "1.1.9: SSE done")
    s.msg("u", "w", "2: Tích chọn khung")
    s.msg("w", "api", "2.1: analyze (layout)\nvới khung cuối được chọn")
    s.ret("api", "w", "2.2: các vùng bố cục")
    s.ret("w", "u", "2.3: Màn hình rà soát")
    return s


def _ocr():
    s = Seq([("u", "Giáo viên", "actor", 30), ("w", "Giao diện web", "boundary", 108), ("api", "FastAPI", "control", 190),
             ("m", "MinerU", "control", 272), ("llm", "gpt-4o-mini\n/ Gemini", "control", 352), ("db", "boards", "entity", 428)])
    s.msg("u", "w", "1: Tải ảnh", dy=12)
    s.msg("w", "api", "1.1: POST /api/boards")
    s.msg("api", "db", "1.1.1: lưu bảng (processing)")
    s.msg("w", "api", "1.2: analyze (layout)")
    s.msg("api", "m", "1.2.1: bố cục")
    s.ret("m", "api", "1.2.2: vùng, nhãn")
    s.self_("api", "1.2.3: khử trùng IoU > 0,8")
    s.ret("api", "w", "1.3: regions")
    s.open("opt", "MinerU lỗi")
    s.msg("w", "llm", "1.4: phân tích dự phòng (qua proxy /api/openai)")
    s.ret("llm", "w", "1.5: vùng, nội dung")
    s.close()
    s.msg("u", "w", "2: Sửa nhãn, xóa vùng")
    s.msg("u", "w", "3: Xác nhận")
    s.msg("w", "api", "3.1: analyze (full, regions)")
    s.msg("api", "m", "3.1.1: công thức, bảng")
    s.ret("m", "api", "3.1.2: LaTeX, HTML")
    s.open("loop", "mỗi vùng chữ, tối đa 4 luồng")
    s.msg("api", "llm", "3.1.3: OCR vùng chữ")
    s.ret("llm", "api", "3.1.4: văn bản")
    s.close()
    s.open("opt", "vùng chữ lỗi hoặc rỗng")
    s.msg("api", "m", "3.1.5: OCR cục bộ")
    s.ret("m", "api", "3.1.6: văn bản")
    s.close()
    s.ret("api", "w", "3.2: contentBlocks")
    s.msg("w", "api", "3.3: POST /api/boards")
    s.msg("api", "db", "3.3.1: lưu bảng (completed)")
    s.ret("w", "u", "3.4: Hiển thị kết quả")
    return s


def _quiz():
    s = Seq([("u", "Học sinh", "actor", 36), ("w", "Giao diện web", "boundary", 130), ("api", "FastAPI", "control", 232),
             ("db", "MongoDB", "entity", 340), ("llm", "gpt-4o-mini", "control", 422)])
    s.msg("u", "w", "1: Mở tab Quiz", dy=10)
    s.msg("w", "api", "1.1: POST .../start")
    s.msg("api", "db", "1.1.1: ghi attempts.started_at")
    s.msg("u", "w", "2: Chọn đáp án, nộp bài")
    s.msg("w", "api", "2.1: POST /api/submissions")
    s.msg("api", "db", "2.1.1: đọc bài tập, lượt làm")
    s.ret("db", "api", "2.1.2: dữ liệu")
    s.self_("api", "2.1.3: kiểm tra quyền")
    s.open("alt", "không hợp lệ")
    s.ret("api", "w", "2.1.4: 400 / 403 / 409")
    s.ret("w", "u", "2.1.5: Hiển thị lỗi")
    s.orelse("hợp lệ")
    s.self_("api", "2.1.4: chấm điểm")
    s.msg("api", "db", "2.1.5: insert_one (duy nhất)")
    s.msg("api", "llm", "2.1.6: phân tích kết quả")
    s.ret("llm", "api", "2.1.7: nhận xét")
    s.msg("api", "db", "2.1.8: update_one(nhận xét)")
    s.ret("api", "w", "2.1.9: điểm, đáp án, nhận xét")
    s.ret("w", "u", "2.1.10: Hiển thị kết quả")
    s.close()
    return s


def _chat():
    s = Seq([("u", "Giáo viên", "actor", 30), ("w", "ChatBot", "boundary", 106), ("api", "API + LangGraph", "control", 188),
             ("ag", "Tác tử\ngpt-4o-mini", "control", 274), ("t", "Công cụ", "control", 354), ("db", "MongoDB", "entity", 428)])
    s.msg("u", "w", "1: Yêu cầu giao bài", dy=10)
    s.msg("w", "api", "1.1: POST /api/agent/chat")
    s.self_("api", "1.1.1: guard_in,\nroute")
    s.msg("api", "ag", "1.1.2: create_assignment")
    s.msg("ag", "t", "1.1.3: gọi công cụ")
    s.msg("t", "db", "1.1.4: đọc, lưu nháp")
    s.ret("db", "t", "1.1.5: dữ liệu")
    s.self_("t", "1.1.6: interrupt()")
    s.ret("t", "api", "1.1.7: dừng chờ duyệt")
    s.msg("api", "db", "1.1.8: lưu phiên trò chuyện")
    s.ret("api", "w", "1.1.9: pending")
    s.ret("w", "u", "1.1.10: Thẻ xác nhận")
    s.msg("u", "w", "2: Duyệt và tạo")
    s.msg("w", "api", "2.1: resume: approve")
    s.msg("api", "t", "2.1.1: chạy tiếp công cụ")
    s.msg("t", "db", "2.1.2: tạo bài tập, lưu đề")
    s.ret("t", "ag", "2.1.3: kết quả")
    s.ret("ag", "api", "2.1.4: câu trả lời")
    s.self_("api", "2.1.5: guard_out")
    s.msg("api", "db", "2.1.6: lưu phiên")
    s.ret("api", "w", "2.1.7: response")
    s.ret("w", "u", "2.1.8: Hiển thị")
    return s


seq_login = _seq_figure("seq_login", _login)
seq_video = _seq_figure("seq_video", _video)
seq_ocr = _seq_figure("seq_ocr", _ocr)
seq_quiz = _seq_figure("seq_quiz", _quiz)
seq_chat = _seq_figure("seq_chat", _chat)


# ============================================================ TRẠNG THÁI
def _state(c, x, y, w, h, name):
    _rect(c, x, y, w, h, r=8)
    mtxt(c, x + w / 2, y + h / 2, name, w - 4, fs=7)


@dim("state_board", 460, 200)
def state_board(c, dw, dh):
    w, h, y = 80, 30, 96
    xs = [10, 130, 250, 370]
    for x, n in zip(xs, ["processing", "review_layout", "extracting_content", "completed"]):
        _state(c, x, y, w, h, n)
    start_node(c, xs[0] + w / 2, 184, r=6)
    _ln(c, [(xs[0] + w / 2, 178), (xs[0] + w / 2, y + h)], head="open")
    _lab(c, xs[0] + w / 2 + 4, 152, "tải ảnh", anchor="l")
    end_node(c, xs[3] + w / 2, 184, r=7)
    _ln(c, [(xs[3] + w / 2, y + h), (xs[3] + w / 2, 177)], head="open")
    for i, t in enumerate(["layout xong", "xác nhận", "OCR xong"]):
        _ln(c, [(xs[i] + w, y + h / 2), (xs[i + 1], y + h / 2)], head="open")
        _lab(c, (xs[i] + w + xs[i + 1]) / 2, y + h / 2 + 3, t, fs=6)
    cx = xs[1] + w / 2
    _ln(c, [(cx - 18, y + h), (cx - 18, y + h + 16), (cx + 18, y + h + 16), (cx + 18, y + h)], head="open")
    _lab(c, cx, y + h + 20, "sửa nhãn / xóa vùng")
    _state(c, 190, 18, 80, 30, "error")
    _ln(c, [(xs[0] + w / 2, y), (xs[0] + w / 2, 33), (190, 33)], head="open")
    _lab(c, 120, 37, "phân tích lỗi")
    _ln(c, [(xs[2] + w / 2, y), (xs[2] + w / 2, 33), (270, 33)], head="open")
    _lab(c, 340, 37, "trích xuất lỗi")


@dim("state_assign", 460, 150)
def state_assign(c, dw, dh):
    w, h, y = 92, 34, 66
    xs = [40, 190, 340]
    for x, n in zip(xs, ["Được giao\n(chưa nộp)", "Đang làm bài", "Đã nộp\n(có điểm, nhận xét)"]):
        _state(c, x, y, w, h, n)
    start_node(c, 14, y + h / 2, r=6)
    _ln(c, [(20, y + h / 2), (xs[0], y + h / 2)], head="open")
    for i, t in enumerate(["mở tab Quiz", "nộp bài (200)"]):
        _ln(c, [(xs[i] + w, y + h / 2), (xs[i + 1], y + h / 2)], head="open")
        _lab(c, (xs[i] + w + xs[i + 1]) / 2, y + h / 2 + 3, t)
    cx = xs[2] + w / 2
    _ln(c, [(cx - 20, y + h), (cx - 20, y + h + 18), (cx + 20, y + h + 18), (cx + 20, y + h)], head="open")
    _lab(c, cx, y + h + 22, "nộp lại / 409")
    end_node(c, cx, 20, r=7)
    _ln(c, [(cx, y), (cx, 27)], head="open")
    _lab(c, cx + 5, 44, "xóa bài tập", anchor="l")


# ============================================================ PHÂN TẦNG, PACKAGE
def _folder(c, x, y, w, h, title, tab=None, fs=7.2):
    """Gói UML (x, y góc trái dưới); tên đặt giữa, sát mép trên."""
    tab = tab or w * 0.38
    _rect(c, x, y + h, tab, 8)
    _rect(c, x, y, w, h)
    txt(c, x + w / 2, y + h - 10, title, fs=fs, font=FB)


def _grid(c, x, y, w, h, items, cols, bh=15, fs=6.3):
    """Các phần tử con của gói, xếp từ trên xuống."""
    bw = (w - 8 - (cols - 1) * 4) / cols
    for i, t in enumerate(items):
        r, k = divmod(i, cols)
        yy = y + h - 16 - bh - r * (bh + 3)
        _rect(c, x + 4 + k * (bw + 4), yy, bw, bh)
        mtxt(c, x + 4 + k * (bw + 4) + bw / 2, yy + bh / 2, t, bw - 2, fs=fs, lead=7.2)


@dim("arch_layers", 460, 390)
def arch_layers(c, dw, dh):
    layers = [
        ("Tầng giao diện (React 19, Vite, TypeScript, Tailwind CSS)",
         ["Teacher\nDashboard", "Student\nDashboard", "Quiz &\nLeaderboard", "ChatBot", "Video\nUploader"]),
        ("Tầng dịch vụ phía khách",
         ["AuthContext", "BoardContext", "api.ts", "videoProcessor.ts\n(SSE)", "gemini.ts\n(LLM client)"]),
        ("Tầng API và nghiệp vụ (FastAPI, JWT, phân quyền, hạn mức)",
         ["auth_routes", "lecture_routes\nassignment_routes", "submission_routes", "agent_routes", "main.py\nboard, video, OCR, PDF"]),
        ("Tầng AI và xử lý",
         ["video_service\nYOLOv8 + median", "mineru_service\nbố cục, OCR", "pdf_generator\nReportLab", "agent\nLangGraph, tools", "guardrails\nrubric, stats"]),
        ("Tầng dữ liệu và dịch vụ ngoài",
         ["MongoDB Atlas", "OpenAI\ngpt-4o-mini", "OpenAI\ngpt-4o-mini,\ngpt-4.1-mini", "Gemini\nOCR chữ", "Langfuse\n(tùy chọn)"]),
    ]
    y = dh - 14
    for i, (title, items) in enumerate(layers):
        _folder(c, 8, y - 54, 444, 54, title, tab=70)
        _grid(c, 8, y - 54, 444, 54, items, 5, bh=30)
        if i < len(layers) - 1:
            _ln(c, [(230, y - 54), (230, y - 70)], head="open", dash=(4, 3))
        y -= 78


@dim("pkg_frontend", 460, 420)
def pkg_frontend(c, dw, dh):
    _folder(c, 4, 4, 452, dh - 16, "smart-whiteboard-digitizer / src", tab=90, fs=7.6)
    P = {}

    def box(k, x, y, w, h, title, items, cols=1):
        _folder(c, x, y, w, h, title, tab=46, fs=7)
        _grid(c, x, y, w, h, items, cols)
        P[k] = (x, y, w, h)

    box("main", 165, 340, 130, 36, "main.tsx", ["Router + Provider"])
    box("pages", 24, 238, 170, 78, "pages", ["Login, Register", "Teacher, Student", "Lecture, Assignment", "AssignmentView", "Leaderboard", "Students"], 2)
    box("app", 266, 252, 170, 50, "App.tsx", ["Workspace số hóa"])
    box("comp", 24, 140, 170, 66, "components", ["Layout, Navbar", "ProtectedRoute", "ChatBot, ChatChart", "VideoUploader"], 2)
    box("ctx", 266, 140, 170, 66, "contexts", ["AuthContext", "BoardContext"])
    box("lib", 24, 62, 170, 48, "lib", ["http, gemini", "videoProcessor", "mathText, ..."], 3)
    box("svc", 266, 62, 170, 48, "services", ["api.ts"])
    box("types", 165, 12, 130, 30, "types.ts (mọi gói dùng)", [])
    d = (4, 3)
    for pts in [
        [(165, 352), (109, 352), (109, 324)],                    # main -> pages
        [(194, 277), (266, 277)],                                # pages -> App
        [(109, 238), (109, 214)],                                # pages -> components
        [(160, 238), (282, 214)],                                # pages -> contexts
        [(282, 252), (160, 214)],                                # App -> components
        [(370, 252), (370, 214)],                                # App -> contexts
        [(194, 165), (266, 165)],                                # components -> contexts
        [(109, 140), (109, 118)],                                # components -> lib
        [(351, 140), (351, 118)],                                # contexts -> services
        [(266, 86), (194, 86)],                                  # services -> lib
        [(194, 150), (244, 150), (244, 94), (266, 94)],          # components -> services
        [(24, 270), (13, 270), (13, 86), (24, 86)],              # pages -> lib
        [(194, 250), (230, 250), (230, 100), (266, 100)],        # pages -> services
        [(436, 277), (448, 277), (448, 86), (436, 86)],          # App -> services
    ]:
        _ln(c, pts, head="open", dash=d)


@dim("pkg_backend", 460, 350)
def pkg_backend(c, dw, dh):
    _folder(c, 4, 4, 452, dh - 16, "smart-whiteboard-digitizer / backend", tab=96, fs=7.6)

    def box(x, y, w, h, title, items, cols=1):
        _folder(c, x, y, w, h, title, tab=42, fs=7)
        _grid(c, x, y, w, h, items, cols, bh=14)

    box(14, 186, 128, 108, "main.py", ["FastAPI app", "Board CRUD", "video, OCR, PDF", "proxy OpenAI"])
    box(166, 186, 128, 108, "routes", ["auth, lecture", "assignment", "submission", "agent"])
    box(318, 186, 128, 108, "agent", ["graph, agent", "tools, prompts", "guardrails, rubric", "sessions, observability"])
    box(14, 72, 128, 76, "dịch vụ AI", ["video_service, temporal", "mineru_service", "pdf_generator"])
    box(166, 72, 128, 76, "bảo mật, nghiệp vụ", ["auth, security, grading", "assignment_service", "student_service, db_setup"])
    box(318, 72, 128, 76, "công cụ, kiểm thử", ["evals", "scripts", "tests"])
    _folder(c, 14, 14, 432, 30, "Hạ tầng", tab=40, fs=7)
    txt(c, 230, 21, "MongoDB Atlas, OpenAI, Gemini, trọng số YOLOv8 và MinerU", fs=6.6)
    d = (4, 3)
    for pts in [
        [(142, 240), (166, 240)],     # main -> routes
        [(294, 240), (318, 240)],     # routes -> agent
        [(60, 186), (60, 156)],       # main -> dịch vụ AI
        [(128, 186), (180, 156)],     # main -> bảo mật
        [(230, 186), (230, 156)],     # routes -> bảo mật
        [(332, 186), (280, 156)],     # agent -> bảo mật
        [(404, 156), (404, 186)],     # evals -> agent
        [(78, 72), (78, 52)],
        [(230, 72), (230, 52)],
        [(318, 200), (306, 200), (306, 52)],   # agent -> hạ tầng
    ]:
        _ln(c, pts, head="open", dash=d)


# ============================================================ TRIỂN KHAI
def _node(c, x, y, w, h, stereo, name, d=6):
    c.saveState()
    c.setLineWidth(LW)
    c.setFillColor(BLUE)
    for pts in ([(x, y + h), (x + d, y + h + d), (x + w + d, y + h + d), (x + w, y + h)],
                [(x + w, y), (x + w + d, y + d), (x + w + d, y + h + d), (x + w, y + h)]):
        p = c.beginPath()
        p.moveTo(*pts[0])
        for q in pts[1:]:
            p.lineTo(*q)
        p.close()
        c.drawPath(p, stroke=1, fill=1)
    c.rect(x, y, w, h, stroke=1, fill=1)
    c.restoreState()
    txt(c, x + w / 2, y + h - 9, "<<%s>>" % stereo, fs=6.2)
    txt(c, x + w / 2, y + h - 17.5, name, fs=6.8, font=FB)


def _artifact(c, x, y, w, h, name):
    _rect(c, x, y, w, h)
    txt(c, x + w / 2, y + h - 8.5, "<<artifact>>", fs=5.8)
    mtxt(c, x + w / 2, y + (h - 9) / 2, name, w - 4, fs=6.4, font=FB, lead=7.4)
    ix, iy = x + w - 9, y + h - 10
    c.saveState()
    c.setLineWidth(0.5)
    p = c.beginPath()
    p.moveTo(ix, iy)
    p.lineTo(ix + 6, iy)
    p.lineTo(ix + 6, iy + 5)
    p.lineTo(ix + 4, iy + 7.5)
    p.lineTo(ix, iy + 7.5)
    p.close()
    c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


@dim("deploy", 460, 358)
def deploy(c, dw, dh):
    c.translate(0, -36)
    _node(c, 6, 280, 118, 98, "device", "Máy người dùng")
    _node(c, 14, 286, 100, 66, "executionEnvironment", "Trình duyệt web", d=5)
    _artifact(c, 22, 292, 84, 28, "React SPA")

    _folder(c, 176, 160, 270, 220, "Railway", tab=60)
    _node(c, 188, 168, 240, 184, "executionEnvironment", "Docker container")
    _node(c, 198, 176, 220, 144, "executionEnvironment", "Python: FastAPI + Uvicorn (1 worker)", d=5)
    _artifact(c, 206, 262, 98, 30, "backend (FastAPI)")
    _artifact(c, 312, 262, 98, 30, "dist (React build)")
    _artifact(c, 206, 224, 98, 30, "yolov8n-seg.pt")
    _artifact(c, 312, 224, 98, 30, "trọng số MinerU")
    _artifact(c, 206, 186, 98, 30, "PyTorch CPU,\nOpenCV")

    def cloud(x, y, w, h, title, items):
        _folder(c, x, y, w, h, title, tab=40, fs=6.8)
        for i, t in enumerate(items):
            _artifact(c, x + 5, y + h - 42 - i * 30, w - 10, 27, t)

    cloud(6, 40, 104, 80, "OpenAI API", ["gpt-4o-mini,\ngpt-4.1-mini"])
    cloud(120, 40, 96, 80, "Gemini API", ["gemini flash"])
    cloud(226, 40, 112, 80, "MongoDB Atlas", ["CSDL (8 collection)"])
    cloud(348, 40, 104, 80, "Hugging Face", ["kho mô hình MinerU"])
    _folder(c, 6, 164, 130, 62, "Máy chủ giám sát (tùy chọn)", tab=40, fs=6.6)
    _artifact(c, 26, 172, 90, 28, "Langfuse")

    _ln(c, [(130, 330), (188, 330)])
    _lab(c, 152, 334, "<<HTTPS>>", fs=6)
    _lab(c, 152, 320, "REST, SSE", fs=6)
    _ln(c, [(188, 260), (160, 260), (160, 186), (116, 186)], dash=(4, 3))
    _lab(c, 162, 240, "<<HTTPS>> trace", fs=6, bg=WHITE)
    for x, xb, ym, label in [(206, 58, 148, "<<HTTPS>>"), (232, 168, 138, "<<HTTPS>>"),
                             (282, 282, 148, "<<TLS>>"), (400, 400, 148, "<<HTTPS>>")]:
        pts = [(x, 160), (x, ym), (xb, ym), (xb, 128)] if x != xb else [(x, 160), (x, 128)]
        _ln(c, pts)
        _lab(c, xb, 132, label, fs=6, bg=WHITE)


# ============================================================ CSDL
ROW = 10


def _key(c, x, y, fk=False):
    c.saveState()
    c.setLineWidth(0.5)
    c.setStrokeColor(C("#8A6D00"))
    c.setFillColor(C("#FFD84A"))
    c.circle(x + 2, y + 3, 2.1, stroke=1, fill=1)
    c.setStrokeColor(C("#B08900"))
    c.setLineWidth(1.1)
    c.line(x + 4, y + 3, x + 8.5, y + 3)
    c.line(x + 7, y + 3, x + 7, y + 1.2)
    c.restoreState()
    if fk:
        c.saveState()
        c.setLineWidth(0.9)
        c.setStrokeColor(C("#1E7B33"))
        c.line(x + 1, y - 0.5, x + 5.5, y + 1.5)
        c.line(x + 5.5, y + 1.5, x + 3, y + 2.3)
        c.restoreState()


def _colicon(c, x, y):
    c.saveState()
    c.setLineWidth(0.4)
    c.setFillColor(WHITE)
    c.rect(x + 0.5, y, 7.5, 6, stroke=1, fill=1)
    c.setFillColor(C("#5B8FD6"))
    c.rect(x + 0.5, y + 4, 7.5, 2, stroke=0, fill=1)
    c.line(x + 3, y, x + 3, y + 4)
    c.line(x + 5.5, y, x + 5.5, y + 4)
    c.restoreState()


def _table(c, x, ytop, w, name, rows):
    """rows: (khóa 'pk'|'fk'|'', tên, kiểu, cho phép trống)."""
    h = 15 + ROW * len(rows) + 3
    _rect(c, x, ytop - h, w, h, fill=ORANGE, r=6)
    _ln(c, [(x, ytop - 15), (x + w, ytop - 15)])
    txt(c, x + w / 2, ytop - 10.5, name, fs=7.4, font=FB)
    for i, (key, col, typ, null) in enumerate(rows):
        y = ytop - 15 - (i + 1) * ROW + 2.5
        if i:
            c.saveState()
            c.setStrokeColor(C("#FBE3CC"))
            c.setLineWidth(0.5)
            c.line(x + 1, y + 7.5, x + w - 1, y + 7.5)
            c.restoreState()
        if key:
            _key(c, x + 3, y, fk=key == "fk")
        else:
            _colicon(c, x + 3, y)
        font = FB if key else F
        txt(c, x + 14, y + 0.5, col, fs=6.2, anchor="l", font=font)
        txt(c, x + w - 46, y + 0.5, typ, fs=6.2, anchor="l", font=font)
        if null:
            txt(c, x + w - 6, y + 0.5, "N", fs=6.4, font=FB)
    return (x, ytop - h, w, h)


def _foot(c, p, q, many, optional=False):
    """Ký hiệu chân quạ tại đầu p; q là điểm kế tiếp trên đường."""
    d = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / d, (q[1] - p[1]) / d
    nx, ny = -uy, ux
    at = lambda a, b: (p[0] + ux * a + nx * b, p[1] + uy * a + ny * b)
    if many:
        for b in (-3.5, 0, 3.5):
            _ln(c, [at(6, 0), at(0, b)])
        c.saveState()
        c.setLineWidth(0.6)
        c.setFillColor(WHITE)
        c.circle(*at(8.6, 0), 2.1, stroke=1, fill=1)
        c.restoreState()
    else:
        _ln(c, [at(4, -3.5), at(4, 3.5)])
        if optional:
            c.saveState()
            c.setLineWidth(0.6)
            c.setFillColor(WHITE)
            c.circle(*at(8.6, 0), 2.1, stroke=1, fill=1)
            c.restoreState()


def _fk(c, pts, a_many=False, b_many=True, label=None, at=None, a_opt=False, b_opt=False):
    _ln(c, pts, dash=(4, 3))
    _foot(c, pts[0], pts[1], a_many, a_opt)
    _foot(c, pts[-1], pts[-2], b_many, b_opt)
    if label:
        _lab(c, at[0], at[1], label, fs=5.8, bg=WHITE)


@dim("erd", 460, 600)
def erd(c, dw, dh):
    W = 128
    X = [6, 166, 326]
    top = dh - 4
    lec = _table(c, X[0], top - 40, W, "lectures", [("pk", "_id", "objectId", 0), ("fk", "teacher_id", "string", 0), ("", "title", "string", 0), ("", "description", "string", 0), ("fk", "board_ids", "array", 0), ("", "video_url", "string", 1), ("", "created_at", "string", 0)])
    brd = _table(c, X[1], top, W, "boards", [("pk", "_id", "string", 0), ("fk", "owner_id", "string", 0), ("", "timestamp", "number", 0), ("", "title", "string", 0), ("", "summary", "string", 0), ("", "text", "string", 0), ("", "math", "array", 1), ("", "diagrams", "array", 1), ("", "contentBlocks", "array", 1), ("", "status", "string", 0), ("", "category", "string", 1), ("", "aspectRatio", "double", 1), ("", "layoutText", "string", 1), ("", "originalImage", "string", 0), ("", "thumbnail", "string", 1), ("", "pdfData", "string", 1), ("", "flashcards", "array", 1), ("", "quiz_questions", "array", 1)])
    drf = _table(c, X[2], top - 40, W, "agent_drafts", [("pk", "_id", "objectId", 0), ("fk", "teacher_id", "string", 0), ("fk", "board_id", "string", 0), ("", "questions", "array", 0), ("", "difficulty", "string", 0), ("", "status", "string", 0), ("", "title", "string", 1), ("fk", "assigned_to", "array", 1), ("fk", "assignment_id", "string", 1)])
    r2 = top - 250
    ses = _table(c, X[0], r2, W, "agent_sessions", [("pk", "_id", "objectId", 0), ("fk", "user_id", "string", 0), ("", "session_id", "string", 0), ("", "title", "string", 0), ("", "messages", "array", 0), ("", "last_intent", "string", 1), ("", "updated_at", "date", 0)])
    usr = _table(c, X[1], r2, W, "users", [("pk", "_id", "objectId", 0), ("", "email", "string", 0), ("", "password_hash", "string", 0), ("", "full_name", "string", 0), ("", "role", "string", 0), ("", "avatar_color", "string", 0), ("", "created_at", "string", 0)])
    asg = _table(c, X[2], r2, W, "assignments", [("pk", "_id", "objectId", 0), ("fk", "teacher_id", "string", 0), ("fk", "board_id", "string", 0), ("", "title", "string", 0), ("", "quiz_questions", "array", 0), ("", "flashcards", "array", 0), ("fk", "assigned_to", "array", 0), ("", "due_date", "string", 1), ("", "created_at", "string", 0)])
    r3 = top - 420
    att = _table(c, X[0], r3, W, "attempts", [("pk", "_id", "objectId", 0), ("fk", "assignment_id", "string", 0), ("fk", "student_id", "string", 0), ("", "started_at", "string", 0)])
    sub = _table(c, X[2], r3, W, "submissions", [("pk", "_id", "objectId", 0), ("fk", "assignment_id", "string", 0), ("fk", "student_id", "string", 0), ("", "answers", "array", 0), ("", "score", "double", 0), ("", "total_questions", "int", 0), ("", "time_spent_sec", "int", 0), ("", "strengths", "string", 1), ("", "improvements", "string", 1), ("", "submitted_at", "string", 0)])
    cls = _table(c, X[1], r3 - 22, W, "classes", [("pk", "_id", "objectId", 0), ("fk", "teacher_id", "string", 0), ("", "name", "string", 0), ("", "code", "string", 0), ("fk", "student_ids", "array", 0), ("", "created_at", "string", 0)])
    T = lambda t: t[1] + t[3]
    ux0, ux1 = X[1], X[1] + W
    # lectures N-N boards
    y = T(lec) - 24
    _fk(c, [(X[0] + W, y), (X[1], y)], a_many=True, label="N - N", at=(150, y + 4))
    # boards 1-N agent_drafts
    y = T(drf) - 24
    _fk(c, [(X[1] + W, y), (X[2], y)], label="board_id", at=(310, y + 5))
    # users 1-N boards
    _fk(c, [(230, T(usr)), (230, brd[1])], label="owner_id", at=(230, (T(usr) + brd[1]) / 2 - 3))
    # users 1-N lectures / agent_drafts
    _fk(c, [(ux0 + 24, T(usr)), (ux0 + 24, r2 + 14), (70, r2 + 14), (70, lec[1])], label="teacher_id", at=(110, r2 + 17))
    _fk(c, [(ux1 - 24, T(usr)), (ux1 - 24, r2 + 8), (350, r2 + 8), (350, drf[1])], label="teacher_id", at=(318, r2 + 11))
    # users 1-N agent_sessions
    y = T(usr) - 30
    _fk(c, [(ux0, y), (X[0] + W, y)], label="user_id", at=(150, y + 5))
    # users 1-N assignments (teacher_id) và N-N (assigned_to)
    y = T(usr) - 24
    _fk(c, [(ux1, y), (X[2], y)], label="teacher_id", at=(310, y + 5))
    y = T(usr) - 66
    _fk(c, [(ux1, y), (X[2], y)], a_many=True, label="assigned_to", at=(310, y + 5))
    # boards 1-N assignments
    xg = X[2] - 9
    _fk(c, [(X[1] + W, brd[1] + 26), (xg, brd[1] + 26), (xg, T(asg) - 8), (X[2], T(asg) - 8)])
    _lab(c, xg, brd[1] - 12, "board_id", fs=5.8, bg=WHITE)
    # agent_drafts 0..1 - 0..1 assignments
    _fk(c, [(430, drf[1]), (430, T(asg))], a_opt=True, b_many=False, b_opt=True, label="assignment_id", at=(430, (drf[1] + T(asg)) / 2 - 3))
    # assignments 1-N submissions
    _fk(c, [(420, asg[1]), (420, T(sub))], label="assignment_id", at=(420, (asg[1] + T(sub)) / 2 - 3))
    # users 1-N submissions, attempts
    ym = r3 + 12
    _fk(c, [(ux1 - 28, usr[1]), (ux1 - 28, ym), (350, ym), (350, T(sub))], label="student_id", at=(318, ym + 3))
    _fk(c, [(ux0 + 28, usr[1]), (ux0 + 28, ym), (100, ym), (100, T(att))], label="student_id", at=(146, ym + 3))
    # users 1-N classes (teacher_id) và N-N (student_ids)
    _fk(c, [(218, usr[1]), (218, T(cls))], label="teacher_id", at=(218, ym - 7))
    _fk(c, [(250, usr[1]), (250, T(cls))], a_many=True, label="student_ids", at=(250, ym - 17))
    # assignments 1-N attempts
    yb = 8
    _fk(c, [(X[2] + W, asg[1] + 12), (458, asg[1] + 12), (458, yb), (70, yb), (70, att[1])], label="assignment_id", at=(230, yb + 3))
    # chú giải
    ly = sub[1] - 8
    _key(c, 340, ly)
    txt(c, 352, ly + 0.5, "khóa chính", fs=6, anchor="l")
    _key(c, 396, ly, fk=True)
    txt(c, 408, ly + 0.5, "tham chiếu", fs=6, anchor="l")
    for i, t in enumerate(["N: trường có thể trống", "Nét đứt: tham chiếu,", "không cưỡng chế"]):
        txt(c, 340, ly - 11 - i * 8, t, fs=6, anchor="l")
