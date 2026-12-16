"""Vẽ các vùng bố cục do hệ thống phát hiện (step=layout, không OCR, không tốn phí) lên ảnh bảng.

Dùng:  python -m scripts.draw_layout <ảnh> [<ảnh> ...] --out <thư mục>
Màu: xanh lá = chữ, đỏ = công thức, xanh dương = hình/bảng, xám = nhãn khác.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image, ImageDraw  # noqa: E402

from scripts.eval_layout import map_label  # noqa: E402

COLORS = {"Text": (30, 150, 60), "Math": (210, 30, 30), "Graph": (30, 80, 220), None: (130, 130, 130)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("images", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    import mineru_service as ms
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for p in a.images:
        img = Image.open(p).convert("RGB")
        w, h = img.size
        res = ms.analyze_image(img, step="layout")
        d = ImageDraw.Draw(img)
        counts = {}
        for r in res.regions:
            c = map_label(r.label, ms)
            counts[c] = counts.get(c, 0) + 1
            b = r.bbox
            d.rectangle([b["x"] * w, b["y"] * h, (b["x"] + b["width"]) * w, (b["y"] + b["height"]) * h], outline=COLORS[c], width=3)
        img.save(out / (Path(p).stem + "_layout.jpg"), quality=90)
        print(Path(p).name, len(res.regions), counts)


if __name__ == "__main__":
    main()
