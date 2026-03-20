"""
Conversation controller — thin layer between routes and conversation_service.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.schemas.response import SuccessResponse
from app.services.conversation_service import (
    create_conversation,
    delete_conversation,
    get_conversation,
    list_conversations,
    send_message,
)


async def handle_send_message(
    db: AsyncIOMotorDatabase,
    user_id: str,
    user_input: str,
    conversation_id: Optional[str] = None,
) -> SuccessResponse:
    """Send a message through the agent pipeline with context."""
    result = await send_message(db, user_id, user_input, conversation_id)
    return SuccessResponse(
        message="Message processed successfully.",
        data=result,
    )


async def handle_list_conversations(
    db: AsyncIOMotorDatabase,
    user_id: str,
) -> SuccessResponse:
    """List all conversations for the user."""
    convs = await list_conversations(db, user_id)
    return SuccessResponse(
        message=f"Retrieved {len(convs)} conversation(s).",
        data=convs,
    )


async def handle_get_conversation(
    db: AsyncIOMotorDatabase,
    user_id: str,
    conversation_id: str,
) -> SuccessResponse:
    """Get a single conversation with full message history."""
    conv = await get_conversation(db, user_id, conversation_id)
    return SuccessResponse(
        message="Conversation retrieved.",
        data=conv,
    )


async def handle_delete_conversation(
    db: AsyncIOMotorDatabase,
    user_id: str,
    conversation_id: str,
) -> SuccessResponse:
    """Delete a conversation."""
    await delete_conversation(db, user_id, conversation_id)
    return SuccessResponse(
        message="Conversation deleted successfully.",
        data=None,
    )
