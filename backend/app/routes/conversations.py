"""
Conversation routes.

POST   /api/conversations/chat            — send a message (creates or continues conversation)
GET    /api/conversations                  — list user's conversations
GET    /api/conversations/{conversation_id} — get full conversation
DELETE /api/conversations/{conversation_id} — delete a conversation

All endpoints require JWT authentication.
"""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.controllers.conversation_controller import (
    handle_delete_conversation,
    handle_get_conversation,
    handle_list_conversations,
    handle_send_message,
)
from app.core.database import get_database
from app.core.security import get_current_user
from app.schemas.conversation import ConversationRequest
from app.schemas.response import SuccessResponse

router = APIRouter(prefix="/api/conversations", tags=["Conversations"])


@router.post("/chat", response_model=SuccessResponse)
async def chat(
    payload: ConversationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SuccessResponse:
    """Send a message to the AI assistant (with conversation context)."""
    return await handle_send_message(
        db=db,
        user_id=str(current_user["_id"]),
        user_input=payload.user_input,
        conversation_id=payload.conversation_id,
    )


@router.get("", response_model=SuccessResponse)
async def list_convs(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SuccessResponse:
    """List all conversations for the authenticated user."""
    return await handle_list_conversations(db, str(current_user["_id"]))


@router.get("/{conversation_id}", response_model=SuccessResponse)
async def get_conv(
    conversation_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SuccessResponse:
    """Get a full conversation with message history."""
    return await handle_get_conversation(
        db, str(current_user["_id"]), conversation_id,
    )


@router.delete("/{conversation_id}", response_model=SuccessResponse)
async def delete_conv(
    conversation_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SuccessResponse:
    """Delete a conversation."""
    return await handle_delete_conversation(
        db, str(current_user["_id"]), conversation_id,
    )
