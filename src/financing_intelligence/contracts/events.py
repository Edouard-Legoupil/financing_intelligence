"""Funding-event API contracts."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from financing_intelligence.contracts.common import (
    ConfidenceBlock,
    MoneyValue,
)


class PartyOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    role: str
    entityType: str | None = None
    entityId: str | None = None
    sourceText: str | None = None
    confidence: float = 0.0


class GeographyOut(BaseModel):
    code: str | None = None
    codeSystem: str | None = None
    name: str | None = None
    sourceText: str | None = None
    confidence: float = 0.0


class CrisisOut(BaseModel):
    id: str | None = None
    name: str
    sourceText: str | None = None
    confidence: float = 0.0


class SectorOut(BaseModel):
    id: str | None = None
    name: str
    weight: float | None = None
    sourceText: str | None = None
    confidence: float = 0.0


class EvidenceSpanOut(BaseModel):
    id: str
    documentId: str
    fieldName: str | None = None
    pageNumber: int | None = None
    blockId: str | None = None
    startOffset: int | None = None
    endOffset: int | None = None
    quote: str
    language: str | None = None


class FundingEventSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    version: int
    eventType: str
    title: str | None = None
    announcementDate: date | None = None
    amount: MoneyValue | None = None
    status: str | None = None
    donors: list[str] = Field(default_factory=list)
    reviewState: str
    publicationState: str
    confidence: ConfidenceBlock
    evidenceCount: int = 0
    publishedAt: datetime | None = None
    updatedAt: datetime | None = None


class FundingEventDetail(FundingEventSummary):
    effectiveDate: date | None = None
    statusSourceText: str | None = None
    modality: str | None = None
    modalitySourceText: str | None = None
    parties: list[PartyOut] = Field(default_factory=list)
    geographies: list[GeographyOut] = Field(default_factory=list)
    crises: list[CrisisOut] = Field(default_factory=list)
    sectors: list[SectorOut] = Field(default_factory=list)
    evidence: list[EvidenceSpanOut] = Field(default_factory=list)
    sourceUrl: str | None = None
    canonicalEventId: str | None = None


class FundingEventVersionOut(BaseModel):
    version: int
    snapshot: dict[str, Any]
    createdBy: str | None = None
    changeReason: str | None = None
    createdAt: datetime


class FundingEventCreate(BaseModel):
    """Manual/API event creation contract (analyst-entered candidate)."""

    model_config = ConfigDict(extra="forbid")

    eventType: str = "new_funding"
    title: str | None = None
    announcementDate: date | None = None
    announcementDatePrecision: str = "day"
    effectiveDate: date | None = None
    effectiveDatePrecision: str | None = None
    amountValue: Decimal | None = None
    amountMin: Decimal | None = None
    amountMax: Decimal | None = None
    currency: str | None = None
    statusNormalized: str | None = None
    statusSourceText: str | None = None
    modalityNormalized: str | None = None
    modalitySourceText: str | None = None
    sourceUrl: str | None = None
