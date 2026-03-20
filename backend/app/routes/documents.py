"""
Document processing routes.

POST   /api/documents/upload     — upload a PDF (multipart)
GET    /api/documents            — list user's documents
POST   /api/documents/search     — semantic search
DELETE /api/documents/{doc_id}   — delete a document

All endpoints require JWT authentication.
"""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, File, UploadFile
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.controllers.document_controller import (
    handle_delete_document,
    handle_list_documents,
    handle_search,
    handle_upload,
)
from app.core.database import get_database
from app.core.security import get_current_user
from app.schemas.document import SearchRequest
from app.schemas.response import SuccessResponse

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post("/upload", response_model=SuccessResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SuccessResponse:
    """Upload a PDF document for processing and semantic search."""
    file_bytes = await file.read()
    return await handle_upload(
        db=db,
        user_id=str(current_user["_id"]),
        filename=file.filename or "untitled.pdf",
        content_type=file.content_type or "application/pdf",
        file_bytes=file_bytes,
    )


@router.get("", response_model=SuccessResponse)
async def list_documents(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SuccessResponse:
    """List all documents belonging to the authenticated user."""
    return await handle_list_documents(db, str(current_user["_id"]))


@router.post("/search", response_model=SuccessResponse)
async def search_documents(
    payload: SearchRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SuccessResponse:
    """Perform semantic search across the user's uploaded documents."""
    return await handle_search(
        db=db,
        user_id=str(current_user["_id"]),
        query=payload.query,
        top_k=payload.top_k,
    )


@router.delete("/{document_id}", response_model=SuccessResponse)
async def delete_document(
    document_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SuccessResponse:
    """Delete a document and all its associated data."""
    return await handle_delete_document(
        db=db,
        user_id=str(current_user["_id"]),
        document_id=document_id,
    )
