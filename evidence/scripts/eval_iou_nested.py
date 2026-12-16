"""Khảo sát ngưỡng khử trùng lặp IoU > 0,8 trên hộp chuẩn của bộ dữ liệu WhiteBoard (không gọi API).

Với mỗi ảnh, xét mọi cặp hộp chuẩn thuộc lớp Text/Graph/Math (bỏ lớp WhiteBoard là cả tấm bảng):
  * cặp bị loại bởi quy tắc hiện tại:  IoU > 0,8;
  * cặp lồng nhau:  vùng giao chiếm >= 90% diện tích hộp nhỏ nhưng IoU <= 0,8 (được giữ lại);
  * cặp lồng nhau "sát ngưỡng": IoU trong (0,5; 0,8].
Dùng:  python scripts/eval_iou_nested.py ../datasets/whiteboard --out ../../docs/thesis_build/assets/iou_nested.json
"""
import argparse, collections, glob, json
from pathlib import Path

NAMES = {1: "Text", 2: "Graph", 3: "Math"}


def box(x, y, w, h):
    return [x - w / 2, y - h / 2, x + w / 2, y + h / 2]


def area(b):
    return (b[2] - b[0]) * (b[3] - b[1])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("root"); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    n_img = n_box = 0
    removed, nested, near = [], [], []
    for f in sorted(glob.glob(str(Path(a.root) / "labels" / "*" / "*.txt"))):
        rows = [t for t in (l.split() for l in open(f)) if len(t) == 5 and int(t[0]) in NAMES]
        B = [(NAMES[int(t[0])], box(*map(float, t[1:]))) for t in rows]
        n_img += 1; n_box += len(B)
        for i in range(len(B)):
            for j in range(i + 1, len(B)):
                (ca, p), (cb, q) = B[i], B[j]
                ix = max(0, min(p[2], q[2]) - max(p[0], q[0])); iy = max(0, min(p[3], q[3]) - max(p[1], q[1]))
                inter = ix * iy; union = area(p) + area(q) - inter
                if union <= 0:
                    continue
                iou = inter / union; cover = inter / max(1e-12, min(area(p), area(q)))
                rec = {"file": Path(f).name, "pair": [ca, cb], "iou": round(iou, 3), "cover_of_smaller": round(cover, 3),
                       "area_ratio": round(min(area(p), area(q)) / max(area(p), area(q)), 3)}
                if iou > 0.8:
                    removed.append(rec)
                elif cover >= 0.9:
                    nested.append(rec)
                    if iou > 0.5:
                        near.append(rec)
    by_pair = collections.Counter("/".join(sorted(r["pair"])) for r in nested)
    out = {"images": n_img, "boxes": n_box, "pairs_removed_iou_gt_08": len(removed), "pairs_nested_kept": len(nested),
           "nested_by_class_pair": dict(by_pair), "max_nested_iou": max((r["iou"] for r in nested), default=0),
           "nested_iou_gt_05": near, "removed_examples": removed[:10]}
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "removed_examples"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
