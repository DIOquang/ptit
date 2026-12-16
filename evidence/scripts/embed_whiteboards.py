#!/usr/bin/env python3
"""
Whiteboard Vector Embedding Script
====================================
Standalone script that connects to MongoDB, fetches all whiteboard documents
that don't have an `embedding` field, generates vector embeddings using
OpenAI's text-embedding-3-small model, and updates each document.

Usage:
    cd backend
    python scripts/embed_whiteboards.py

Prerequisites:
    - Set OPENAI_API_KEY (or VITE_OPENAI_API_KEY) in your .env file
    - Set MONGODB_URI in your .env file
    - Install dependencies: pip install -r requirements.txt

The script processes documents in batches and logs progress. If a single
document fails, it logs the error and continues with the remaining documents.
"""

import sys
import os
import logging
import time

# Ensure the backend directory is in the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pymongo import MongoClient
from agent.config import (
    MONGODB_URI,
    DATABASE_NAME,
    BOARDS_COLLECTION,
    validate_config,
)
from agent.embeddings import create_embedding_text, generate_embedding_sync

# ── Logging Setup ───────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── Constants ───────────────────────────────────────────────────────────────
BATCH_SIZE = 100  # Number of documents to process per batch


def run_embedding_pipeline() -> None:
    """
    Main pipeline:
    1. Connect to MongoDB
    2. Find documents without embeddings
    3. Generate embeddings and update documents
    """
    # Validate configuration
    try:
        validate_config()
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)

    # Connect to MongoDB (sync client for scripts)
    logger.info(f"Connecting to MongoDB...")
    try:
        client = MongoClient(MONGODB_URI)
        # Verify connection
        client.admin.command("ping")
        logger.info("✅ Connected to MongoDB successfully")
    except Exception as e:
        logger.error(f"❌ Failed to connect to MongoDB: {e}")
        sys.exit(1)

    db = client[DATABASE_NAME]
    collection = db[BOARDS_COLLECTION]

    # Find documents that don't have an embedding yet
    query = {"embedding": {"$exists": False}}
    total_count = collection.count_documents(query)

    if total_count == 0:
        logger.info("✅ All documents already have embeddings. Nothing to do.")
        return

    logger.info(f"📋 Found {total_count} documents without embeddings")

    # Process in batches
    processed = 0
    failed = 0
    start_time = time.time()

    cursor = collection.find(query, {"_id": 1, "title": 1, "summary": 1, "text": 1})

    for doc in cursor:
        doc_id = doc["_id"]
        try:
            # Create the combined text for embedding
            embedding_text = create_embedding_text(doc)

            if not embedding_text.strip():
                logger.warning(
                    f"⚠️  Document {doc_id} has no text content, skipping."
                )
                failed += 1
                continue

            # Generate the embedding vector
            embedding = generate_embedding_sync(embedding_text)

            # Update the document with the embedding
            collection.update_one(
                {"_id": doc_id},
                {"$set": {"embedding": embedding}},
            )

            processed += 1
            if processed % 10 == 0 or processed == total_count:
                elapsed = time.time() - start_time
                rate = processed / elapsed if elapsed > 0 else 0
                logger.info(
                    f"📊 Progress: {processed}/{total_count} documents "
                    f"({processed * 100 / total_count:.1f}%) "
                    f"| {rate:.1f} docs/sec"
                )

        except Exception as e:
            logger.error(f"❌ Failed to embed document {doc_id}: {e}")
            failed += 1
            continue

    # Final summary
    elapsed = time.time() - start_time
    logger.info("=" * 60)
    logger.info(f"🏁 Embedding pipeline complete!")
    logger.info(f"   ✅ Successfully embedded: {processed} documents")
    if failed > 0:
        logger.info(f"   ❌ Failed: {failed} documents")
    logger.info(f"   ⏱️  Total time: {elapsed:.1f}s")
    logger.info("=" * 60)


if __name__ == "__main__":
    run_embedding_pipeline()
