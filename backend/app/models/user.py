"""
User document model for MongoDB.

Defines the shape of user documents stored in the 'users' collection,
plus helpers for serialisation between MongoDB and Pydantic.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict


def user_document(
    email: str,
    username: str,
    hashed_password: str,
) -> Dict[str, Any]:
    """
    Build a new user document ready for MongoDB insertion.

    Returns a plain dict — Motor inserts this directly.
    """
    now = datetime.now(timezone.utc)
    return {
        "email": email.lower().strip(),
        "username": username.strip(),
        "hashed_password": hashed_password,
        "is_active": True,
        "created_at": now,
        "updated_at": now,
    }


def user_to_dict(user: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert a raw MongoDB user document into a JSON-safe dict.

    Converts ObjectId → str and strips the hashed password.
    """
    return {
        "id": str(user["_id"]),
        "email": user["email"],
        "username": user["username"],
        "is_active": user.get("is_active", True),
        "created_at": user["created_at"].isoformat() if isinstance(user.get("created_at"), datetime) else user.get("created_at"),
        "updated_at": user["updated_at"].isoformat() if isinstance(user.get("updated_at"), datetime) else user.get("updated_at"),
    }
