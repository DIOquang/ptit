# -*- coding: utf-8 -*-
"""
Thực nghiệm mô phỏng cho Masked Median Filter (Chương 3 của đồ án).

Mục đích: kiểm chứng ý tưởng khôi phục bảng trắng bị người giảng che khuất
bằng trung vị theo thời gian có mặt nạ (giống cách video_service.py cài đặt:
np.ma.median trên các pixel không thuộc vùng người).

Dữ liệu là SYNTHETIC: bảng trắng vẽ bằng font chữ viết tay, người giảng là hình
mô phỏng di chuyển ngang qua bảng. Không dùng video thật hay mô hình YOLOv8 thật;
mặt nạ được suy ra từ hình mô phỏng (có thể làm "thiếu rìa" để mô phỏng lỗi phân vùng).

Chạy:  python3 experiment.py   (cần numpy, Pillow)
Kết quả: assets/exp_*.png và assets/exp_results.json
"""
import json
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets")
os.makedirs(OUT, exist_ok=True)
W, H = 640, 360
rng = np.random.default_rng(2026)


def make_board():
    img = Image.new("L", (W, H), 245)
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("/System/Library/Fonts/Noteworthy.ttc", 30, index=1)
    small = ImageFont.truetype("/System/Library/Fonts/Noteworthy.ttc", 23, index=1)
    lines = [
        (30, 20, "Định luật II Newton", font),
        (30, 70, "F = m . a", font),
        (30, 120, "Gia tốc a = (v - v0) / t", small),
        (30, 165, "Quãng đường: s = v0.t + a.t^2 / 2", small),
        (30, 210, "Ví dụ: m = 2 kg, F = 10 N", small),
        (30, 255, "=> a = F / m = 5 m/s^2", small),
        (330, 70, "Đồ thị v - t", small),
    ]
    for x, y, t, f in lines:
        d.text((x, y), t, fill=25, font=f)
    # khung và đồ thị đơn giản
    d.rectangle((320, 105, 600, 300), outline=40, width=3)
    d.line((340, 285, 340, 120), fill=40, width=3)
    d.line((340, 285, 585, 285), fill=40, width=3)
    d.line((340, 280, 560, 150), fill=30, width=4)
    for k in range(5):
        d.line((380 + 40 * k, 281, 380 + 40 * k, 290), fill=40, width=2)
    d.line((30, 320, 300, 320), fill=60, width=3)
    return np.asarray(img, dtype=np.float32)


def person_mask(cx, w=120, feather=0):
    """Hình người đơn giản (đầu tròn + thân) có tâm ngang tại cx."""
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((cx - 28, 20, cx + 28, 80), fill=255)                 # đầu
    d.rounded_rectangle((cx - w // 2, 80, cx + w // 2, H), radius=36, fill=255)  # thân
    if feather:
        m = m.filter(ImageFilter.GaussianBlur(feather))
    return np.asarray(m, dtype=np.float32) / 255.0


def dilate(mask, k):
    if k <= 0:
        return mask
    im = Image.fromarray((mask * 255).astype(np.uint8))
    im = im.filter(ImageFilter.MaxFilter(2 * k + 1))
    return np.asarray(im) > 127


def make_sequence(board, n_frames, speed, feather=6, person_gray=70):
    """Người đi qua lại; mỗi khung = nền + người (có viền mờ do chuyển động)."""
    frames, true_masks, cores = [], [], []
    for t in range(n_frames):
        phase = (t * speed) % (2 * (W + 160))
        cx = -80 + phase if phase < W + 160 else -80 + 2 * (W + 160) - phase
        soft = person_mask(cx, feather=feather)
        core = soft > 0.5          # vùng mà bộ phân vùng "nhìn thấy"
        frame = board * (1 - soft) + person_gray * soft
        frame += rng.normal(0, 1.5, frame.shape).astype(np.float32)   # nhiễu cảm biến
        frames.append(np.clip(frame, 0, 255))
        cores.append(core)
    return np.stack(frames), np.stack(cores)


def make_dwell_sequence(board, n_frames, frac, feather=6, person_gray=70):
    """Người đứng yên giữa bảng trong frac * n_frames khung đầu, sau đó rời khỏi khung hình."""
    frames, cores = [], []
    stay = int(round(frac * n_frames))
    for t in range(n_frames):
        cx = W * 0.45 if t < stay else -300
        soft = person_mask(cx, feather=feather)
        core = soft > 0.5
        frame = board * (1 - soft) + person_gray * soft
        frame += rng.normal(0, 1.5, frame.shape).astype(np.float32)
        frames.append(np.clip(frame, 0, 255))
        cores.append(core)
    return np.stack(frames), np.stack(cores)


def psnr(a, b):
    mse = float(np.mean((a - b) ** 2))
    return 99.0 if mse == 0 else 10 * np.log10(255.0 ** 2 / mse)


def psnr_ink(a, b, ref):
    """PSNR chỉ tính trên vùng gần nét chữ của bảng chuẩn (nơi lỗi khôi phục quan trọng nhất)."""
    ink = dilate((ref < 200).astype(np.float32), 6)
    mse = float(np.mean((a[ink] - b[ink]) ** 2))
    return 99.0 if mse == 0 else 10 * np.log10(255.0 ** 2 / mse)


def ssim(a, b, win=8):
    """SSIM trung bình trên cửa sổ không chồng lấn (đủ cho so sánh tương đối)."""
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    h, w = a.shape
    vals = []
    for y in range(0, h - win + 1, win):
        for x in range(0, w - win + 1, win):
            pa, pb = a[y:y + win, x:x + win], b[y:y + win, x:x + win]
            ma, mb = pa.mean(), pb.mean()
            va, vb = pa.var(), pb.var()
            cov = ((pa - ma) * (pb - mb)).mean()
            vals.append(((2 * ma * mb + c1) * (2 * cov + c2)) / ((ma ** 2 + mb ** 2 + c1) * (va + vb + c2)))
    return float(np.mean(vals))


def masked_stat(frames, masks, fn):
    arr = frames.copy()
    arr[masks] = np.nan
    out = fn(arr, axis=0)
    # pixel nào bị che ở mọi khung -> điền trắng (255) như repo (filled(255))
    return np.where(np.isnan(out), 255.0, out)


def evaluate(frames, cores, truth, dil):
    masks = np.stack([dilate(c, dil) for c in cores])
    res = {
        "Một khung hình (không xử lý)": frames[len(frames) // 2],
        "Trung bình theo thời gian": frames.mean(axis=0),
        "Median (không mặt nạ)": np.median(frames, axis=0),
        "Trung bình có mặt nạ": masked_stat(frames, masks, np.nanmean),
        "Median có mặt nạ (đề xuất)": masked_stat(frames, masks, np.nanmedian),
    }
    return {k: v for k, v in res.items()}, masks


def to_img(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def main():
    board = make_board()
    results = {"settings": {"W": W, "H": H, "seed": 2026}}

    # --- Thí nghiệm 1: so sánh phương pháp (N=60 khung, tốc độ vừa) ---
    frames, cores = make_sequence(board, 60, speed=14, feather=6)
    k = max(3, int(min(H, W) * 0.08 * 0.5))      # cùng công thức kernel của video_service.py
    outs, masks = evaluate(frames, cores, board, k)
    exp1 = {}
    for name, img in outs.items():
        exp1[name] = {"psnr": round(psnr(img, board), 2), "psnr_ink": round(psnr_ink(img, board, board), 2), "ssim": round(ssim(img, board), 4)}
    results["exp1_methods"] = exp1
    results["exp1_kernel"] = k

    # --- Thí nghiệm 2: ảnh hưởng của giãn nở mặt nạ khi phân vùng bị hụt rìa (viền mờ rộng) ---
    fr2, co2 = make_sequence(board, 60, speed=14, feather=12)
    exp2 = {}
    for label, dil in [("0 (không giãn)", 0), ("kernel = %d (8%%)" % k, k), ("kernel = %d (16%%)" % (2 * k), 2 * k)]:
        o, _ = evaluate(fr2, co2, board, dil)
        a = o["Median có mặt nạ (đề xuất)"]
        b = o["Trung bình có mặt nạ"]
        exp2[label] = {"median_psnr_ink": round(psnr_ink(a, board, board), 2), "mean_psnr_ink": round(psnr_ink(b, board, board), 2),
                       "median_psnr": round(psnr(a, board), 2), "mean_psnr": round(psnr(b, board), 2)}
    results["exp2_dilation"] = exp2

    # --- Thí nghiệm 3: số khung hình trong cửa sổ ---
    exp3 = {}
    for n in (5, 10, 20, 30, 60):
        fr, co = make_sequence(board, n, speed=14 * 60 // n, feather=6)  # cùng quãng đường quét
        o, _ = evaluate(fr, co, board, k)
        a = o["Median có mặt nạ (đề xuất)"]
        b = o["Median (không mặt nạ)"]
        exp3[str(n)] = {"masked_psnr": round(psnr(a, board), 2), "plain_psnr": round(psnr(b, board), 2), "masked_ink": round(psnr_ink(a, board, board), 2), "plain_ink": round(psnr_ink(b, board, board), 2)}
    results["exp3_window"] = exp3

    # --- Thí nghiệm 4: người dừng lại giữa bảng trong một phần thời gian của cửa sổ ---
    exp4 = {}
    for frac in (0.2, 0.4, 0.6, 0.8, 0.95):
        fr, co = make_dwell_sequence(board, 60, frac, feather=6)
        o, _ = evaluate(fr, co, board, k)
        a = o["Median có mặt nạ (đề xuất)"]
        b = o["Median (không mặt nạ)"]
        exp4["%d%%" % round(frac * 100)] = {"masked_psnr": round(psnr(a, board), 2), "plain_psnr": round(psnr(b, board), 2),
                       "masked_ink": round(psnr_ink(a, board, board), 2), "plain_ink": round(psnr_ink(b, board, board), 2),
                       "never_visible_px": int(masks_all_covered(co, k).sum())}
    # trường hợp cực đoan: người đứng suốt cửa sổ -> vùng bị che mọi khung, không thể khôi phục
    fr, co = make_dwell_sequence(board, 60, 1.0, feather=6)
    o, _ = evaluate(fr, co, board, k)
    exp4["100%"] = {"masked_psnr": round(psnr(o["Median có mặt nạ (đề xuất)"], board), 2),
                    "plain_psnr": round(psnr(o["Median (không mặt nạ)"], board), 2),
                    "masked_ink": round(psnr_ink(o["Median có mặt nạ (đề xuất)"], board, board), 2),
                    "plain_ink": round(psnr_ink(o["Median (không mặt nạ)"], board, board), 2),
                    "never_visible_px": int(masks_all_covered(co, k).sum())}
    results["exp4_dwell"] = exp4

    # --- Ảnh minh họa cho đồ án ---
    tiles = [to_img(frames[5]), to_img(frames[30]), to_img(frames[50])]
    for i, t in enumerate(tiles):
        t.save(os.path.join(OUT, "exp_frame%d.png" % i))
    to_img(frames[30] * 0 + np.where(masks[30], 255, 0)).save(os.path.join(OUT, "exp_mask.png"))
    for key, name in [("Trung bình theo thời gian", "mean"), ("Median (không mặt nạ)", "median"),
                      ("Median có mặt nạ (đề xuất)", "masked_median")]:
        to_img(outs[key]).save(os.path.join(OUT, "exp_%s.png" % name))
    to_img(board).save(os.path.join(OUT, "exp_truth.png"))

    with open(os.path.join(OUT, "exp_results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps(results, ensure_ascii=False, indent=2))


def masks_all_covered(cores, dil):
    m = np.stack([dilate(c, dil) for c in cores])
    return m.all(axis=0)


if __name__ == "__main__":
    main()
