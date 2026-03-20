"""
Document model for MongoDB.

Tracks uploaded PDF metadata in the 'documents' collection.
Actual text chunks and embeddings are stored in ChromaDB.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict


def document_record(
    user_id: str,
    filename: str,
    file_size: int,
    content_type: str,
    total_chunks: int,
    status: str = "ready",
) -> Dict[str, Any]:
    """
    Build a new document metadata dict for MongoDB insertion.
    """
    now = datetime.now(timezone.utc)
    return {
        "user_id": user_id,
        "filename": filename,
        "file_size": file_size,
        "content_type": content_type,
        "total_chunks": total_chunks,
        "status": status,
        "created_at": now,
        "updated_at": now,
    }


def document_to_dict(doc: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert a raw MongoDB document record into a JSON-safe dict.
    """
    return {
        "id": str(doc["_id"]),
        "user_id": doc["user_id"],
        "filename": doc["filename"],
        "file_size": doc.get("file_size", 0),
        "content_type": doc.get("content_type", "application/pdf"),
        "total_chunks": doc.get("total_chunks", 0),
        "status": doc.get("status", "ready"),
        "created_at": (
            doc["created_at"].isoformat()
            if isinstance(doc.get("created_at"), datetime)
            else doc.get("created_at")
        ),
        "updated_at": (
            doc["updated_at"].isoformat()
            if isinstance(doc.get("updated_at"), datetime)
            else doc.get("updated_at")
        ),
    }
