"""
Application configuration loaded from environment variables.

Uses pydantic-settings to validate and type-check every config value
at startup so misconfigurations fail fast.
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration — all values come from .env or OS env vars."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── Application ───────────────────────────────────
    APP_NAME: str = "AI-Digital-Assistant"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # ── Server ────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # ── MongoDB ───────────────────────────────────────
    MONGODB_URI: str = "mongodb://localhost:27017"
    DB_NAME: str = "ai_digital_assistant"

    # ── JWT ────────────────────────────────────────────
    JWT_SECRET: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 60

    # ── External APIs (Google, Notion, Email) ─────────
    GROQ_API_KEY: str = ""
    
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    
    NOTION_API_KEY: str = ""
    NOTION_PARENT_ID: str = ""
    
    EMAIL_USER: str = ""
    EMAIL_PASSWORD: str = ""

    # ── ChromaDB ──────────────────────────────────────
    CHROMA_PERSIST_DIR: str = "./chroma_data"

    # ── Document Processing ───────────────────────────
    UPLOAD_DIR: str = "./uploads"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"

    # ── CORS ──────────────────────────────────────────
    CORS_ORIGINS: str = '["http://localhost:3000"]'

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse the JSON-encoded CORS_ORIGINS string into a Python list."""
        try:
            return json.loads(self.CORS_ORIGINS)
        except (json.JSONDecodeError, TypeError):
            return ["http://localhost:3000"]


@lru_cache()
def get_settings() -> Settings:
    """Return a cached Settings instance (parsed once, reused everywhere)."""
    return Settings()

