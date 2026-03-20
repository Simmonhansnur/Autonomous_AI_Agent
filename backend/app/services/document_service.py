"""
Document processing service — upload, search, list, delete.

Orchestrates PDF extraction, chunking, embedding, ChromaDB storage,
and MongoDB metadata management.
"""

from __future__ import annotations

import logging
import os
import uuid
from typing import Any, Dict, List

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import get_settings
from app.core.embeddings import get_embedder
from app.core.exceptions import BadRequestException, NotFoundException
from app.core.vectorstore import (
    add_documents_to_collection,
    delete_from_collection,
    query_collection,
)
from app.models.document import document_record, document_to_dict
from app.utils.pdf_utils import chunk_text, extract_text_from_pdf

logger = logging.getLogger(__name__)

# ── Constants ─────────────────────────────────────────
COLLECTION_NAME = "documents"
ALLOWED_CONTENT_TYPES = {"application/pdf"}


async def upload_document(
    db: AsyncIOMotorDatabase,
    user_id: str,
    filename: str,
    content_type: str,
    file_bytes: bytes,
) -> Dict[str, Any]:
    """
    Process a PDF upload end-to-end:
    1. Validate file type
    2. Save raw PDF to uploads/
    3. Extract text
    4. Chunk text
    5. Generate embeddings
    6. Store chunks + embeddings in ChromaDB
    7. Save metadata in MongoDB

    Returns the public document dict.
    """
    # 1 — Validate
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise BadRequestException(
            f"Unsupported file type: {content_type}. Only PDF is allowed."
        )

    if len(file_bytes) == 0:
        raise BadRequestException("Uploaded file is empty.")

    settings = get_settings()
    upload_dir = settings.UPLOAD_DIR

    # 2 — Save raw file
    os.makedirs(upload_dir, exist_ok=True)
    file_id = uuid.uuid4().hex
    file_path = os.path.join(upload_dir, f"{file_id}.pdf")

    with open(file_path, "wb") as f:
        f.write(file_bytes)

    logger.info("Saved PDF to %s (%d bytes)", file_path, len(file_bytes))

    # 3 — Extract text
    text = extract_text_from_pdf(file_bytes)
    if not text.strip():
        raise BadRequestException(
            "Could not extract any text from the PDF. "
            "The file may be image-only or corrupted."
        )

    # 4 — Chunk
    chunks = chunk_text(text, chunk_size=1000, chunk_overlap=200)

    # 5 — Embed
    embedder = get_embedder()
    embeddings = embedder.embed_documents(chunks)

    # 6 — Store in ChromaDB
    chunk_ids = [f"{file_id}_chunk_{i}" for i in range(len(chunks))]
    metadatas = [
        {
            "user_id": user_id,
            "document_id": file_id,
            "filename": filename,
            "chunk_index": i,
        }
        for i in range(len(chunks))
    ]

    add_documents_to_collection(
        collection_name=COLLECTION_NAME,
        ids=chunk_ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
    )

    # 7 — MongoDB metadata
    doc = document_record(
        user_id=user_id,
        filename=filename,
        file_size=len(file_bytes),
        content_type=content_type,
        total_chunks=len(chunks),
        status="ready",
    )
    doc["file_id"] = file_id  # link to ChromaDB chunks

    result = await db["documents"].insert_one(doc)
    doc["_id"] = result.inserted_id

    logger.info(
        "Document '%s' processed: %d chunks embedded.",
        filename,
        len(chunks),
    )
    return document_to_dict(doc)


async def search_documents(
    db: AsyncIOMotorDatabase,
    user_id: str,
    query: str,
    top_k: int = 5,
) -> Dict[str, Any]:
    """
    Semantic search across the user's uploaded documents.

    Returns matching chunks with relevance scores.
    """
    embedder = get_embedder()
    query_embedding = embedder.embed_query(query)

    results = query_collection(
        collection_name=COLLECTION_NAME,
        query_embedding=query_embedding,
        n_results=top_k,
        where={"user_id": user_id},
    )

    search_results: List[Dict[str, Any]] = []

    if results["ids"] and results["ids"][0]:
        for i, doc_id in enumerate(results["ids"][0]):
            distance = results["distances"][0][i] if results["distances"] else 0.0
            score = round(1.0 - distance, 4)  # cosine: lower distance = higher score
            search_results.append({
                "chunk_text": results["documents"][0][i],
                "score": score,
                "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
            })

    return {
        "query": query,
        "results": search_results,
        "total": len(search_results),
    }


async def list_user_documents(
    db: AsyncIOMotorDatabase,
    user_id: str,
) -> List[Dict[str, Any]]:
    """List all documents belonging to *user_id*."""
    cursor = db["documents"].find({"user_id": user_id}).sort("created_at", -1)
    docs = await cursor.to_list(length=100)
    return [document_to_dict(d) for d in docs]


async def delete_document(
    db: AsyncIOMotorDatabase,
    user_id: str,
    document_id: str,
) -> None:
    """
    Delete a document's metadata from MongoDB and its chunks from ChromaDB.
    """
    try:
        obj_id = ObjectId(document_id)
    except Exception:
        raise NotFoundException("Invalid document ID.")

    doc = await db["documents"].find_one({
        "_id": obj_id,
        "user_id": user_id,
    })

    if doc is None:
        raise NotFoundException("Document not found.")

    file_id = doc.get("file_id", "")

    # Remove chunks from ChromaDB
    if file_id:
        delete_from_collection(
            collection_name=COLLECTION_NAME,
            where={"document_id": file_id},
        )

    # Remove metadata from MongoDB
    await db["documents"].delete_one({"_id": obj_id})

    # Remove the physical file
    settings = get_settings()
    file_path = os.path.join(settings.UPLOAD_DIR, f"{file_id}.pdf")
    if os.path.exists(file_path):
        os.remove(file_path)

    logger.info("Document '%s' deleted.", document_id)
