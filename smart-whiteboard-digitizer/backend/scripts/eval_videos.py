"""
Đánh giá khôi phục bảng trên VIDEO THẬT (YOLOv8-seg + Masked Median).

  python backend/scripts/eval_videos.py ~/videos_bang

Cách quay: camera cố định, 1–3 phút, người giảng đứng/đi trước bảng; ít nhất hai
video có viết thêm nội dung giữa chừng; 6 giây cuối người giảng ra khỏi khung để
làm ảnh đối chứng (hoặc đặt ảnh chụp bảng cùng góc máy: <tên video>.gt.png).
Tùy chọn: <tên video>.json = {"scenario": "viết thêm ở giây 50"}.

Script lấy mẫu 1 khung/giây để có thể so sánh các cấu hình. Cửa sổ đánh giá là
WINDOW_SECONDS (60) mẫu CUỐI trước đoạn đối chứng, vì ảnh đối chứng là trạng thái
cuối của bảng. Cấu hình mặc định của hệ thống (một mẫu mỗi 2 giây) tương ứng với
masked_median_30: chọn 30 khung cách đều trong 60 khung; masked_median_60 dùng
mọi khung 1 giây để so sánh.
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

VIDEO_EXT = (".mp4", ".mov", ".avi", ".mkv", ".webm")
# tên -> (dùng mặt nạ, số khung tối đa, số mẫu đuôi)
# Khóa *_30 = 30 khung cách đều (≈ 1 mẫu/2 giây, cấu hình của hệ thống); *_60 = mọi mẫu 1 giây.
METHODS = {
    "single_frame": None,
    "median_30": (False, 30, 0),
    "masked_median_30": (True, 30, 0),
    "masked_median_60": (True, 60, 0),
    "masked_tail_30": (True, 30, 7),
}
DEFAULT_OUT = os.path.join(BACKEND, "..", "..", "docs", "thesis_build", "assets", "real_results.json")


def ink_map(img: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return cv2.adaptiveThreshold(gray, 1, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 12)


def metrics(result: np.ndarray, truth: np.ndarray) -> dict:
    """MAE mức xám và F1 nét mực (dung sai 2 px)."""
    a, b = ink_map(result), ink_map(truth)
    k = np.ones((5, 5), np.uint8)
    precision = float((a & cv2.dilate(b, k)).sum() / max(1, a.sum()))
    recall = float((b & cv2.dilate(a, k)).sum() / max(1, b.sum()))
    f1 = 2 * precision * recall / max(1e-9, precision + recall)
    mae = np.abs(cv2.cvtColor(result, cv2.COLOR_BGR2GRAY).astype(float)
                 - cv2.cvtColor(truth, cv2.COLOR_BGR2GRAY)).mean()
    return {"mae": round(float(mae), 2), "precision": round(precision, 3),
            "recall": round(recall, 3), "f1": round(f1, 3)}


def sample_video(path: str, processor):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise ValueError(f"Cannot open {path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step, n, frames, masks = max(1, round(fps)), 0, [], []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if n % step == 0:
            small, _ = processor._resize_frame(frame)
            frames.append(small)
            masks.append(processor._get_person_mask(small))
        n += 1
    cap.release()
    return frames, masks, n / fps


def evaluate(path: str, processor, gt_tail: int, image_dir: str) -> dict:
    stem = os.path.splitext(path)[0]
    name = os.path.basename(stem)
    frames, masks, duration = sample_video(path, processor)

    info = {}
    if os.path.exists(stem + ".json"):
        with open(stem + ".json", encoding="utf-8") as f:
            info = json.load(f)

    if os.path.exists(stem + ".gt.png"):
        truth = cv2.resize(cv2.imread(stem + ".gt.png"), (frames[0].shape[1], frames[0].shape[0]))
        source, tail_person = "photo", 0.0
    else:
        if len(frames) < gt_tail + 10:
            raise ValueError(f"{name}: video too short")
        tail_f, tail_m = frames[-gt_tail:], masks[-gt_tail:]
        tail_person = float(np.mean([m.mean() for m in tail_m]))
        truth = combine_frames(tail_f, tail_m, max_frames=gt_tail, tail_samples=0)
        frames, masks = frames[:-gt_tail], masks[:-gt_tail]
        source = "video_tail"

    frames, masks = frames[-WINDOW_SECONDS:], masks[-WINDOW_SECONDS:]
    row = {
        "name": name,
        "scenario": info.get("scenario", ""),
        "duration_sec": round(duration, 1),
        "resolution": f"{frames[0].shape[1]}x{frames[0].shape[0]}",
        "samples": len(frames),
        "person_coverage": round(float(np.mean([m.mean() for m in masks])), 3),
        "frames_with_person": int(sum(m.any() for m in masks)),
        "never_visible": round(float(np.logical_and.reduce(masks).mean()), 4),
        "truth_source": source,
        "truth_person_coverage": round(tail_person, 4),
        "methods": {},
    }
    os.makedirs(image_dir, exist_ok=True)
    cv2.imwrite(os.path.join(image_dir, f"{name}_truth.jpg"), truth)
    none = [np.zeros_like(m) for m in masks]
    for method, cfg in METHODS.items():
        start = time.perf_counter()
        if cfg is None:
            out, used = frames[-1], 1
        else:
            use_mask, max_frames, tail = cfg
            out = combine_frames(frames, masks if use_mask else none, max_frames, tail)
            used = len(select_indices(len(frames), max_frames))
        row["methods"][method] = {
            **metrics(out, truth), "frames_used": used,
            "seconds": round(time.perf_counter() - start, 2),
        }
        cv2.imwrite(os.path.join(image_dir, f"{name}_{method}.jpg"), out)
    return row


def summarize(videos: list) -> dict:
    return {
        m: {k: round(float(np.mean([v["methods"][m][k] for v in videos])), 3)
            for k in ("mae", "precision", "recall", "f1", "seconds")}
        for m in METHODS
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("--out", default=DEFAULT_OUT)
    parser.add_argument("--gt-tail", type=int, default=5, help="số giây cuối dùng làm đối chứng")
    args = parser.parse_args()

    paths = sorted(os.path.join(args.folder, f) for f in os.listdir(args.folder)
                   if f.lower().endswith(VIDEO_EXT))
    if not paths:
        raise SystemExit("No videos found")
    if len(paths) < 5:
        print(f"WARNING: only {len(paths)} videos; the review asks for 5-10")

    from video_service import get_video_processor

    processor = get_video_processor()
    image_dir = os.path.join(os.path.dirname(os.path.abspath(args.out)), "real")
    videos = []
    for path in paths:
        print("Processing", os.path.basename(path))
        row = evaluate(path, processor, args.gt_tail, image_dir)
        if row["truth_person_coverage"] > 0.01:
            print("  WARNING: a person is still visible in the ground-truth tail")
        videos.append(row)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"videos": videos, "summary": summarize(videos)}, f, ensure_ascii=False, indent=2)
    print("Saved", args.out)


if __name__ == "__main__":
    main()
