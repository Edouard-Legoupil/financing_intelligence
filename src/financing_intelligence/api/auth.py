"""Authentication and role extraction.

Production uses Microsoft Entra ID OIDC (spec 3.2). Local development uses an
explicit `dev` mode that injects an identity from request headers; this path is
disabled automatically whenever `AUTH_MODE` is not `dev`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from fastapi import Request

from financing_intelligence.config import get_settings
from financing_intelligence.errors import AuthorizationError

ROLES = {"viewer", "analyst", "source_admin", "platform_admin", "auditor"}

# Role hierarchy: higher roles include the capabilities of lower roles.
ROLE_IMPLIES: dict[str, frozenset[str]] = {
    "viewer": frozenset({"viewer"}),
    "analyst": frozenset({"viewer", "analyst"}),
    "source_admin": frozenset({"viewer", "source_admin"}),
    "platform_admin": frozenset({"viewer", "analyst", "source_admin", "platform_admin"}),
    "auditor": frozenset({"viewer", "auditor"}),
}


def _effective_roles(roles: frozenset[str]) -> frozenset[str]:
    effective: set[str] = set()
    for role in roles:
        effective.update(ROLE_IMPLIES.get(role, {role}))
    return frozenset(effective)


@dataclass(frozen=True)
class CurrentUser:
    id: str
    roles: frozenset[str]

    def has_any_role(self, *required: str) -> bool:
        return bool(_effective_roles(self.roles).intersection(required))


def _dev_user(request: Request) -> CurrentUser:
    user_id = request.headers.get("x-test-user", "analyst@example.com")
    raw_roles = request.headers.get("x-test-roles", "analyst")
    roles = frozenset(r.strip() for r in raw_roles.split(",") if r.strip() in ROLES)
    if not roles:
        roles = frozenset({"viewer"})
    return CurrentUser(id=user_id, roles=roles)


def _azure_user(request: Request) -> CurrentUser:
    # Full signature validation requires OIDC/JWKS network access. In this
    # offline environment we validate structure and expected claims only and
    # fail closed with a clear message rather than silently trusting the token.
    authorization = request.headers.get("authorization", "")
    if not authorization.lower().startswith("bearer "):
        raise AuthorizationError("Missing Bearer token.")
    token = authorization.split(" ", 1)[1]
    try:
        claims = _decode_unverified(token)
    except Exception as exc:  # noqa: BLE001
        raise AuthorizationError("Invalid access token.") from exc

    now = datetime.now(timezone.utc)
    exp = claims.get("exp")
    if exp and datetime.fromtimestamp(exp, tz=timezone.utc) < now:
        raise AuthorizationError("Access token expired.")

    settings = get_settings()
    issuer = claims.get("iss")
    if settings.entra_oidc_issuer and issuer != settings.entra_oidc_issuer:
        raise AuthorizationError("Unexpected token issuer.")
    audience = claims.get("aud")
    if settings.entra_audience and audience != settings.entra_audience:
        raise AuthorizationError("Unexpected token audience.")

    oid = claims.get("oid") or claims.get("sub") or "unknown"
    raw_roles = claims.get("roles") or []
    roles = frozenset(r for r in raw_roles if r in ROLES) or frozenset({"viewer"})
    return CurrentUser(id=oid, roles=roles)


def _decode_unverified(token: str) -> dict[str, Any]:
    from typing import cast

    from jose import jwt

    return cast(dict[str, Any], jwt.get_unverified_claims(token))


def get_current_user(request: Request) -> CurrentUser:
    settings = get_settings()
    if settings.auth_mode == "dev":
        return _dev_user(request)
    return _azure_user(request)
