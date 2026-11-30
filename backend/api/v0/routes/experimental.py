"""Experimental API routes (v0).

These endpoints are preview features and may change without notice.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/v0/experimental", tags=["experimental"])


@router.get("/feature")
async def experimental_feature():
    """Example experimental feature endpoint."""
    return {
        "success": True,
        "data": {"feature": "experimental"},
        "error": None,
        "meta": {
            "version": "v0",
            "status": "preview",
        },
    }


__all__ = ["router"]
