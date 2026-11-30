"""Health check API routes (v1)."""

from fastapi import APIRouter

router = APIRouter(prefix="/v1/health", tags=["health"])


@router.get("")
async def health_check():
    """Health check endpoint."""
    return {
        "success": True,
        "data": {"status": "healthy"},
        "error": None,
        "meta": {"version": "v1"},
    }


__all__ = ["router"]
