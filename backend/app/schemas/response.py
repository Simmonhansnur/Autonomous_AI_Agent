"""
Standard API response schemas.

Every endpoint should return either a SuccessResponse or an ErrorResponse
so the frontend can rely on a predictable JSON shape.
"""

from __future__ import annotations

from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class SuccessResponse(BaseModel, Generic[T]):
    """Wrapper for all successful API responses."""

    success: bool = True
    message: str = "Request completed successfully."
    data: Optional[T] = None


class ErrorResponse(BaseModel):
    """Wrapper for all error API responses."""

    success: bool = False
    message: str = "An error occurred."
    data: None = None
    errors: Optional[Any] = None
