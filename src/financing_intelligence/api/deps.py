"""FastAPI dependency injection: sessions, auth, roles, pagination."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from financing_intelligence.api.auth import CurrentUser, get_current_user
from financing_intelligence.config import Settings, get_settings
from financing_intelligence.db.session import new_session
from financing_intelligence.errors import AuthorizationError


def get_db() -> Any:
    """Yield a scoped session per request."""
    session: Session = new_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_settings_dep() -> Settings:
    return get_settings()


def require_roles(*roles: str) -> Callable[[CurrentUser], CurrentUser]:
    """Backend-enforced RBAC (spec 3.2, AC-09)."""

    def dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if not user.has_any_role(*roles):
            raise AuthorizationError(f"Requires one of roles: {', '.join(roles)}.")
        return user

    return dependency


def get_correlation_id(request: Request) -> str | None:
    return request.headers.get("x-correlation-id")
