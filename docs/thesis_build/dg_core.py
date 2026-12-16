# -*- coding: utf-8 -*-
"""Bộ công cụ vẽ sơ đồ UML bằng canvas ReportLab (hệ tọa độ y hướng lên)."""
import math
from reportlab.lib import colors
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
import thesis_lib  # noqa: F401  (đăng ký font)

F, FB, FI = "Ar", "Ar-B", "Ar-I"
BLK = colors.black
C = lambda h: colors.HexColor(h)

# bảng màu dịu, dùng nhất quán
FILL_UC = C("#E8F1FB")
FILL_BOX = C("#FFFFFF")
FILL_SYS = C("#F6F9FD")
FILL_A = C("#FFF4D6")
FILL_B = C("#E6F4EA")
FILL_C = C("#FDE8E8")
FILL_D = C("#EDE7F6")
FILL_G = C("#F0F0F0")


def tw(s, font=F, fs=8):
    return pdfmetrics.stringWidth(s, font, fs)


def txt(c, x, y, s, fs=8, font=F, anchor="c", color=BLK):
    c.setFillColor(color)
    c.setFont(font, fs)
    if anchor == "c":
        c.drawCentredString(x, y, s)
    elif anchor == "l":
        c.drawString(x, y, s)
    else:
        c.drawRightString(x, y, s)


def mtxt(c, cx, cy, s, w, fs=8, font=F, color=BLK, lead=None, anchor="c"):
    """Văn bản nhiều dòng, căn giữa theo (cx, cy)."""
    lead = lead or fs * 1.22
    lines = []
    for part in s.split("\n"):
        lines += simpleSplit(part, font, fs, w) or [""]
    h = lead * len(lines)
    y = cy + h / 2 - fs * 0.82
    c.setFillColor(color)
    c.setFont(font, fs)
    for ln in lines:
        if anchor == "c":
            c.drawCentredString(cx, y, ln)
        else:
            c.drawString(cx - w / 2, y, ln)
        y -= lead
    return h


def rbox(c, x, y, w, h, text="", fs=8, fill=FILL_BOX, stroke=BLK, lw=0.8, r=4, font=F, dash=None, tcolor=BLK, anchor="c"):
    c.saveState()
    c.setLineWidth(lw)
    c.setStrokeColor(stroke)
    c.setFillColor(fill)
    if dash:
        c.setDash(*dash)
    c.roundRect(x, y, w, h, r, stroke=1, fill=1)
    c.restoreState()
    if text:
        mtxt(c, x + w / 2, y + h / 2, text, w - 8, fs=fs, font=font, color=tcolor, anchor=anchor)


def ell(c, cx, cy, rx, ry, text="", fs=7.6, fill=FILL_UC, stroke=BLK, lw=0.8, font=F, dash=None):
    c.saveState()
    c.setLineWidth(lw)
    c.setStrokeColor(stroke)
    c.setFillColor(fill)
    if dash:
        c.setDash(*dash)
    c.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, stroke=1, fill=1)
    c.restoreState()
    if text:
        mtxt(c, cx, cy, text, rx * 1.55, fs=fs, font=font)


def diamond(c, cx, cy, w, h, text="", fs=7.2, fill=FILL_A):
    c.saveState()
    c.setLineWidth(0.8)
    c.setFillColor(fill)
    p = c.beginPath()
    p.moveTo(cx - w / 2, cy)
    p.lineTo(cx, cy + h / 2)
    p.lineTo(cx + w / 2, cy)
    p.lineTo(cx, cy - h / 2)
    p.close()
    c.drawPath(p, stroke=1, fill=1)
    c.restoreState()
    if text:
        mtxt(c, cx, cy, text, w * 0.62, fs=fs)


def start_node(c, cx, cy, r=5):
    c.saveState()
    c.setFillColor(BLK)
    c.circle(cx, cy, r, stroke=0, fill=1)
    c.restoreState()


def end_node(c, cx, cy, r=6):
    c.saveState()
    c.setLineWidth(0.9)
    c.setFillColor(colors.white)
    c.circle(cx, cy, r, stroke=1, fill=1)
    c.setFillColor(BLK)
    c.circle(cx, cy, r - 2.6, stroke=0, fill=1)
    c.restoreState()


def actor(c, x, y, label, fs=8, scale=1.0):
    """Người que: (x, y) là chân; cao khoảng 40*scale."""
    s = scale
    c.saveState()
    c.setLineWidth(1.0)
    c.setStrokeColor(BLK)
    c.setFillColor(colors.white)
    c.circle(x, y + 34 * s, 5.5 * s, stroke=1, fill=1)
    c.line(x, y + 28.5 * s, x, y + 14 * s)
    c.line(x - 9 * s, y + 24 * s, x + 9 * s, y + 24 * s)
    c.line(x, y + 14 * s, x - 8 * s, y + 2 * s)
    c.line(x, y + 14 * s, x + 8 * s, y + 2 * s)
    c.restoreState()
    mtxt(c, x, y - 9, label, 80, fs=fs, font=F)


def _head(c, x1, y1, x2, y2, kind, size=5.2):
    ang = math.atan2(y2 - y1, x2 - x1)
    a1, a2 = ang + math.radians(155), ang - math.radians(155)
    p1 = (x2 + size * math.cos(a1), y2 + size * math.sin(a1))
    p2 = (x2 + size * math.cos(a2), y2 + size * math.sin(a2))
    c.saveState()
    c.setDash()
    if kind == "open":
        c.setLineWidth(0.8)
        c.line(p1[0], p1[1], x2, y2)
        c.line(p2[0], p2[1], x2, y2)
    elif kind in ("filled", "tri"):
        pth = c.beginPath()
        pth.moveTo(x2, y2)
        pth.lineTo(*p1)
        pth.lineTo(*p2)
        pth.close()
        c.setFillColor(BLK if kind == "filled" else colors.white)
        c.setLineWidth(0.8)
        c.drawPath(pth, stroke=1, fill=1)
    elif kind == "diamond":
        back = (x2 + size * 2 * math.cos(ang + math.pi), y2 + size * 2 * math.sin(ang + math.pi))
        pth = c.beginPath()
        pth.moveTo(x2, y2)
        pth.lineTo(*p1)
        pth.lineTo(*back)
        pth.lineTo(*p2)
        pth.close()
        c.setFillColor(BLK)
        c.drawPath(pth, stroke=1, fill=1)
    c.restoreState()


def arrow(c, pts, head="open", dash=None, lw=0.8, label=None, lpos=0.5, lfs=7, ldx=0, ldy=4, color=BLK, lbg=True, seg=None):
    """Mũi tên theo đường gấp khúc pts; nhãn đặt trên đoạn dài nhất (hoặc seg)."""
    c.saveState()
    c.setLineWidth(lw)
    c.setStrokeColor(color)
    if dash:
        c.setDash(*dash)
    p = c.beginPath()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    c.drawPath(p, stroke=1, fill=0)
    c.restoreState()
    if head:
        _head(c, pts[-2][0], pts[-2][1], pts[-1][0], pts[-1][1], head)
    if label:
        segs = list(zip(pts[:-1], pts[1:]))
        if seg is None:
            seg = max(range(len(segs)), key=lambda i: math.hypot(segs[i][1][0] - segs[i][0][0], segs[i][1][1] - segs[i][0][1]))
        (ax, ay), (bx, by) = segs[seg]
        mx, my = ax + (bx - ax) * lpos + ldx, ay + (by - ay) * lpos + ldy
        w = tw(label, FI, lfs) + 4
        if lbg:
            c.saveState()
            c.setFillColor(colors.white)
            c.setStrokeColor(colors.white)
            c.rect(mx - w / 2, my - 2, w, lfs + 2.5, stroke=0, fill=1)
            c.restoreState()
        txt(c, mx, my, label, fs=lfs, font=FI)


def line(c, pts, dash=None, lw=0.8, color=BLK):
    arrow(c, pts, head=None, dash=dash, lw=lw, color=color)


def classbox(c, x, ytop, w, name, attrs=(), methods=(), fill=FILL_BOX, fs=7.2, stereotype=None, head_fill=C("#DCE9F7")):
    """Hộp lớp; (x, ytop) = góc trái-trên. Trả về (x, y_bottom, w, h)."""
    lh = fs * 1.38
    hh = 17 + (9 if stereotype else 0)
    ah = max(6, lh * len(attrs) + 6)
    mh = (lh * len(methods) + 6) if methods else 0
    h = hh + ah + mh
    y = ytop - h
    c.saveState()
    c.setLineWidth(0.8)
    c.setFillColor(fill)
    c.rect(x, y, w, h, stroke=1, fill=1)
    c.setFillColor(head_fill)
    c.rect(x, ytop - hh, w, hh, stroke=1, fill=1)
    c.restoreState()
    if stereotype:
        txt(c, x + w / 2, ytop - 9, "«%s»" % stereotype, fs=6.4, font=FI)
        txt(c, x + w / 2, ytop - hh + 5, name, fs=8.2, font=FB)
    else:
        txt(c, x + w / 2, ytop - hh + 5.5, name, fs=8.2, font=FB)
    yy = ytop - hh - lh + 2
    for a in attrs:
        txt(c, x + 4, yy, a, fs=fs, anchor="l")
        yy -= lh
    if methods:
        c.line(x, ytop - hh - ah, x + w, ytop - hh - ah)
        yy = ytop - hh - ah - lh + 2
        for m in methods:
            txt(c, x + 4, yy, m, fs=fs, anchor="l")
            yy -= lh
    return (x, y, w, h)


# ------------------------------------------------------------------ sequence
def sequence(c, dw, dh, parts, steps, top=None, step=22, actors=(), box_w=84, label_fs=7.2):
    """
    parts: [(name, x)] ; steps: danh sách
      ('msg', a, b, text)   - gọi đồng bộ (mũi tên đặc)
      ('async', a, b, text) - bất đồng bộ (mũi tên mở)
      ('ret', a, b, text)   - trả về (nét đứt)
      ('self', a, text)     - tự gọi
      ('gap', h)
      ('open', label) / ('close',) - khung alt/loop
      ('note', a, text)
    """
    top = dh - 8 if top is None else top
    xs = {n: x for n, x in parts}
    bh = 26
    # đầu
    for n, x in parts:
        rbox(c, x - box_w / 2, top - bh, box_w, bh, n, fs=7.4, fill=C("#DCE9F7"), r=2, font=FB if n in actors else F)
    y = top - bh - 14
    ys = y
    # tính y từng bước
    pos = []
    prev = None
    for s in steps:
        # khung mở ngay sau lời tự gọi cần thêm chỗ cho vòng mũi tên
        if s[0] == "open" and prev == "self":
            y -= 14
        prev = s[0]
        if s[0] == "gap":
            y -= s[1]
            pos.append(y)
            continue
        if s[0] in ("open", "close"):
            y -= 8 if s[0] == "open" else 4
            pos.append(y)
            continue
        y -= step
        pos.append(y)
    bottom = y - 14
    # lifelines
    c.saveState()
    c.setDash(3, 3)
    c.setLineWidth(0.6)
    for n, x in parts:
        c.line(x, top - bh, x, bottom)
    c.restoreState()
    # activations (tự động)
    open_act = {}
    acts = []
    for s, yy in zip(steps, pos):
        if s[0] in ("msg", "async"):
            if s[2] not in open_act:
                open_act[s[2]] = yy + 5
        elif s[0] == "ret":
            if s[1] in open_act:
                acts.append((s[1], open_act.pop(s[1]), yy - 3))
    for p, y0 in open_act.items():
        acts.append((p, y0, bottom + 8))
    c.saveState()
    c.setFillColor(C("#F2F2F2"))
    c.setLineWidth(0.7)
    for p, y1, y2 in acts:
        c.rect(xs[p] - 3.2, y2, 6.4, y1 - y2, stroke=1, fill=1)
    c.restoreState()
    # khung
    stack = []
    for s, yy in zip(steps, pos):
        if s[0] == "open":
            stack.append((s[1], yy))
        elif s[0] == "close" and stack:
            lab, y0 = stack.pop()
            x0 = min(xs.values()) - box_w / 2 + 6
            x1 = max(xs.values()) + box_w / 2 - 6
            c.saveState()
            c.setLineWidth(0.7)
            c.setStrokeColor(C("#777777"))
            c.rect(x0, yy, x1 - x0, y0 - yy + 6, stroke=1, fill=0)
            c.setFillColor(C("#EEEEEE"))
            lw = tw(lab, FB, 6.8) + 10
            c.rect(x0, y0 + 6 - 11, lw, 11, stroke=1, fill=1)
            c.restoreState()
            txt(c, x0 + 5, y0 + 6 - 8.4, lab, fs=6.8, font=FB, anchor="l")
    for s, yy in zip(steps, pos):
        k = s[0]
        if k in ("msg", "async", "ret"):
            a, b, label = s[1], s[2], s[3]
            xa, xb = xs[a], xs[b]
            dx = 3.6 if xb > xa else -3.6
            x1 = xa + (3.2 if xb > xa else -3.2)
            x2 = xb - (3.2 if xb > xa else -3.2)
            arrow(c, [(x1, yy), (x2, yy)], head="filled" if k == "msg" else "open", dash=(3, 2) if k == "ret" else None,
                  label=label, lfs=label_fs, ldy=2.5, lbg=False)
        elif k == "self":
            a, label = s[1], s[2]
            x0 = xs[a] + 3.2
            arrow(c, [(x0, yy), (x0 + 20, yy), (x0 + 20, yy - 11), (x0, yy - 11)], head="open", label=None)
            txt(c, x0 + 24, yy - 6, label, fs=label_fs, font=FI, anchor="l")
        elif k == "note":
            a, label = s[1], s[2]
            w = max(60, tw(label, F, 7) + 12)
            c.saveState()
            c.setFillColor(C("#FFFBE0"))
            c.setLineWidth(0.6)
            c.rect(xs[a] - w / 2, yy - 6, w, 14, stroke=1, fill=1)
            c.restoreState()
            txt(c, xs[a], yy - 2.2, label, fs=7)
    return bottom


def need_height(n_steps, step=22, top_pad=60):
    return top_pad + n_steps * step
