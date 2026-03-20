"""
Task request / response schemas.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class TaskCreateRequest(BaseModel):
    """Payload for manually creating a task."""

    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    priority: str = Field(default="medium", pattern="^(high|medium|low)$")


class TaskUpdateRequest(BaseModel):
    """Payload for updating a task."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    priority: Optional[str] = Field(default=None, pattern="^(high|medium|low)$")
    status: Optional[str] = Field(default=None, pattern="^(pending|in_progress|completed)$")


class TaskGenerateRequest(BaseModel):
    """Payload for AI-generated tasks from a prompt."""

    prompt: str = Field(..., min_length=1, max_length=5000)


class TaskResponse(BaseModel):
    """Public task data."""

    id: str
    user_id: str
    title: str
    description: str = ""
    priority: str = "medium"
    status: str = "pending"
    source: str = "manual"
    conversation_id: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
