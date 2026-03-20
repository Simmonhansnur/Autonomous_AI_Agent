"""
Security utilities — password hashing and JWT management.

Provides reusable functions and a FastAPI dependency for extracting
the current authenticated user from the Authorization header.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from fastapi import Depends, Request
from jose import JWTError, jwt
from motor.motor_asyncio import AsyncIOMotorDatabase
import bcrypt

from app.core.config import Settings, get_settings
from app.core.database import get_database
from app.core.exceptions import UnauthorizedException

logger = logging.getLogger(__name__)

# ── Password Hashing ──────────────────────────────────

def hash_password(plain: str) -> str:
    """Return the bcrypt hash of *plain*."""
    pwd_bytes = plain.encode("utf-8")[:72]  # bcrypt max 72 bytes
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Return True if *plain* matches the *hashed* value."""
    pwd_bytes = plain.encode("utf-8")[:72]
    hashed_bytes = hashed.encode("utf-8")
    return bcrypt.checkpw(pwd_bytes, hashed_bytes)


# ── JWT Tokens ────────────────────────────────────────
def create_access_token(
    data: Dict[str, Any],
    settings: Settings | None = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create a signed JWT containing *data* as claims.

    Falls back to ``settings.JWT_EXPIRATION_MINUTES`` when no explicit
    *expires_delta* is supplied.
    """
    if settings is None:
        settings = get_settings()

    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta
        if expires_delta
        else timedelta(minutes=settings.JWT_EXPIRATION_MINUTES)
    )
    to_encode.update({"exp": expire})

    return jwt.encode(
        to_encode,
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )


def decode_access_token(
    token: str,
    settings: Settings | None = None,
) -> Dict[str, Any]:
    """
    Decode and validate a JWT.

    Raises ``UnauthorizedException`` if the token is expired, malformed
    or missing the ``sub`` claim.
    """
    if settings is None:
        settings = get_settings()

    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )
        if payload.get("sub") is None:
            raise UnauthorizedException("Invalid token: missing subject.")
        return payload
    except JWTError as exc:
        logger.warning("JWT decode error: %s", exc)
        raise UnauthorizedException("Invalid or expired token.") from exc


# ── FastAPI Dependency ────────────────────────────────
async def get_current_user(
    request: Request,
    db: AsyncIOMotorDatabase = Depends(get_database),
    settings: Settings = Depends(get_settings),
) -> Dict[str, Any]:
    """
    Dependency that extracts the JWT from the ``Authorization: Bearer``
    header, decodes it, and returns the corresponding user document.

    Raises ``UnauthorizedException`` on any failure.
    """
    auth_header: Optional[str] = request.headers.get("Authorization")

    if not auth_header or not auth_header.startswith("Bearer "):
        raise UnauthorizedException("Missing or malformed Authorization header.")

    token = auth_header.split(" ", 1)[1]
    payload = decode_access_token(token, settings=settings)

    user_id = payload["sub"]

    from bson import ObjectId  # local import to avoid circular deps

    user = await db["users"].find_one({"_id": ObjectId(user_id)})
    if user is None:
        raise UnauthorizedException("User not found.")

    if not user.get("is_active", True):
        raise UnauthorizedException("User account is deactivated.")

    return user
