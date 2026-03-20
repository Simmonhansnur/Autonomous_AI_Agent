"""
Agent request / response schemas.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AgentRequest(BaseModel):
    """Payload for POST /api/agent/process."""

    user_input: str = Field(..., min_length=1, max_length=5000)


class AgentResponse(BaseModel):
    """Structured response from the planner agent."""

    final_response: str
    plan: List[str] = []
    agent_results: Dict[str, Any] = {}
