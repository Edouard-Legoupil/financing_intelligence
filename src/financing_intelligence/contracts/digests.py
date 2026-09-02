"""Digest contracts."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DigestReference(BaseModel):
    eventId: str
    evidenceSpanIds: list[str] = Field(default_factory=list)


class DigestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=512)
    dateFrom: date
    dateTo: date
    audience: str | None = None


class DigestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    title: str
    dateFrom: date = Field(validation_alias="date_from")
    dateTo: date = Field(validation_alias="date_to")
    audience: str | None = None
    status: str
    createdBy: str | None = Field(default=None, validation_alias="created_by")
    approvedBy: str | None = Field(default=None, validation_alias="approved_by")
    approvedAt: datetime | None = Field(default=None, validation_alias="approved_at")
    publishedAt: datetime | None = Field(default=None, validation_alias="published_at")
    createdAt: datetime = Field(validation_alias="created_at")
    updatedAt: datetime = Field(validation_alias="updated_at")


class DigestVersionOut(BaseModel):
    version: int
    content: str
    references: list[dict[str, Any]] = []
    createdBy: str | None = None
    createdAt: datetime


class DigestDetail(DigestOut):
    versions: list[DigestVersionOut] = []
