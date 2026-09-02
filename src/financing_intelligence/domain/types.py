"""Domain value objects shared by extraction, validation, and scoring.

These are deliberately free of persistence and web concerns so they can be
constructed by connectors, AI pipelines, fixtures, and tests alike.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class EvidenceSpan:
    """An exact evidence span in a stored, normalized text version (spec 8.3)."""

    document_id: str
    quote: str
    language: str | None = None
    page_number: int | None = None
    block_id: str | None = None
    start_offset: int | None = None
    end_offset: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "document_id": self.document_id,
            "page_number": self.page_number,
            "block_id": self.block_id,
            "start_offset": self.start_offset,
            "end_offset": self.end_offset,
            "quote": self.quote,
            "language": self.language,
        }


@dataclass
class PartyExtraction:
    """A donor, recipient, or implementing partner mention."""

    name: str
    role: str
    source_text: str | None = None
    entity_id: str | None = None
    confidence: float = 0.0
    evidence: list[EvidenceSpan] = field(default_factory=list)


@dataclass
class GeographyExtraction:
    code: str | None
    code_system: str | None
    name: str | None
    source_text: str | None = None
    entity_id: str | None = None
    confidence: float = 0.0
    evidence: list[EvidenceSpan] = field(default_factory=list)


@dataclass
class CrisisExtraction:
    name: str
    source_text: str | None = None
    entity_id: str | None = None
    confidence: float = 0.0
    evidence: list[EvidenceSpan] = field(default_factory=list)


@dataclass
class SectorExtraction:
    name: str
    weight: float | None = None
    source_text: str | None = None
    confidence: float = 0.0
    evidence: list[EvidenceSpan] = field(default_factory=list)


@dataclass
class ExtractedEvent:
    """A single funding-event candidate produced by structured extraction."""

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
    model_confidence: float = 0.0
    evidence_confidence: float = 0.0
    entity_resolution_confidence: float = 0.0
    parties: list[PartyExtraction] = field(default_factory=list)
    geographies: list[GeographyExtraction] = field(default_factory=list)
    crises: list[CrisisExtraction] = field(default_factory=list)
    sectors: list[SectorExtraction] = field(default_factory=list)
    evidence: list[EvidenceSpan] = field(default_factory=list)

    def donor_names(self) -> list[str]:
        return [p.name for p in self.parties if p.role == "donor"]

    def recipient_names(self) -> list[str]:
        return [p.name for p in self.parties if p.role == "recipient"]
