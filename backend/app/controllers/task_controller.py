"""
Task controller — wraps task_service in SuccessResponse.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.schemas.response import SuccessResponse
from app.services.task_service import (
    create_task,
    delete_task,
    generate_tasks,
    list_tasks,
    update_task,
)


async def handle_create_task(
    db: AsyncIOMotorDatabase,
    user_id: str,
    title: str,
    description: str = "",
    priority: str = "medium",
) -> SuccessResponse:
    task = await create_task(db, user_id, title, description, priority)
    return SuccessResponse(message="Task created successfully.", data=task)


async def handle_list_tasks(
    db: AsyncIOMotorDatabase,
    user_id: str,
    status: Optional[str] = None,
) -> SuccessResponse:
    tasks = await list_tasks(db, user_id, status)
    return SuccessResponse(message=f"Retrieved {len(tasks)} task(s).", data=tasks)


async def handle_update_task(
    db: AsyncIOMotorDatabase,
    user_id: str,
    task_id: str,
    updates: Dict[str, Any],
) -> SuccessResponse:
    task = await update_task(db, user_id, task_id, updates)
    return SuccessResponse(message="Task updated successfully.", data=task)


async def handle_delete_task(
    db: AsyncIOMotorDatabase,
    user_id: str,
    task_id: str,
) -> SuccessResponse:
    await delete_task(db, user_id, task_id)
    return SuccessResponse(message="Task deleted successfully.", data=None)


async def handle_generate_tasks(
    db: AsyncIOMotorDatabase,
    user_id: str,
    prompt: str,
) -> SuccessResponse:
    tasks = await generate_tasks(db, user_id, prompt)
    return SuccessResponse(
        message=f"Generated {len(tasks)} task(s).",
        data=tasks,
    )
