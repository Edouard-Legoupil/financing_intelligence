"""Health endpoints (spec 11.2)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from financing_intelligence.api.deps import get_db, get_settings_dep
from financing_intelligence.config import Settings

router = APIRouter(tags=["health"])


@router.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
def ready(
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> dict[str, object]:
    try:
        session.execute(text("SELECT 1"))
        db_ok = True
    except Exception:  # noqa: BLE001
        db_ok = False
    return {
        "status": "ready" if db_ok else "not_ready",
        "database": db_ok,
        "config": settings.as_dict(),
    }
