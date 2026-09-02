"""Deterministic validation rules (spec 8.5).

Validation is deterministic and runs *after* model extraction and *before* any
record may be persisted as publishable. A record that fails a hard validation
cannot auto-publish and is routed to review (spec FR-REV-006, AC-06).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

from financing_intelligence.domain.money import parse_decimal
from financing_intelligence.domain.taxonomies import (
    is_valid_currency,
    is_valid_modality,
    is_valid_sector,
)
from financing_intelligence.domain.types import EvidenceSpan, ExtractedEvent

# Event types where a negative amount may represent an explicit correction
# delta rather than an error (spec 8.5).
CORRECTION_EVENT_TYPES = {"funding_correction", "funding_cancellation"}


@dataclass
class ValidationIssue:
    code: str
    message: str
    field: str | None = None
    severity: str = "error"  # error | warning

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "field": self.field,
            "severity": self.severity,
        }


@dataclass
class ValidationResult:
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def is_valid(self) -> bool:
        return not self.errors

    def add(
        self, code: str, message: str, field: str | None = None, severity: str = "error"
    ) -> None:
        self.issues.append(ValidationIssue(code, message, field, severity))

    def to_dict(self) -> dict[str, Any]:
        return {"valid": self.is_valid, "issues": [i.to_dict() for i in self.issues]}


def validate_currency(currency: str | None, field_name: str = "currency") -> list[ValidationIssue]:
    if currency is None:
        return []
    if not is_valid_currency(currency):
        return [
            ValidationIssue(
                "currency.unknown_code",
                f"Currency '{currency}' is not a recognized ISO 4217 code or 'unknown'.",
                field_name,
            )
        ]
    return []


def validate_amount(
    value: str | None,
    min_value: str | None,
    max_value: str | None,
    event_type: str,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    amount = parse_decimal(value) if value is not None else None
    if amount is not None and amount < 0 and event_type not in CORRECTION_EVENT_TYPES:
        issues.append(
            ValidationIssue(
                "amount.negative",
                "Amount is negative but the event type does not represent a correction delta.",
                "amount",
            )
        )
    lo = parse_decimal(min_value) if min_value is not None else None
    hi = parse_decimal(max_value) if max_value is not None else None
    if (lo is not None or hi is not None) and value is not None:
        issues.append(
            ValidationIssue(
                "amount.range_and_value",
                "Provide either a single amount or a range, not both.",
                "amount",
            )
        )
    if lo is not None and hi is not None and hi < lo:
        issues.append(
            ValidationIssue(
                "amount.range_invalid",
                "Amount range upper bound is lower than the lower bound.",
                "amount",
            )
        )
    return issues


def validate_dates(
    announcement_date: str | None, retrieval_date: date | None
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    if announcement_date is None:
        return issues
    try:
        parsed = date.fromisoformat(announcement_date)
    except ValueError:
        issues.append(
            ValidationIssue(
                "date.invalid",
                f"Announcement date '{announcement_date}' is not a valid ISO 8601 date.",
                "announcement_date",
            )
        )
        return issues
    if retrieval_date is not None and parsed > retrieval_date:
        issues.append(
            ValidationIssue(
                "date.future",
                "Announcement date is later than the retrieval date.",
                "announcement_date",
                severity="warning",
            )
        )
    return issues


def validate_evidence_spans(
    spans: list[EvidenceSpan], document_text: str | None
) -> list[ValidationIssue]:
    """Evidence quotes must match the stored normalized text exactly (spec 8.5,
    FR-EXT-003, AC-06)."""
    issues: list[ValidationIssue] = []
    if not spans:
        return issues
    if document_text is None:
        issues.append(
            ValidationIssue(
                "evidence.missing_text",
                "Evidence spans were provided but no stored text is available to verify against.",
                "evidence",
            )
        )
        return issues

    for idx, span in enumerate(spans):
        field_name = f"evidence[{idx}]"
        if span.start_offset is not None and span.end_offset is not None:
            if span.start_offset < 0 or span.end_offset > len(document_text):
                issues.append(
                    ValidationIssue(
                        "evidence.offset_out_of_bounds",
                        f"Evidence span offsets [{span.start_offset}:{span.end_offset}] "
                        f"exceed stored text length {len(document_text)}.",
                        field_name,
                    )
                )
                continue
            actual = document_text[span.start_offset : span.end_offset]
            if actual != span.quote:
                issues.append(
                    ValidationIssue(
                        "evidence.offset_mismatch",
                        "Evidence quote does not match the text at the stored offsets.",
                        field_name,
                    )
                )
        elif span.quote not in document_text:
            issues.append(
                ValidationIssue(
                    "evidence.quote_mismatch",
                    "Evidence quote does not match stored text exactly.",
                    field_name,
                )
            )
    return issues


def validate_entities(event: ExtractedEvent) -> list[ValidationIssue]:
    """Normalized entities must exist in a controlled record or be marked
    unresolved (spec 8.5). Extraction may leave `entity_id` null; resolution is
    a separate pipeline stage, so a null id is a warning here, not an error."""
    issues: list[ValidationIssue] = []
    for party in event.parties:
        if not party.name.strip():
            issues.append(
                ValidationIssue("entity.empty_name", "Party has an empty name.", "parties")
            )
        if party.entity_id is None:
            issues.append(
                ValidationIssue(
                    "entity.unresolved",
                    f"Party '{party.name}' has not been resolved to a controlled entity.",
                    "parties",
                    severity="warning",
                )
            )
    for sector in event.sectors:
        if not is_valid_sector(sector.name):
            issues.append(
                ValidationIssue(
                    "sector.unknown",
                    f"Sector '{sector.name}' is not in the controlled taxonomy.",
                    "sectors",
                )
            )
    return issues


def validate_taxonomy_values(event: ExtractedEvent) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    if event.modality_normalized is not None and not is_valid_modality(event.modality_normalized):
        issues.append(
            ValidationIssue(
                "modality.unknown",
                f"Modality '{event.modality_normalized}' is not in the controlled taxonomy.",
                "modality",
            )
        )
    for geo in event.geographies:
        if geo.code is None and not geo.name:
            issues.append(
                ValidationIssue("geo.empty", "Geography has no code or name.", "geographies")
            )
        if geo.code_system is not None and geo.code_system not in {
            "ISO3166-1",
            "UN_M49",
            "ISO3166-2",
        }:
            issues.append(
                ValidationIssue(
                    "geo.code_system",
                    f"Geography code system '{geo.code_system}' is not recognized.",
                    "geographies",
                )
            )
    return issues


def validate_extracted_event(
    event: ExtractedEvent,
    document_text: str | None = None,
    retrieval_date: date | None = None,
) -> ValidationResult:
    result = ValidationResult()

    result.issues.extend(validate_currency(event.currency))
    result.issues.extend(
        validate_amount(
            _dec(event.amount_value),
            _dec(event.amount_min),
            _dec(event.amount_max),
            event.event_type,
        )
    )
    result.issues.extend(validate_dates(event.announcement_date, retrieval_date))
    result.issues.extend(validate_evidence_spans(event.evidence, document_text))
    result.issues.extend(validate_entities(event))
    result.issues.extend(validate_taxonomy_values(event))

    if not event.evidence:
        result.add(
            "evidence.missing",
            "A funding event requires at least one evidence span.",
            "evidence",
            severity="warning",
        )

    return result


def _dec(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)
