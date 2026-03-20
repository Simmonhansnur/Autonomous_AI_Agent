"""
Task service — CRUD + AI-powered task generation.

Manages user tasks and integrates with the Task Agent to generate
structured tasks from natural language prompts.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.exceptions import BadRequestException, NotFoundException
from app.core.llm import get_llm
from app.models.task import task_record, task_to_dict

logger = logging.getLogger(__name__)


async def create_task(
    db: AsyncIOMotorDatabase,
    user_id: str,
    title: str,
    description: str = "",
    priority: str = "medium",
) -> Dict[str, Any]:
    """Create a task manually."""
    doc = task_record(
        user_id=user_id,
        title=title,
        description=description,
        priority=priority,
        source="manual",
    )
    result = await db["tasks"].insert_one(doc)
    doc["_id"] = result.inserted_id
    return task_to_dict(doc)


async def list_tasks(
    db: AsyncIOMotorDatabase,
    user_id: str,
    status: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """List all tasks for a user, optionally filtered by status."""
    query: Dict[str, Any] = {"user_id": user_id}
    if status:
        query["status"] = status

    cursor = db["tasks"].find(query).sort("created_at", -1)
    docs = await cursor.to_list(length=100)
    return [task_to_dict(d) for d in docs]


async def update_task(
    db: AsyncIOMotorDatabase,
    user_id: str,
    task_id: str,
    updates: Dict[str, Any],
) -> Dict[str, Any]:
    """Update a task's fields."""
    try:
        obj_id = ObjectId(task_id)
    except Exception:
        raise NotFoundException("Invalid task ID.")

    # Filter out None values
    set_fields = {k: v for k, v in updates.items() if v is not None}
    if not set_fields:
        raise BadRequestException("No fields to update.")

    set_fields["updated_at"] = datetime.now(timezone.utc)

    result = await db["tasks"].update_one(
        {"_id": obj_id, "user_id": user_id},
        {"$set": set_fields},
    )

    if result.matched_count == 0:
        raise NotFoundException("Task not found.")

    doc = await db["tasks"].find_one({"_id": obj_id})
    return task_to_dict(doc)


async def delete_task(
    db: AsyncIOMotorDatabase,
    user_id: str,
    task_id: str,
) -> None:
    """Delete a task."""
    try:
        obj_id = ObjectId(task_id)
    except Exception:
        raise NotFoundException("Invalid task ID.")

    result = await db["tasks"].delete_one({
        "_id": obj_id,
        "user_id": user_id,
    })
    if result.deleted_count == 0:
        raise NotFoundException("Task not found.")


async def generate_tasks(
    db: AsyncIOMotorDatabase,
    user_id: str,
    prompt: str,
) -> List[Dict[str, Any]]:
    """
    Use the LLM to generate structured tasks from a natural language prompt,
    then save them to MongoDB.
    """
    llm = get_llm()

    system_prompt = (
        "You are a task management assistant. Based on the user's prompt, "
        "generate a list of actionable tasks as a JSON array. Each task should "
        "have these fields:\n"
        '- "title": short task title (max 100 chars)\n'
        '- "description": detailed description (max 500 chars)\n'
        '- "priority": "high", "medium", or "low"\n\n'
        "Respond with ONLY a valid JSON array, no other text.\n\n"
        f"User prompt: {prompt}\n\nJSON tasks:"
    )

    try:
        response = await llm.ainvoke(system_prompt)
        content = response.content if hasattr(response, "content") else str(response)

        # Clean up markdown code blocks
        content = content.strip()
        if content.startswith("```"):
            content = content.split("\n", 1)[-1].rsplit("```", 1)[0].strip()

        tasks_data = json.loads(content)

        if not isinstance(tasks_data, list):
            tasks_data = [tasks_data]

    except (json.JSONDecodeError, Exception) as exc:
        logger.error("Task generation failed: %s", exc)
        raise BadRequestException(
            "Could not generate tasks from the provided prompt. Please try again."
        )

    # Save each task to MongoDB
    created_tasks = []
    for t in tasks_data:
        if not isinstance(t, dict) or not t.get("title"):
            continue

        doc = task_record(
            user_id=user_id,
            title=t["title"][:200],
            description=t.get("description", "")[:2000],
            priority=t.get("priority", "medium"),
            source="agent",
        )
        result = await db["tasks"].insert_one(doc)
        doc["_id"] = result.inserted_id
        created_tasks.append(task_to_dict(doc))

    logger.info("Generated %d tasks for user %s.", len(created_tasks), user_id)
    return created_tasks
