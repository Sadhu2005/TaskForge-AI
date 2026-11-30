"""Task API controllers (v1)."""


class TaskController:
    """Controller for task endpoints."""

    async def list_tasks(self):
        return []

    async def create_task(self, task_data):
        return {}

    async def get_task(self, task_id: str):
        return {"id": task_id}


__all__ = ["TaskController"]
