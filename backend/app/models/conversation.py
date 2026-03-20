"""
Conversation model for MongoDB.

Stores conversation history to provide context-aware responses.
Each conversation belongs to a user and contains a list of messages.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List


def conversation_record(
    user_id: str,
    title: str = "New Conversation",
) -> Dict[str, Any]:
    """Build a new conversation document for MongoDB insertion."""
    now = datetime.now(timezone.utc)
    return {
        "user_id": user_id,
        "title": title,
        "messages": [],
        "created_at": now,
        "updated_at": now,
    }


def message_record(
    role: str,
    content: str,
    agent_plan: List[str] | None = None,
) -> Dict[str, Any]:
    """Build a message entry to append to a conversation."""
    msg: Dict[str, Any] = {
        "role": role,  # "user" or "assistant"
        "content": content,
        "timestamp": datetime.now(timezone.utc),
    }
    if agent_plan:
        msg["agent_plan"] = agent_plan
    return msg


def conversation_to_dict(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Convert a MongoDB conversation document to a JSON-safe dict."""
    messages = []
    for msg in doc.get("messages", []):
        m = {
            "role": msg["role"],
            "content": msg["content"],
            "timestamp": (
                msg["timestamp"].isoformat()
                if isinstance(msg.get("timestamp"), datetime)
                else msg.get("timestamp")
            ),
        }
        if msg.get("agent_plan"):
            m["agent_plan"] = msg["agent_plan"]
        messages.append(m)

    return {
        "id": str(doc["_id"]),
        "user_id": doc["user_id"],
        "title": doc.get("title", "New Conversation"),
        "messages": messages,
        "created_at": (
            doc["created_at"].isoformat()
            if isinstance(doc.get("created_at"), datetime)
            else doc.get("created_at")
        ),
        "updated_at": (
            doc["updated_at"].isoformat()
            if isinstance(doc.get("updated_at"), datetime)
            else doc.get("updated_at")
        ),
    }
