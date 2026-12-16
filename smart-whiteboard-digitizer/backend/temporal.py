"""
Gộp khung hình theo thời gian (Masked Median) cho video bảng trắng.

Cửa sổ thời gian và nhịp lấy mẫu được khai báo bằng đơn vị giây:
  * WINDOW_SECONDS          – độ dài một cửa sổ (mặc định 60 giây).
  * SAMPLE_INTERVAL_SECONDS – cứ bao nhiêu giây lấy một mẫu (mặc định 2 giây).
  * WINDOW_SAMPLES          – số mẫu trong một cửa sổ = WINDOW_SECONDS / SAMPLE_INTERVAL
                              (mặc định 30). YOLOv8-seg chỉ chạy trên các mẫu này.
  * MEDIAN_MAX_FRAMES       – trần số khung đưa vào phép trung vị; mặc định bằng
                              WINDOW_SAMPLES nên mọi mẫu đều được dùng. Chỉ hạ thấp
                              khi cần ép giới hạn bộ nhớ hoặc khi chạy thí nghiệm
                              với mẫu dày hơn (xem scripts/eval_videos.py).

Module này chỉ cần NumPy nên kiểm thử được mà không cần YOLO.
"""
import os
from typing import List, Optional

import numpy as np

WINDOW_SECONDS = max(1, int(os.getenv("WINDOW_SECONDS", "60")))
SAMPLE_INTERVAL_SECONDS = max(1, int(os.getenv("SAMPLE_INTERVAL_SECONDS", "2")))
WINDOW_SAMPLES = max(1, WINDOW_SECONDS // SAMPLE_INTERVAL_SECONDS)
MEDIAN_MAX_FRAMES = max(1, int(os.getenv("MEDIAN_MAX_FRAMES", str(WINDOW_SAMPLES))))
# 0 = trung vị toàn cửa sổ (mặc định). K > 0: bật chế độ "đuôi ổn định" thử nghiệm.
MEDIAN_TAIL_SAMPLES = max(0, int(os.getenv("MEDIAN_TAIL_SAMPLES", "0")))
TAIL_TOLERANCE = 25  # mức xám: các quan sát cuối lệch nhau không quá ngưỡng này
CHUNK_ROWS = 128     # tính theo dải hàng để giới hạn bộ nhớ đỉnh, kết quả không đổi


def select_indices(n: int, max_frames: int = MEDIAN_MAX_FRAMES) -> np.ndarray:
    """Chỉ số các mẫu được dùng: cách đều, gồm mẫu đầu và mẫu cuối."""
    if n <= max_frames:
        return np.arange(n)
    return np.unique(np.linspace(0, n - 1, max_frames).round().astype(int))


def _masked_median(stack: np.ndarray, masks: np.ndarray) -> np.ndarray:
    masked = np.ma.masked_array(stack, mask=np.repeat(masks[..., None], 3, axis=3))
    # Điểm ảnh bị che ở mọi khung được điền trắng.
    return np.ma.median(masked, axis=0).filled(255).astype(np.uint8)


def _stable_tail(stack: np.ndarray, masks: np.ndarray, base: np.ndarray, k: int) -> np.ndarray:
    """
    Với mỗi điểm ảnh, nếu k quan sát không bị che gần nhất giống nhau thì lấy
    chúng (nội dung mới viết hoặc mới xóa); nếu không thì giữ trung vị cả cửa sổ.
    """
    valid = ~masks
    # thứ hạng tính từ cuối trong số các quan sát hợp lệ: 1 = mới nhất
    rank = np.cumsum(valid[::-1], axis=0)[::-1]
    tail = valid & (rank <= k)
    enough = tail.sum(axis=0) == k
    gray = stack.astype(np.int16).sum(axis=3) // 3
    hi = np.where(tail, gray, -1).max(axis=0)
    lo = np.where(tail, gray, 999).min(axis=0)
    stable = enough & (hi - lo <= TAIL_TOLERANCE)
    recent = _masked_median(stack, ~tail)
    return np.where(stable[..., None], recent, base)


def combine_frames(
    frames: List[np.ndarray],
    masks: List[np.ndarray],
    max_frames: int = MEDIAN_MAX_FRAMES,
    tail_samples: int = MEDIAN_TAIL_SAMPLES,
) -> Optional[np.ndarray]:
    """Trả về ảnh bảng sạch (uint8, H×W×3) hoặc None nếu không có khung nào."""
    if not frames:
        return None
    idx = select_indices(len(frames), max_frames)
    height = frames[0].shape[0]
    out = np.empty_like(frames[0])
    for y in range(0, height, CHUNK_ROWS):
        stack = np.stack([frames[i][y:y + CHUNK_ROWS] for i in idx])
        m = np.stack([masks[i][y:y + CHUNK_ROWS] for i in idx]).astype(bool)
        band = _masked_median(stack, m)
        if tail_samples and len(idx) >= tail_samples:
            band = _stable_tail(stack, m, band, tail_samples)
        out[y:y + CHUNK_ROWS] = band
    return out


class WindowAccumulator:
    """
    Gom mẫu thành cửa sổ WINDOW_SAMPLES. Cửa sổ cuối quá ngắn được bù bằng các
    mẫu cuối của cửa sổ trước, để không tạo khung kết quả từ vài mẫu lẻ.
    """

    def __init__(self, window: int = WINDOW_SAMPLES):
        self.window = window
        self.min_final = max(1, window // 2)
        self.frames: list = []
        self.masks: list = []
        self._previous: tuple = ([], [])

    def add(self, frame, mask):
        """Trả về (frames, masks) khi đủ một cửa sổ, ngược lại None."""
        self.frames.append(frame)
        self.masks.append(mask)
        if len(self.frames) < self.window:
            return None
        full = (self.frames, self.masks)
        self._previous = (full[0][-self.min_final:], full[1][-self.min_final:])
        self.frames, self.masks = [], []
        return full

    def flush(self):
        """Phần còn lại ở cuối video, hoặc None nếu không còn mẫu mới."""
        if not self.frames:
            return None
        need = max(0, self.min_final - len(self.frames))
        prev_f, prev_m = self._previous
        frames = (prev_f[-need:] if need else []) + self.frames
        masks = (prev_m[-need:] if need else []) + self.masks
        self.frames, self.masks = [], []
        return frames, masks
