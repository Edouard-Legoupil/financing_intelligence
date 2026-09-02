"""Review and duplicate-resolution contracts."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ReviewActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: str
    reason: str | None = None
    changes: dict[str, Any] | None = None
    targetEventId: str | None = None
    idempotencyKey: str | None = None


class ReviewActionOut(BaseModel):
    id: str
    eventId: str
    action: str
    reason: str | None = None
    before: dict[str, Any] | None = None
    after: dict[str, Any] | None = None
    reviewerId: str
    createdAt: datetime


class ReviewQueueItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    eventId: str
    title: str | None = None
    reviewState: str
    confidence: float
    announcementDate: datetime | None = None
    amountValue: str | None = None
    currency: str | None = None
    donorNames: list[str] = []
    validationErrors: list[str] = []
    ageHours: float | None = None
    sourceId: str | None = None


class DuplicateCandidateOut(BaseModel):
    id: str
    eventAId: str
    eventBId: str
    score: float
    features: dict[str, Any]
    status: str
    createdAt: datetime


class DuplicateResolveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resolution: str  # link | reject
    reason: str | None = None
