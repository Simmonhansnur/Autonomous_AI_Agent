"""
Authentication routes.

POST /api/auth/register  — create a new account
POST /api/auth/login     — authenticate and receive a JWT
GET  /api/auth/me        — retrieve the current user (protected)
"""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.controllers.auth_controller import handle_login, handle_me, handle_register
from app.core.database import get_database
from app.core.security import get_current_user
from app.schemas.auth import UserLoginRequest, UserRegisterRequest
from app.schemas.response import SuccessResponse

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=SuccessResponse, status_code=201)
async def register(
    payload: UserRegisterRequest,
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SuccessResponse:
    """Register a new user account."""
    return await handle_register(db, payload)


@router.post("/login", response_model=SuccessResponse)
async def login(
    payload: UserLoginRequest,
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SuccessResponse:
    """Log in and receive a JWT access token."""
    return await handle_login(db, payload)


@router.get("/me", response_model=SuccessResponse)
async def me(
    current_user: Dict[str, Any] = Depends(get_current_user),
) -> SuccessResponse:
    """Return the authenticated user's profile (requires Bearer token)."""
    return await handle_me(current_user)
