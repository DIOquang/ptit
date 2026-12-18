"""
MinerU Hybrid OCR Service
- Layout detection: PPDocLayoutV2 (MinerU pipeline)
- Formula recognition: UnimerNet → LaTeX (MinerU pipeline)
- Table recognition: MinerU pipeline → HTML
- Text OCR: GPT-4o via OpenAI API (better for handwritten Vietnamese)

All results assembled in MinerU's native reading order (preserves 2D layout).
"""

import base64
import io
import os
import json
import time
import gc
import logging
from dataclasses import dataclass, field
from typing import Optional

# Tự động cấu hình MinerU để sử dụng models từ thư mục cục bộ của project (Portable)
_backend_dir = os.path.dirname(os.path.abspath(__file__))
_mineru_models_dir = os.path.join(_backend_dir, "models", "mineru")
_mineru_config_path = os.path.join(_backend_dir, "mineru.json")

# Ghi đè file mineru.json với đường dẫn tuyệt đối động trên máy tính đang chạy
with open(_mineru_config_path, "w", encoding="utf-8") as _f:
    json.dump({"models-dir": _mineru_models_dir}, _f)

# Thiết lập biến môi trường để thư viện mineru đọc cấu hình này
os.environ["MINERU_TOOLS_CONFIG_JSON"] = _mineru_config_path

import numpy as np
from PIL import Image
import concurrent.futures

logger = logging.getLogger(__name__)

# ── MinerU Pipeline imports (lazy-loaded) ──────────────────────────────────
_mineru_model = None
_mineru_ready = False


def _ensure_mineru():
    """Lazy-init MinerU pipeline models (heavy, ~5-15s first load)."""
    global _mineru_model, _mineru_ready
    if _mineru_ready:
        return
    try:
        from mineru.backend.pipeline.pipeline_analyze import ModelSingleton, batch_image_analyze
        _mineru_model = ModelSingleton()
        _mineru_ready = True
        logger.info("MinerU pipeline models loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load MinerU models: {e}")
        raise


def _run_layout_and_formula(pil_image: Image.Image, lang: str = "en", ocr_enable: bool = True, formula_enable: bool = True, table_enable: bool = True):
    """
    Run MinerU batch_image_analyze on a single image.
    Returns the layout_res list from MinerU (already in reading order).
    """
    _ensure_mineru()
    from mineru.backend.pipeline.pipeline_analyze import batch_image_analyze

    np_img = np.asarray(pil_image.convert("RGB"))
    # images_with_extra_info: list of (PIL.Image, ocr_enable: bool, lang: str)
    images_with_extra_info = [(pil_image, ocr_enable, lang)]

    results = batch_image_analyze(
        images_with_extra_info,
        formula_enable=formula_enable,
        table_enable=table_enable,
    )

    if results and len(results) > 0:
        return results[0], np_img
    return [], np_img


def _run_batch_extraction(crops_with_info, formula_enable=True, table_enable=True):
    """
    Run MinerU recognition on a batch of crops.
    crops_with_info: list of (PIL.Image, ocr_enable, lang)
    Returns a list of result lists (one per crop).
    """
    if not crops_with_info:
        return []
    _ensure_mineru()
    from mineru.backend.pipeline.pipeline_analyze import batch_image_analyze
    
    results = batch_image_analyze(
        crops_with_info,
        formula_enable=formula_enable,
        table_enable=table_enable,
    )
    return results


# ── GPT-4o Text OCR ───────────────────────────────────────────────────────

def _call_gpt4o_ocr(image_base64: str, api_key: str) -> str:
    """
    Send a cropped text region image to GPT-4o for OCR.
    Returns the recognized text string.
    """
    import httpx

    if not api_key:
        logger.warning("No OpenAI API key provided, skipping GPT OCR")
        return ""

    try:
        response = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            json={
                "model": "gpt-4o-mini",
                "temperature": 0,
                "max_tokens": 2000,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": (
                                    "OCR nội dung chữ viết tay trong ảnh này. "
                                    "Chỉ trả về văn bản thuần, giữ nguyên xuống dòng, "
                                    "KHÔNG thêm bất kỳ giải thích hay comment nào."
                                ),
                            },
                            {
                                "type": "image_url",
                                "image_url": {"url": image_base64},
                            },
                        ],
                    }
                ],
            },
            timeout=30.0,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        logger.error(f"GPT-4o OCR failed: {e}")
        return ""


def _call_gemini_ocr(image_base64: str, api_key: str) -> str:
    """Send a cropped text region image to Gemini for fast OCR."""
    import google.generativeai as genai
    from PIL import Image
    import io
    import base64

    try:
        # Configure is global, but we call it here to ensure the worker uses the rotated key
        genai.configure(api_key=api_key)
        
        if "," in image_base64:
            image_base64 = image_base64.split(",")[1]
        img_data = base64.b64decode(image_base64)
        pil_img = Image.open(io.BytesIO(img_data))
        
        # Try generic/newer models first
        for model_name in ['gemini-2.0-flash', 'gemini-1.5-flash', 'gemini-flash-latest']:
            try:
                model = genai.GenerativeModel(model_name)
                response = model.generate_content([
                    "OCR nội dung chữ viết trong ảnh này (bao gồm cả chữ viết tay và chữ in). "
                    "Chỉ trả về văn bản thuần, giữ nguyên xuống dòng, KHÔNG thêm bất kỳ giải thích hay comment nào.",
                    pil_img
                ])
                if response.text:
                    # Clean PIL image
                    pil_img.close()
                    return response.text.strip()
            except Exception as model_err:
                logger.warning(f"Gemini model {model_name} failed: {model_err}")
                continue
                
        pil_img.close()
        return ""
    except Exception as e:
        logger.error(f"Gemini OCR failed: {e}")
        return ""


def _crop_region(np_img: np.ndarray, bbox: list) -> str:
    """Crop a region from np image and return as base64 data URI (PNG lossless)."""
    h, w = np_img.shape[:2]
    x0, y0, x1, y1 = int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])
    x0 = max(0, min(w - 1, x0))
    y0 = max(0, min(h - 1, y0))
    x1 = max(x0 + 1, min(w, x1))
    y1 = max(y0 + 1, min(h, y1))

    cropped = np_img[y0:y1, x0:x1]
    if cropped.size == 0:
        return ""

    pil_crop = Image.fromarray(cropped)
    buf = io.BytesIO()
    pil_crop.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _calculate_iou(bbox1: list, bbox2: list) -> float:
    """Calculate Intersection over Union (IoU) of two bboxes [x0, y0, x1, y1]."""
    if len(bbox1) < 4 or len(bbox2) < 4:
        return 0.0
    x0 = max(bbox1[0], bbox2[0])
    y0 = max(bbox1[1], bbox2[1])
    x1 = min(bbox1[2], bbox2[2])
    y1 = min(bbox1[3], bbox2[3])

    if x1 <= x0 or y1 <= y0:
        return 0.0

    inter_area = (x1 - x0) * (y1 - y0)
    area1 = (bbox1[2] - bbox1[0]) * (bbox1[3] - bbox1[1])
    area2 = (bbox2[2] - bbox2[0]) * (bbox2[3] - bbox2[1])
    
    total_area = float(area1 + area2 - inter_area)
    return inter_area / total_area if total_area > 0 else 0.0


# ── Result structure ──────────────────────────────────────────────────────

@dataclass
class LayoutRegion:
    label: str
    bbox: dict  # {x, y, width, height} normalized 0-1
    text: str = ""
    latex: str = ""
    html: str = ""
    score: float = 0.0


@dataclass
class ContentBlock:
    """A single content block in reading order."""
    type: str  # 'text', 'formula', 'table', 'diagram'
    content: str  # text content, latex, html, or description
    bbox: dict  # {x, y, width, height} normalized 0-1
    image_content: str = ""  # Base64 crop for PDF rendering


@dataclass
class MineruAnalysisResult:
    title: str = ""
    text: str = ""
    math: list = field(default_factory=list)
    tables: list = field(default_factory=list)
    regions: list = field(default_factory=list)
    content_blocks: list = field(default_factory=list)

    def to_dict(self):
        return {
            "title": self.title,
            "text": self.text,
            "math": self.math,
            "tables": self.tables,
            "regions": [
                {
                    "label": r.label,
                    "bbox": r.bbox,
                    "text": r.text,
                    "latex": r.latex,
                    "html": r.html,
                }
                for r in self.regions
            ],
            "contentBlocks": [
                {
                    "type": cb.type,
                    "content": cb.content,
                    "bbox": cb.bbox,
                    "imageContent": cb.image_content,
                }
                for cb in self.content_blocks
            ],
        }


# ── Main analysis function ────────────────────────────────────────────────

# PPDocLayoutV2 label categories (from PP_DOCLAYOUT_V2_LABELS):
# Text-like: abstract(0), aside_text(2), content(4), doc_title(6), figure_title(7),
#   footer(8), footnote(10), header(12), number(16), paragraph_title(17),
#   reference(18), reference_content(19), text(22), vertical_text(23), vision_footnote(24)
# Formula: display_formula(5), inline_formula(15), formula_number(11)
# Table: table(21)
# Diagram/Image: algorithm(1), chart(3), image(14), seal(20)
# Decorative (skip): footer_image(9), header_image(13)

# Priority for deduplication: Higher number means higher priority
LABEL_PRIORITY = {
    "display_formula": 10,
    "inline_formula": 10,
    "formula_number": 10,
    "equation": 10,
    "math": 10,
    "formula": 10,
    "table": 9,
    "doc_title": 8,
    "title": 8,
    "paragraph_title": 7,
    "header": 6,
    "footer": 6,
    "text": 5,
    "content": 5,
}

# Add more common variants for text-like labels (excluding ocr_text/plain_text as requested)
TEXT_LABELS = {
    "text", 
    "title", "doc_title", "paragraph_title", "caption",
    "abstract", "aside_text", "content", "paragraph",
    "footer", "footnote", "header",
    "reference", "reference_content",
    "vertical_text", "vision_footnote",
    "figure_title", "number", "list_item", "table_caption",
    "figure_caption", "equation_number"
}

FORMULA_LABELS = {"display_formula", "inline_formula", "formula_number", "equation", "math", "formula"}
TABLE_LABEL = "table"
DIAGRAM_LABELS = {"image", "figure", "chart", "algorithm", "seal"}


def analyze_image(
    pil_image: Image.Image,
    openai_api_key: str = "",
    lang: str = "en",
    step: str = "full",
    existing_regions: list = None
) -> MineruAnalysisResult:
    """
    Hybrid analysis pipeline (Locked Bounding Boxes):
    1. MinerU layout detection (PPDocLayoutV2) → Regions (Absolute Truth)
       (Optional: Use existing_regions if provided by user)
    2. If step is 'full':
       a. Formula regions → Batch MinerU UnimerNet on crops → LaTeX
       b. Text regions → Parallel GPT-4o/Gemini OCR on crops
       c. Table regions → Batch MinerU table recognition on crops → HTML
    3. Assemble preserving original PPDocLayoutV2 reading order and bboxes.
    """
    start_time = time.time()
    result = MineruAnalysisResult()

    img_w, img_h = pil_image.size
    if img_w == 0 or img_h == 0:
        return result

    layout_res_sorted = []
    scale_x = 1.0
    scale_y = 1.0

    if existing_regions is not None:
        logger.info(f"Using {len(existing_regions)} existing regions from frontend")
        # Frontend regions are normalized 0-1. 
        # We convert them back to a format compatible with the rest of the function.
        
        has_formula = any(reg.get("label", "").lower() in FORMULA_LABELS for reg in existing_regions)
        full_page_res = []
        if has_formula and step == "full":
            try:
                full_page_res, _ = _run_layout_and_formula(
                    pil_image, lang, ocr_enable=False, formula_enable=True, table_enable=False
                )
            except Exception as e:
                logger.error(f"Full page formula extraction failed: {e}")

        for reg in existing_regions:
            nb = reg["bbox"]
            # Reconstruct bbox_rect in pixel coordinates
            bbox_rect = [
                nb["x"] * img_w,
                nb["y"] * img_h,
                (nb["x"] + nb["width"]) * img_w,
                (nb["y"] + nb["height"]) * img_h
            ]
            item = {
                "label": reg["label"],
                "bbox_rect": bbox_rect,
                "score": 1.0
            }
            
            if full_page_res and reg["label"].lower() in FORMULA_LABELS:
                best_iou = 0.0
                best_match = None
                for fp in full_page_res:
                    if fp.get("label", "").lower() in FORMULA_LABELS:
                        fp_bbox = fp.get("bbox", [0, 0, 0, 0])
                        if len(fp_bbox) >= 8:
                            fp_bbox = [min(fp_bbox[0::2]), min(fp_bbox[1::2]), max(fp_bbox[0::2]), max(fp_bbox[1::2])]
                        iou = _calculate_iou(bbox_rect, fp_bbox)
                        if iou > best_iou:
                            best_iou = iou
                            best_match = fp
                
                # If we have a reasonable overlap, use the latex
                if best_match and best_iou > 0.1:
                    if "latex" in best_match:
                        item["latex"] = best_match["latex"]

            layout_res_sorted.append(item)
    else:
        # Step 1: Run MinerU layout-only pass to get ABSOLUTE bboxes from PPDocLayoutV2
        # We disable internal OCR, formula, and table recognition to ensure the bboxes 
        # are strictly from the layout model and won't be "refined" or changed.
        do_extra = (step == "full")
        try:
            layout_res, np_img = _run_layout_and_formula(
                pil_image, 
                lang, 
                ocr_enable=False,
                formula_enable=do_extra,
                table_enable=False
            )
        except Exception as e:
            logger.error(f"MinerU layout pass failed: {e}")
            return result

        if not layout_res:
            logger.info("MinerU returned empty layout")
            return result

        # Step 2: Sort by PPDocLayoutV2's native reading order
        layout_res_sorted = sorted(
            layout_res,
            key=lambda r: r.get("index", 999)
        )

        # Deduplicate overlapping regions (IoU > 0.8)
        unique_layout = []
        for item in layout_res_sorted:
            label = item.get("label", "").lower()
            if label in ["ocr_text", "plain_text"]:
                continue
                
            raw_bbox = item.get("bbox", [0, 0, 0, 0])
            
            if len(raw_bbox) >= 8:
                x0 = min(raw_bbox[0::2]); y0 = min(raw_bbox[1::2])
                x1 = max(raw_bbox[0::2]); y1 = max(raw_bbox[1::2])
                bbox = [x0, y0, x1, y1]
            else:
                bbox = raw_bbox
            
            is_duplicate = False
            target_to_replace = None
            for existing in unique_layout:
                ebbox = existing.get("bbox_rect", [0, 0, 0, 0])
                iou = _calculate_iou(bbox, ebbox)
                if iou > 0.8:
                    existing_label = existing.get("label", "").lower()
                    p_current = LABEL_PRIORITY.get(label, 1)
                    p_existing = LABEL_PRIORITY.get(existing_label, 1)
                    if p_current > p_existing:
                        target_to_replace = existing
                    is_duplicate = True
                    break
            
            item["bbox_rect"] = bbox 
            if target_to_replace:
                unique_layout.remove(target_to_replace)
                unique_layout.append(item)
            elif not is_duplicate:
                unique_layout.append(item)
        
        layout_res_sorted = unique_layout

        # Detect coordinate scaling
        raw_bboxes = [r.get("bbox", [0, 0, 0, 0]) for r in layout_res_sorted]
        max_rx = max([b[2] for b in raw_bboxes]) if raw_bboxes else 0
        
        # If max coordinates are suspiciously near 1000 but image is much larger/smaller,
        # or if they are obviously not image-scale.
        if max_rx > 0 and max_rx < 1.5 * 1000 and (abs(max_rx - 1000) < 50 or abs(max_rx - img_w) > 100):
            scale_x = img_w / 1000.0
            scale_y = img_h / 1000.0
            logger.info(f"MinerU Scaling Detected: Using {scale_x:.2f}x{scale_y:.2f} factor")

    # Ensure we have np_img for cropping
    np_img = np.asarray(pil_image.convert("RGB"))

    is_layout_only = step == "layout"
    regions = []
    content_blocks = []
    
    # Task lists for extraction
    text_tasks = []      # (region_index, cropped_b64) for GPT/Gemini
    mineru_tasks = []    # (region_index, pil_crop, ocr_enable, formula_enable, table_enable) for batch MinerU
    pil_crops_by_idx = {}

    for i, item in enumerate(layout_res_sorted):
        label_raw = item.get("label", "")
        label = label_raw.lower()
        bbox = item["bbox_rect"]
        score = item.get("score", 0.0)

        # Use scaled coordinates for cropping but original for normalization
        real_bbox = [
            bbox[0] * scale_x,
            bbox[1] * scale_y,
            bbox[2] * scale_x,
            bbox[3] * scale_y
        ]

        norm_bbox = {
            "x": max(0, min(1, real_bbox[0] / img_w)) if img_w else 0,
            "y": max(0, min(1, real_bbox[1] / img_h)) if img_h else 0,
            "width": max(0, min(1, (real_bbox[2] - real_bbox[0]) / img_w)) if img_w else 0,
            "height": max(0, min(1, (real_bbox[3] - real_bbox[1]) / img_h)) if img_h else 0,
        }

        region = LayoutRegion(label=label_raw, bbox=norm_bbox, score=score)
        regions.append(region)

        # Create placeholder content block
        cb_type = "text"
        if label in FORMULA_LABELS: cb_type = "formula"
        elif label == TABLE_LABEL: cb_type = "table"
        elif label in DIAGRAM_LABELS: cb_type = "diagram"
        
        content_block = ContentBlock(type=cb_type, content="", bbox=norm_bbox)
        content_blocks.append(content_block)

        # If full extraction is requested, prepare tasks
        if not is_layout_only:
            # Crop region for extraction using real image pixels
            h, w = np_img.shape[:2]
            x0, y0, x1, y1 = int(real_bbox[0]), int(real_bbox[1]), int(real_bbox[2]), int(real_bbox[3])
            
            # Expand bounding box by 15% for formulas to help MinerU detect them on crops
            if label in FORMULA_LABELS:
                pad_x = int((x1 - x0) * 0.075)
                pad_y = int((y1 - y0) * 0.075)
                x0 -= pad_x
                y0 -= pad_y
                x1 += pad_x
                y1 += pad_y
                
            x0, y0 = max(0, min(w-1, x0)), max(0, min(h-1, y0))
            x1, y1 = max(x0+1, min(w, x1)), max(y0+1, min(h, y1))
            cropped_np = np_img[y0:y1, x0:x1]
            
            if cropped_np.size > 0:
                pil_crop = Image.fromarray(cropped_np)
                pil_crops_by_idx[i] = pil_crop
                
                if label in TEXT_LABELS:
                    # Get all available keys
                    env_keys_str = os.getenv("GEMINI_API_KEYS", "")
                    env_keys = [k.strip() for k in env_keys_str.split(",") if k.strip()]
                    
                    # Prioritize user-provided key, fallback to server-side OPENAI_API_KEY
                    actual_openai_key = openai_api_key or os.getenv("OPENAI_API_KEY", "")
                    all_available_keys = ([actual_openai_key] if actual_openai_key else []) + env_keys

                    if all_available_keys:
                        # Use GPT/Gemini for text
                        buf = io.BytesIO()
                        pil_crop.save(buf, format="PNG")
                        b64 = f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode('ascii')}"
                        text_tasks.append((i, b64))
                        # User requested NO fallback to MinerU OCR when API keys are present
                    else:
                        # Use MinerU's internal OCR ONLY if absolutely no API keys are available
                        mineru_tasks.append((i, pil_crop, True, False, False))
                
                elif label in FORMULA_LABELS:
                    if item.get("latex"):
                        regions[i].latex = item["latex"]
                        content_blocks[i].content = item["latex"]
                    else:
                        mineru_tasks.append((i, pil_crop, False, True, False))
                
                elif label == TABLE_LABEL:
                    mineru_tasks.append((i, pil_crop, False, False, True))
                    # Also save crop for PDF rendering
                    buf = io.BytesIO()
                    pil_crop.save(buf, format="PNG")
                    b64 = f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode('ascii')}"
                    content_blocks[i].image_content = b64
                
                elif label in DIAGRAM_LABELS:
                    # For diagrams/images, we don't do OCR, just save the crop
                    buf = io.BytesIO()
                    pil_crop.save(buf, format="PNG")
                    b64 = f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode('ascii')}"
                    regions[i].text = "[Hình ảnh]"
                    content_blocks[i].content = b64
                    content_blocks[i].image_content = b64

    # Step 4: Execute Extraction Tasks (Only fills content, never changes bboxes)
    
    # 4a: Run MinerU Batch Extraction (Formulas, Tables, and optionally Text OCR)
    if mineru_tasks:
        batch_input = [(t[1], t[2], lang) for t in mineru_tasks]
        try:
            batch_results = _run_batch_extraction(batch_input, formula_enable=True, table_enable=True)
            for task_info, result_list in zip(mineru_tasks, batch_results):
                idx = task_info[0]
                label = layout_res_sorted[idx].get("label", "").lower()
                
                # Extract best content from result_list
                best_text = ""
                best_latex = ""
                best_html = ""
                for res_item in result_list:
                    if res_item.get("text") and not best_text: best_text = res_item["text"]
                    if res_item.get("latex") and not best_latex: best_latex = res_item["latex"]
                    if res_item.get("html") and not best_html: best_html = res_item["html"]
                
                if label in FORMULA_LABELS and best_latex:
                    regions[idx].latex = best_latex
                    content_blocks[idx].content = best_latex
                elif label == TABLE_LABEL and best_html:
                    regions[idx].html = best_html
                    content_blocks[idx].content = best_html
                elif label in TEXT_LABELS and best_text:
                    # Fill MinerU OCR as primary (if no GPT) or fallback
                    regions[idx].text = best_text
                    content_blocks[idx].content = best_text
        except Exception as e:
            logger.error(f"Batch MinerU extraction failed: {e}")

    # 4b: Run Parallel GPT/Gemini OCR for Text
    if text_tasks:
        env_keys_str = os.getenv("GEMINI_API_KEYS", "")
        env_keys = [k.strip() for k in env_keys_str.split(",") if k.strip()]
        
        # Determine the primary pool of keys. 
        # Prioritize request key, fallback to server-side environment key.
        actual_openai_key = openai_api_key or os.getenv("OPENAI_API_KEY", "")
        if actual_openai_key:
            all_keys = [actual_openai_key] + env_keys
        else:
            all_keys = env_keys
        
        if all_keys:
            # Initialize Gemini configuration once if needed
            gemini_keys = [k for k in all_keys if k.startswith("AIzaSy")]
            if gemini_keys:
                import google.generativeai as genai
                try:
                    genai.configure(api_key=gemini_keys[0])
                except:
                    pass

            with concurrent.futures.ThreadPoolExecutor(max_workers=min(len(text_tasks), 4)) as executor:
                future_to_idx = {}
                for j, (idx, b64) in enumerate(text_tasks):
                    # Rotate keys
                    key = all_keys[j % len(all_keys)]
                    if key.startswith("AIzaSy"):
                        future = executor.submit(_call_gemini_ocr, b64, key)
                    else:
                        future = executor.submit(_call_gpt4o_ocr, b64, key)
                    future_to_idx[future] = idx

                failed_or_empty_indices = []
                for future in concurrent.futures.as_completed(future_to_idx):
                    idx = future_to_idx[future]
                    res_text = ""
                    try:
                        res_text = future.result().strip()
                    except Exception as exc:
                        logger.error(f"OCR task {idx} failed: {exc}")
                    
                    if res_text:
                        regions[idx].text = res_text
                        content_blocks[idx].content = res_text
                    else:
                        failed_or_empty_indices.append(idx)

                if failed_or_empty_indices:
                    logger.info(f"🔄 Falling back to MinerU local OCR for {len(failed_or_empty_indices)} failed text tasks")
                    fallback_tasks = []
                    for idx in failed_or_empty_indices:
                        crop = pil_crops_by_idx.get(idx)
                        if crop:
                            fallback_tasks.append((idx, crop, True, False, False))

                    if fallback_tasks:
                        batch_input = [(t[1], t[2], lang) for t in fallback_tasks]
                        try:
                            batch_results = _run_batch_extraction(batch_input, formula_enable=False, table_enable=False)
                            for task_info, result_list in zip(fallback_tasks, batch_results):
                                f_idx = task_info[0]
                                f_best_text = ""
                                for res_item in result_list:
                                    if res_item.get("text"):
                                        f_best_text = res_item["text"]
                                        break
                                if f_best_text:
                                    regions[f_idx].text = f_best_text
                                    content_blocks[f_idx].content = f_best_text
                        except Exception as e:
                            logger.error(f"Fallback MinerU OCR extraction failed: {e}")

    # Final Assembly
    result.regions = regions
    result.content_blocks = content_blocks
    result.text = "\n\n".join([r.text for r in regions if r.text])
    result.math = [r.latex for r in regions if r.latex]
    result.tables = [r.html for r in regions if r.html]

    if result.text:
        first_line = result.text.split("\n")[0].strip()
        result.title = first_line[:80] if first_line else "Untitled Board"
    else:
        result.title = "Untitled Board"

    # Cleanup large intermediate data
    del np_img
    gc.collect()

    elapsed = time.time() - start_time
    logger.info(f"Analysis completed in {elapsed:.2f}s | Step: {step} | Bboxes locked via PPDocLayoutV2")
    return result
