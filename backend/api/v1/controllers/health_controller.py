"""Health API controllers (v1)."""


class HealthController:
    """Controller for health endpoints."""

    async def check_health(self):
        return {"status": "healthy"}


__all__ = ["HealthController"]
