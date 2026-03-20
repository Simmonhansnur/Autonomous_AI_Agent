"""
Authentication service — business logic for register and login.

Sits between the controller layer and the database / security utils,
keeping route handlers thin and testable.
"""

from __future__ import annotations

import logging
from typing import Any, Dict

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.exceptions import BadRequestException, UnauthorizedException
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import user_document, user_to_dict
from app.schemas.auth import UserLoginRequest, UserRegisterRequest

logger = logging.getLogger(__name__)


async def register_user(
    db: AsyncIOMotorDatabase,
    payload: UserRegisterRequest,
) -> Dict[str, Any]:
    """
    Create a new user account.

    Raises ``BadRequestException`` if the email is already taken.
    Returns the public user dict (no password).
    """
    existing = await db["users"].find_one({"email": payload.email.lower().strip()})
    if existing:
        raise BadRequestException("A user with this email already exists.")

    doc = user_document(
        email=payload.email,
        username=payload.username,
        hashed_password=hash_password(payload.password),
    )

    result = await db["users"].insert_one(doc)
    doc["_id"] = result.inserted_id

    logger.info("User registered: %s", payload.email)
    return user_to_dict(doc)


async def login_user(
    db: AsyncIOMotorDatabase,
    payload: UserLoginRequest,
) -> Dict[str, Any]:
    """
    Authenticate a user and return a JWT.

    Raises ``UnauthorizedException`` on bad credentials.
    Returns ``{ "access_token": "...", "token_type": "bearer" }``.
    """
    user = await db["users"].find_one({"email": payload.email.lower().strip()})
    if user is None:
        raise UnauthorizedException("Invalid email or password.")

    if not verify_password(payload.password, user["hashed_password"]):
        raise UnauthorizedException("Invalid email or password.")

    if not user.get("is_active", True):
        raise UnauthorizedException("User account is deactivated.")

    token = create_access_token(data={"sub": str(user["_id"])})

    logger.info("User logged in: %s", payload.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user_to_dict(user),
    }
