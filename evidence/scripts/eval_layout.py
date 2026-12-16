"""Đánh giá phát hiện bố cục (Text / Math / Graph) trên dataset WhiteBoard (Roboflow).

Chạy lớp layout của MinerU (step="layout", không OCR, không gọi API trả phí) trên từng ảnh,
ánh xạ nhãn PPDocLayoutV2 sang 3 lớp của dataset rồi so với box chuẩn bằng IoU.
Dùng:  python scripts/eval_layout.py ../datasets/whiteboard --out results.json [--split valid|train|all]
"""
import argparse, json, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image

CLASSES = {1: "Text", 2: "Graph", 3: "Math"}


def map_label(label, ms):
    l = label.lower()
    if l in ms.FORMULA_LABELS:
        return "Math"
    if l in ms.TEXT_LABELS:
        return "Text"
    if l in ms.DIAGRAM_LABELS or l == ms.TABLE_LABEL:
        return "Graph"
    return None


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / u if u > 0 else 0.0


def center_in(p, g):
    cx, cy = (p[0] + p[2]) / 2, (p[1] + p[3]) / 2
    return g[0] <= cx <= g[2] and g[1] <= cy <= g[3]


def match(preds, gts, ok):
    """Ghép tham lam theo (điểm khớp) giảm dần; trả về số cặp khớp."""
    pairs = sorted(((iou(p, g), i, j) for i, p in enumerate(preds) for j, g in enumerate(gts) if ok(p, g)), reverse=True)
    up, ug, n = set(), set(), 0
    for _, i, j in pairs:
        if i in up or j in ug:
            continue
        up.add(i); ug.add(j); n += 1
    return n


def prf(tp, npred, ngt):
    p = tp / npred if npred else 0.0
    r = tp / ngt if ngt else 0.0
    return {"tp": tp, "pred": npred, "gt": ngt, "precision": p, "recall": r, "f1": 2 * p * r / (p + r) if p + r else 0.0}


def load_gt(lbl, w, h):
    out = []
    if lbl.exists():
        for line in lbl.read_text().splitlines():
            t = line.split()
            if len(t) != 5 or int(t[0]) not in CLASSES:
                continue
            c, x, y, bw, bh = int(t[0]), *map(float, t[1:])
            out.append((CLASSES[c], [(x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root"); ap.add_argument("--out", required=True)
    ap.add_argument("--split", default="all"); ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    import mineru_service as ms
    root = Path(a.root)
    splits = ["train", "valid"] if a.split == "all" else [a.split]
    files = [(s, p) for s in splits for p in sorted((root / "images" / s).glob("*.jpg"))]
    if a.limit:
        files = files[:a.limit]
    thr = [0.3, 0.5]
    agg = {k: {t: [0, 0, 0] for t in thr + ["center"]} for k in list(CLASSES.values()) + ["Any"]}
    per_image, t_all = [], []
    for n, (s, p) in enumerate(files, 1):
        img = Image.open(p).convert("RGB"); w, h = img.size
        gts = load_gt(root / "labels" / s / (p.stem + ".txt"), w, h)
        t0 = time.time()
        res = ms.analyze_image(img, step="layout")
        dt = time.time() - t0; t_all.append(dt)
        preds = []
        for r in res.regions:
            c = map_label(r.label, ms)
            if c:
                b = r.bbox
                preds.append((c, [b["x"] * w, b["y"] * h, (b["x"] + b["width"]) * w, (b["y"] + b["height"]) * h], r.label))
        row = {"split": s, "image": p.name, "size": [w, h], "n_gt": len(gts), "n_pred": len(preds), "sec": round(dt, 2)}
        for cls in list(CLASSES.values()) + ["Any"]:
            P = [x[1] for x in preds if cls == "Any" or x[0] == cls]
            G = [x[1] for x in gts if cls == "Any" or x[0] == cls]
            for t in thr:
                tp = match(P, G, lambda pp, gg, t=t: iou(pp, gg) >= t)
                agg[cls][t][0] += tp; agg[cls][t][1] += len(P); agg[cls][t][2] += len(G)
            tp = match(P, G, lambda pp, gg: center_in(pp, gg) or center_in(gg, pp))
            agg[cls]["center"][0] += tp; agg[cls]["center"][1] += len(P); agg[cls]["center"][2] += len(G)
        for cls in list(CLASSES.values()) + ["Any"]:
            G = [x[1] for x in gts if cls == "Any" or x[0] == cls]
            P = [x[1] for x in preds if cls == "Any" or x[0] == cls]
            cov = agg[cls].setdefault("cover", [0, 0, 0])
            cov[0] += sum(any(center_in(g, q) for q in P) for g in G); cov[2] += len(G)
        per_image.append(row)
        print(f"[{n}/{len(files)}] {s}/{p.name} gt={len(gts)} pred={len(preds)} {dt:.1f}s", flush=True)
    summary = {cls: {str(t): (prf(*v) if t != "cover" else {"covered": v[0], "gt": v[2], "coverage": v[0] / v[2] if v[2] else 0.0}) for t, v in d.items()} for cls, d in agg.items()}
    # nhãn gốc của MinerU → số lượng (để mô tả lỗi ánh xạ)
    json.dump({"n_images": len(files), "sec_mean": sum(t_all) / max(1, len(t_all)), "summary": summary, "images": per_image},
              open(a.out, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
