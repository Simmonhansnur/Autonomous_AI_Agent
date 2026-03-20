"""
Task management routes.

POST   /api/tasks              — create a task manually
GET    /api/tasks              — list tasks (optional ?status=pending)
PUT    /api/tasks/{task_id}    — update a task
DELETE /api/tasks/{task_id}    — delete a task
POST   /api/tasks/generate     — AI-generate tasks from a prompt

All endpoints require JWT authentication.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.controllers.task_controller import (
    handle_create_task,
    handle_delete_task,
    handle_generate_tasks,
    handle_list_tasks,
    handle_update_task,
)
from app.core.database import get_database
from app.core.security import get_current_user
from app.schemas.response import SuccessResponse
from app.schemas.task import TaskCreateRequest, TaskGenerateRequest, TaskUpdateRequest

router = APIRouter(prefix="/api/tasks", tags=["Tasks"])


@router.post("", response_model=SuccessResponse, status_code=201)
async def create_task(
    payload: TaskCreateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SuccessResponse:
    """Create a task manually."""
    return await handle_create_task(
        db, str(current_user["_id"]),
        payload.title, payload.description, payload.priority,
    )


@router.get("", response_model=SuccessResponse)
async def get_tasks(
    status: Optional[str] = Query(default=None, pattern="^(pending|in_progress|completed)$"),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SuccessResponse:
    """List tasks for the authenticated user."""
    return await handle_list_tasks(db, str(current_user["_id"]), status)


@router.put("/{task_id}", response_model=SuccessResponse)
async def update_task_route(
    task_id: str,
    payload: TaskUpdateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SuccessResponse:
    """Update a task."""
    return await handle_update_task(
        db, str(current_user["_id"]), task_id,
        payload.model_dump(exclude_none=True),
    )


@router.delete("/{task_id}", response_model=SuccessResponse)
async def delete_task_route(
    task_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SuccessResponse:
    """Delete a task."""
    return await handle_delete_task(db, str(current_user["_id"]), task_id)


@router.post("/generate", response_model=SuccessResponse, status_code=201)
async def generate_tasks_route(
    payload: TaskGenerateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> SuccessResponse:
    """Generate tasks from a prompt using AI."""
    return await handle_generate_tasks(
        db, str(current_user["_id"]), payload.prompt,
    )
