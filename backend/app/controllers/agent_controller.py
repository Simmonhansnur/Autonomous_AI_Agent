"""
Agent controller — thin layer between routes and agent_service.
"""

from __future__ import annotations

from app.schemas.response import SuccessResponse
from app.services.agent_service import process_request


async def handle_process(
    user_id: str,
    user_input: str,
) -> SuccessResponse:
    """Process a user request through the AI agent pipeline."""
    result = await process_request(user_id, user_input)
    return SuccessResponse(
        message="Request processed successfully.",
        data=result,
    )
