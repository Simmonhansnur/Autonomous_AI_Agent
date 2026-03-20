"""
Groq LLM client factory.

Provides a lazy-loaded, cached ChatGroq instance configured from
environment variables for use across all agents.
"""

from __future__ import annotations

import logging
from typing import Optional

from langchain_groq import ChatGroq

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_llm: Optional[ChatGroq] = None


def get_llm() -> ChatGroq:
    """
    Return a cached ChatGroq instance.

    The model is initialised on first call using the GROQ_API_KEY
    from environment variables.
    """
    global _llm

    if _llm is None:
        settings = get_settings()

        if not settings.GROQ_API_KEY:
            logger.warning(
                "⚠️  GROQ_API_KEY is not set. LLM calls will fail."
            )

        _llm = ChatGroq(
            api_key=settings.GROQ_API_KEY,
            model_name="llama-3.1-8b-instant",
            temperature=0.1,
            max_tokens=2048,
        )
        logger.info("✅ Groq LLM client initialised (llama-3.1-8b-instant).")

    return _llm
