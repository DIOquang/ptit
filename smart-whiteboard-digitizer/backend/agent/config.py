"""
Agent Configuration
====================
Centralized configuration for the AI agent, loaded from environment variables.
"""

import os
from dotenv import load_dotenv

# Load .env from project root (backend/.env or project root .env)
load_dotenv()
load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))

# ── OpenAI Configuration ────────────────────────────────────────────────────
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", os.getenv("VITE_OPENAI_API_KEY", ""))

# ── Model Configuration ─────────────────────────────────────────────────────
AGENT_MODEL: str = os.getenv("AGENT_MODEL", "gpt-4o")
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
EMBEDDING_DIMENSIONS: int = 1536

# ── MongoDB Configuration ───────────────────────────────────────────────────
MONGODB_URI: str = os.getenv(
    "MONGODB_URI", "mongodb://localhost:27017"
)
DATABASE_NAME: str = os.getenv("DATABASE_NAME", "whiteboard_digitizer")
BOARDS_COLLECTION: str = "boards"

# ── Vector Search Configuration ─────────────────────────────────────────────
VECTOR_INDEX_NAME: str = os.getenv("VECTOR_INDEX_NAME", "vector_index")
VECTOR_SEARCH_NUM_CANDIDATES: int = 100  # Number of candidates for ANN search
VECTOR_SEARCH_LIMIT: int = 3            # Top-K results to return

# ── Agent Memory Configuration ──────────────────────────────────────────────
MAX_HISTORY_MESSAGES: int = 20  # Trim conversation history to avoid context overflow


def validate_config() -> None:
    """Validate that all required configuration is present."""
    if not OPENAI_API_KEY:
        raise ValueError(
            "OPENAI_API_KEY is not set. "
            "Please set it in your .env file or environment variables. "
            "Get your key from https://platform.openai.com/account/api-keys"
        )
    if not MONGODB_URI:
        raise ValueError(
            "MONGODB_URI is not set. "
            "Please set it in your .env file or environment variables."
        )
