"""
Custom application exceptions and a FastAPI exception-handler registrar.

All domain-level errors inherit from AppException so they can be caught
by a single handler and returned as structured JSON responses.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


# ── Base Exception ────────────────────────────────────
class AppException(Exception):
    """Base exception for the application."""

    def __init__(
        self,
        message: str = "An unexpected error occurred.",
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


# ── Specific Exceptions ──────────────────────────────
class NotFoundException(AppException):
    """Resource not found (404)."""

    def __init__(self, message: str = "Resource not found.", **kwargs: Any) -> None:
        super().__init__(message=message, status_code=404, **kwargs)


class BadRequestException(AppException):
    """Client sent invalid data (400)."""

    def __init__(self, message: str = "Bad request.", **kwargs: Any) -> None:
        super().__init__(message=message, status_code=400, **kwargs)


class UnauthorizedException(AppException):
    """Authentication required or failed (401)."""

    def __init__(self, message: str = "Unauthorized.", **kwargs: Any) -> None:
        super().__init__(message=message, status_code=401, **kwargs)


class ForbiddenException(AppException):
    """Insufficient permissions (403)."""

    def __init__(self, message: str = "Forbidden.", **kwargs: Any) -> None:
        super().__init__(message=message, status_code=403, **kwargs)


# ── Handler Registration ──────────────────────────────
def register_exception_handlers(app: FastAPI) -> None:
    """Attach custom exception handlers to the FastAPI app."""

    @app.exception_handler(AppException)
    async def app_exception_handler(
        _request: Request, exc: AppException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "message": exc.message,
                "data": None,
                "errors": exc.details if exc.details else None,
            },
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(
        _request: Request, exc: Exception
    ) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": "Internal server error.",
                "data": None,
                "errors": {"detail": str(exc)},
            },
        )
