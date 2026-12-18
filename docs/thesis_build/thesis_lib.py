# -*- coding: utf-8 -*-
"""Thư viện dựng đồ án theo mẫu LaTeX của PTIT bằng ReportLab."""
import os
import re
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT, TA_CENTER
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table,
                                TableStyle, PageBreak, Flowable, KeepTogether, Image,
                                CondPageBreak, NextPageTemplate)

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
PAGE_W, PAGE_H = A4
LM = RM = 92
TM, BM = 80, 78
FW = PAGE_W - LM - RM           # chiều rộng khung chữ

# ---------------------------------------------------------------- fonts
SUP = "/System/Library/Fonts/Supplemental/"
pdfmetrics.registerFont(TTFont("Pal", SUP + "Times New Roman.ttf"))
pdfmetrics.registerFont(TTFont("Pal-I", SUP + "Times New Roman Italic.ttf"))
pdfmetrics.registerFont(TTFont("Pal-B", SUP + "Times New Roman Bold.ttf"))
pdfmetrics.registerFont(TTFont("Pal-BI", SUP + "Times New Roman Bold Italic.ttf"))
pdfmetrics.registerFontFamily("Pal", normal="Pal", bold="Pal-B", italic="Pal-I", boldItalic="Pal-BI")
pdfmetrics.registerFont(TTFont("Cour", SUP + "Courier New.ttf"))
pdfmetrics.registerFont(TTFont("Cour-B", SUP + "Courier New Bold.ttf"))
pdfmetrics.registerFont(TTFont("Cour-I", SUP + "Courier New Italic.ttf"))
pdfmetrics.registerFont(TTFont("Cour-BI", SUP + "Courier New Bold Italic.ttf"))
pdfmetrics.registerFontFamily("Cour", normal="Cour", bold="Cour-B", italic="Cour-I", boldItalic="Cour-BI")
pdfmetrics.registerFont(TTFont("Ar", SUP + "Arial.ttf"))
pdfmetrics.registerFont(TTFont("Ar-B", SUP + "Arial Bold.ttf"))
pdfmetrics.registerFont(TTFont("Ar-I", SUP + "Arial Italic.ttf"))
pdfmetrics.registerFont(TTFont("Ar-BI", SUP + "Arial Bold Italic.ttf"))
pdfmetrics.registerFontFamily("Ar", normal="Ar", bold="Ar-B", italic="Ar-I", boldItalic="Ar-BI")
pdfmetrics.registerFont(TTFont("AU", "/Library/Fonts/Arial Unicode.ttf"))
pdfmetrics.registerFont(TTFont("TNR", SUP + "Times New Roman.ttf"))

# Palatino thường thiếu glyph “ớ”; dùng Times New Roman cho riêng ký tự này.
MISSING_IN_PAL = "ớ"


def text_width(s, font, fs):
    if font != "Pal":
        return pdfmetrics.stringWidth(s, font, fs)
    w = 0
    for ch in s:
        w += pdfmetrics.stringWidth(ch, "TNR" if ch in MISSING_IN_PAL else font, fs)
    return w


def draw_text(c, x, y, s, font, fs, anchor="l"):
    """Vẽ chuỗi, thay thế font cho các ký tự Palatino thiếu."""
    if anchor == "r":
        x -= text_width(s, font, fs)
    elif anchor == "c":
        x -= text_width(s, font, fs) / 2
    if font != "Pal" or not any(ch in s for ch in MISSING_IN_PAL):
        c.setFont(font, fs)
        c.drawString(x, y, s)
        return
    buf = ""
    for ch in s + "\0":
        if ch in MISSING_IN_PAL or ch == "\0":
            if buf:
                c.setFont(font, fs)
                c.drawString(x, y, buf)
                x += pdfmetrics.stringWidth(buf, font, fs)
                buf = ""
            if ch != "\0":
                c.setFont("TNR", fs)
                c.drawString(x, y, ch)
                x += pdfmetrics.stringWidth(ch, "TNR", fs)
        else:
            buf += ch

BODY = 13
LEAD = 18


def PS(name, **kw):
    base = dict(fontName="Pal", fontSize=BODY, leading=LEAD, alignment=TA_JUSTIFY, textColor=colors.black)
    base.update(kw)
    return ParagraphStyle(name, **base)


ST = {
    "body": PS("body", firstLineIndent=16, spaceAfter=3),
    "body0": PS("body0", spaceAfter=3),
    "bullet": PS("bullet", leftIndent=30, bulletIndent=14, spaceAfter=2.5),
    "chapter": PS("chapter", fontName="Pal-B", fontSize=20, leading=26, alignment=TA_LEFT, spaceAfter=18, spaceBefore=6),
    "uchapter": PS("uchapter", fontName="Pal-B", fontSize=20, leading=26, alignment=TA_LEFT, spaceAfter=16, spaceBefore=6),
    "sec": PS("sec", fontName="Pal-B", fontSize=16, leading=21, alignment=TA_LEFT, spaceBefore=15, spaceAfter=8, keepWithNext=1),
    "usec": PS("usec", fontName="Pal-B", fontSize=16, leading=21, alignment=TA_LEFT, spaceBefore=15, spaceAfter=8, keepWithNext=1),
    "sub": PS("sub", fontName="Pal-B", fontSize=14, leading=19, alignment=TA_LEFT, spaceBefore=11, spaceAfter=5, keepWithNext=1),
    "run": PS("run", fontName="Pal-B", fontSize=BODY, leading=LEAD, alignment=TA_LEFT, spaceBefore=7, spaceAfter=2, keepWithNext=1),
    "cap": PS("cap", fontSize=11.5, leading=14.5, alignment=TA_CENTER, spaceBefore=3, spaceAfter=8),
    "cell": PS("cell", fontSize=11.5, leading=14.2, alignment=TA_LEFT),
    "cellb": PS("cellb", fontName="Pal-B", fontSize=11.5, leading=14.2, alignment=TA_LEFT),
    "cellc": PS("cellc", fontSize=11.5, leading=14.2, alignment=TA_CENTER),
    "cellhd": PS("cellhd", fontName="Pal-B", fontSize=11.5, leading=14.2, alignment=TA_LEFT),
    "title0": PS("title0", fontName="Pal-B", fontSize=17, leading=23, alignment=TA_LEFT, spaceAfter=14),
    "abstract": PS("abstract", alignment=TA_JUSTIFY, firstLineIndent=28, spaceAfter=7, leading=18),
    "front": PS("front", alignment=TA_JUSTIFY, firstLineIndent=0, spaceAfter=7, leading=18),
    "refs": PS("refs", fontSize=12, leading=15, leftIndent=26, firstLineIndent=-26, spaceAfter=4.5, alignment=TA_LEFT),
    "code": ParagraphStyle("code", fontName="Cour", fontSize=7.9, leading=9.6, textColor=colors.black,
                           leftIndent=0, alignment=TA_LEFT),
}


# ---------------------------------------------------------------- state
def roman(n):
    vals = [(10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    s = ""
    for v, r in vals:
        while n >= v:
            s += r
            n -= v
    return s


class State:
    def __init__(self):
        self.mode = "none"      # none | roman | arabic
        self.base = 1
        self.header = ""
        self.plain = set()
        self.labels = {}
        self.toc = []           # (level, num, text, label)
        self.lof = []           # (num, text, label)
        self.lot = []
        self.prev = None

    def label_for(self, phys):
        if self.mode == "none":
            return ""
        n = phys - self.base + 1
        return roman(n) if self.mode == "roman" else str(n)


class SetNumbering(Flowable):
    def __init__(self, state, mode, header=None, plain=False):
        super().__init__()
        self.state, self.mode, self.header, self.plain = state, mode, header, plain
        self.width = self.height = 0

    def wrap(self, aw, ah):
        return 0, 0

    def draw(self):
        st = self.state
        phys = self.canv.getPageNumber()
        if self.mode != st.mode:
            st.mode = self.mode
            st.base = phys
        if self.header is not None:
            st.header = self.header
        if self.plain:
            st.plain.add(phys)


class SetHeader(SetNumbering):
    def __init__(self, state, header, plain=False):
        super().__init__(state, None, header, plain)

    def draw(self):
        st = self.state
        if self.header is not None:
            st.header = self.header
        if self.plain:
            st.plain.add(self.canv.getPageNumber())


class Entry(Flowable):
    """Cờ ghi nhận mục lục/danh sách hình/bảng; không chiếm chỗ."""
    def __init__(self, state, kind, level=0, num="", text=""):
        super().__init__()
        self.state, self.kind, self.level, self.num, self.text = state, kind, level, num, text
        self.width = self.height = 0
        self.keepWithNext = 1

    def wrap(self, aw, ah):
        return 0, 0

    def draw(self):
        st = self.state
        phys = self.canv.getPageNumber()
        lab = st.label_for(phys)
        if self.kind == "toc":
            st.toc.append((self.level, self.num, self.text, lab))
        elif self.kind == "lof":
            st.lof.append((self.num, self.text, lab))
        elif self.kind == "lot":
            st.lot.append((self.num, self.text, lab))


class TocLine(Flowable):
    def __init__(self, level, num, text, label, width=FW, num_w=None):
        super().__init__()
        self.level, self.num, self.text, self.label, self.w = level, num, text, label, width
        self.num_w = num_w
        if level == 0:
            self.font, self.fs, self.indent, self.gap = "Pal-B", 12.5, 0, 6
        elif level == 1:
            self.font, self.fs, self.indent, self.gap = "Pal", 12.5, 0, 0
        else:
            self.font, self.fs, self.indent, self.gap = "Pal", 12.5, 22, 0
        if num_w is None:
            self.num_w = {0: 20, 1: 34, 2: 46}.get(level, 34)
        self.lead = self.fs + 3.6

    def wrap(self, aw, ah):
        tw = self.w - self.indent - self.num_w - 36
        self.lines = simpleSplit(self.text, self.font, self.fs, tw) or [""]
        self.height = self.lead * len(self.lines) + self.gap
        return self.w, self.height

    def draw(self):
        c = self.canv
        y = self.height - self.fs - self.gap + 2
        for i, ln in enumerate(self.lines):
            if i == 0 and self.num:
                draw_text(c, 0 + self.indent, y, self.num, self.font, self.fs)
            draw_text(c, self.indent + self.num_w, y, ln, self.font, self.fs)
            if i == len(self.lines) - 1:
                tx = self.indent + self.num_w + text_width(ln, self.font, self.fs) + 4
                px = self.w - text_width(self.label, self.font, self.fs)
                if self.level > 0:
                    dw = pdfmetrics.stringWidth(". ", "Pal", self.fs)
                    x = tx
                    c.setFont("Pal", self.fs)
                    while x + dw < px - 6:
                        c.drawString(x, y, ".")
                        x += dw
                draw_text(c, self.w, y, self.label, self.font, self.fs, anchor="r")
            y -= self.lead


class Fig(Flowable):
    """Hình vẽ bằng canvas: draw_fn(canvas, w, h) trong hệ tọa độ thiết kế (dw x dh)."""
    def __init__(self, draw_fn, dw, dh, width=None):
        super().__init__()
        self.fn, self.dw, self.dh = draw_fn, dw, dh
        self.w = min(width or FW, FW)
        self.scale = self.w / dw
        self.h = dh * self.scale

    def wrap(self, aw, ah):
        s = self.scale
        if self.h > ah - 40:
            s = (ah - 40) / self.dh
            self.scale = s
            self.w, self.h = self.dw * s, self.dh * s
        return self.w, self.h

    def draw(self):
        c = self.canv
        c.saveState()
        c.scale(self.scale, self.scale)
        self.fn(c, self.dw, self.dh)
        c.restoreState()


class Equation(Flowable):
    def __init__(self, text, num):
        super().__init__()
        self.text, self.num = text, num

    def wrap(self, aw, ah):
        self.p = Paragraph(self.text, PS("eq", fontName="AU", fontSize=11, leading=15, alignment=TA_CENTER))
        _, h = self.p.wrap(FW - 70, ah)
        self.h = h + 12
        return FW, self.h

    def draw(self):
        self.p.drawOn(self.canv, 35, 6)
        self.canv.setFont("Pal", BODY)
        self.canv.drawRightString(FW, self.h / 2 - 3, "(%s)" % self.num)


# ---------------------------------------------------------------- page decoration
def make_doc(path, state, title, author):
    doc = BaseDocTemplate(path, pagesize=A4, leftMargin=LM, rightMargin=RM, topMargin=TM, bottomMargin=BM,
                          title=title, author=author, creator="ReportLab", subject="Đồ án tốt nghiệp đại học")
    frame = Frame(LM, BM, FW, PAGE_H - TM - BM, id="main", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)

    def on_cover(c, d):
        draw_cover(c, d)

    def on_page_end(c, d):
        phys = c.getPageNumber()
        lab = state.label_for(phys)
        if not lab:
            return
        c.saveState()
        if phys in state.plain:
            c.setFont("Pal", 11)
            c.drawCentredString(PAGE_W / 2, 44, lab)
        else:
            try:
                odd = (int(lab) % 2 == 1) if lab.isdigit() else None
            except ValueError:
                odd = None
            if odd is None:   # số La Mã: lẻ/chẵn theo vị trí
                odd = ((phys - state.base + 1) % 2 == 1)
            y = PAGE_H - 56
            c.setFont("Pal-I", 11.5)
            hdr = state.header
            if odd:
                c.drawString(LM, y, hdr)
                c.setFont("Pal", 11.5)
                c.drawRightString(PAGE_W - RM, y, lab)
            else:
                c.setFont("Pal", 11.5)
                c.drawString(LM, y, lab)
                c.setFont("Pal-I", 11.5)
                c.drawRightString(PAGE_W - RM, y, hdr)
            c.setLineWidth(0.5)
            c.line(LM, y - 6, PAGE_W - RM, y - 6)
        c.restoreState()

    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[frame], onPage=on_cover),
        PageTemplate(id="main", frames=[frame], onPageEnd=on_page_end),
    ])
    return doc


COVER = {}


def draw_cover(c, d):
    cv = COVER
    c.saveState()
    border = os.path.join(ASSETS, "tpl_X4.png")
    if os.path.exists(border):
        c.drawImage(border, 30, 30, PAGE_W - 60, PAGE_H - 60, mask=None)
    cx = PAGE_W / 2
    c.setFont("Pal-B", 13.5)
    c.drawCentredString(cx, PAGE_H - 97, "HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG")
    c.drawCentredString(cx, PAGE_H - 114, "KHOA CÔNG NGHỆ THÔNG TIN 1")
    c.setLineWidth(0.8)
    c.line(cx - 112, PAGE_H - 126, cx - 38, PAGE_H - 126)
    c.setFont("Pal-B", 11)
    c.drawCentredString(cx, PAGE_H - 129, "o0o")
    c.line(cx + 38, PAGE_H - 126, cx + 112, PAGE_H - 126)
    logo = os.path.join(ASSETS, "tpl_Im25.png")
    if os.path.exists(logo):
        c.drawImage(logo, cx - 72, PAGE_H - 345, 144.9, 179.8, mask="auto")
    c.setFont("Pal-B", 25)
    c.drawCentredString(cx, PAGE_H - 414, "ĐỒ ÁN")
    c.drawCentredString(cx, PAGE_H - 452, "TỐT NGHIỆP ĐẠI HỌC")
    c.setFont("Pal-B", 15)
    y = PAGE_H - 500
    for ln in cv["title_lines"]:
        c.drawCentredString(cx, y, ln)
        y -= 21
    c.setFont("Pal-B", 11)
    y = PAGE_H - 625
    x1, x2 = 96, 246
    for label, vals in cv["info"]:
        c.setFont("Pal-B", 11)
        c.drawString(x1, y, label)
        for i, v in enumerate(vals):
            c.drawString(x2, y - 16 * i, v)
        y -= 16 * max(1, len(vals)) + 10
    c.setFont("Pal", 11.5)
    c.drawCentredString(cx, 56, cv["place_year"])
    c.restoreState()
