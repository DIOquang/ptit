# -*- coding: utf-8 -*-
"""
Thực nghiệm bổ sung trên CHÍNH mã gộp khung của hệ thống (backend/temporal.py):
  A. Nhịp lấy mẫu: 30 khung (2 giây/mẫu, cấu hình hệ thống) so với 60 khung (1 giây/mẫu).
  B. Giáo viên viết thêm / xóa nội dung trong cửa sổ.
  C. Đánh đổi của chế độ "đuôi ổn định" khi người giảng đứng yên và mặt nạ bỏ sót.
Dữ liệu mô phỏng, hạt giống cố định. Chạy: python3 experiment_window.py
"""
import json
import os
import sys
import time
import tracemalloc

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "smart-whiteboard-digitizer", "backend"))

import experiment as E  # noqa: E402
from temporal import combine_frames  # noqa: E402

K = max(3, int(min(E.H, E.W) * 0.08 * 0.5))
NEW_BOX = (330, 312, 610, 356)  # vùng trống ở góc dưới bên phải
METHODS = [("Median, 30 khung (2 giây/mẫu)", 30, 0),
           ("Median, 60 khung (1 giây/mẫu)", 60, 0),
           ("Đuôi ổn định k = 7 (thử nghiệm)", 30, 7)]


def rgb(a):
    return np.repeat(np.clip(a, 0, 255).astype(np.uint8)[..., None], 3, axis=2)


def run(frames, masks, max_frames, tail):
    out = combine_frames([rgb(f) for f in frames], list(masks), max_frames, tail)
    return out[..., 0].astype(np.float32)


def dilated(cores, k=K):
    return np.stack([E.dilate(c, k) for c in cores])


def with_new_text(board):
    img = Image.fromarray(board.astype(np.uint8))
    font = ImageFont.truetype("/System/Library/Fonts/Noteworthy.ttc", 23, index=1)
    ImageDraw.Draw(img).text((NEW_BOX[0] + 4, NEW_BOX[1] + 4), "Kết luận: F tỉ lệ a", fill=25, font=font)
    return np.asarray(img, dtype=np.float32)


def changing_sequence(before, after, change_at, n=60):
    """Nền đổi từ `before` sang `after` tại mẫu change_at; người đi qua lại như Thí nghiệm 1."""
    a, cores = E.make_sequence(before, n, speed=14, feather=6)
    b, _ = E.make_sequence(after, n, speed=14, feather=6)
    frames = np.concatenate([a[:change_at], b[change_at:]])
    return frames, dilated(cores)


def main():
    board = E.make_board()
    full = with_new_text(board)
    new_ink = (full < 128) & (board >= 128)
    res = {"kernel": K, "new_ink_px": int(new_ink.sum())}

    # ---------------------------------------------------------------- A
    frames, cores = E.make_sequence(board, 60, speed=14, feather=6)
    masks = dilated(cores)
    big = [np.full((720, 1280, 3), 240, np.uint8) for _ in range(60)]
    rng = np.random.default_rng(7)
    big_masks = [rng.random((720, 1280)) < 0.15 for _ in range(60)]
    res["frames_used"] = {}
    for max_frames in (15, 30, 60):
        out = run(frames, masks, max_frames, 0)
        tracemalloc.start()
        combine_frames(big, big_masks, max_frames, 0)
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        times = []
        for _ in range(3):
            t = time.perf_counter()
            combine_frames(big, big_masks, max_frames, 0)
            times.append(time.perf_counter() - t)
        res["frames_used"][str(max_frames)] = {
            "psnr": round(E.psnr(out, board), 2), "psnr_ink": round(E.psnr_ink(out, board, board), 2),
            "seconds_720p": round(float(np.median(times)), 2), "peak_mb_720p": round(peak / 1e6),
        }

    # ---------------------------------------------------------------- B
    res["write"], res["erase"] = {}, {}
    for t in (0, 10, 20, 25, 35, 45, 50, 55):
        fr, m = changing_sequence(board, full, t)
        res["write"][str(t)] = {n: round(float((run(fr, m, mx, tl)[new_ink] < 128).mean()), 3)
                                for n, mx, tl in METHODS}
    for t in (10, 25, 35, 45, 50):
        fr, m = changing_sequence(full, board, t)
        res["erase"][str(t)] = {n: round(float((run(fr, m, mx, tl)[new_ink] < 128).mean()), 3)
                                for n, mx, tl in METHODS}

    # Viết ở giây 50 của cửa sổ 1, rồi giữ nguyên sang cửa sổ 2.
    fr2, m2 = changing_sequence(full, full, 0)
    res["next_window_recall"] = round(float((run(fr2, m2, 30, 0)[new_ink] < 128).mean()), 3)

    # ---------------------------------------------------------------- C
    res["tradeoff"] = {}
    stand_f, stand_c = E.make_dwell_sequence(board, 60, 1.0)
    for miss in (0, 10, 20, 30):
        fr, co = E.make_sequence(board, 60, speed=14, feather=6)
        m = dilated(co)
        if miss:  # người đứng yên ở cuối cửa sổ và bộ phân vùng KHÔNG nhận ra
            fr[-miss:] = stand_f[:miss]
            m[-miss:] = False
        res["tradeoff"][str(miss)] = {n: round(E.psnr_ink(run(fr, m, mx, tl), board, board), 2)
                                      for n, mx, tl in METHODS}

    with open(os.path.join(HERE, "assets", "exp_window.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
