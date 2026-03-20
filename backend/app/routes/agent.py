"""
Agent processing route.

POST /api/agent/process — send a request to the AI planner agent (protected)
"""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends

from app.controllers.agent_controller import handle_process
from app.core.security import get_current_user
from app.schemas.agent import AgentRequest
from app.schemas.response import SuccessResponse

router = APIRouter(prefix="/api/agent", tags=["Agent"])


@router.post("/process", response_model=SuccessResponse)
async def process_agent_request(
    payload: AgentRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
) -> SuccessResponse:
    """Send a natural language request to the AI planner agent."""
    return await handle_process(
        user_id=str(current_user["_id"]),
        user_input=payload.user_input,
    )
