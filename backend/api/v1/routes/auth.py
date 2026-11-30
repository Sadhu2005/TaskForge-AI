"""Authentication API routes (v1)."""

from fastapi import APIRouter

router = APIRouter(prefix="/v1/auth", tags=["auth"])


@router.post("/login")
async def login():
    """User login endpoint."""
    return {
        "success": True,
        "data": {},
        "error": None,
        "meta": {"version": "v1"},
    }


__all__ = ["router"]
