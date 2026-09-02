"""Funding-event creation and lifecycle helpers."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from financing_intelligence.config import get_settings
from financing_intelligence.db.models import (
    Document,
    Donor,
    EvidenceSpan,
    FundingEvent,
    FundingEventCrisis,
    FundingEventGeography,
    FundingEventParty,
    FundingEventSector,
    FundingEventVersion,
    Recipient,
    Source,
)
from financing_intelligence.domain.confidence import aggregate_confidence
from financing_intelligence.domain.enums import (
    EventType,
    LifecycleStatus,
    PublicationState,
    ReviewState,
)
from financing_intelligence.domain.review import resolve_initial_state
from financing_intelligence.domain.types import EvidenceSpan as EvidenceSpanValue
from financing_intelligence.domain.types import ExtractedEvent
from financing_intelligence.domain.validation import ValidationResult
from financing_intelligence.services import entities as entity_service
from financing_intelligence.services.audit import record_audit

SOURCE_CONFIDENCE_BY_TIER: dict[str, float] = {
    "primary_authoritative": 1.0,
    "institutional_secondary": 0.85,
    "media_secondary": 0.60,
    "signal_only": 0.30,
}

AUTO_PUBLISH_TIERS = {"primary_authoritative", "institutional_secondary"}


def source_confidence(tier: str | None) -> float:
    return SOURCE_CONFIDENCE_BY_TIER.get(tier or "", 0.30)


def can_auto_publish(
    trust_tier: str | None,
    overall_confidence: float,
    validation_valid: bool,
    settings: Any | None = None,
) -> bool:
    settings = settings or get_settings()
    if not settings.feature_auto_publish:
        return False
    if trust_tier not in AUTO_PUBLISH_TIERS:
        return False
    if overall_confidence < settings.confidence_high:
        return False
    return validation_valid


def _dedup_spans(
    spans: list[tuple[str | None, EvidenceSpanValue]],
) -> list[tuple[str | None, EvidenceSpanValue]]:
    seen: set[tuple[Any, ...]] = set()
    result: list[tuple[str | None, EvidenceSpanValue]] = []
    for field_name, span in spans:
        key = (span.document_id, span.start_offset, span.end_offset, span.quote)
        if key in seen:
            continue
        seen.add(key)
        result.append((field_name, span))
    return result


def create_event_from_extraction(
    session: Session,
    *,
    document: Document,
    source: Source,
    extracted: ExtractedEvent,
    validation: ValidationResult,
    actor_id: str = "system",
    auto_publish: bool = False,
    correlation_id: str | None = None,
) -> FundingEvent:
    src_conf = source_confidence(source.trust_tier)

    score = aggregate_confidence(
        model=extracted.model_confidence,
        evidence=extracted.evidence_confidence,
        entity_resolution=extracted.entity_resolution_confidence,
        source=src_conf,
    )

    event = FundingEvent(
        event_type=EventType(extracted.event_type),
        title=extracted.title,
        announcement_date=_date(extracted.announcement_date),
        announcement_date_precision=extracted.announcement_date_precision or "day",
        effective_date=_date(extracted.effective_date),
        effective_date_precision=extracted.effective_date_precision,
        amount_value=extracted.amount_value,
        amount_min=extracted.amount_min,
        amount_max=extracted.amount_max,
        currency=extracted.currency.upper() if extracted.currency else None,
        status_normalized=_status(extracted.status_normalized),
        status_source_text=extracted.status_source_text,
        modality_normalized=extracted.modality_normalized,
        modality_source_text=extracted.modality_source_text,
        source_url=extracted.source_url,
        overall_confidence=score.overall,
        model_confidence=score.model,
        evidence_confidence=score.evidence,
        entity_resolution_confidence=score.entity_resolution,
        source_confidence=score.source,
        review_state=resolve_initial_state(auto_publish, validation.is_valid, False),
        publication_state=PublicationState.DRAFT,
        validation_errors=validation.to_dict()["issues"] if validation.issues else None,
    )
    session.add(event)
    session.flush()

    _attach_parties(session, event, extracted)
    _attach_geographies(session, event, extracted)
    _attach_crises(session, event, extracted)
    _attach_sectors(session, event, extracted)
    _attach_evidence(session, event, document, extracted)

    session.add(
        FundingEventVersion(
            event_id=event.id,
            version=1,
            snapshot=_snapshot(event),
            created_by=actor_id,
        )
    )
    record_audit(
        session,
        actor_id=actor_id,
        action="create",
        resource_type="funding_event",
        resource_id=event.id,
        after=_snapshot(event),
        reason="extraction",
        correlation_id=correlation_id,
    )
    return event


def _attach_parties(session: Session, event: FundingEvent, extracted: ExtractedEvent) -> None:
    for party in extracted.parties:
        entity_type = "donor" if party.role == "donor" else "recipient"
        entity_id, score = entity_service.resolve_party_name(session, party.name, entity_type)
        if party.role == "donor":
            if entity_id is None:
                donor: Donor = entity_service.get_or_create_donor(session, party.name)
                entity_id = donor.id
            else:
                entity_service.get_or_create_donor(session, party.name)
        else:
            if entity_id is None:
                recipient: Recipient = entity_service.get_or_create_recipient(session, party.name)
                entity_id = recipient.id
            else:
                entity_service.get_or_create_recipient(session, party.name)

        session.add(
            FundingEventParty(
                event_id=event.id,
                role=party.role,
                entity_type=entity_type,
                entity_id=entity_id,
                name=party.name,
                source_text=party.source_text,
                confidence=party.confidence if party.confidence > 0 else score,
            )
        )


def _attach_geographies(session: Session, event: FundingEvent, extracted: ExtractedEvent) -> None:
    for geo in extracted.geographies:
        geography_id = None
        if geo.code and geo.code_system:
            row = entity_service.get_or_create_geography(
                session, geo.code, geo.code_system, geo.name or geo.code
            )
            geography_id = row.id
        session.add(
            FundingEventGeography(
                event_id=event.id,
                geography_id=geography_id,
                source_text=geo.source_text,
                confidence=geo.confidence,
            )
        )


def _attach_crises(session: Session, event: FundingEvent, extracted: ExtractedEvent) -> None:
    for crisis in extracted.crises:
        row = entity_service.get_or_create_crisis(session, crisis.name)
        session.add(
            FundingEventCrisis(
                event_id=event.id,
                crisis_id=row.id,
                source_text=crisis.source_text,
                confidence=crisis.confidence,
            )
        )


def _attach_sectors(session: Session, event: FundingEvent, extracted: ExtractedEvent) -> None:
    for sector in extracted.sectors:
        row = entity_service.get_or_create_sector(session, sector.name)
        session.add(
            FundingEventSector(
                event_id=event.id,
                sector_id=row.id,
                weight=sector.weight,
                source_text=sector.source_text,
                confidence=sector.confidence,
            )
        )


def _attach_evidence(
    session: Session,
    event: FundingEvent,
    document: Document,
    extracted: ExtractedEvent,
) -> None:
    spans: list[tuple[str | None, EvidenceSpanValue]] = []
    for span in extracted.evidence:
        spans.append((None, span))
    for party in extracted.parties:
        for span in party.evidence:
            spans.append((f"party:{party.role}:{party.name}", span))
    for geo in extracted.geographies:
        for span in geo.evidence:
            spans.append(("geography", span))
    for crisis in extracted.crises:
        for span in crisis.evidence:
            spans.append(("crisis", span))
    for sector in extracted.sectors:
        for span in sector.evidence:
            spans.append(("sector", span))

    for field_name, span in _dedup_spans(spans):
        session.add(
            EvidenceSpan(
                document_id=document.id,
                funding_event_id=event.id,
                field_name=field_name,
                page_number=span.page_number,
                block_id=span.block_id,
                start_offset=span.start_offset,
                end_offset=span.end_offset,
                quote=span.quote,
                language=span.language,
            )
        )


def create_event_from_payload(
    session: Session, payload: dict[str, Any], *, actor_id: str
) -> FundingEvent:
    """Create an analyst-entered funding-event candidate."""

    event = FundingEvent(
        event_type=EventType(payload.get("eventType", "new_funding")),
        title=payload.get("title"),
        announcement_date=_date(payload.get("announcementDate")),
        announcement_date_precision=payload.get("announcementDatePrecision", "day"),
        effective_date=_date(payload.get("effectiveDate")),
        effective_date_precision=payload.get("effectiveDatePrecision"),
        amount_value=_decimal(payload.get("amountValue")),
        amount_min=_decimal(payload.get("amountMin")),
        amount_max=_decimal(payload.get("amountMax")),
        currency=(str(payload["currency"]).upper() if payload.get("currency") else None),
        status_normalized=_status(payload.get("statusNormalized")),
        status_source_text=payload.get("statusSourceText"),
        modality_normalized=payload.get("modalityNormalized"),
        modality_source_text=payload.get("modalitySourceText"),
        source_url=payload.get("sourceUrl"),
        review_state=ReviewState.NEEDS_REVIEW,
        publication_state=PublicationState.DRAFT,
        overall_confidence=0.5,
        model_confidence=0.0,
        evidence_confidence=0.0,
        entity_resolution_confidence=0.5,
        source_confidence=0.5,
    )
    session.add(event)
    session.flush()

    for name in payload.get("donors", []) or []:
        donor = entity_service.get_or_create_donor(session, name)
        session.add(
            FundingEventParty(
                event_id=event.id,
                role="donor",
                entity_type="donor",
                entity_id=donor.id,
                name=name,
                confidence=1.0,
            )
        )
    for name in payload.get("recipients", []) or []:
        recipient = entity_service.get_or_create_recipient(session, name)
        session.add(
            FundingEventParty(
                event_id=event.id,
                role="recipient",
                entity_type="recipient",
                entity_id=recipient.id,
                name=name,
                confidence=1.0,
            )
        )
    for geo in payload.get("geographies", []) or []:
        geo_row = entity_service.get_or_create_geography(
            session, geo["code"], geo.get("codeSystem", "ISO3166-1"), geo.get("name", geo["code"])
        )
        session.add(FundingEventGeography(event_id=event.id, geography_id=geo_row.id))
    for name in payload.get("crises", []) or []:
        crisis_row = entity_service.get_or_create_crisis(session, name)
        session.add(FundingEventCrisis(event_id=event.id, crisis_id=crisis_row.id))
    for name in payload.get("sectors", []) or []:
        sector_row = entity_service.get_or_create_sector(session, name)
        session.add(FundingEventSector(event_id=event.id, sector_id=sector_row.id))

    session.add(
        FundingEventVersion(
            event_id=event.id, version=1, snapshot=_snapshot(event), created_by=actor_id
        )
    )
    return event


def _decimal(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    return Decimal(str(value))


def _date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value)


def _status(value: str | None) -> LifecycleStatus | None:
    if not value:
        return None
    try:
        return LifecycleStatus(value)
    except ValueError:
        return LifecycleStatus.UNKNOWN


def _snapshot(event: FundingEvent) -> dict[str, Any]:
    return {
        "id": event.id,
        "event_type": event.event_type,
        "title": event.title,
        "announcement_date": event.announcement_date.isoformat()
        if event.announcement_date
        else None,
        "amount_value": str(event.amount_value) if event.amount_value is not None else None,
        "currency": event.currency,
        "status_normalized": event.status_normalized,
        "modality_normalized": event.modality_normalized,
        "review_state": event.review_state,
        "publication_state": event.publication_state,
        "overall_confidence": event.overall_confidence,
    }
