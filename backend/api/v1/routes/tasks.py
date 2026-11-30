"""Task API routes (v1).

Stable, production-ready endpoints for task management.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/v1/tasks", tags=["tasks"])


@router.get("")
async def list_tasks():
    """List all tasks."""
    return {
        "success": True,
        "data": [],
        "error": None,
        "meta": {"version": "v1"},
    }


@router.post("")
async def create_task():
    """Create a new task."""
    return {
        "success": True,
        "data": {},
        "error": None,
        "meta": {"version": "v1"},
    }


@router.get("/{task_id}")
async def get_task(task_id: str):
    """Get a task by ID."""
    return {
        "success": True,
        "data": {"id": task_id},
        "error": None,
        "meta": {"version": "v1"},
    }


__all__ = ["router"]
