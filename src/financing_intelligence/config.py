"""Configuration loading.

All environment-specific values are read from the process environment so that
the same artifact can run in `local`, `dev`, `test`, and `prod` (spec 17.1).
No environment-specific constants are embedded in source code (spec 15.7).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Any


def _env(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name)
    return value if value not in (None, "") else default


def _env_bool(name: str, default: bool = False) -> bool:
    raw = _env(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_float(name: str, default: float) -> float:
    raw = _env(name)
    if raw is None:
        return default
    return float(raw)


def _env_int(name: str, default: int) -> int:
    raw = _env(name)
    if raw is None:
        return default
    return int(raw)


@dataclass(frozen=True)
class Settings:
    app_name: str = "UNHCR Refugee Financing Intelligence Platform"
    environment: str = "local"

    database_url: str = "sqlite:///./data/financing_intelligence.db"

    auth_mode: str = "dev"
    entra_tenant_id: str | None = None
    entra_client_id: str | None = None
    entra_audience: str | None = None
    entra_oidc_issuer: str | None = None

    ai_provider: str = "fake"
    azure_openai_endpoint: str | None = None
    azure_openai_api_key: str | None = None
    azure_openai_deployment_classify: str | None = None
    azure_openai_deployment_extract: str | None = None
    azure_openai_api_version: str = "2024-02-15-preview"

    alert_channels: tuple[str, ...] = ("email", "teams")
    alert_email_from: str = "no-reply@example.org"
    teams_webhook_url: str | None = None

    feature_auto_publish: bool = False
    feature_appeal_or_request: bool = False

    api_rate_limit_per_minute: int = 300
    api_max_request_bytes: int = 1_048_576

    duplicate_auto_link_threshold: float = 0.98
    duplicate_review_threshold: float = 0.80
    entity_auto_match_threshold: float = 0.95
    entity_review_threshold: float = 0.85

    confidence_high: float = 0.85
    confidence_medium: float = 0.65

    def as_dict(self) -> dict[str, Any]:
        """Return non-secret settings for the health/ready endpoint."""
        return {
            "environment": self.environment,
            "auth_mode": self.auth_mode,
            "ai_provider": self.ai_provider,
            "alert_channels": list(self.alert_channels),
            "feature_auto_publish": self.feature_auto_publish,
            "feature_appeal_or_request": self.feature_appeal_or_request,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings(
        environment=_env("APP_ENV", "local") or "local",
        database_url=_env("DATABASE_URL", "sqlite:///./data/financing_intelligence.db")
        or "sqlite:///./data/financing_intelligence.db",
        auth_mode=(_env("AUTH_MODE", "dev") or "dev").lower(),
        entra_tenant_id=_env("ENTRA_TENANT_ID"),
        entra_client_id=_env("ENTRA_CLIENT_ID"),
        entra_audience=_env("ENTRA_AUDIENCE"),
        entra_oidc_issuer=_env("ENTRA_OIDC_ISSUER"),
        ai_provider=(_env("AI_PROVIDER", "fake") or "fake").lower(),
        azure_openai_endpoint=_env("AZURE_OPENAI_ENDPOINT"),
        azure_openai_api_key=_env("AZURE_OPENAI_API_KEY"),
        azure_openai_deployment_classify=_env("AZURE_OPENAI_DEPLOYMENT_CLASSIFY"),
        azure_openai_deployment_extract=_env("AZURE_OPENAI_DEPLOYMENT_EXTRACT"),
        azure_openai_api_version=_env("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
        or "2024-02-15-preview",
        alert_channels=tuple(
            c.strip()
            for c in (_env("ALERT_CHANNELS", "email,teams") or "email,teams").split(",")
            if c.strip()
        ),
        alert_email_from=_env("ALERT_EMAIL_FROM", "no-reply@example.org") or "no-reply@example.org",
        teams_webhook_url=_env("TEAMS_WEBHOOK_URL"),
        feature_auto_publish=_env_bool("FEATURE_AUTO_PUBLISH", False),
        feature_appeal_or_request=_env_bool("FEATURE_APPEAL_OR_REQUEST", False),
        api_rate_limit_per_minute=_env_int("API_RATE_LIMIT_PER_MINUTE", 300),
        api_max_request_bytes=_env_int("API_MAX_REQUEST_BYTES", 1_048_576),
        duplicate_auto_link_threshold=_env_float("DUPLICATE_AUTO_LINK_THRESHOLD", 0.98),
        duplicate_review_threshold=_env_float("DUPLICATE_REVIEW_THRESHOLD", 0.80),
        entity_auto_match_threshold=_env_float("ENTITY_AUTO_MATCH_THRESHOLD", 0.95),
        entity_review_threshold=_env_float("ENTITY_REVIEW_THRESHOLD", 0.85),
        confidence_high=_env_float("CONFIDENCE_HIGH", 0.85),
        confidence_medium=_env_float("CONFIDENCE_MEDIUM", 0.65),
    )
