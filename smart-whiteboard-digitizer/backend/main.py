import asyncio
import base64
from io import BytesIO
import io
import gc
import os
import sys

# Ensure backend directory is in sys.path
backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

import logging
from contextlib import asynccontextmanager
from PIL import Image
from fastapi import FastAPI, HTTPException, Body, UploadFile, File, Request, Depends
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from motor.motor_asyncio import AsyncIOMotorClient
from pathlib import Path
from dotenv import load_dotenv
from pymongo.errors import DuplicateKeyError

# Load environment variables
load_dotenv()

from db_setup import ensure_indexes
from security import limited_teacher, require_teacher

# ── Performance Tuning ──────────────────────────────────────────────────────
# Limit PyTorch threads to prevent CPU oversubscription with multiple workers
import torch
TORCH_THREADS = int(os.getenv("TORCH_THREADS", "2"))
torch.set_num_threads(TORCH_THREADS)

# Limit OpenMP/MKL threads for numpy/scipy
os.environ.setdefault("OMP_NUM_THREADS", str(TORCH_THREADS))
os.environ.setdefault("MKL_NUM_THREADS", str(TORCH_THREADS))
os.environ.setdefault("OPENBLAS_NUM_THREADS", str(TORCH_THREADS))

# Monkey patch torch.load to fix PyTorch 2.6 weights_only loading issue
original_load = torch.load
def safe_load(*args, **kwargs):
    kwargs['weights_only'] = False
    return original_load(*args, **kwargs)
torch.load = safe_load

# ── Tuned Garbage Collector ────────────────────────────────────────────────
# More aggressive GC for memory-constrained environment (8GB)
gc.set_threshold(700, 10, 5)

# ── Logging Setup ──────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── MongoDB Setup ──────────────────────────────────────────────────────────
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "whiteboard_digitizer")

# Optimized MongoDB connection pool for constrained environment
client = AsyncIOMotorClient(
    MONGODB_URI,
    maxPoolSize=20,           # Limit connection pool
    minPoolSize=2,            # Keep minimum connections warm
    maxIdleTimeMS=30000,      # Close idle connections after 30s
    connectTimeoutMS=5000,    # Fast fail on connection
    serverSelectionTimeoutMS=5000,
    retryWrites=True,
    compressors="zstd,snappy,zlib",  # Compress wire traffic
)
db = client[DATABASE_NAME]
boards_collection = db["boards"]


# ── Lifespan (replaces deprecated on_event) ─────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    # ── Startup ──
    # Không chạy khi chưa bảo đảm được chỉ mục duy nhất (chống nộp bài trùng).
    await client.admin.command('ping')
    logger.info("✅ Connected to MongoDB successfully")
    await ensure_indexes(db)
    logger.info("✅ MongoDB indexes created successfully")

    logger.info(f"🚀 Server started | PyTorch threads: {TORCH_THREADS} | PID: {os.getpid()}")
    
    yield  # App is running
    
    # ── Shutdown ──
    try:
        client.close()
        logger.info("Server shutting down, MongoDB connection closed")
    except Exception as e:
        logger.warning(f"Error closing MongoDB connection: {e}")


app = FastAPI(lifespan=lifespan)

# ── Middleware ──────────────────────────────────────────────────────────────
# GZip compression for API responses (min 500 bytes to avoid compressing tiny responses)
app.add_middleware(GZipMiddleware, minimum_size=500)

# CORS
app.add_middleware(
    CORSMiddleware,
    # Triển khai chung một container thì không cần CORS; khai báo thêm nguồn khi tách frontend.
    allow_origins=[o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Initialize Route Modules with DB ────────────────────────────────────────
from routes.auth_routes import router as auth_router, init_db as init_auth_db
from routes.lecture_routes import router as lecture_router, init_db as init_lecture_db
from routes.assignment_routes import router as assignment_router, init_db as init_assignment_db
from routes.submission_routes import router as submission_router, init_db as init_submission_db
from routes.agent_routes import router as agent_router, init_db as init_agent_db

init_auth_db(db)
init_lecture_db(db)
init_assignment_db(db)
init_submission_db(db)
init_agent_db(db)

app.include_router(auth_router)
app.include_router(lecture_router)
app.include_router(assignment_router)
app.include_router(submission_router)
app.include_router(agent_router)


# ── Health Check (for Railway monitoring) ──────────────────────────────────

@app.get("/health")
@app.get("/api/health")
async def health_check():
    """Lightweight health check for Railway uptime monitoring."""
    import psutil
    process = psutil.Process(os.getpid())
    mem_info = process.memory_info()
    return {
        "status": "healthy",
        "pid": os.getpid(),
        "memory_mb": round(mem_info.rss / 1024 / 1024, 1),
        "torch_threads": TORCH_THREADS,
    }


# ── OpenAI Proxy ─────────────────────────────────────────────────────────
# Khóa API chỉ nằm ở server. Proxy chỉ phục vụ giáo viên đã đăng nhập, chỉ một
# endpoint, một số mô hình, giới hạn kích thước, số token và tần suất.

PROXY_PATHS = {"v1/chat/completions"}
PROXY_MODELS = {"gpt-4o-mini", "gpt-4.1-mini"}
PROXY_MAX_BODY = 12 * 1024 * 1024
PROXY_MAX_TOKENS = 4000


def sanitize_openai_payload(payload: Any) -> Dict[str, Any]:
    if not isinstance(payload, dict) or payload.get("model") not in PROXY_MODELS:
        raise HTTPException(status_code=400, detail="Model is not allowed")
    if not isinstance(payload.get("messages"), list):
        raise HTTPException(status_code=400, detail="messages is required")
    clean = {k: payload[k] for k in ("model", "messages", "temperature", "response_format") if k in payload}
    requested = payload.get("max_tokens")
    clean["max_tokens"] = min(requested, PROXY_MAX_TOKENS) if isinstance(requested, int) else PROXY_MAX_TOKENS
    return clean


@app.post("/api/openai/{path:path}")
async def openai_proxy(path: str, request: Request, user: dict = Depends(limited_teacher("openai"))):
    import httpx
    import json

    if path not in PROXY_PATHS:
        raise HTTPException(status_code=404, detail="API route not found")
    openai_api_key = os.getenv("OPENAI_API_KEY", "")
    if not openai_api_key:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not configured on the server.")

    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > PROXY_MAX_BODY:
            raise HTTPException(status_code=413, detail="Request too large")
    try:
        payload = sanitize_openai_payload(json.loads(bytes(body)))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    try:
        async with httpx.AsyncClient(timeout=120.0) as http:
            resp = await http.post(
                f"https://api.openai.com/{path}",
                headers={"Authorization": f"Bearer {openai_api_key}"},
                json=payload,
            )
        return JSONResponse(content=resp.json(), status_code=resp.status_code)
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="OpenAI API request timed out.")
    except Exception as e:
        logger.error(f"OpenAI proxy error: {e}")
        raise HTTPException(status_code=502, detail="OpenAI proxy error")


# ── Models ──────────────────────────────────────────────────────────────────

class NormalizedBBox(BaseModel):
    x: float
    y: float
    width: float
    height: float

class ContentBlock(BaseModel):
    type: str
    content: str
    bbox: NormalizedBBox
    imageContent: Optional[str] = None

class DiagramImage(BaseModel):
    image: str
    description: str

class BoardCreateUpdate(BaseModel):
    id: str
    timestamp: float
    originalImage: str
    title: str
    summary: str
    text: str
    math: Optional[List[str]] = []
    diagrams: Optional[List[DiagramImage]] = []
    contentBlocks: Optional[List[ContentBlock]] = []
    status: str
    category: Optional[str] = "other"
    aspectRatio: Optional[float] = None
    layoutText: Optional[str] = None
    pdfData: Optional[str] = None
    flashcards: Optional[List[Dict[str, Any]]] = []
    quiz_questions: Optional[List[Dict[str, Any]]] = []

    model_config = {
        "extra": "allow",
        "populate_by_name": True
    }

def decode_image(data_url: str) -> Image.Image:
    try:
        if "," in data_url:
            base64_data = data_url.split(",")[1]
        else:
            base64_data = data_url
        image_data = base64.b64decode(base64_data)
        image = Image.open(BytesIO(image_data)).convert("RGB")
        return image
    except Exception as e:
        raise ValueError(f"Invalid image format: {e}")

def create_thumbnail(data_url: str, size=(400, 400)) -> str:
    """Create a JPEG thumbnail from a base64 data URL. Memory-optimized."""
    try:
        image = decode_image(data_url)
        image.thumbnail(size)
        buffered = BytesIO()
        image.save(buffered, format="JPEG", quality=75)  # Reduced quality for smaller payload
        thumb_base64 = base64.b64encode(buffered.getvalue()).decode()
        # Explicitly free PIL image
        image.close()
        del image
        return f"data:image/jpeg;base64,{thumb_base64}"
    except Exception as e:
        logger.error(f"Thumbnail creation failed: {e}")
        return ""


# ── Board CRUD Endpoints ──────────────────────────────────────────────────
# Chỉ giáo viên, và chỉ trên bảng của chính mình. Học sinh nhận nội dung bảng qua
# bài giảng/bài tập (đã loại đáp án).

# Trường client được phép ghi; owner_id và embedding do server quản lý.
BOARD_FIELDS = (set(BoardCreateUpdate.model_fields) - {"id"}) | {"regions", "thumbnail", "diagramRegions"}


def _owned(board_id: str, user: dict) -> Dict[str, Any]:
    return {"_id": board_id, "owner_id": user["user_id"]}


@app.get("/api/boards")
async def get_boards(limit: int = 50, skip: int = 0, user: dict = Depends(require_teacher)):
    # Extra light projection for the initial list
    projection = {
        "originalImage": 0,
        "text": 0,
        "math": 0,
        "diagrams": 0,
        "contentBlocks": 0,
        "regions": 0,
        "pdfData": 0,
        "thumbnail": 0,
        "embedding": 0,    # Also exclude heavy embedding vectors
        "owner_id": 0,
    }
    cursor = boards_collection.find({"owner_id": user["user_id"]}, projection) \
        .sort("timestamp", -1).skip(max(0, skip)).limit(min(max(1, limit), 100))
    boards = []
    async for document in cursor:
        document["id"] = document.pop("_id")
        # Add a flag that this is a summary
        document["isSummary"] = True
        boards.append(document)
    return boards


async def _get_owned_board(board_id: str, user: dict, projection: Dict[str, int]):
    document = await boards_collection.find_one(_owned(board_id, user), projection)
    if not document:
        raise HTTPException(status_code=404, detail="Board not found")
    document["id"] = document.pop("_id")
    return document


@app.get("/api/boards/{board_id}/summary")
async def get_board_summary(board_id: str, user: dict = Depends(require_teacher)):
    return await _get_owned_board(board_id, user, {"originalImage": 0, "embedding": 0, "owner_id": 0})


@app.get("/api/boards/{board_id}")
async def get_board_detail(board_id: str, user: dict = Depends(require_teacher)):
    # Exclude embedding vector from detail view (not needed by frontend)
    return await _get_owned_board(board_id, user, {"embedding": 0, "owner_id": 0})


@app.post("/api/boards")
async def save_board(board: Dict[str, Any] = Body(...), user: dict = Depends(require_teacher)):
    board_id = board.get("id")
    if not board_id or not isinstance(board_id, str):
        raise HTTPException(status_code=400, detail="Missing board id")

    data = {k: v for k, v in board.items() if k in BOARD_FIELDS}

    # Auto-generate thumbnail if originalImage is present
    if data.get("originalImage") and not data.get("thumbnail"):
        data["thumbnail"] = create_thumbnail(data.get("originalImage"))

    try:
        # Use the 'id' from frontend as the MongoDB '_id'. Nếu id đã thuộc người
        # khác thì upsert vi phạm khóa _id và bị từ chối.
        await boards_collection.update_one(
            _owned(board_id, user),
            {"$set": data} if data else {"$setOnInsert": {"title": ""}},
            upsert=True,
        )
    except DuplicateKeyError:
        raise HTTPException(status_code=403, detail="You do not own this board")

    # --- Auto-generate Embedding for the AI Chatbot ---
    # We run this as a background task so it doesn't delay the API response
    async def generate_and_save_embedding(b_id: str, b_data: dict):
        try:
            from agent.embeddings import create_embedding_text, generate_embedding
            embed_text = create_embedding_text(b_data)
            if embed_text.strip():
                vector = await generate_embedding(embed_text)
                await boards_collection.update_one(
                    {"_id": b_id},
                    {"$set": {"embedding": vector}}
                )
        except Exception as embed_err:
            logger.error(f"Failed to auto-generate embedding for {b_id}: {embed_err}")

    asyncio.create_task(generate_and_save_embedding(board_id, data))

    return {"status": "success", "id": board_id}


@app.delete("/api/boards/{board_id}")
async def delete_board(board_id: str, user: dict = Depends(require_teacher)):
    result = await boards_collection.delete_one(_owned(board_id, user))
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Board not found")
    return {"status": "success"}


@app.patch("/api/boards/{board_id}/category")
async def update_board_category(
    board_id: str,
    category: str = Body(..., embed=True),
    user: dict = Depends(require_teacher),
):
    result = await boards_collection.update_one(
        _owned(board_id, user),
        {"$set": {"category": category}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Board not found")
    return {"status": "success"}


# ── MinerU Hybrid Analysis Endpoint ──────────────────────────────────────

class MineruAnalyzeRequest(BaseModel):
    images: List[str]  # List of base64 data URIs
    lang: str = "en"
    step: str = "full"  # 'layout' or 'full'
    regions: Optional[List[Dict[str, Any]]] = None

@app.post("/api/mineru/analyze")
async def mineru_analyze(request: MineruAnalyzeRequest, user: dict = Depends(limited_teacher("ocr"))):
    """
    Hybrid MinerU + GPT-4o analysis:
    - MinerU: layout detection, formula → LaTeX, table → HTML
    - GPT-4o: text regions OCR (better for handwritten Vietnamese)
    """
    # Ensure models are downloaded on demand before running analysis
    try:
        from download_models import download_mineru_models
        download_mineru_models()
    except Exception as e:
        logger.error(f"Failed to auto-download MinerU models on demand: {e}")

    try:
        from mineru_service import analyze_image as mineru_analyze_image
    except ImportError as e:
        raise HTTPException(
            status_code=500,
            detail=f"MinerU not installed: {e}. Run: pip install mineru[pipeline]",
        )

    if not request.images:
        raise HTTPException(status_code=400, detail="No images provided")

    # Use the last image (most complete frame for video)
    data_url = request.images[-1]
    try:
        pil_image = decode_image(data_url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        result = mineru_analyze_image(
            pil_image,
            lang=request.lang,
            step=request.step,
            existing_regions=request.regions
        )
        response_data = result.to_dict()

        # Force memory cleanup after heavy analysis
        del pil_image
        gc.collect()

        # PDF generation is now manual to allow for OCR corrections
        return response_data
    except Exception as e:
        logger.error(f"MinerU analysis failed: {e}")
        gc.collect()  # Cleanup even on failure
        raise HTTPException(status_code=500, detail=str(e))

# ── Standalone PDF Generation Endpoint ────────────────────────────────────

class GeneratePdfRequest(BaseModel):
    contentBlocks: List[Dict[str, Any]]
    originalImage: str = ""  # base64 data URI
    aspectRatio: float = 1.333
    title: str = "Digitized Board"

@app.post("/api/generate-pdf")
async def generate_pdf(request: GeneratePdfRequest, user: dict = Depends(limited_teacher("pdf"))):
    """Generate a PDF from content blocks without re-running analysis."""
    try:
        from pdf_generator import generate_pdf_from_analysis

        pdf_b64 = generate_pdf_from_analysis(
            content_blocks=request.contentBlocks,
            original_image_b64=request.originalImage or None,
            aspect_ratio=request.aspectRatio,
            title=request.title,
        )
        return {"pdfBase64": pdf_b64}
    except Exception as e:
        logger.error(f"PDF generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ── Video Processing Endpoint ───────────────────────────────────────────

@app.post("/api/video/process")
async def process_video_endpoint(file: UploadFile = File(...), user: dict = Depends(limited_teacher("video"))):
    """
    Upload a video and extract clean whiteboard frames using YOLOv8 person masking.
    """
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".mp4", ".mov", ".avi", ".mkv", ".webm"}:
        raise HTTPException(status_code=415, detail="Unsupported video format")

    # Validate file size (max 500MB)
    MAX_VIDEO_SIZE = 500 * 1024 * 1024
    
    try:
        from video_service import get_video_processor
        import tempfile
        import os
        import shutil

        # Save uploaded file to a temporary location with size check
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            total_size = 0
            while True:
                chunk = await file.read(1024 * 1024)  # Read 1MB chunks
                if not chunk:
                    break
                total_size += len(chunk)
                if total_size > MAX_VIDEO_SIZE:
                    os.unlink(tmp.name)
                    raise HTTPException(status_code=413, detail="Video file too large (max 500MB)")
                tmp.write(chunk)
            tmp_path = tmp.name

        try:
            processor = get_video_processor()
            return StreamingResponse(
                processor.process_video_stream(tmp_path),
                media_type="text/event-stream"
            )
        except Exception as e:
            # Clean up temp file on immediate error
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            raise e

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Video processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Serve Frontend Single Page Application (SPA) in Production
def safe_dist_file(root: Path, relative: str) -> Optional[Path]:
    """File nằm trong dist, hoặc None. Chặn đọc ra ngoài (ví dụ ../.env)."""
    target = (root / relative).resolve()
    return target if target.is_relative_to(root.resolve()) and target.is_file() else None


dist_dir = Path(__file__).parent / "dist"
if dist_dir.exists():
    from fastapi.staticfiles import StaticFiles
    from fastapi.responses import FileResponse
    logger.info("Frontend dist directory found! Mounting static files...")
    # Mount assets folder containing static JS/CSS
    if (dist_dir / "assets").exists():
        app.mount("/assets", StaticFiles(directory=dist_dir / "assets"), name="assets")
    
    @app.get("/")
    async def serve_root():
        return FileResponse(dist_dir / "index.html")

    # Catch-all route to serve index.html for React Router paths
    @app.get("/{catchall:path}")
    async def serve_spa(catchall: str):
        # Do not block API requests
        if catchall.startswith("api/") or catchall.startswith("docs") or catchall.startswith("openapi.json"):
            raise HTTPException(status_code=404, detail="API route not found")
        # Serve exact file from dist if it exists (e.g. favicon, robots.txt)
        file_path = safe_dist_file(dist_dir, catchall)
        if file_path:
            return FileResponse(file_path)
        return FileResponse(dist_dir / "index.html")
else:
    logger.warning("Frontend dist directory NOT found! Running in API-only mode.")

    @app.get("/")
    async def api_root():
        return {"status": "ok", "message": "Smart Whiteboard Digitizer API is running"}


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    workers = int(os.getenv("WEB_CONCURRENCY", "1"))
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        workers=workers,
        app_dir=str(Path(__file__).parent),
        limit_concurrency=50,       # Max concurrent connections per worker
        limit_max_requests=2000,    # Restart workers after 2000 requests to prevent memory leaks
        timeout_keep_alive=30,      # Close idle connections after 30s
        access_log=False,           # Reduce I/O overhead
    )
