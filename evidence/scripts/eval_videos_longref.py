"""
Đánh giá khôi phục bảng trên video bài giảng THẬT khi KHÔNG có khung bảng sạch.

Video bài giảng trên mạng hầu như không có thời điểm giáo viên rời hẳn khỏi khung,
nên cách "6 giây cuối" của eval_videos.py không áp dụng được. Script này dùng giao
thức thay thế (ảnh tham chiếu GIẢ, không phải ảnh chụp bảng thật):

  1. Lấy mẫu 1 khung/giây, dự đoán mặt nạ người bằng YOLOv8-seg thật (bộ nhớ đệm).
  2. Chia video thành khối 15 giây; mỗi khối ước lượng nền bằng median có mặt nạ
     (mặt nạ nở ra 7 px). Các khối liên tiếp gần như không đổi tạo thành "đoạn ổn định"
     (giáo viên không viết/xóa).
  3. Trong mỗi đoạn ổn định đủ dài: cửa sổ đánh giá = 60 mẫu liên tục; ảnh tham chiếu =
     median có mặt nạ nở 15 px của các mẫu NGOÀI cửa sổ (cách cửa sổ >= 5 giây) trong
     cùng đoạn. Tham chiếu dùng khung khác thời điểm nên vị trí che khuất của người khác
     cửa sổ; chỉ so trên điểm ảnh tham chiếu quan sát được.
  4. So 5 cách gộp (như eval_videos.py) trên cửa sổ đánh giá. Cấu hình "30 khung" lấy các mẫu
     thứ 0, 2, 4, ... (một mẫu mỗi 2 giây, như hệ thống); "60 khung" dùng mọi mẫu 1 giây.

Giới hạn: tham chiếu vẫn do chính phương pháp median tạo ra (từ nhiều khung hơn và mặt
nạ rộng hơn), nên kết quả đo mức "gần với đồng thuận dài hạn", không phải sai số tuyệt đối.

  python backend/scripts/eval_videos_longref.py <thư_mục_video> --cache <thư_mục_cache>
"""
import argparse
import json
import os
import sys
import time

BACKEND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, BACKEND)

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from temporal import WINDOW_SECONDS, combine_frames, select_indices  # noqa: E402
from scripts.eval_videos import METHODS, VIDEO_EXT, ink_map  # noqa: E402

BLOCK = 15            # giây mỗi khối
BLOCK_FRAMES = 8      # số khung dùng để ước lượng nền của một khối
DILATE_BLOCK = 7
DILATE_REF = 15
MARGIN = 5            # giây đệm giữa cửa sổ đánh giá và mẫu tham chiếu
MIN_REF = 40          # số mẫu tham chiếu tối thiểu
CHANGE_T = 0.004      # tỉ lệ điểm ảnh đổi giữa hai khối liên tiếp
PHASE = 0            # vị trí lấy mẫu đầu tiên trong cửa sổ khi lấy một mẫu mỗi 2 giây (0 hoặc 1)
DEFAULT_OUT = os.path.join(BACKEND, "..", "..", "docs", "thesis_build", "assets", "real_results.json")


GT_DIR = None  # --gt-dir: thư mục chứa ảnh bảng sạch do người xác thực cung cấp, tên <videoN>_<sK>.png/.jpg


def load_ground_truth(name, tag, shape):
    """Ảnh đối chứng thật (nếu có) cho đoạn <name>_<tag>, đưa về kích thước khung đánh giá."""
    if not GT_DIR:
        return None
    for ext in (".png", ".jpg", ".jpeg"):
        path = os.path.join(GT_DIR, "%s_%s%s" % (name, tag, ext))
        if os.path.exists(path):
            img = cv2.imread(path)
            return cv2.resize(img, (shape[1], shape[0]), interpolation=cv2.INTER_AREA)
    return None


def dilate(mask, px):
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * px + 1, 2 * px + 1))
    return cv2.dilate(mask.astype(np.uint8), k).astype(bool)


def read_samples(path, processor, want=None):
    """Đọc mẫu 1 khung/giây. want=None: đọc mọi mẫu và dự đoán mặt nạ; ngược lại chỉ giữ chỉ số trong want."""
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step, n, i, frames, masks = max(1, round(fps)), 0, 0, {}, {}
    while True:
        ok = cap.grab()
        if not ok:
            break
        if n % step == 0:
            if want is None or i in want:
                ok, frame = cap.retrieve()
                small, _ = processor._resize_frame(frame)
                frames[i] = small
                if want is None:
                    masks[i] = processor._get_person_mask(small)
            i += 1
        n += 1
    cap.release()
    return frames, masks, n / fps, i


def masked_gray_median(frames, masks, dil):
    g = np.stack([cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames]).astype(np.float32)
    m = np.stack([dilate(x, dil) for x in masks])
    ma = np.ma.masked_array(g, mask=m)
    med = np.ma.median(ma, axis=0)
    valid = ~np.ma.getmaskarray(med)
    return np.ma.filled(med, 0).astype(np.float32), valid


def scan(path, processor, cache):
    if os.path.exists(cache):
        z = np.load(cache)
        return z["masks"], z["blocks"], z["valid"], float(z["duration"])
    frames, masks, duration, n = read_samples(path, processor)
    mk = np.stack([np.packbits(masks[i]) for i in range(n)])
    shape = masks[0].shape
    blocks, valids = [], []
    for b in range(0, n, BLOCK):
        idx = list(range(b, min(n, b + BLOCK)))
        sel = np.array(idx)[select_indices(len(idx), BLOCK_FRAMES)]
        med, valid = masked_gray_median([cv2.resize(frames[i], (shape[1] // 2, shape[0] // 2)) for i in sel],
                                        [cv2.resize(masks[i].astype(np.uint8), (shape[1] // 2, shape[0] // 2),
                                                    interpolation=cv2.INTER_NEAREST) for i in sel], DILATE_BLOCK)
        blocks.append(med.astype(np.uint8))
        valids.append(valid)
    np.savez_compressed(cache, masks=mk, shape=np.array(shape), blocks=np.stack(blocks),
                        valid=np.stack(valids), duration=duration)
    return mk, np.stack(blocks), np.stack(valids), duration


def block_changes(blocks, valid):
    out = []
    for a in range(1, len(blocks)):
        both = valid[a] & valid[a - 1]
        if both.sum() < 0.3 * both.size:
            out.append(1.0)
            continue
        out.append(float((np.abs(blocks[a].astype(int) - blocks[a - 1]) > 40)[both].mean()))
    return out


def stable_runs(changes, nblocks, thr):
    runs, start = [], 0
    for a, c in enumerate(changes, start=1):
        if c > thr:
            runs.append((start, a))
            start = a
    runs.append((start, nblocks))
    return runs


def evaluate_case(name, path, processor, run, packed, shape, fps_idx_total, image_dir, tag):
    lo, hi = run[0] * BLOCK, min(fps_idx_total, run[1] * BLOCK)
    # cửa sổ đánh giá nằm ở giữa đoạn
    w0 = lo + max(0, ((hi - lo) - WINDOW_SECONDS) // 2)
    w1 = w0 + WINDOW_SECONDS
    ref_idx = [i for i in range(lo, hi) if i < w0 - MARGIN or i >= w1 + MARGIN]
    if len(ref_idx) < MIN_REF or w1 > hi:
        return None
    ref_pick = [ref_idx[j] for j in select_indices(len(ref_idx), 60)]
    frames, _, _, _ = read_samples(path, processor, set(ref_pick) | set(range(w0, w1)))
    unpack = lambda i: np.unpackbits(packed[i])[: shape[0] * shape[1]].reshape(shape).astype(bool)
    ref_f = [frames[i] for i in ref_pick]
    ref_m = [dilate(unpack(i), DILATE_REF) for i in ref_pick]
    truth = combine_frames(ref_f, ref_m, max_frames=len(ref_f), tail_samples=0)
    seen = ~np.logical_and.reduce(ref_m)          # điểm ảnh tham chiếu quan sát được
    reference_type = "pseudo"
    gt = load_ground_truth(name, tag, truth.shape)
    if gt is not None:                              # ảnh bảng sạch do người xác thực cung cấp
        truth, seen, reference_type = gt, np.ones(truth.shape[:2], bool), "ground_truth"
    win_f = [frames[i] for i in range(w0, w1)]
    win_m = [unpack(i) for i in range(w0, w1)]
    none = [np.zeros_like(m) for m in win_m]
    row = {
        "name": name, "segment": tag, "scenario": "đoạn ổn định %d–%d giây (không viết/xóa)" % (lo, hi),
        "duration_sec": hi - lo, "window": [w0, w1], "reference_samples": len(ref_pick),
        "resolution": "%dx%d" % (shape[1], shape[0]),
        "person_coverage": round(float(np.mean([m.mean() for m in win_m])), 3),
        "reference_visible": round(float(seen.mean()), 4), "reference_type": reference_type, "methods": {},
    }
    os.makedirs(image_dir, exist_ok=True)
    stem = "%s_%s" % (name, tag)
    cv2.imwrite(os.path.join(image_dir, stem + "_reference.jpg"), truth)
    cv2.imwrite(os.path.join(image_dir, stem + "_sample.jpg"), win_f[len(win_f) // 2])
    for method, cfg in METHODS.items():
        t0 = time.perf_counter()
        if cfg is None:
            out = win_f[-1]
        else:
            use_mask, mx, tail = cfg
            # Cấu hình hệ thống = một mẫu mỗi 2 giây: lấy mẫu thứ 0, 2, 4, ... của cửa sổ 60 mẫu/giây.
            stride = max(1, round(len(win_f) / mx))
            sub_f, sub_m = win_f[PHASE::stride], (win_m if use_mask else none)[PHASE::stride]
            out = combine_frames(sub_f, sub_m, mx, tail)
        sec = time.perf_counter() - t0
        out2 = np.where(seen[..., None], out, truth)  # chỉ so trên điểm ảnh quan sát được
        a, b = ink_map(out2), ink_map(truth)
        k = np.ones((5, 5), np.uint8)
        p = float((a & cv2.dilate(b, k)).sum() / max(1, a.sum()))
        r = float((b & cv2.dilate(a, k)).sum() / max(1, b.sum()))
        f1 = 2 * p * r / max(1e-9, p + r)
        mae = float(np.abs(cv2.cvtColor(out2, cv2.COLOR_BGR2GRAY).astype(float)
                           - cv2.cvtColor(truth, cv2.COLOR_BGR2GRAY))[seen].mean())
        row["methods"][method] = {"mae": round(mae, 2), "precision": round(p, 3), "recall": round(r, 3),
                                  "f1": round(f1, 3), "seconds": round(sec, 2),
                                  "frames_used": 1 if cfg is None else len(win_f[PHASE::max(1, round(len(win_f) / cfg[1]))])}
        cv2.imwrite(os.path.join(image_dir, "%s_%s.jpg" % (stem, method)), out)
    return row


def summarize(rows):
    return {m: {k: round(float(np.mean([r["methods"][m][k] for r in rows])), 3)
                for k in ("mae", "precision", "recall", "f1", "seconds")} for m in METHODS}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--change", type=float, default=CHANGE_T)
    ap.add_argument("--explore", action="store_true", help="chỉ in chuỗi thay đổi giữa các khối")
    ap.add_argument("--gt-dir", default=None, help="thư mục ảnh bảng sạch thật <videoN>_<sK>.png; có ảnh thì dùng thay ảnh tham chiếu giả")
    ap.add_argument("--phase", type=int, default=0, choices=[0, 1], help="mẫu đầu tiên của nhịp 2 giây: 0 (giây chẵn) hoặc 1")
    ap.add_argument("--max-cases", type=int, default=2, help="số đoạn tối đa mỗi video")
    args = ap.parse_args()
    global PHASE, GT_DIR
    PHASE = args.phase
    GT_DIR = args.gt_dir
    os.makedirs(args.cache, exist_ok=True)
    paths = sorted(os.path.join(args.folder, f) for f in os.listdir(args.folder) if f.lower().endswith(VIDEO_EXT))
    from video_service import get_video_processor
    processor = get_video_processor()
    rows, meta = [], []
    for vi, path in enumerate(paths, start=1):
        name = "video%d" % vi
        packed, blocks, valid, duration = scan(path, processor, os.path.join(args.cache, name + ".npz"))
        shape = tuple(int(x) for x in np.load(os.path.join(args.cache, name + ".npz"))["shape"])
        ch = block_changes(blocks, valid)
        runs = [r for r in stable_runs(ch, len(blocks), args.change) if (r[1] - r[0]) * BLOCK >= WINDOW_SECONDS + 2 * MIN_REF // 2 + 2 * MARGIN]
        meta.append({"name": name, "file": os.path.basename(path), "duration_sec": round(duration, 1),
                     "samples": int(len(packed)), "resolution": "%dx%d" % (shape[1], shape[0]),
                     "person_coverage": round(float(np.mean([np.unpackbits(p)[: shape[0] * shape[1]].mean() for p in packed[::5]])), 3),
                     "stable_runs_sec": [[a * BLOCK, b * BLOCK] for a, b in runs]})
        print(name, os.path.basename(path)[:40], "dur", round(duration), "runs>=min:", [(a * BLOCK, b * BLOCK) for a, b in runs])
        if args.explore:
            print("  changes:", " ".join("%.3f" % c for c in ch))
            continue
        runs.sort(key=lambda r: r[0] - r[1])
        image_dir = os.path.join(os.path.dirname(os.path.abspath(args.out)), "real")
        for ci, run in enumerate(runs[: args.max_cases], start=1):
            row = evaluate_case(name, path, processor, run, packed, shape, len(packed), image_dir, "s%d" % ci)
            if row:
                rows.append(row)
                print("  case", row["segment"], {m: row["methods"][m]["f1"] for m in METHODS})
    if args.explore:
        return
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"protocol": "long_reference", "videos_meta": meta, "videos": rows, "summary": summarize(rows)},
                  f, ensure_ascii=False, indent=2)
    print("Saved", args.out)


if __name__ == "__main__":
    main()
