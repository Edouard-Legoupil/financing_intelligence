"""Versioned structured-extraction contract (spec 8.2, FR-EXT-002..010).

This is the JSON schema a model must emit. Prompts instruct the model to return
null for unsupported fields and never invent facts. Validation consumes the
domain projection of this contract.
"""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

EXTRACTION_SCHEMA_VERSION = "1.0"


class EvidenceSpanContract(BaseModel):
    document_id: str
    page_number: int | None = None
    block_id: str | None = None
    start_offset: int | None = None
    end_offset: int | None = None
    quote: str = Field(min_length=1, max_length=2000)
    language: str | None = None


class PartyContract(BaseModel):
    name: str
    role: str
    source_text: str | None = None
    entity_id: str | None = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence: list[EvidenceSpanContract] = Field(default_factory=list)


class GeographyContract(BaseModel):
    code: str | None = None
    code_system: str | None = None
    name: str | None = None
    source_text: str | None = None
    entity_id: str | None = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence: list[EvidenceSpanContract] = Field(default_factory=list)


class CrisisContract(BaseModel):
    name: str
    source_text: str | None = None
    entity_id: str | None = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence: list[EvidenceSpanContract] = Field(default_factory=list)


class SectorContract(BaseModel):
    name: str
    weight: float | None = Field(default=None, ge=0.0, le=1.0)
    source_text: str | None = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence: list[EvidenceSpanContract] = Field(default_factory=list)


class ExtractedEventContract(BaseModel):
    """A single funding-event candidate from one document."""

    model_config = ConfigDict(extra="forbid")

    event_type: str = "new_funding"
    title: str | None = None
    announcement_date: str | None = None
    announcement_date_precision: str = "day"
    effective_date: str | None = None
    effective_date_precision: str | None = None
    amount_value: Decimal | None = None
    amount_min: Decimal | None = None
    amount_max: Decimal | None = None
    currency: str | None = None
    status_normalized: str | None = None
    status_source_text: str | None = None
    modality_normalized: str | None = None
    modality_source_text: str | None = None
    source_url: str | None = None
    model_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    evidence_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    entity_resolution_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    parties: list[PartyContract] = Field(default_factory=list)
    geographies: list[GeographyContract] = Field(default_factory=list)
    crises: list[CrisisContract] = Field(default_factory=list)
    sectors: list[SectorContract] = Field(default_factory=list)
    evidence: list[EvidenceSpanContract] = Field(default_factory=list)


class ClassificationContract(BaseModel):
    relevance: str  # relevant | not_relevant | uncertain
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str | None = None


class ExtractionResponseContract(BaseModel):
    schema_version: str = EXTRACTION_SCHEMA_VERSION
    classification: ClassificationContract
    events: list[ExtractedEventContract] = Field(default_factory=list)
