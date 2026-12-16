"""
Embedding Utilities
====================
Shared embedding functions used by both the standalone embedding script
and the agent's search tool.
"""

import logging
from typing import Dict, Any, List

from langchain_openai import OpenAIEmbeddings

from agent.config import OPENAI_API_KEY, EMBEDDING_MODEL, EMBEDDING_DIMENSIONS

logger = logging.getLogger(__name__)

# ── Singleton embedding model ───────────────────────────────────────────────
_embedding_model: OpenAIEmbeddings | None = None


def get_embedding_model() -> OpenAIEmbeddings:
    """
    Returns a singleton OpenAIEmbeddings instance.
    Uses text-embedding-3-small (1536 dimensions) for cost-efficiency.
    """
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = OpenAIEmbeddings(
            model=EMBEDDING_MODEL,
            openai_api_key=OPENAI_API_KEY,
            dimensions=EMBEDDING_DIMENSIONS,
        )
        logger.info(f"Initialized embedding model: {EMBEDDING_MODEL}")
    return _embedding_model


def create_embedding_text(doc: Dict[str, Any]) -> str:
    """
    Combines a whiteboard document's key fields into a single string
    suitable for embedding generation.

    Fields used: title, summary, text
    Each field is separated by a newline for clear semantic boundaries.

    Args:
        doc: A whiteboard MongoDB document.

    Returns:
        A combined string for embedding.
    """
    parts = []

    title = doc.get("title", "").strip()
    if title:
        parts.append(f"Tiêu đề: {title}")

    summary = doc.get("summary", "").strip()
    if summary:
        parts.append(f"Tóm tắt: {summary}")

    text = doc.get("text", "").strip()
    if text:
        parts.append(f"Nội dung: {text}")

    return "\n".join(parts)


async def generate_embedding(text: str) -> List[float]:
    """
    Generate a vector embedding for the given text using OpenAI.

    Args:
        text: The text to embed.

    Returns:
        A list of floats representing the embedding vector.

    Raises:
        Exception: If the embedding generation fails.
    """
    model = get_embedding_model()
    try:
        embedding = await model.aembed_query(text)
        return embedding
    except Exception as e:
        logger.error(f"Failed to generate embedding: {e}")
        raise


def generate_embedding_sync(text: str) -> List[float]:
    """
    Synchronous version of generate_embedding for use in scripts.

    Args:
        text: The text to embed.

    Returns:
        A list of floats representing the embedding vector.
    """
    model = get_embedding_model()
    try:
        embedding = model.embed_query(text)
        return embedding
    except Exception as e:
        logger.error(f"Failed to generate embedding (sync): {e}")
        raise
