"""
Health-check route.

Provides a quick liveness / readiness probe that also verifies
database connectivity by issuing a MongoDB ping.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import Settings, get_settings
from app.core.database import get_database
from app.schemas.response import SuccessResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Health"])


@router.get("/health", response_model=SuccessResponse)
async def health_check(
    db: AsyncIOMotorDatabase = Depends(get_database),
    settings: Settings = Depends(get_settings),
) -> SuccessResponse:
    """
    Return application health status including database connectivity.
    """
    # Ping MongoDB
    db_status = "disconnected"
    try:
        await db.command("ping")
        db_status = "connected"
    except Exception as exc:
        logger.warning("Health-check DB ping failed: %s", exc)

    return SuccessResponse(
        message="Service is healthy.",
        data={
            "status": "healthy",
            "app_name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "database": db_status,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )
