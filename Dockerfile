# ==========================================
# STAGE 1: Build Frontend (React + Vite)
# ==========================================
FROM node:20-alpine AS frontend-builder
WORKDIR /app

# Copy package files and install dependencies
COPY smart-whiteboard-digitizer/package*.json ./
RUN npm ci --prefer-offline

# Copy frontend source code and build
COPY smart-whiteboard-digitizer/ ./
RUN npm run build

# ==========================================
# STAGE 2: Build Backend & Final Image
# ==========================================
FROM python:3.10-slim AS final
WORKDIR /app

# Install system dependencies for OpenCV and Git
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgl1 \
    libglib2.0-0 \
    git \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Upgrade pip to latest version and install CPU-only PyTorch and hf_transfer
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir hf_transfer && \
    pip install --no-cache-dir torch==2.12.1 torchvision==0.27.1 --index-url https://download.pytorch.org/whl/cpu

# Copy backend requirements and install dependencies
COPY smart-whiteboard-digitizer/backend/requirements.txt smart-whiteboard-digitizer/backend/constraints.txt ./backend/
RUN pip install --no-cache-dir -r backend/requirements.txt -c backend/constraints.txt

# Copy backend code
COPY smart-whiteboard-digitizer/backend/ ./backend/

# Copy compiled frontend from Stage 1 into backend/dist
COPY --from=frontend-builder /app/dist ./backend/dist

# Pre-download YOLOv8-seg model weights at build time to backend/models/
RUN mkdir -p backend/models && \
    python -c "import urllib.request; urllib.request.urlretrieve('https://github.com/ultralytics/assets/releases/download/v8.2.0/yolov8n-seg.pt', 'backend/models/yolov8n-seg.pt')"

# Remove build-essential after pip install to reduce image size
RUN apt-get purge -y build-essential && \
    apt-get autoremove -y && \
    rm -rf /var/lib/apt/lists/*

# Enable fast Hugging Face transfer at runtime for auto-downloading models
ENV HF_HUB_ENABLE_HF_TRANSFER=1
ENV PYTHONPATH=/app/backend

# ── Performance-tuned environment variables ──────────────────────────────
# PyTorch: limit threads per worker (works with multi-worker uvicorn)
ENV TORCH_THREADS=2
# OpenMP/BLAS thread limits
ENV OMP_NUM_THREADS=2
ENV MKL_NUM_THREADS=2
ENV OPENBLAS_NUM_THREADS=2
# Disable memory-hungry features
ENV PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:128
# Python memory optimization
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONHASHSEED=random
# Malloc tuning for reduced memory fragmentation
ENV MALLOC_TRIM_THRESHOLD_=65536
ENV MALLOC_MMAP_THRESHOLD_=131072

# Default Uvicorn workers: 1 worker (safe for standard Railway containers, can be overridden via env)
ENV WEB_CONCURRENCY=1

# Configure runtime port and host
ENV PORT=8000
ENV HOST=0.0.0.0
EXPOSE 8000

# Start the FastAPI server with optimized uvicorn settings
CMD ["python", "backend/main.py"]
