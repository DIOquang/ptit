"""
PDF Generator Module
Creates professional PDF files from MinerU + GPT analysis results.
Uses reportlab and matplotlib to render text + LaTeX formulas.
"""

import io
import os
import re
import base64
import logging
import tempfile
from html.parser import HTMLParser
from typing import List, Dict, Any, Optional

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas as pdf_canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

logger = logging.getLogger(__name__)

# ── Font Setup ────────────────────────────────────────────────────────────

_FONT_REGISTERED = False

def _register_fonts():
    """Register DejaVuSans font (from matplotlib) for Unicode support."""
    global _FONT_REGISTERED
    if _FONT_REGISTERED:
        return
    try:
        import matplotlib
        mpl_fonts = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
        regular = os.path.join(mpl_fonts, "DejaVuSans.ttf")
        bold = os.path.join(mpl_fonts, "DejaVuSans-Bold.ttf")
        if os.path.exists(regular):
            pdfmetrics.registerFont(TTFont("DejaVu", regular))
        if os.path.exists(bold):
            pdfmetrics.registerFont(TTFont("DejaVu-Bold", bold))
        _FONT_REGISTERED = True
        logger.info("Registered DejaVuSans fonts for PDF generation")
    except Exception as e:
        logger.warning(f"Could not register DejaVuSans: {e}. Falling back to Helvetica.")


# ── LaTeX Rendering ───────────────────────────────────────────────────────

def _render_latex_to_image(latex: str, fontsize: int = 14) -> Optional[bytes]:
    """Render a LaTeX string to a PNG image using matplotlib. Returns PNG bytes or None."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        # Clean up the LaTeX string
        latex_clean = latex.strip()
        if not latex_clean:
            return None

        # Handle various LaTeX delimiters
        # If it's already wrapped in any of these, we try to standardize it to $...$ for matplotlib
        if latex_clean.startswith("$$") and latex_clean.endswith("$$"):
            latex_clean = latex_clean[2:-2].strip()
        elif latex_clean.startswith("$") and latex_clean.endswith("$"):
            latex_clean = latex_clean[1:-1].strip()
        elif latex_clean.startswith("\(") and latex_clean.endswith("\)"):
            latex_clean = latex_clean[2:-2].strip()
        elif latex_clean.startswith("\[") and latex_clean.endswith("\]"):
            latex_clean = latex_clean[2:-2].strip()
        
        # Standardize to $...$ for matplotlib.text
        latex_clean = f"${latex_clean}$"

        fig, ax = plt.subplots(figsize=(0.1, 0.1))  # tiny initial size
        ax.axis("off")

        text_obj = ax.text(
            0, 0.5, latex_clean,
            fontsize=fontsize,
            verticalalignment="center",
            transform=ax.transAxes,
        )

        # Render once to measure bounding box
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        bbox = text_obj.get_window_extent(renderer=renderer)

        # Resize figure to fit the text tightly
        dpi = fig.dpi
        fig.set_size_inches(
            (bbox.width / dpi) + 0.15,
            (bbox.height / dpi) + 0.15,
        )

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", pad_inches=0.02, transparent=True)
        plt.close(fig)
        buf.seek(0)
        return buf.read()
    except Exception as e:
        logger.warning(f"LaTeX render failed for '{latex[:50]}...': {e}")
        return None


# ── Main PDF Generator ────────────────────────────────────────────────────

def generate_pdf_from_analysis(
    content_blocks: List[Dict[str, Any]],
    original_image_b64: Optional[str] = None,
    aspect_ratio: float = 4 / 3,
    title: str = "Digitized Board",
) -> str:
    """
    Generate a PDF from content blocks and return it as a base64 data URI string.

    Args:
        content_blocks: List of dicts with keys: type, content, bbox
                        bbox = {x, y, width, height} normalized 0-1
        original_image_b64: Optional base64 data URI of the original image
        aspect_ratio: Width / Height ratio
        title: Title for the PDF

    Returns:
        Base64 data URI string of the generated PDF (data:application/pdf;base64,...)
    """
    _register_fonts()

    # Determine page size based on aspect ratio
    PAGE_WIDTH = 595  # A4 width in points
    PAGE_HEIGHT = PAGE_WIDTH / aspect_ratio

    # Ensure minimum height
    PAGE_HEIGHT = max(PAGE_HEIGHT, 400)

    buf = io.BytesIO()
    c = pdf_canvas.Canvas(buf, pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
    c.setTitle(title)

    font_name = "DejaVu" if _FONT_REGISTERED else "Helvetica"
    font_bold = "DejaVu-Bold" if _FONT_REGISTERED else "Helvetica-Bold"

    # ── Draw background image (faded) ─────────────────────────────────────
    if original_image_b64:
        try:
            img_data = _decode_b64_image(original_image_b64)
            if img_data:
                tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                tmp.write(img_data)
                tmp.close()
                # Save graphics state, apply transparency
                c.saveState()
                c.setFillAlpha(0.08)
                c.drawImage(tmp.name, 0, 0, width=PAGE_WIDTH, height=PAGE_HEIGHT, preserveAspectRatio=False)
                c.restoreState()
                os.unlink(tmp.name)
        except Exception as e:
            logger.warning(f"Could not draw background image: {e}")


    # ── Draw content blocks ───────────────────────────────────────────────
    for block in content_blocks:
        block_type = block.get("type", "text")
        content = block.get("content", "")
        bbox = block.get("bbox", {})

        # Check both camelCase and snake_case for compatibility
        image_content = block.get("imageContent") or block.get("image_content") or ""

        if not content and not bbox and not image_content:
            continue

        # Convert normalized bbox to page coordinates
        bx = bbox.get("x", 0) * PAGE_WIDTH
        by = bbox.get("y", 0) * PAGE_HEIGHT
        bw = bbox.get("width", 1) * PAGE_WIDTH
        bh = bbox.get("height", 0.1) * PAGE_HEIGHT

        # reportlab uses bottom-left origin, so we flip Y
        # y_top is the top boundary in RL coords
        y_top = PAGE_HEIGHT - by 

        if block_type == "formula":
            _draw_formula(c, content, bx, y_top, bw, bh)
        elif image_content and str(image_content).startswith("data:image"):
            _draw_image_block(c, str(image_content), bx, y_top, bw, bh)
        elif content and str(content).startswith("data:image"):
            _draw_image_block(c, str(content), bx, y_top, bw, bh)
        elif block_type == "table" and not image_content:
            _draw_table(c, content, bx, y_top, bw, bh, font_name)
        elif block_type in ["table", "diagram"] and not image_content:
            # Fallback for diagrams or unknown tables
            _draw_text(c, content, bx, y_top, bw, bh, font_name)
        else:
            _draw_text(c, content, bx, y_top, bw, bh, font_name)

    c.save()
    buf.seek(0)
    pdf_bytes = buf.read()
    b64_pdf = base64.b64encode(pdf_bytes).decode("ascii")
    return f"data:application/pdf;base64,{b64_pdf}"


def _draw_text(c, text: str, x: float, y_top: float, width: float, height: float, font_name: str):
    """Draw a text block at the given position."""
    c.saveState()
    c.setFont(font_name, 9)
    c.setFillColor(HexColor("#111827"))

    # Simple word wrapping
    lines = _wrap_text(text, width, font_name, 9)
    line_height = 12
    current_y = y_top - 11  # start from top, offset down a bit

    for line in lines:
        if current_y < (y_top - height):
            break  # stop if we exceed bounding box
        c.drawString(x + 2, current_y, line)
        current_y -= line_height

    c.restoreState()


def _draw_formula(c, latex: str, x: float, y_top: float, width: float, height: float):
    """Draw a LaTeX formula as a rendered image."""
    png_bytes = _render_latex_to_image(latex, fontsize=12)
    if png_bytes:
        try:
            tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
            tmp.write(png_bytes)
            tmp.close()

            # Scale image to fit within bounding box while preserving aspect ratio
            from reportlab.lib.utils import ImageReader
            img_reader = ImageReader(tmp.name)
            img_w, img_h = img_reader.getSize()

            scale_w = width / max(img_w, 1)
            scale_h = height / max(img_h, 1)
            scale = min(scale_w, scale_h, 1.5)  # cap at 1.5x

            draw_w = img_w * scale
            draw_h = img_h * scale

            # Center vertically within the bounding box
            rl_y = y_top - height + (height - draw_h) / 2

            c.drawImage(tmp.name, x + 2, rl_y, width=draw_w, height=draw_h, mask="auto")
            os.unlink(tmp.name)
        except Exception as e:
            logger.warning(f"Formula image draw failed: {e}")
            # Fallback: draw LaTeX source as text
            c.saveState()
            font_name = "DejaVu" if _FONT_REGISTERED else "Helvetica"
            c.setFont(font_name, 8)
            c.setFillColor(HexColor("#16a34a"))
            c.drawString(x + 2, y_top - 12, latex[:100])
            c.restoreState()
    else:
        # Fallback: draw LaTeX source as text
        c.saveState()
        font_name = "DejaVu" if _FONT_REGISTERED else "Helvetica"
        c.setFont(font_name, 8)
        c.setFillColor(HexColor("#16a34a"))
        c.drawString(x + 2, y_top - 12, latex[:100])
        c.restoreState()

def _draw_image_block(c, image_b64: str, x: float, y_top: float, width: float, height: float):
    """Draw a base64 image block."""
    try:
        img_data = _decode_b64_image(image_b64)
        if not img_data:
            return

        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        tmp.write(img_data)
        tmp.close()

        # Scale image to fit within bounding box while preserving aspect ratio
        from reportlab.lib.utils import ImageReader
        img_reader = ImageReader(tmp.name)
        img_w, img_h = img_reader.getSize()

        scale_w = width / max(img_w, 1)
        scale_h = height / max(img_h, 1)
        scale = min(scale_w, scale_h)

        draw_w = img_w * scale
        draw_h = img_h * scale

        # Center vertically and horizontally within the bounding box
        center_x = x + (width - draw_w) / 2
        rl_y = y_top - height + (height - draw_h) / 2

        c.drawImage(tmp.name, center_x, rl_y, width=draw_w, height=draw_h, mask="auto")
        os.unlink(tmp.name)
    except Exception as e:
        logger.warning(f"Image block draw failed: {e}")

def _wrap_text(text: str, max_width: float, font_name: str, font_size: int) -> List[str]:
    """Simple word-wrapping for reportlab."""
    try:
        from reportlab.pdfbase.pdfmetrics import stringWidth
    except ImportError:
        # Rough fallback
        chars_per_line = max(int(max_width / (font_size * 0.5)), 10)
        lines = []
        for paragraph in text.split("\n"):
            while len(paragraph) > chars_per_line:
                lines.append(paragraph[:chars_per_line])
                paragraph = paragraph[chars_per_line:]
            lines.append(paragraph)
        return lines

    result = []
    for paragraph in text.split("\n"):
        words = paragraph.split()
        if not words:
            result.append("")
            continue
        current_line = words[0]
        for word in words[1:]:
            test_line = current_line + " " + word
            if stringWidth(test_line, font_name, font_size) <= max_width - 4:
                current_line = test_line
            else:
                result.append(current_line)
                current_line = word
        result.append(current_line)
    return result


def _decode_b64_image(data_url: str) -> Optional[bytes]:
    """Decode a base64 data URI to bytes."""
    try:
        if "," in data_url:
            data_url = data_url.split(",", 1)[1]
        return base64.b64decode(data_url)
    except Exception:
        return None

# ── HTML Table Parsing ──────────────────────────────────────────────────

class HTMLTableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.table_data = []
        self.current_row = []
        self.current_cell = ""
        self.in_td = False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.current_row = []
        elif tag in ["td", "th"]:
            self.in_td = True
            self.current_cell = ""

    def handle_endtag(self, tag):
        if tag == "tr":
            if self.current_row:
                self.table_data.append(self.current_row)
        elif tag in ["td", "th"]:
            self.in_td = False
            self.current_row.append(self.current_cell.strip())

    def handle_data(self, data):
        if self.in_td:
            self.current_cell += data

def _draw_table(c, html_content: str, x: float, y_top: float, width: float, height: float, font_name: str):
    """Parse HTML table and draw it using ReportLab's Table."""
    try:
        from reportlab.platypus import Table, TableStyle
        from reportlab.lib import colors

        # Parse HTML
        parser = HTMLTableParser()
        parser.feed(html_content)
        data = parser.table_data

        if not data:
            # Fallback to text if parsing failed or empty
            _draw_text(c, html_content, x, y_top, width, height, font_name)
            return

        # Create ReportLab Table
        # We need to estimate column widths. For now, equal widths.
        num_cols = max(len(row) for row in data) if data else 1
        col_widths = [width / num_cols] * num_cols

        t = Table(data, colWidths=col_widths)
        
        # Style
        style = [
            ('FONTNAME', (0, 0), (-1, -1), font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 3),
            ('RIGHTPADDING', (0, 0), (-1, -1), 3),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ]
        
        # Bold first row if it looks like a header (or just by default)
        if len(data) > 1:
            style.append(('FONTNAME', (0, 0), (-1, 0), f"{font_name}-Bold" if "Bold" not in font_name else font_name))
            style.append(('BACKGROUND', (0, 0), (-1, 0), colors.whitesmoke))

        t.setStyle(TableStyle(style))

        # Wrap and Draw
        t_w, t_h = t.wrap(width, height)
        
        # Center vertically if there's room, otherwise start from top
        draw_y = y_top - t_h
        if t_h > height:
             # If it overflows, we still draw it but it might look messy
             draw_y = y_top - height
        
        t.drawOn(c, x, draw_y)

    except Exception as e:
        logger.warning(f"Table rendering failed: {e}")
        _draw_text(c, html_content, x, y_top, width, height, font_name)
