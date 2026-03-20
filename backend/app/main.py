"""
FastAPI application entry point.

Creates the app, registers middleware, exception handlers, lifespan
events, and includes all routers.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import close_db, connect_db
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import setup_logging
from app.core.vectorstore import init_vectorstore
from app.routes.agent import router as agent_router
from app.routes.auth import router as auth_router
from app.routes.conversations import router as conversations_router
from app.routes.documents import router as documents_router
from app.routes.health import router as health_router
from app.routes.tasks import router as tasks_router
from app.routes.system import router as system_router
from app.services.scheduler_service import start_scheduler, stop_scheduler

logger = logging.getLogger(__name__)


# ── Lifespan ──────────────────────────────────────────
@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup / shutdown lifecycle hook."""
    settings = get_settings()
    setup_logging(level="DEBUG" if settings.DEBUG else "INFO")
    logger.info("🚀 Starting %s v%s", settings.APP_NAME, settings.APP_VERSION)

    await connect_db()
    init_vectorstore()
    start_scheduler()
    try:
        yield
    finally:
        stop_scheduler()
        await close_db()
        logger.info("👋 Application shut down gracefully.")


# ── App Factory ───────────────────────────────────────
def create_app() -> FastAPI:
    """Build and return the configured FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="AI-powered digital assistant with multi-agent architecture.",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # ── CORS ──────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Exception handlers ────────────────────────────
    register_exception_handlers(app)

    # ── Routers ───────────────────────────────────────
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(documents_router)
    app.include_router(conversations_router)
    app.include_router(tasks_router)
    app.include_router(agent_router)
    app.include_router(system_router)

    return app


app = create_app()
