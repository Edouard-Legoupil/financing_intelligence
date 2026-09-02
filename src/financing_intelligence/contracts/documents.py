"""Document contracts."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    sourceId: str = Field(validation_alias="source_id")
    canonicalUrl: str | None = Field(default=None, validation_alias="canonical_url")
    title: str | None = None
    language: str | None = None
    contentHash: str = Field(validation_alias="content_hash")
    contentType: str | None = Field(default=None, validation_alias="content_type")
    sizeBytes: int | None = Field(default=None, validation_alias="size_bytes")
    status: str
    publishedAt: datetime | None = Field(default=None, validation_alias="published_at")
    createdAt: datetime = Field(validation_alias="created_at")
    updatedAt: datetime = Field(validation_alias="updated_at")


class DocumentContentOut(BaseModel):
    id: str
    contentHash: str
    text: str
    storageUri: str | None = None


class ReprocessOut(BaseModel):
    processingRunId: str
    status: str
