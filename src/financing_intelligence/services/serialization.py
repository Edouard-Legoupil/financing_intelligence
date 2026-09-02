"""ORM -> API contract serialization."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from financing_intelligence.db.models import (
    FundingEvent,
    FundingEventParty,
)
from financing_intelligence.domain.confidence import confidence_label


def _num(value: Decimal | None) -> str | None:
    if value is None:
        return None
    from decimal import ROUND_HALF_UP

    # Store full precision; format to two decimal places at the boundary.
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _party_dict(p: FundingEventParty) -> dict[str, Any]:
    return {
        "id": p.id,
        "name": p.name,
        "role": p.role,
        "entityType": p.entity_type,
        "entityId": p.entity_id,
        "sourceText": p.source_text,
        "confidence": p.confidence,
    }


def confidence_block(event: FundingEvent) -> dict[str, Any]:
    label = confidence_label(event.overall_confidence)
    return {
        "overall": event.overall_confidence,
        "label": label.value,
        "model": event.model_confidence,
        "evidence": event.evidence_confidence,
        "entityResolution": event.entity_resolution_confidence,
        "source": event.source_confidence,
    }


def amount_dict(event: FundingEvent) -> dict[str, Any] | None:
    value = event.amount_value if event.amount_value is not None else event.amount_min
    if value is None or event.currency is None:
        return None
    return {
        "value": _num(value),
        "currency": event.currency,
        "amountUsd": _num(event.amount_usd),
        "exchangeRateDate": None,
    }


def event_summary(event: FundingEvent) -> dict[str, Any]:
    donors = [p.name for p in event.parties if p.role == "donor"]
    return {
        "id": event.id,
        "version": event.current_version,
        "eventType": event.event_type,
        "title": event.title,
        "announcementDate": event.announcement_date.isoformat()
        if event.announcement_date
        else None,
        "amount": amount_dict(event),
        "status": event.status_normalized,
        "donors": donors,
        "reviewState": event.review_state,
        "publicationState": event.publication_state,
        "confidence": confidence_block(event),
        "evidenceCount": len(event.evidence_spans),
        "publishedAt": event.published_at.isoformat() if event.published_at else None,
        "updatedAt": event.updated_at.isoformat() if event.updated_at else None,
    }


def event_detail(event: FundingEvent) -> dict[str, Any]:
    data = event_summary(event)
    data.update(
        {
            "effectiveDate": event.effective_date.isoformat() if event.effective_date else None,
            "statusSourceText": event.status_source_text,
            "modality": event.modality_normalized,
            "modalitySourceText": event.modality_source_text,
            "parties": [_party_dict(p) for p in event.parties],
            "geographies": [
                {
                    "code": g.geography.code if g.geography else None,
                    "codeSystem": g.geography.code_system if g.geography else None,
                    "name": g.geography.name if g.geography else None,
                    "sourceText": g.source_text,
                    "confidence": g.confidence,
                }
                for g in event.geographies
            ],
            "crises": [
                {
                    "id": c.crisis.id if c.crisis else None,
                    "name": c.crisis.name if c.crisis else c.source_text or "unresolved",
                    "sourceText": c.source_text,
                    "confidence": c.confidence,
                }
                for c in event.crises
            ],
            "sectors": [
                {
                    "id": s.sector.id if s.sector else None,
                    "name": s.sector.name if s.sector else s.source_text or "unresolved",
                    "weight": s.weight,
                    "sourceText": s.source_text,
                    "confidence": s.confidence,
                }
                for s in event.sectors
            ],
            "evidence": [
                {
                    "id": e.id,
                    "documentId": e.document_id,
                    "fieldName": e.field_name,
                    "pageNumber": e.page_number,
                    "blockId": e.block_id,
                    "startOffset": e.start_offset,
                    "endOffset": e.end_offset,
                    "quote": e.quote,
                    "language": e.language,
                }
                for e in event.evidence_spans
            ],
            "sourceUrl": event.source_url,
            "canonicalEventId": event.canonical_event_id,
        }
    )
    return data
