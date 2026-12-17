# -*- coding: utf-8 -*-
import contextlib
import re
import evidence
import os
from reportlab.platypus import (Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, Image,
                                CondPageBreak, Flowable)
from reportlab.lib import colors
from PIL import Image as PILImage
from thesis_lib import (ST, PS, FW, Fig, Equation, SetHeader, Entry, TocLine, ASSETS)

TAG = re.compile(r"(</?(?:b|i|u|font|br|sub|super|strike)(?:\s[^<>]*)?/?>)")
ENT = re.compile(r"&amp;(amp|lt|gt|nbsp|#\d+);")
CODE = re.compile(r"`([^`]+)`")


def esc(s):
    s = s.replace("&", "&amp;")
    s = ENT.sub(r"&\1;", s)
    return s.replace("<", "&lt;").replace(">", "&gt;")


def fmt(text, regular=True):
    """Chuyển markup đơn giản sang XML của ReportLab. regular=False cho đoạn có nền chữ đậm/nghiêng."""
    depth = {"b": 0, "i": 0}
    out = []
    pos = 0
    for m in CODE.finditer(text):
        out.append(_plain(text[pos:m.start()], depth, regular))
        out.append('<font name="Cour" size="9.9">' + esc(m.group(1)) + "</font>")
        pos = m.end()
    out.append(_plain(text[pos:], depth, regular))
    return "".join(out)


def _plain(seg, depth, regular):
    seg = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", seg)
    parts = TAG.split(seg)
    res = []
    for i, p in enumerate(parts):
        if i % 2 == 1:
            tag = p.lower()
            for k in ("b", "i"):
                if tag == "<%s>" % k:
                    depth[k] += 1
                elif tag == "</%s>" % k:
                    depth[k] = max(0, depth[k] - 1)
            res.append(p)
        else:
            e = esc(p)
            if regular and depth["b"] == 0 and depth["i"] == 0:
                e = e.replace("ớ", '<font name="TNR">ớ</font>')
            res.append(e)
    return "".join(res)


class Builder:
    def __init__(self, state, labels=None, cites=None):
        self.state = state
        self.collect = labels is None
        self.labels = {} if labels is None else labels
        self.cites = cites or {}
        self.story = []
        self.ch = 0
        self.sec_n = self.sub_n = self.fig_n = self.tab_n = self.eq_n = self.code_n = 0
        self.unnumbered = False
        self.appx = {}

    # ------------------------------------------------ phụ lục
    _COUNTERS = ("sec_n", "sub_n", "fig_n", "tab_n", "eq_n", "code_n")

    @contextlib.contextmanager
    def appendix(self, key, topic=None):
        """
        Nội dung tạo trong khối này được gom vào phụ lục `key` (đánh số A.1, A.2, ...) và in sau
        tài liệu tham khảo bằng emit_appendices(). `topic` là tiêu đề mục trong phụ lục.
        """
        box = self.appx.setdefault(key, {"story": [], "topics": [], "counters": dict.fromkeys(self._COUNTERS, 0)})
        saved = (self.story, self.ch, self.unnumbered, {n: getattr(self, n) for n in self._COUNTERS})
        self.story, self.ch, self.unnumbered = box["story"], key, False
        for name, value in box["counters"].items():
            setattr(self, name, value)
        try:
            if topic and topic not in box["topics"]:
                box["topics"].append(topic)
                self.sec(topic)
            yield
        finally:
            box["counters"] = {n: getattr(self, n) for n in self._COUNTERS}
            self.story, self.ch, self.unnumbered = saved[:3]
            for name, value in saved[3].items():
                setattr(self, name, value)

    def emit_appendices(self, titles):
        assert set(self.appx) <= set(titles), set(self.appx) - set(titles)
        for key, title in titles.items():
            if key not in self.appx:
                continue
            self._add(PageBreak(), SetHeader(self.state, "Phụ lục %s" % key, plain=True),
                      Entry(self.state, "toc", 0, "", "Phụ lục %s. %s" % (key, title)),
                      Paragraph("PHỤ LỤC %s: %s" % (key, fmt(title.upper(), False)), ST["chapter"]))
            self._add(*self.appx[key]["story"])

    # ------------------------------------------------ text helpers
    def rt(self, text, regular=True):
        def sub(m):
            kind, key = m.group(1), m.group(2)
            if kind == "cite":
                nums = sorted({self.cites.get(k.strip(), 0) for k in key.split(",")})
                return "[" + ", ".join(str(n) if n else "?" for n in nums) + "]"
            v = self.labels.get(kind + ":" + key, "?")
            name = {"fig": "Hình", "tab": "Bảng", "code": "Mã nguồn", "eq": ""}[kind]
            if kind == "eq":
                return "(%s)" % v
            return "%s&nbsp;%s" % (name, v)
        return fmt(re.sub(r"\{(fig|tab|code|eq|cite):([^}]+)\}", sub, text), regular)

    def _add(self, *flow):
        if not self.collect:
            self.story.extend(flow)

    def _reg(self, key, num):
        if self.collect:
            self.labels[key] = num

    # ------------------------------------------------ headings
    def chapter(self, title, header):
        self.ch += 1
        self.sec_n = self.sub_n = self.fig_n = self.tab_n = self.eq_n = self.code_n = 0
        self.unnumbered = False
        num = str(self.ch)
        self._add(PageBreak(), SetHeader(self.state, "%s. %s" % (num, header), plain=True),
                  Entry(self.state, "toc", 0, num, title),
                  Paragraph("CHƯƠNG %s: %s" % (num, fmt(title.upper(), False)), ST["chapter"]))

    def uchapter(self, title, header=None, toc=True, upper=True):
        self.unnumbered = True
        self.sec_n = self.sub_n = 0
        flows = [PageBreak(), SetHeader(self.state, header or title, plain=True)]
        if toc:
            flows.append(Entry(self.state, "toc", 0, "", title))
        flows.append(Paragraph(fmt(title.upper() if upper else title, False), ST["uchapter"]))
        self._add(*flows)

    def sec(self, title):
        if self.unnumbered:
            self._add(Entry(self.state, "toc", 1, "", title), Paragraph(fmt(title, False), ST["usec"]))
            return
        self.sec_n += 1
        self.sub_n = 0
        num = "%s.%d" % (self.ch, self.sec_n)
        self._add(Entry(self.state, "toc", 1, num, title),
                  Paragraph("%s&nbsp;&nbsp;&nbsp;&nbsp;%s" % (num, fmt(title, False)), ST["sec"]))

    def sub(self, title):
        self.sub_n += 1
        num = "%s.%d.%d" % (self.ch, self.sec_n, self.sub_n)
        self._add(Entry(self.state, "toc", 2, num, title),
                  Paragraph("%s&nbsp;&nbsp;&nbsp;%s" % (num, fmt(title, False)), ST["sub"]))

    def run(self, title):
        self._add(Paragraph(fmt(title, False), ST["run"]))

    # ------------------------------------------------ text blocks
    def p(self, text, indent=True):
        self._add(Paragraph(self.rt(text), ST["body"] if indent else ST["body0"]))

    def demo(self, lead):
        url = "https://docs.google.com/videos/d/1KxdyoSBhgal-QWKJqopRL5Yr-PFscv3o-RO1WpduiyA/play?usp=sharing"
        self._add(Paragraph(self.rt(lead) + ' <a href="%s" color="#1a4fa0">%s</a>.' % (url, url), ST["body0"]))

    def bullets(self, items, style="bullet"):
        self._add(*[Paragraph(self.rt(t), ST[style], bulletText="•") for t in items])
        self._add(Spacer(1, 3))

    def numbered(self, items):
        self._add(*[Paragraph(self.rt(t), ST["bullet"], bulletText="%d." % (i + 1)) for i, t in enumerate(items)])
        self._add(Spacer(1, 3))

    def space(self, h=6):
        self._add(Spacer(1, h))

    def pagebreak(self):
        self._add(PageBreak())

    def condbreak(self, h):
        self._add(CondPageBreak(h))

    # ------------------------------------------------ numbered objects
    def _caption(self, kind, num, text):
        return Paragraph("<b>%s %s:</b> <i>%s</i>" % (kind, num, self.rt(text)), ST["cap"])

    def table(self, label, caption, header, rows, widths=None, align=None, fs=None, keep=True):
        self.tab_n += 1
        num = "%s.%d" % (self.ch, self.tab_n)
        self._reg("tab:" + label, num)
        if self.collect:
            return
        ncol = len(header)
        widths = widths or [1.0 / ncol] * ncol
        tot = float(sum(widths))
        cw = [FW * w / tot for w in widths]
        base = ST["cell"]
        if fs:
            base = PS("cellx", fontSize=fs, leading=fs * 1.26, alignment=0)
        hdr = PS("hdrx", fontName="Pal-B", fontSize=base.fontSize, leading=base.leading, alignment=0)
        data = [[Paragraph(self.rt(h, False), hdr) for h in header]]
        spans = []
        for r in rows:
            if isinstance(r, tuple) and r and r[0] == "span":
                data.append([Paragraph(self.rt(r[1], False), hdr)] + [""] * (ncol - 1))
                spans.append(len(data) - 1)
            else:
                data.append([Paragraph(self.rt(str(c)), base) for c in r])
        t = Table(data, colWidths=cw, repeatRows=1)
        style = [("GRID", (0, 0), (-1, -1), 0.6, colors.black), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                 ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                 ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                 ("LINEBELOW", (0, 0), (-1, 0), 1.0, colors.black), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EFEFEF"))]
        for r in spans:
            style += [("SPAN", (0, r), (-1, r)), ("BACKGROUND", (0, r), (-1, r), colors.HexColor("#F6F6F6"))]
        t.setStyle(TableStyle(style))
        cap = self._caption("Bảng", num, caption)
        entry = Entry(self.state, "lot", 0, num, caption)
        total_rows = len(data)
        if keep and total_rows <= 8:
            self.story.append(KeepTogether([entry, cap, t, Spacer(1, 8)]))
        else:
            self.story.extend([entry, cap, t, Spacer(1, 8)])

    def spec(self, label, caption, rows):
        """Bảng đặc tả use case: cột trái in đậm."""
        self.tab_n += 1
        num = "%s.%d" % (self.ch, self.tab_n)
        self._reg("tab:" + label, num)
        if self.collect:
            return
        cw = [FW * 0.22, FW * 0.78]
        data = []
        for k, v in rows:
            if isinstance(v, (list, tuple)):
                v = "<br/>".join(self.rt(x) for x in v)
            else:
                v = self.rt(v)
            data.append([Paragraph(fmt(k, False), ST["cellb"]), Paragraph(v, ST["cell"])])
        t = Table(data, colWidths=cw)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.6, colors.black), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                               ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                               ("BOX", (0, 0), (-1, -1), 1.0, colors.black)]))
        nh = evidence.note_html(label)
        note = [Spacer(1, 3), Paragraph(nh, PS("evn", fontSize=10.5, leading=13, alignment=0))] if nh else []
        self.story.extend([Entry(self.state, "lot", 0, num, caption), self._caption("Bảng", num, caption), t] + note + [Spacer(1, 8)])

    def fig(self, label, caption, content, width=None):
        self.fig_n += 1
        num = "%s.%d" % (self.ch, self.fig_n)
        self._reg("fig:" + label, num)
        if self.collect:
            return
        if isinstance(content, str):
            path = content if os.path.isabs(content) else os.path.join(ASSETS, content)
            iw, ih = PILImage.open(path).size
            w = min(width or FW, FW)
            content = Image(path, width=w, height=w * ih / iw)
        nh = evidence.note_html(label)
        note = [Paragraph(nh, PS("evn", fontSize=10, leading=12.5, alignment=0))] if nh else []
        self.story.append(KeepTogether([Entry(self.state, "lof", 0, num, caption), Spacer(1, 4), content, self._caption("Hình", num, caption)] + note))

    def figrow(self, label, caption, paths, subcaps, width=None):
        """Nhiều ảnh cạnh nhau (mỗi ảnh có chú thích nhỏ)."""
        self.fig_n += 1
        num = "%s.%d" % (self.ch, self.fig_n)
        self._reg("fig:" + label, num)
        if self.collect:
            return
        n = len(paths)
        total = min(width or FW, FW)
        gap = 6
        w = (total - gap * (n - 1)) / n
        cells, subs = [], []
        small = PS("small", fontSize=8.8, leading=10.5, alignment=1)
        for p, s in zip(paths, subcaps):
            pp = p if os.path.isabs(p) else os.path.join(ASSETS, p)
            iw, ih = PILImage.open(pp).size
            cells.append(Image(pp, width=w, height=w * ih / iw))
            subs.append(Paragraph(self.rt(s), small))
        t = Table([cells, subs], colWidths=[w] * n)
        t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), gap / 2), ("RIGHTPADDING", (0, 0), (-1, -1), gap / 2),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
        nh = evidence.note_html(label)
        note = [Paragraph(nh, PS("evn", fontSize=10, leading=12.5, alignment=0))] if nh else []
        self.story.append(KeepTogether([Entry(self.state, "lof", 0, num, caption), Spacer(1, 4), t, self._caption("Hình", num, caption)] + note))

    def eq(self, label, text):
        self.eq_n += 1
        num = "%s.%d" % (self.ch, self.eq_n)
        self._reg("eq:" + label, num)
        if self.collect:
            return
        self.story.append(Equation(fmt(text), num))

    def code(self, label, caption, code):
        self.code_n += 1
        num = "%s.%d" % (self.ch, self.code_n)
        self._reg("code:" + label, num)
        if self.collect:
            return
        rows = []
        for ln in code.strip("\n").split("\n"):
            ln = ln.replace("\t", "    ")
            rows.append([Paragraph(esc(ln).replace(" ", "&nbsp;") or "&nbsp;", ST["code"])])
        t = Table(rows, colWidths=[FW])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F4F4F4")),
                               ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#999999")),
                               ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                               ("TOPPADDING", (0, 0), (-1, -1), 0.4), ("BOTTOMPADDING", (0, 0), (-1, -1), 0.4),
                               ("TOPPADDING", (0, 0), (-1, 0), 5), ("BOTTOMPADDING", (0, -1), (-1, -1), 5)]))
        cap = Paragraph("<b>Mã nguồn %s:</b> <i>%s</i>" % (num, self.rt(caption)), ST["cap"])
        if len(rows) <= 22:
            self.story.append(KeepTogether([cap, t, Spacer(1, 8)]))
        else:
            self.story.extend([cap, t, Spacer(1, 8)])

    def raw(self, *flow):
        self._add(*flow)
