"""Source management contracts."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SourceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=255)
    baseUrl: str = Field(min_length=1, max_length=1024)
    connectorType: str
    schedule: str | None = None
    trustTier: str = "media_secondary"
    languageHints: list[str] | None = None
    rateLimit: str | None = None
    termsNotes: str | None = None
    active: bool = True


class SourceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    baseUrl: str | None = None
    schedule: str | None = None
    trustTier: str | None = None
    languageHints: list[str] | None = None
    rateLimit: str | None = None
    termsNotes: str | None = None
    active: bool | None = None


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    name: str
    baseUrl: str = Field(validation_alias="base_url")
    connectorType: str = Field(validation_alias="connector_type")
    schedule: str | None = None
    trustTier: str = Field(validation_alias="trust_tier")
    languageHints: list[str] | None = Field(default=None, validation_alias="language_hints")
    rateLimit: str | None = Field(default=None, validation_alias="rate_limit")
    termsNotes: str | None = Field(default=None, validation_alias="terms_notes")
    active: bool
    lastSuccessAt: datetime | None = Field(default=None, validation_alias="last_success_at")
    lastFailureAt: datetime | None = Field(default=None, validation_alias="last_failure_at")
    consecutiveFailures: int = Field(default=0, validation_alias="consecutive_failures")
    createdAt: datetime = Field(validation_alias="created_at")
    updatedAt: datetime = Field(validation_alias="updated_at")


class SourceTestOut(BaseModel):
    ok: bool
    statusCode: int | None = None
    error: str | None = None
    detail: str | None = None


class SourceRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    sourceId: str = Field(validation_alias="source_id")
    status: str
    triggeredBy: str | None = Field(default=None, validation_alias="triggered_by")
    startedAt: datetime | None = Field(default=None, validation_alias="started_at")
    finishedAt: datetime | None = Field(default=None, validation_alias="finished_at")
    documentsDiscovered: int = Field(default=0, validation_alias="documents_discovered")
    error: str | None = None
