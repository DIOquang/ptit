"""Chạy thử trong ảnh Docker: nạp YOLO và các mô hình MinerU rồi suy luận một ảnh giả.

Không cần khóa API, không gọi dịch vụ trả phí. Lần đầu sẽ tải trọng số từ Hugging Face.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def sample_board() -> Image.Image:
    image = Image.new("RGB", (1280, 720), "white")
    draw = ImageDraw.Draw(image)
    draw.text((80, 60), "DONG DIEN KHONG DOI", fill="black", font=ImageFont.load_default(size=64))
    for row, line in enumerate(["I = q / t", "U = I . R", "P = U . I"]):
        draw.text((80, 220 + row * 130), line, fill="black", font=ImageFont.load_default(size=56))
    return image


def main() -> None:
    from video_service import get_video_processor

    get_video_processor().model(np.zeros((640, 640, 3), dtype=np.uint8), verbose=False)
    print("YOLO OK")

    from download_models import download_mineru_models

    download_mineru_models()
    import mineru_service

    image = sample_board()
    layout, _ = mineru_service._run_layout_and_formula(image)
    assert layout, "MinerU không phát hiện vùng nào"
    assert {"label", "bbox"} <= set(layout[0]), f"Khóa kết quả bố cục khác mã đang đọc: {sorted(layout[0])}"

    mineru_service._run_batch_extraction([(image.crop((60, 200, 600, 320)), False, "en")])
    result = mineru_service.analyze_image(image)
    assert result.regions, "analyze_image không trả về vùng nào"
    print(f"MinerU OK: {len(result.regions)} vùng")


if __name__ == "__main__":
    main()
