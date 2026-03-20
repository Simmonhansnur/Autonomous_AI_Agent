"""
Document controller — thin layer between routes and document_service.

Wraps service results in the standard SuccessResponse envelope.
"""

from __future__ import annotations

from typing import Any, Dict, List

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.schemas.response import SuccessResponse
from app.services.document_service import (
    delete_document,
    list_user_documents,
    search_documents,
    upload_document,
)


async def handle_upload(
    db: AsyncIOMotorDatabase,
    user_id: str,
    filename: str,
    content_type: str,
    file_bytes: bytes,
) -> SuccessResponse:
    """Process an uploaded PDF and return its metadata."""
    doc_data = await upload_document(db, user_id, filename, content_type, file_bytes)
    return SuccessResponse(
        message="Document uploaded and processed successfully.",
        data=doc_data,
    )


async def handle_search(
    db: AsyncIOMotorDatabase,
    user_id: str,
    query: str,
    top_k: int = 5,
) -> SuccessResponse:
    """Perform semantic search and return matching chunks."""
    results = await search_documents(db, user_id, query, top_k)
    return SuccessResponse(
        message=f"Found {results['total']} matching chunks.",
        data=results,
    )


async def handle_list_documents(
    db: AsyncIOMotorDatabase,
    user_id: str,
) -> SuccessResponse:
    """List all documents for the current user."""
    docs = await list_user_documents(db, user_id)
    return SuccessResponse(
        message=f"Retrieved {len(docs)} document(s).",
        data=docs,
    )


async def handle_delete_document(
    db: AsyncIOMotorDatabase,
    user_id: str,
    document_id: str,
) -> SuccessResponse:
    """Delete a document and its associated data."""
    await delete_document(db, user_id, document_id)
    return SuccessResponse(
        message="Document deleted successfully.",
        data=None,
    )
