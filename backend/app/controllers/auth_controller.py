"""
Authentication controller — thin layer between routes and services.

Calls auth_service functions and wraps results in the standard
SuccessResponse envelope.
"""

from __future__ import annotations

from typing import Any, Dict

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.user import user_to_dict
from app.schemas.auth import UserLoginRequest, UserRegisterRequest
from app.schemas.response import SuccessResponse
from app.services.auth_service import login_user, register_user


async def handle_register(
    db: AsyncIOMotorDatabase,
    payload: UserRegisterRequest,
) -> SuccessResponse:
    """Register a new user and return the public profile."""
    user_data = await register_user(db, payload)
    return SuccessResponse(
        message="User registered successfully.",
        data=user_data,
    )


async def handle_login(
    db: AsyncIOMotorDatabase,
    payload: UserLoginRequest,
) -> SuccessResponse:
    """Authenticate a user and return a JWT."""
    token_data = await login_user(db, payload)
    return SuccessResponse(
        message="Login successful.",
        data=token_data,
    )


async def handle_me(user: Dict[str, Any]) -> SuccessResponse:
    """Return the authenticated user's public profile."""
    return SuccessResponse(
        message="User profile retrieved.",
        data=user_to_dict(user),
    )
