"""
Document processing request / response schemas.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    """Public document metadata returned by the API."""

    id: str
    user_id: str
    filename: str
    file_size: int = 0
    content_type: str = "application/pdf"
    total_chunks: int = 0
    status: str = "ready"
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class SearchRequest(BaseModel):
    """Payload for POST /api/documents/search."""

    query: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)


class SearchResult(BaseModel):
    """A single search result with its matched chunk and relevance score."""

    chunk_text: str
    score: float
    metadata: Dict[str, Any] = {}


class SearchResultResponse(BaseModel):
    """Collection of search results."""

    query: str
    results: List[SearchResult]
    total: int
