# -*- coding: utf-8 -*-
"""
Dựng đồ án tốt nghiệp (PDF) theo mẫu PTIT bằng ReportLab.
Chạy:  python3 build.py [đường_dẫn_PDF_đầu_ra]
Thông tin sinh viên/giảng viên đặt ở khối CONFIG bên dưới.
"""
import os
import sys
import glob

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.platypus import Paragraph, Spacer, PageBreak, NextPageTemplate, Flowable, Table, TableStyle
from reportlab.lib.enums import TA_RIGHT, TA_CENTER
import thesis_lib as L
from thesis_lib import (State, make_doc, ST, PS, FW, SetNumbering, SetHeader, Entry, TocLine)
from builder import Builder, fmt
import refs
from content_a import intro, ch1
from content_b import ch2
from content_c import ch3
from content_d import ch4, conclusion

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")

# ====================================================================== CONFIG
CONFIG = {
    "title": "Phát triển hệ thống số hóa bảng trắng và quản lý học tập thông minh ứng dụng trí tuệ nhân tạo",
    "cover_title_lines": ["ĐỀ TÀI: PHÁT TRIỂN HỆ THỐNG SỐ HÓA BẢNG TRẮNG", "VÀ QUẢN LÝ HỌC TẬP THÔNG MINH", "ỨNG DỤNG TRÍ TUỆ NHÂN TẠO"],
    "advisor": "TS. Đào Thị Thúy Quỳnh",
    "students": [("Phạm Minh Quang", "B22DCVT415"), ("Bùi Quang Huy", "B22DCKH049")],
    "course": "2022 – 2027",
    "program": "Đại học chính quy",
    "place_year": "Hà Nội, 2026",
    "thanks_date": "Hà Nội, tháng 11 năm 2026",
}


def prepare_images():
    """Chuyển ảnh PNG sang JPEG (giảm dung lượng PDF)."""
    for p in glob.glob(os.path.join(ASSETS, "exp_*.png")):
        out = p[:-4] + ".jpg"
        if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(p):
            PILImage.open(p).convert("RGB").save(out, quality=90)
    for p in glob.glob(os.path.join(ASSETS, "ui_*.png")):
        out = p[:-4] + ".jpg"
        if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(p):
            im = PILImage.open(p).convert("RGB")
            if im.width > 1300:
                im = im.resize((1300, int(im.height * 1300 / im.width)))
            im.save(out, quality=86)


class DotLines(Flowable):
    def __init__(self, n, lead=21):
        super().__init__()
        self.n, self.lead = n, lead

    def wrap(self, aw, ah):
        return FW, self.n * self.lead

    def draw(self):
        from reportlab.pdfbase import pdfmetrics
        c = self.canv
        c.setFont("Pal", 11.5)
        dw = pdfmetrics.stringWidth(".", "Pal", 11.5)
        s = "." * int(FW / dw)
        for i in range(self.n):
            c.drawString(0, self.n * self.lead - (i + 1) * self.lead + 6, s)


KEYWORDS = ("số hóa bảng trắng; YOLOv8-seg; median có mặt nạ; nhận dạng ký tự quang học; "
            "hệ thống quản lý học tập; trợ lý giảng dạy; tác tử gọi công cụ (LangGraph); FastAPI; kiểm soát truy cập")

ABSTRACT = [
    "Nội dung giảng dạy viết trên bảng trắng thường chỉ được lưu lại bằng ảnh chụp rời rạc, khó tìm kiếm và tái sử dụng, nhất là khi người giảng che khuất một phần bảng trong video. Đồ án xây dựng BoardVision, hệ thống web số hóa nội dung bảng và đưa nội dung đó vào một nền tảng quản lý học tập cho giáo viên và học sinh.",
    "Với video, hệ thống phân vùng người bằng YOLOv8-seg và khôi phục bảng bằng median có mặt nạ trên từng cửa sổ 60 giây (cứ 2 giây lấy một mẫu, 30 mẫu mỗi cửa sổ). Với ảnh, hệ thống phân tích bố cục, nhận dạng chữ viết tay tiếng Việt, công thức và bảng, có bước giáo viên rà soát. Từ nội dung đã số hóa, mô hình ngôn ngữ lớn sinh flashcard, câu hỏi trắc nghiệm và nhận xét. Giáo viên có thêm trợ lý dạng chatbot, xây dựng bằng LangGraph, để tìm bảng, soạn đề, giao bài (chỉ ghi sau khi giáo viên duyệt), xem thống kê và quản lý học sinh. Backend FastAPI và MongoDB kiểm tra vai trò, quyền sở hữu, phạm vi lớp học và chấm điểm phía server.",
    "Mô phỏng (không dùng kết quả phân vùng thật của YOLOv8-seg) cho thấy nội dung viết ở nửa sau cửa sổ chưa xuất hiện cho đến cửa sổ sau và nội dung xóa ở nửa sau vẫn còn trong ảnh. Bộ kiểm thử tự động xác nhận các chức năng quản lý học tập, chấm điểm và phân quyền, không phải độ chính xác của mô hình AI. Trên 5 đoạn của 3 video bài giảng thật, median có mặt nạ cho F1 nét mực cao hơn một khung đơn rõ rệt và lấy mẫu 2 giây gần như ngang lấy mẫu 1 giây; median được giữ vì ít nhạy với lỗi mặt nạ chứ không vì chính xác hơn trung bình có mặt nạ khi mặt nạ tốt. Ảnh Docker được build và chạy thử tự động trên GitHub Actions; hệ thống chưa được triển khai lại lên đám mây sau các chỉnh sửa cuối. Thử nghiệm trên 20 mục chữ và công thức cho thấy nhận dạng chữ viết tay tiếng Việt còn yếu (1–2/11 dòng chữ khớp hoàn toàn tùy lần chạy), câu hỏi AI sinh từ nội dung đã rà soát lý tưởng đạt 18/45 câu ở bản đầu và 27/30 câu sau khi thêm bước kiểm và siết bám nội dung bảng (đã tinh chỉnh trên chính tập đo); trợ lý giảng dạy được kiểm thử bằng mô hình giả và mới chạy thử 8 ca với mô hình thật (7 ca đạt), chưa được đánh giá đầy đủ.",
]

# Phân công theo mảng do nhóm xác nhận; cột thứ hai là tuần (hoặc giai đoạn hoàn thiện).
DEMO_URL = "https://docs.google.com/videos/d/1KxdyoSBhgal-QWKJqopRL5Yr-PFscv3o-RO1WpduiyA/play?usp=sharing"
REPO_URL = "https://github.com/DIOquang/ptit"

ASSIGNMENTS = [
    ("Phạm Minh Quang", [(2, "Thử nghiệm MinerU và đánh giá các mô hình OCR"),
                         (3, "Backend xử lý OCR song song bằng GPT-4o"),
                         (4, "Chuyển dữ liệu từ IndexedDB lên MongoDB Atlas"),
                         (5, "Quy trình trích xuất khung bảng từ video (YOLOv8-seg)"),
                         (5, "Chuyển xuất PDF từ client sang backend (ReportLab) và sửa lỗi hiển thị bảng"),
                         ("Hoàn thiện", "Bảo mật và kiểm thử tự động phía backend"),
                         ("Hoàn thiện", "Xây dựng lại chatbot thành trợ lý giảng dạy (LangGraph), trang quản lý học sinh")]),
    ("Bùi Quang Huy", [(1, "Khởi tạo dự án React/TypeScript, cấu hình Git và hooks"),
                       (2, "Thiết kế UI/UX trang Dashboard"),
                       (3, "Giao diện tải ảnh và hiển thị hộp bao vùng nội dung"),
                       (4, "Giao diện flashcard ôn tập"),
                       (4, "Giao diện đăng nhập, đăng ký và phân quyền hiển thị theo vai trò"),
                       (5, "Giao diện tải video, hiển thị tiến độ và khung xem trước qua SSE"),
                       (6, "Tối ưu UI/UX hệ thống quản lý học tập cho giáo viên và học sinh"),
                       (6, "Luồng giáo viên rà soát và tổ chức lại mã nguồn")]),
    ("Cả hai", [(1, "Thảo luận ý tưởng, chốt đề tài và công nghệ"),
                (6, "Kiểm thử hệ thống, hoàn thiện tài liệu và viết báo cáo"),
                (6, "Quay video trình diễn chức năng, đưa mã nguồn và bằng chứng lên GitHub")]),
]


def summary_pages(st):
    """Trang tóm tắt, từ khóa và trang phân công công việc."""
    head = PS("fmhead", fontName="Pal-B", fontSize=15, leading=20, alignment=TA_CENTER, spaceAfter=14)
    flows = [PageBreak(), SetHeader(st, "TÓM TẮT", plain=True), Entry(st, "toc", 0, "", "Tóm tắt"),
             Paragraph("TÓM TẮT", head)]
    flows += [Paragraph(fmt(t), ST["abstract"]) for t in ABSTRACT]
    flows += [Spacer(1, 6), Paragraph(fmt("**Từ khóa:** " + KEYWORDS + "."), ST["front"])]

    cell = PS("asg", fontSize=10.5, leading=14, alignment=0)
    bold = PS("asgb", fontName="Pal-B", fontSize=10.5, leading=14, alignment=0)
    rows = [[Paragraph(h, bold) for h in ("Thành viên", "Công việc phụ trách", "Tuần")]]
    spans = []
    for name, tasks in ASSIGNMENTS:
        first = len(rows)
        for i, (week, task) in enumerate(tasks):
            rows.append([Paragraph(name if i == 0 else "", bold), Paragraph(task, cell), Paragraph(str(week), cell)])
        spans.append(("SPAN", (0, first), (0, len(rows) - 1)))
    table = Table(rows, colWidths=[FW * 0.23, FW * 0.63, FW * 0.14], repeatRows=1)
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.6, colors.black), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EFEFEF"))] + spans))
    flows += [PageBreak(), SetHeader(st, "PHÂN CÔNG CÔNG VIỆC", plain=True),
              Entry(st, "toc", 0, "", "Bảng phân công công việc"),
              Paragraph("BẢNG PHÂN CÔNG CÔNG VIỆC", head), table,
              Spacer(1, 10),
              Paragraph('<b>Video trình diễn toàn bộ chức năng của hệ thống:</b><br/><a href="%s" color="#1a4fa0">%s</a>' % (DEMO_URL, DEMO_URL), cell),
              Spacer(1, 6),
              Paragraph('<b>Mã nguồn dự án (GitHub):</b><br/><a href="%s" color="#1a4fa0">%s</a>' % (REPO_URL, REPO_URL), cell)]
    return flows


def front_matter(b, st, prev):
    C = CONFIG
    flows = []
    flows += [Spacer(1, 1), NextPageTemplate("main"), PageBreak(), Spacer(1, 1), PageBreak()]
    # ---------------- Lời cảm ơn
    flows += [SetNumbering(st, "roman", header="", plain=True),
              Paragraph("LỜI CẢM ƠN", ST["title0"]), Spacer(1, 6)]
    thanks = [
        "Trước hết, chúng em xin gửi lời cảm ơn chân thành đến các thầy cô trong Học viện Công nghệ Bưu chính Viễn thông, đặc biệt là các thầy cô Khoa Công nghệ thông tin 1. Chúng em vô cùng biết ơn vì trong suốt những năm học tập, các thầy cô đã truyền đạt cho chúng em nhiều kiến thức chuyên môn quý giá, đồng thời chia sẻ kinh nghiệm thực tiễn, giúp chúng em có nền tảng vững chắc để phát triển bản thân và chuẩn bị tốt cho con đường sự nghiệp tương lai.",
        "Chúng em xin gửi lời cảm ơn đặc biệt đến %s, người đã tận tình hướng dẫn, chỉ dẫn và tạo điều kiện để chúng em hoàn thành đồ án này. Sự quan tâm và những lời khuyên quý báu của thầy cô đã giúp chúng em vượt qua nhiều khó khăn trong quá trình nghiên cứu." % C["advisor"],
        "Do thời gian có hạn và kiến thức còn hạn chế, đồ án chắc chắn vẫn còn những thiếu sót. Chúng em rất mong nhận được góp ý từ các thầy cô để đồ án được hoàn thiện hơn.",
        "Một lần nữa, chúng em xin chân thành cảm ơn!",
    ]
    flows += [Paragraph(fmt(t), ST["front"]) for t in thanks]
    right = PS("right", alignment=TA_RIGHT, leading=18, spaceAfter=0)
    flows += [Spacer(1, 10), Paragraph(C["thanks_date"], right), Paragraph("Nhóm sinh viên thực hiện", right), Spacer(1, 30)]
    flows += [Paragraph(n, right) for n, _ in C["students"]]
    # ---------------- Nhận xét
    for title in ("NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN", "NHẬN XÉT CỦA GIẢNG VIÊN PHẢN BIỆN"):
        flows += [PageBreak(), SetHeader(st, "", plain=True),
                  Paragraph(title, PS("nx", fontName="Pal-B", fontSize=15, leading=20, alignment=TA_CENTER, spaceAfter=18)),
                  DotLines(30)]
    flows += summary_pages(st)
    # ---------------- Mục lục
    flows += [PageBreak(), SetHeader(st, "MỤC LỤC", plain=True), Entry(st, "toc", 0, "", "Mục lục"),
              Paragraph("MỤC LỤC", ST["title0"])]
    if prev:
        # Mục lục chỉ liệt kê chương và mục (bỏ tiểu mục) để gọn.
        for lvl, num, text, lab in prev.toc:
            if lvl < 2:
                flows.append(TocLine(lvl, num, text, lab))
    # ---------------- Danh sách hình
    flows += [PageBreak(), SetHeader(st, "DANH SÁCH HÌNH VẼ", plain=True), Entry(st, "toc", 0, "", "Danh sách hình vẽ"),
              Paragraph("DANH SÁCH HÌNH VẼ", ST["title0"])]
    if prev:
        # Chỉ liệt kê phần chính; hình và bảng ở phụ lục đánh số theo chữ cái (A.1, B.2, ...).
        for num, text, lab in prev.lof:
            if num[0].isdigit():
                flows.append(TocLine(1, num, text, lab, num_w=36))
    # ---------------- Danh sách bảng (đánh lại số trang kiểu Ả Rập từ đây, như mẫu)
    flows += [PageBreak(), SetNumbering(st, "arabic", header="DANH SÁCH BẢNG BIỂU", plain=True),
              Entry(st, "toc", 0, "", "Danh sách bảng biểu"), Paragraph("DANH SÁCH BẢNG BIỂU", ST["title0"])]
    if prev:
        # Chỉ liệt kê phần chính; hình và bảng ở phụ lục đánh số theo chữ cái (A.1, B.2, ...).
        for num, text, lab in prev.lot:
            if num[0].isdigit():
                flows.append(TocLine(1, num, text, lab, num_w=36))
    b.raw(*flows)


APPENDICES = {
    "A": "Chi tiết thực nghiệm",
    "B": "Kiểm thử",
    "C": "Cài đặt và mã nguồn tiêu biểu",
    "D": "Giao diện hệ thống",
}


def references(b, cite_keys):
    b.uchapter("Tài liệu tham khảo", "Tài liệu tham khảo")
    num, keys = refs.numbering()
    flows = [Paragraph("[%d] %s" % (i + 1, fmt(refs.REFS[k][1])), ST["refs"]) for i, k in enumerate(keys)]
    b.raw(*flows)


def content(b, st, prev):
    front_matter(b, st, prev)
    intro(b)
    ch1(b)
    ch2(b)
    ch3(b)
    ch4(b)
    conclusion(b)
    references(b, None)
    b.emit_appendices(APPENDICES)


def run(out_path):
    prepare_images()
    cites, _ = refs.numbering()
    # lượt thu thập nhãn (đánh số hình, bảng, công thức)
    st0 = State()
    b0 = Builder(st0, None, cites)
    content(b0, st0, None)
    labels = b0.labels
    L.COVER.update({
        "title_lines": CONFIG["cover_title_lines"],
        "info": [("Giảng viên hướng dẫn:", [CONFIG["advisor"]]),
                 ("Sinh viên thực hiện:", ["%s – %s" % s for s in CONFIG["students"]]),
                 ("Niên khóa:", [CONFIG["course"]]),
                 ("Hệ đào tạo:", [CONFIG["program"]])],
        "place_year": CONFIG["place_year"],
    })
    prev = None
    last_sig = None
    for it in range(5):
        st = State()
        st.prev = prev
        b = Builder(st, labels, cites)
        content(b, st, prev)
        doc = make_doc(out_path, st, CONFIG["title"], ", ".join(n for n, _ in CONFIG["students"]))
        doc.build(b.story)
        sig = (tuple(st.toc), tuple(st.lof), tuple(st.lot))
        print("pass", it + 1, "pages:", doc.page, "toc:", len(st.toc), "lof:", len(st.lof), "lot:", len(st.lot))
        if sig == last_sig:
            break
        last_sig = sig
        prev = st
    return out_path


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "Do_an_tot_nghiep_Smart_Whiteboard_Digitizer_v5.pdf")
    print(run(os.path.abspath(out)))
