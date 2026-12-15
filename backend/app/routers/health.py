"""Health and environment capability check routes."""

from fastapi import APIRouter
from sqlalchemy import text

from app.config import settings
from app.db import SessionLocal

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict:
    """Verify API readiness, database connectivity, and configured LLM providers."""
    db_ok = True
    db_dialect = settings.database_url.split("://", 1)[0]
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    return {
        "status": "ok" if db_ok else "degraded",
        "service": settings.app_name,
        "version": settings.version,
        "database_connected": db_ok,
        "database_dialect": db_dialect,
        "providers": {
            "mock": True,
            "gemini": bool(settings.gemini_api_key),
            "openai": bool(settings.openai_api_key),
        },
    }

