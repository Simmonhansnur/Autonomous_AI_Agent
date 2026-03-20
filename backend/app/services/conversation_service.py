"""
Conversation service — manages conversation history and context-aware processing.

Creates/retrieves conversations, sends messages through the agent pipeline
with conversation context, and persists both user and assistant messages.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.agents.planner_agent import build_agent_graph
from app.agents.state import AgentState
from app.core.exceptions import NotFoundException
from app.models.conversation import (
    conversation_record,
    conversation_to_dict,
    message_record,
)

logger = logging.getLogger(__name__)

MAX_CONTEXT_MESSAGES = 10  # last N messages for LLM context


def _build_context_string(messages: List[Dict[str, Any]]) -> str:
    """
    Format recent messages into a context string for the LLM.
    """
    recent = messages[-MAX_CONTEXT_MESSAGES:]
    parts = []
    for msg in recent:
        role = msg["role"].capitalize()
        parts.append(f"{role}: {msg['content']}")
    return "\n".join(parts)


async def create_conversation(
    db: AsyncIOMotorDatabase,
    user_id: str,
    title: str = "New Conversation",
) -> Dict[str, Any]:
    """Create a new empty conversation."""
    doc = conversation_record(user_id=user_id, title=title)
    result = await db["conversations"].insert_one(doc)
    doc["_id"] = result.inserted_id
    return conversation_to_dict(doc)


async def get_conversation(
    db: AsyncIOMotorDatabase,
    user_id: str,
    conversation_id: str,
) -> Dict[str, Any]:
    """Retrieve a conversation by ID."""
    try:
        obj_id = ObjectId(conversation_id)
    except Exception:
        raise NotFoundException("Invalid conversation ID.")

    doc = await db["conversations"].find_one({
        "_id": obj_id,
        "user_id": user_id,
    })
    if doc is None:
        raise NotFoundException("Conversation not found.")
    return conversation_to_dict(doc)


async def list_conversations(
    db: AsyncIOMotorDatabase,
    user_id: str,
) -> List[Dict[str, Any]]:
    """List all conversations for a user (most recent first), without full messages."""
    cursor = db["conversations"].find(
        {"user_id": user_id},
        {"messages": {"$slice": -1}},  # only return last message
    ).sort("updated_at", -1)
    docs = await cursor.to_list(length=50)
    return [conversation_to_dict(d) for d in docs]


async def send_message(
    db: AsyncIOMotorDatabase,
    user_id: str,
    user_input: str,
    conversation_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Send a message in a conversation.

    1. Create or retrieve the conversation
    2. Append the user message
    3. Build context from history
    4. Run through agent pipeline with context
    5. Append the assistant response
    6. Return the updated conversation
    """
    # 1 — Get or create conversation
    if conversation_id:
        try:
            obj_id = ObjectId(conversation_id)
        except Exception:
            raise NotFoundException("Invalid conversation ID.")

        conv = await db["conversations"].find_one({
            "_id": obj_id,
            "user_id": user_id,
        })
        if conv is None:
            raise NotFoundException("Conversation not found.")
    else:
        # Create new conversation with first words as title
        title = user_input[:50].strip() + ("..." if len(user_input) > 50 else "")
        conv = conversation_record(user_id=user_id, title=title)
        result = await db["conversations"].insert_one(conv)
        conv["_id"] = result.inserted_id
        conversation_id = str(result.inserted_id)

    # 2 — Append user message
    user_msg = message_record(role="user", content=user_input)
    await db["conversations"].update_one(
        {"_id": conv["_id"]},
        {"$push": {"messages": user_msg}, "$set": {"updated_at": user_msg["timestamp"]}},
    )

    # 3 — Re-read conversation to get ALL messages (including just-appended one)
    conv = await db["conversations"].find_one({"_id": conv["_id"]})
    all_messages = conv.get("messages", [])

    # Build context from all messages EXCEPT the current one (last message)
    previous_messages = all_messages[:-1] if len(all_messages) > 1 else []
    context = _build_context_string(previous_messages) if previous_messages else ""

    # Add context to user input for the agent
    contextual_input = user_input
    if context:
        contextual_input = (
            f"[Conversation history]\n{context}\n\n"
            f"[Current message]\n{user_input}"
        )

    # 4 — Check if user has uploaded documents (for RAG routing)
    doc_count = await db["documents"].count_documents({"user_id": user_id})

    # 5 — Run agent pipeline
    initial_state: AgentState = {
        "user_input": contextual_input,
        "user_id": user_id,
        "has_documents": doc_count > 0,
        "plan": [],
        "results": {},
        "final_response": "",
        "error": None,
    }

    try:
        graph = build_agent_graph()
        final_state = await graph.ainvoke(initial_state)
    except Exception as exc:
        logger.error("Agent pipeline failed: %s", exc)
        final_state = {
            "final_response": "I'm sorry, I encountered an error processing your request. Please try again.",
            "plan": [],
            "results": {},
        }

    assistant_response = final_state.get("final_response", "I couldn't process your request.")
    plan = final_state.get("plan", [])

    # 5 — Append assistant message
    assistant_msg = message_record(
        role="assistant",
        content=assistant_response,
        agent_plan=plan,
    )
    await db["conversations"].update_one(
        {"_id": conv["_id"]},
        {"$push": {"messages": assistant_msg}, "$set": {"updated_at": assistant_msg["timestamp"]}},
    )

    logger.info("Conversation %s: plan=%s", conversation_id, plan)

    # 6 — Return response
    return {
        "conversation_id": str(conv["_id"]),
        "response": assistant_response,
        "plan": plan,
        "agent_results": final_state.get("results", {}),
    }


async def delete_conversation(
    db: AsyncIOMotorDatabase,
    user_id: str,
    conversation_id: str,
) -> None:
    """Delete a conversation."""
    try:
        obj_id = ObjectId(conversation_id)
    except Exception:
        raise NotFoundException("Invalid conversation ID.")

    result = await db["conversations"].delete_one({
        "_id": obj_id,
        "user_id": user_id,
    })
    if result.deleted_count == 0:
        raise NotFoundException("Conversation not found.")
