"""
Async MongoDB connection manager using Motor.

Provides lifecycle hooks (connect / close) for FastAPI's lifespan,
and a dependency function to inject the database into route handlers.
"""

from __future__ import annotations

import logging
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import get_settings

logger = logging.getLogger(__name__)

# ── Module-level state ────────────────────────────────
_client: Optional[AsyncIOMotorClient] = None
_database: Optional[AsyncIOMotorDatabase] = None


async def connect_db() -> None:
    """
    Open the Motor client and verify connectivity with a server ping.
    Called once during application startup.
    """
    global _client, _database

    settings = get_settings()
    logger.info("Connecting to MongoDB at %s …", settings.MONGODB_URI)

    _client = AsyncIOMotorClient(
        settings.MONGODB_URI,
        maxPoolSize=50,
        minPoolSize=10,
        serverSelectionTimeoutMS=5000,
    )
    _database = _client[settings.DB_NAME]

    # Verify the connection is alive
    try:
        await _client.admin.command("ping")
        logger.info("✅ MongoDB connected — database: %s", settings.DB_NAME)

        # Ensure indexes exist
        await _database["users"].create_index("email", unique=True)
        logger.info("✅ MongoDB indexes ensured.")
    except Exception as exc:
        logger.warning(
            "⚠️  MongoDB is not reachable (%s). "
            "The server will start, but database operations will fail "
            "until MongoDB becomes available.",
            exc,
        )


async def close_db() -> None:
    """Close the Motor client. Called during application shutdown."""
    global _client, _database

    if _client is not None:
        _client.close()
        _client = None
        _database = None
        logger.info("MongoDB connection closed.")


def get_database() -> AsyncIOMotorDatabase:
    """
    FastAPI dependency — returns the active database handle.

    Usage:
        @router.get("/items")
        async def list_items(db: AsyncIOMotorDatabase = Depends(get_database)):
            ...
    """
    if _database is None:
        raise RuntimeError(
            "Database is not initialised. "
            "Ensure connect_db() was called during app startup."
        )
    return _database
