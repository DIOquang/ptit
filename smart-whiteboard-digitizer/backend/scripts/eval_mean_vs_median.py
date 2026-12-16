# -*- coding: utf-8 -*-
"""
So sánh trung bình có mặt nạ (masked mean) với median có mặt nạ trên các đoạn video thật.

Dùng lại đúng giao thức của eval_videos_longref.py (cùng đoạn ổn định, cùng ảnh tham chiếu giả,
cùng 30 mẫu cách nhau 2 giây) và chỉ thêm một cách gộp: trung bình các điểm ảnh không bị che.
Cần thư mục --cache do eval_videos_longref.py tạo (mặt nạ người đã lưu), nên không chạy lại YOLOv8-seg.

Chạy:  python -m scripts.eval_mean_vs_median <thư mục video> --cache <cache> --out <json>
Ảnh trung gian được ghi cạnh tệp --out, đặt --out ngoài assets/ để không ghi đè kết quả chính.
"""
import sys

import numpy as np

from scripts import eval_videos_longref as L
from scripts.eval_videos import METHODS

_orig = L.combine_frames


def _masked_mean(frames, masks, max_frames):
    idx = L.select_indices(len(frames), max_frames)
    f = np.stack([frames[i] for i in idx]).astype(np.float32)
    m = np.stack([masks[i] for i in idx]).astype(bool)[..., None]
    w = (~m).astype(np.float32)
    s = (f * w).sum(0)
    n = w.sum(0)
    out = np.where(n > 0, s / np.maximum(n, 1), 255.0)  # điểm bị che ở mọi khung: trắng, như median
    return np.clip(out, 0, 255).astype(np.uint8)


def combine(frames, masks, max_frames=30, tail=0, tail_samples=None):
    tail = tail if tail_samples is None else tail_samples
    if tail == -1:
        return _masked_mean(frames, masks, max_frames)
    return _orig(frames, masks, max_frames, tail)


if __name__ == "__main__":
    METHODS.clear()
    METHODS.update({"masked_median_30": (True, 30, 0), "masked_mean_30": (True, 30, -1),
                    "median_30": (False, 30, 0), "mean_30": (False, 30, -1)})
    L.combine_frames = combine
    sys.argv[0] = "eval_mean_vs_median"
    L.main()
