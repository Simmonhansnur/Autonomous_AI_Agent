"""
Shared embedding model factory.

Provides a lazy-loaded, cached HuggingFaceEmbeddings instance
used by both the document service and document agent.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_embedder = None


def get_embedder():
    """
    Return a cached HuggingFaceEmbeddings instance.

    Lazy-loads on first call to avoid slow imports at startup.
    """
    global _embedder

    if _embedder is None:
        from langchain_huggingface import HuggingFaceEmbeddings

        settings = get_settings()
        _embedder = HuggingFaceEmbeddings(model_name=settings.EMBEDDING_MODEL)
        logger.info("✅ Embedding model loaded: %s", settings.EMBEDDING_MODEL)

    return _embedder
