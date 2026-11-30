"""Experimental API controllers (v0)."""


class ExperimentalController:
    """Controller for experimental/preview endpoints."""

    async def get_feature(self):
        return {"feature": "experimental", "status": "preview"}


__all__ = ["ExperimentalController"]
