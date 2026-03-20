"""
Authentication request / response schemas.

Validated by Pydantic before any business logic runs, ensuring
the controller / service layers always receive clean data.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, EmailStr, Field


# ── Requests ──────────────────────────────────────────
class UserRegisterRequest(BaseModel):
    """Payload for POST /api/auth/register."""

    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8, max_length=128)


class UserLoginRequest(BaseModel):
    """Payload for POST /api/auth/login."""

    email: EmailStr
    password: str = Field(..., min_length=1)


# ── Responses ─────────────────────────────────────────
class UserResponse(BaseModel):
    """Public user data — never includes hashed_password."""

    id: str
    email: str
    username: str
    is_active: bool = True
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class TokenResponse(BaseModel):
    """JWT token returned after successful login."""

    access_token: str
    token_type: str = "bearer"
