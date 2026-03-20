"""
Conversation request / response schemas.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class MessageSchema(BaseModel):
    """A single message in a conversation."""

    role: str
    content: str
    timestamp: Optional[str] = None
    agent_plan: Optional[List[str]] = None


class ConversationResponse(BaseModel):
    """Public conversation data."""

    id: str
    user_id: str
    title: str = "New Conversation"
    messages: List[MessageSchema] = []
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class ConversationRequest(BaseModel):
    """Payload for sending a message within a conversation."""

    user_input: str = Field(..., min_length=1, max_length=5000)
    conversation_id: Optional[str] = None  # None = start new conversation
