"""
LangChain Agent Tools
======================
Defines the three core tools the AI agent can use:

1. search_whiteboards   — Semantic vector search across whiteboard content
2. get_whiteboard_details — Fetch full details for a specific whiteboard
3. generate_quiz        — Generate random quiz questions from a category

All tools use async Motor client for MongoDB access.
"""

import json
import random
import logging
from typing import Optional

from langchain_core.tools import tool
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from agent.config import (
    MONGODB_URI,
    DATABASE_NAME,
    BOARDS_COLLECTION,
    VECTOR_INDEX_NAME,
    VECTOR_SEARCH_NUM_CANDIDATES,
    VECTOR_SEARCH_LIMIT,
)
from agent.context import get_current_user_ctx
from agent.embeddings import generate_embedding
from security import pending_board_ids, student_board_ids

logger = logging.getLogger(__name__)

# ── Database Connection ─────────────────────────────────────────────────────
# This will be initialized by init_tools_db() called from main.py
_db: Optional[AsyncIOMotorDatabase] = None


def init_tools_db(db: AsyncIOMotorDatabase) -> None:
    """Initialize the database reference for all tools."""
    global _db
    _db = db
    logger.info("Agent tools initialized with database connection")


def _get_db() -> AsyncIOMotorDatabase:
    """Get the database reference, raising if not initialized."""
    if _db is None:
        raise RuntimeError(
            "Agent tools database not initialized. "
            "Call init_tools_db(db) during app startup."
        )
    return _db


async def _scope() -> dict:
    """Bộ lọc MongoDB giới hạn bảng theo người dùng. Không có người dùng thì chặn."""
    user = get_current_user_ctx()
    if not user:
        raise PermissionError("No authenticated user for this tool call")
    if user["role"] == "teacher":
        return {"owner_id": user["user_id"]}
    ids = await student_board_ids(_get_db(), user["user_id"])
    return {"_id": {"$in": sorted(ids)}}


def _is_student() -> bool:
    user = get_current_user_ctx()
    return not user or user["role"] != "teacher"


# ── Tool 1: Semantic Search ─────────────────────────────────────────────────


@tool
async def search_whiteboards(query: str) -> str:
    """
    Search for whiteboard lessons semantically.
    Converts the user's query into a vector embedding,
    then finds the top 3 most relevant whiteboards.

    Use this tool when the user wants to search for lessons, topics,
    or specific content on a whiteboard.

    Args:
        query: The user's search query (e.g., "wave interference", "quadratic equation")
    """
    db = _get_db()
    collection = db[BOARDS_COLLECTION]

    try:
        # Step 1: Generate embedding for the search query
        query_embedding = await generate_embedding(query)

        # Step 2: Execute MongoDB Atlas Vector Search
        pipeline = [
            {
                "$vectorSearch": {
                    "index": VECTOR_INDEX_NAME,
                    "path": "embedding",
                    "queryVector": query_embedding,
                    "numCandidates": VECTOR_SEARCH_NUM_CANDIDATES,
                    "limit": VECTOR_SEARCH_NUM_CANDIDATES,
                }
            },
            # Lọc quyền sau truy xuất rồi mới lấy top-k.
            {"$match": await _scope()},
            {"$limit": VECTOR_SEARCH_LIMIT},
            {
                "$project": {
                    "_id": 1,
                    "title": 1,
                    "summary": 1,
                    "category": 1,
                    "score": {"$meta": "vectorSearchScore"},
                }
            },
        ]

        results = []
        async for doc in collection.aggregate(pipeline):
            results.append(
                {
                    "id": str(doc["_id"]),
                    "title": doc.get("title", "No title"),
                    "summary": doc.get("summary", "No summary"),
                    "category": doc.get("category", "other"),
                    "relevance_score": round(doc.get("score", 0), 4),
                }
            )

        if not results:
            return "No matching lessons found for the query."

        # Format results as a readable string
        output_lines = [f"Found {len(results)} relevant lessons:\n"]
        for i, r in enumerate(results, 1):
            output_lines.append(
                f"{i}. **{r['title']}** (ID: {r['id']})\n"
                f"   - Category: {r['category']}\n"
                f"   - Relevance score: {r['relevance_score']}\n"
                f"   - Summary: {r['summary'][:200]}...\n"
            )

        return "\n".join(output_lines)

    except Exception as e:
        logger.error(f"search_whiteboards failed: {e}")
        return "Error searching lessons."


# ── Tool 2: Get Whiteboard Details ──────────────────────────────────────────


@tool
async def get_whiteboard_details(whiteboard_id: str) -> str:
    """
    Get detailed information of a specific whiteboard by ID.
    Returns full content including: text, mathematical formulas (math),
    flashcards, and multiple-choice questions.

    Use this tool when a detailed explanation of a lesson is needed,
    to view formulas, or to get flashcards/quiz from a specific whiteboard.

    Args:
        whiteboard_id: The ID of the whiteboard (e.g., "r8ehu2j4r")
    """
    db = _get_db()
    collection = db[BOARDS_COLLECTION]

    try:
        # Fetch document, excluding heavy binary fields
        projection = {
            "originalImage": 0,
            "embedding": 0,
            "thumbnail": 0,
            "pdfData": 0,
            "regions": 0,
        }
        doc = await collection.find_one({"$and": [{"_id": whiteboard_id}, await _scope()]}, projection)

        if not doc:
            return f"Whiteboard not found with ID: {whiteboard_id}"

        # Build detailed response
        parts = []

        # Title and category
        parts.append(f"📋 **{doc.get('title', 'No title')}**")
        parts.append(f"📁 Category: {doc.get('category', 'other')}")
        parts.append("")

        # Summary
        summary = doc.get("summary", "")
        if summary:
            parts.append(f"📝 **Summary:**\n{summary}")
            parts.append("")

        # Full text content
        text = doc.get("text", "")
        if text:
            parts.append(f"📄 **Full Content:**\n{text}")
            parts.append("")

        # Math formulas
        math_list = doc.get("math", [])
        if math_list:
            parts.append(f"🔢 **Math Formulas ({len(math_list)} formulas):**")
            for i, formula in enumerate(math_list, 1):
                parts.append(f"  {i}. $${formula}$$")
            parts.append("")

        # Flashcards
        flashcards = doc.get("flashcards", [])
        if flashcards:
            parts.append(f"🃏 **Flashcards ({len(flashcards)} cards):**")
            for fc in flashcards:
                parts.append(f"  - **Q:** {fc.get('question', '')}")
                parts.append(f"    **A:** {fc.get('answer', '')}")
            parts.append("")

        # Quiz questions
        # Đề trắc nghiệm (và đáp án) chỉ dành cho giáo viên.
        quiz = [] if _is_student() else doc.get("quiz_questions", [])
        if quiz:
            parts.append(f"❓ **Multiple-choice Questions ({len(quiz)} questions):**")
            for q in quiz:
                parts.append(f"  - {q.get('question', '')}")
                options = q.get("options", [])
                for opt in options:
                    key = opt.get("key", "")
                    value = opt.get("value", opt.get("text", ""))
                    parts.append(f"    {key}. {value}")
                parts.append(f"    ✅ Correct Answer: {q.get('correctKey', '')}")
            parts.append("")

        return "\n".join(parts)

    except Exception as e:
        logger.error(f"get_whiteboard_details failed: {e}")
        return "Error retrieving whiteboard details."


# ── Tool 3: Generate Quiz ──────────────────────────────────────────────────


@tool
async def generate_quiz(category: str, num_questions: int = 5) -> str:
    """
    Create a random multiple-choice quiz from whiteboards by category.
    Retrieves questions from multiple different whiteboards in the same category.

    Use this tool when the user wants to review, practice,
    or test their knowledge on a specific topic.

    Args:
        category: Subject category (e.g., "physics", "math", "chemistry", "biology")
        num_questions: Number of questions to generate (default: 5)
    """
    db = _get_db()
    collection = db[BOARDS_COLLECTION]

    try:
        # Học sinh: chỉ bảng được xem, trừ bảng thuộc bài tập chưa nộp.
        scope = await _scope()
        if _is_student():
            user = get_current_user_ctx()
            pending = await pending_board_ids(db, user["user_id"])
            scope = {"_id": {"$in": [i for i in scope["_id"]["$in"] if i not in pending]}}

        # Step 1: Find whiteboards with quiz questions in the given category
        pipeline = [
            {"$match": scope},
            {
                "$match": {
                    "category": category,
                    "quiz_questions": {"$exists": True, "$ne": []},
                }
            },
            {"$sample": {"size": 10}},  # Random sample of boards
            {
                "$project": {
                    "_id": 1,
                    "title": 1,
                    "quiz_questions": 1,
                }
            },
        ]

        all_questions = []
        async for doc in collection.aggregate(pipeline):
            board_title = doc.get("title", "Unknown")
            for q in doc.get("quiz_questions", []):
                q["source_board"] = board_title
                all_questions.append(q)

        # Step 2: If not enough questions in the category, try all categories
        if len(all_questions) < num_questions:
            logger.info(
                f"Only found {len(all_questions)} questions in '{category}', "
                f"searching all categories..."
            )
            fallback_pipeline = [
                {"$match": scope},
                {
                    "$match": {
                        "quiz_questions": {"$exists": True, "$ne": []},
                    }
                },
                {"$sample": {"size": 10}},
                {
                    "$project": {
                        "_id": 1,
                        "title": 1,
                        "category": 1,
                        "quiz_questions": 1,
                    }
                },
            ]
            async for doc in collection.aggregate(fallback_pipeline):
                board_title = doc.get("title", "Unknown")
                for q in doc.get("quiz_questions", []):
                    q["source_board"] = board_title
                    # Avoid duplicates
                    if q not in all_questions:
                        all_questions.append(q)

        if not all_questions:
            return (
                f"No multiple-choice questions found for category '{category}'. "
                f"Please try another category or check the data."
            )

        # Step 3: Shuffle and select the requested number of questions
        random.shuffle(all_questions)
        selected = all_questions[:num_questions]

        # Step 4: Format output
        parts = [
            f"📝 **Quiz - {category.upper()}** ({len(selected)} questions)\n"
        ]

        for i, q in enumerate(selected, 1):
            parts.append(f"**Question {i}:** {q.get('question', 'N/A')}")
            parts.append(f"_(Source: {q.get('source_board', 'N/A')})_")

            options = q.get("options", [])
            for opt in options:
                key = opt.get("key", "")
                value = opt.get("value", opt.get("text", ""))
                parts.append(f"  {key}. {value}")

            # Include the correct answer (the agent can choose to reveal or hide it)
            if not _is_student():
                parts.append(f"  ✅ Correct Answer: {q.get('correctKey', 'N/A')}")
            parts.append("")

        return "\n".join(parts)

    except Exception as e:
        logger.error(f"generate_quiz failed: {e}")
        return "Error generating quiz."


# ── Export all tools ────────────────────────────────────────────────────────

ALL_TOOLS = [search_whiteboards, get_whiteboard_details, generate_quiz]
