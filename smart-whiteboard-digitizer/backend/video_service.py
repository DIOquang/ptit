import cv2
import numpy as np
import torch
from pathlib import Path
from ultralytics import YOLO
from typing import List, Dict, Any, Tuple, Generator
import logging
import base64
from io import BytesIO
from PIL import Image
import tempfile
import os
import json
import gc

from temporal import (
    MEDIAN_MAX_FRAMES, SAMPLE_INTERVAL_SECONDS, WINDOW_SAMPLES, WINDOW_SECONDS, WindowAccumulator, combine_frames, select_indices,
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Model path
MODEL_PATH = Path(__file__).parent / "models" / "yolov8n-seg.pt"

# ── Memory-aware constants ──────────────────────────────────────────────
# Limit frame resolution to reduce memory (max 1280px on longest side)
MAX_FRAME_DIM = int(os.getenv("MAX_FRAME_DIM", "1280"))
# JPEG quality for streaming (lower = faster, less bandwidth)
STREAM_JPEG_QUALITY = int(os.getenv("STREAM_JPEG_QUALITY", "70"))
# Output JPEG quality for final frames
OUTPUT_JPEG_QUALITY = int(os.getenv("OUTPUT_JPEG_QUALITY", "85"))


class VideoProcessor:
    def __init__(self, model_path: str = str(MODEL_PATH)):
        self.model = self._load_model(model_path)
        self.conf = 0.4
        self.iou = 0.6
        self.alpha = 0.45
        self.expansion = 0.08

    def _load_model(self, model_path: str) -> YOLO:
        # Force weights_only=False for Ultralytics checkpoints on PyTorch >= 2.6.
        original_torch_load = torch.load
        def _torch_load(*args, **kwargs):
            kwargs.setdefault("weights_only", False)
            return original_torch_load(*args, **kwargs)
        torch.load = _torch_load
        
        if not os.path.exists(model_path):
            logger.warning(f"Model not found at {model_path}. Downloading yolov8n-seg.pt...")
            return YOLO("yolov8n-seg.pt")
        return YOLO(model_path)

    def _resize_frame(self, frame: np.ndarray) -> Tuple[np.ndarray, float]:
        """
        Resize frame if it exceeds MAX_FRAME_DIM to reduce memory usage.
        Returns (resized_frame, scale_factor).
        """
        h, w = frame.shape[:2]
        max_dim = max(h, w)
        if max_dim <= MAX_FRAME_DIM:
            return frame, 1.0
        
        scale = MAX_FRAME_DIM / max_dim
        new_w, new_h = int(w * scale), int(h * scale)
        resized = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
        return resized, scale

    def _get_person_mask(self, frame: np.ndarray) -> np.ndarray:
        results = self.model.predict(frame, conf=self.conf, iou=self.iou, verbose=False)
        h, w = frame.shape[:2]
        combined_mask = np.zeros((h, w), dtype=bool)
        
        if not results or results[0].masks is None:
            return combined_mask

        masks = results[0].masks.data.cpu().numpy()
        classes = results[0].boxes.cls.cpu().numpy().astype(int)

        for mask, cls_id in zip(masks, classes):
            if cls_id != 0: # 0 is person in COCO
                continue
            mask = mask > 0.5
            if mask.shape[:2] != (h, w):
                mask = cv2.resize(mask.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST).astype(bool)
            
            if self.expansion > 0:
                kernel_size = max(3, int(min(h, w) * self.expansion * 0.5))
                kernel = np.ones((kernel_size, kernel_size), np.uint8)
                mask = cv2.dilate(mask.astype(np.uint8), kernel, iterations=1).astype(bool)

            combined_mask |= mask
        return combined_mask

    def _blend_mask(self, frame: np.ndarray, mask: np.ndarray, color: tuple = (0, 200, 0), alpha: float = 0.4) -> np.ndarray:
        overlay = frame.copy()
        if mask.any():
            overlay[mask] = color
        return cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0)

    def _count_ink(self, frame: np.ndarray, threshold: int = 100) -> int:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        ink_pixels = np.sum(gray < threshold)
        return int(ink_pixels)

    def process_video_stream(self, video_path: str) -> Generator[str, None, None]:
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            logger.error(f"Could not open video: {video_path}")
            yield f"data: {json.dumps({'error': 'Could not open video'})}\n\n"
            return

        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0: fps = 30.0
        
        total_frames = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))

        # Cứ SAMPLE_INTERVAL_SECONDS giây lấy một mẫu và chỉ chạy YOLO trên mẫu đó;
        # đủ WINDOW_SAMPLES mẫu (= WINDOW_SECONDS giây) thì cho ra một khung bảng sạch.
        sample_step = max(1, round(fps * SAMPLE_INTERVAL_SECONDS))
        window = WindowAccumulator(WINDOW_SAMPLES)

        logger.info(
            f"Streaming video (FPS: {fps}, Total: {total_frames}, "
            f"window: {WINDOW_SECONDS}s = {WINDOW_SAMPLES} samples every {SAMPLE_INTERVAL_SECONDS}s, "
            f"median uses <= {MEDIAN_MAX_FRAMES} frames)"
        )

        frame_count = 0
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                if frame_count % sample_step == 0:
                    # Resize for memory efficiency
                    resized_frame, _ = self._resize_frame(frame)
                    mask = self._get_person_mask(resized_frame)

                    # Send live progress frame (lower quality for speed)
                    blended = self._blend_mask(resized_frame, mask)
                    yield f"data: {json.dumps({'type': 'progress', 'frame': self._frame_to_base64(blended, quality=STREAM_JPEG_QUALITY), 'percent': min(99, (frame_count/total_frames)*100)})}\n\n"
                    del blended

                    full = window.add(resized_frame, mask)
                    if full:
                        yield self._result_event(full, frame_count / fps)
                        del full
                        gc.collect()

                del frame  # Free the original high-res frame
                frame_count += 1

            rest = window.flush()
            if rest:
                yield self._result_event(rest, frame_count / fps)

            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        finally:
            cap.release()
            if os.path.exists(video_path):
                try:
                    os.remove(video_path)
                    logger.info(f"Cleaned up temp file: {video_path}")
                except Exception as e:
                    logger.error(f"Failed to cleanup temp file {video_path}: {e}")

            # Force garbage collection after video processing
            gc.collect()
            logger.info(f"Video processing completed. Processed {frame_count} frames.")

    def _result_event(self, window: Tuple[list, list], time_sec: float) -> str:
        frames, masks = window
        clean = combine_frames(frames, masks)
        payload = {
            "type": "result",
            "time": time_sec,
            "samples": len(frames),
            "framesUsed": len(select_indices(len(frames))),
            "dataUrl": self._frame_to_base64(clean, quality=OUTPUT_JPEG_QUALITY),
        }
        return f"data: {json.dumps(payload)}\n\n"

    def _frame_to_base64(self, frame: np.ndarray, quality: int = 85) -> str:
        """Convert frame to base64 JPEG string. Uses cv2 for speed instead of PIL."""
        encode_params = [cv2.IMWRITE_JPEG_QUALITY, quality]
        _, buffer = cv2.imencode('.jpg', frame, encode_params)
        img_str = base64.b64encode(buffer).decode()
        del buffer
        return f"data:image/jpeg;base64,{img_str}"

# Singleton instance
_processor = None

def get_video_processor():
    global _processor
    if _processor is None:
        _processor = VideoProcessor()
    return _processor
