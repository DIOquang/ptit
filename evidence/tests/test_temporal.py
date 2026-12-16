"""Masked Median: cấu hình cửa sổ 60 giây / 30 mẫu và các trường hợp nội dung thay đổi trong cửa sổ.

Một mẫu cách nhau 2 giây nên chỉ số mẫu t ứng với giây 2t."""
import numpy as np
import pytest

from temporal import (MEDIAN_MAX_FRAMES, SAMPLE_INTERVAL_SECONDS, WINDOW_SAMPLES, WINDOW_SECONDS,
                      WindowAccumulator, combine_frames, select_indices)

BOARD, INK = 245, 25
H, W = 40, 60
REGION = (slice(10, 20), slice(10, 30))  # nơi giáo viên viết thêm


def _window(n=WINDOW_SAMPLES, write_at=None, erase_at=None):
    frames, masks = [], []
    for t in range(n):
        f = np.full((H, W, 3), BOARD, np.uint8)
        if write_at is not None and t >= write_at:
            f[REGION] = INK
        if erase_at is not None and t < erase_at:
            f[REGION] = INK
        frames.append(f)
        masks.append(np.zeros((H, W), bool))
    return frames, masks


def _has_ink(img):
    return bool((img[REGION] < 100).mean() > 0.99)


def test_default_window_is_60_seconds_of_30_samples_every_2_seconds():
    assert (WINDOW_SECONDS, SAMPLE_INTERVAL_SECONDS) == (60, 2)
    assert WINDOW_SAMPLES == 30 and MEDIAN_MAX_FRAMES == 30


def test_every_collected_sample_enters_the_median():
    # Không còn mẫu nào được thu thập (và chạy YOLO) rồi bỏ đi.
    assert list(select_indices(WINDOW_SAMPLES)) == list(range(WINDOW_SAMPLES))


def test_select_indices_subsamples_evenly_for_denser_input():
    # Dùng trong thí nghiệm với mẫu 1 giây: 60 mẫu -> 30 khung cách đều, gồm đầu và cuối.
    idx = select_indices(60, 30)
    assert len(idx) == 30 and idx[0] == 0 and idx[-1] == 59


@pytest.mark.parametrize("n", [1, 29, 30, 31, 45, 59, 61])
def test_never_more_than_max_frames(n):
    assert len(select_indices(n, 30)) == min(n, 30)


@pytest.mark.parametrize("write_at,kept", [(0, True), (5, True), (12, True), (17, False), (25, False)])
def test_writing_during_window_with_plain_median(write_at, kept):
    # Hạn chế của trung vị: nét xuất hiện dưới một nửa số khung sẽ bị loại.
    assert _has_ink(combine_frames(*_window(write_at=write_at), tail_samples=0)) is kept


@pytest.mark.parametrize("write_at", [5, 17, 22])
def test_writing_during_window_with_stable_tail(write_at):
    assert _has_ink(combine_frames(*_window(write_at=write_at), tail_samples=7))


def test_writing_too_late_is_lost_even_with_stable_tail():
    assert not _has_ink(combine_frames(*_window(write_at=27), tail_samples=7))


def test_late_content_is_recovered_by_next_window():
    acc = WindowAccumulator(WINDOW_SAMPLES)
    frames, masks = _window(2 * WINDOW_SAMPLES, write_at=25)
    outputs = []
    for f, m in zip(frames, masks):
        full = acc.add(f, m)
        if full:
            outputs.append(combine_frames(*full, tail_samples=0))
    assert [_has_ink(o) for o in outputs] == [False, True]


def test_erased_content_late_in_window_stays_with_plain_median():
    assert _has_ink(combine_frames(*_window(erase_at=22), tail_samples=0))
    assert not _has_ink(combine_frames(*_window(erase_at=22), tail_samples=7))


def test_writing_while_teacher_occludes_region():
    # Giáo viên che vùng đang viết đến mẫu 20 (giây 40) rồi bước ra.
    frames, masks = _window(write_at=10)
    for t in range(10, 20):
        frames[t][REGION] = 90
        masks[t][REGION] = True
    # Khung nhìn thấy được: 10 khung trống trước khi viết, 10 khung có chữ sau khi bước ra.
    assert _has_ink(combine_frames(frames, masks, tail_samples=7))


def test_never_visible_pixels_are_white():
    frames, masks = _window()
    for m in masks:
        m[REGION] = True
    assert (combine_frames(frames, masks)[REGION] == 255).all()


def test_short_final_window_borrows_previous_samples():
    acc = WindowAccumulator(WINDOW_SAMPLES)
    for i in range(WINDOW_SAMPLES + 3):
        acc.add(i, i)
    frames, _ = acc.flush()
    assert frames == list(range(18, 33))   # 12 mẫu cuối của cửa sổ trước + 3 mẫu mới
    assert acc.flush() is None


def test_chunked_median_matches_direct_median():
    rng = np.random.default_rng(1)
    frames = [rng.integers(0, 256, (300, 20, 3), np.uint8) for _ in range(9)]
    masks = [rng.random((300, 20)) < 0.3 for _ in range(9)]
    direct = np.ma.median(
        np.ma.masked_array(np.stack(frames), np.repeat(np.stack(masks)[..., None], 3, 3)), axis=0
    ).filled(255).astype(np.uint8)
    assert np.array_equal(combine_frames(frames, masks), direct)


def test_video_runs_yolo_once_per_sample_interval(tmp_path):
    """Pipeline chỉ dự đoán mặt nạ ở nhịp 1 mẫu / SAMPLE_INTERVAL_SECONDS (không chạy YOLO rồi bỏ)."""
    cv2 = pytest.importorskip("cv2")
    video_service = pytest.importorskip("video_service")
    fps, seconds = 5, 25
    path = tmp_path / "v.mp4"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (64, 36))
    for _ in range(fps * seconds):
        writer.write(np.full((36, 64, 3), 240, np.uint8))
    writer.release()

    calls = []
    proc = video_service.VideoProcessor.__new__(video_service.VideoProcessor)
    proc._get_person_mask = lambda frame: (calls.append(1), np.zeros(frame.shape[:2], bool))[1]
    list(proc.process_video_stream(str(path)))
    assert len(calls) == -(-seconds // SAMPLE_INTERVAL_SECONDS)   # 25 giây -> 13 mẫu
