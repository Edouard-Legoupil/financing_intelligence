"""Funding-event endpoints (spec 11.2, 11.3)."""

from __future__ import annotations

import base64
from typing import Any

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from financing_intelligence.api.auth import CurrentUser
from financing_intelligence.api.deps import get_db, require_roles
from financing_intelligence.contracts.events import FundingEventDetail, FundingEventSummary
from financing_intelligence.db.models import FundingEvent, FundingEventVersion
from financing_intelligence.errors import NotFoundError, ValidationFailed
from financing_intelligence.services import events as event_service
from financing_intelligence.services import review as review_service
from financing_intelligence.services.audit import record_audit
from financing_intelligence.services.serialization import event_detail, event_summary

router = APIRouter(tags=["funding-events"])

READER = require_roles("viewer", "analyst", "source_admin", "platform_admin", "auditor")


@router.get("/funding-events", response_model=dict[str, Any])
def list_funding_events(
    q: str | None = Query(default=None),
    status: str | None = Query(default=None),
    review_state: str | None = Query(default=None),
    currency: str | None = Query(default=None),
    donor: str | None = Query(default=None),
    event_type: str | None = Query(default=None),
    min_confidence: float | None = Query(default=None, ge=0.0, le=1.0),
    limit: int = Query(default=50, ge=1, le=200),
    cursor: str | None = Query(default=None),
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(READER),
) -> dict[str, Any]:
    offset = _decode_cursor(cursor)
    stmt = select(FundingEvent).order_by(FundingEvent.created_at.desc(), FundingEvent.id)

    if q:
        like = f"%{q}%"
        stmt = stmt.where(
            or_(
                FundingEvent.title.ilike(like),
                FundingEvent.source_url.ilike(like),
                FundingEvent.status_source_text.ilike(like),
            )
        )
    if status:
        stmt = stmt.where(FundingEvent.status_normalized == status)
    if review_state:
        stmt = stmt.where(FundingEvent.review_state == review_state)
    if currency:
        stmt = stmt.where(FundingEvent.currency == currency.upper())
    if event_type:
        stmt = stmt.where(FundingEvent.event_type == event_type)
    if min_confidence is not None:
        stmt = stmt.where(FundingEvent.overall_confidence >= min_confidence)

    total = len(session.execute(stmt).scalars().all())
    events = list(session.execute(stmt.offset(offset).limit(limit)).scalars().all())

    if donor:
        events = [
            e
            for e in events
            if any(p.name.lower() == donor.lower() for p in e.parties if p.role == "donor")
        ]

    next_cursor = _encode_cursor(offset + limit) if offset + limit < total else None
    return {
        "items": [event_summary(e) for e in events],
        "next_cursor": next_cursor,
        "total": total,
    }


@router.get("/funding-events/{event_id}", response_model=FundingEventDetail)
def get_funding_event(
    event_id: str,
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(READER),
) -> dict[str, Any]:
    return event_detail(_get_event_or_404(session, event_id))


@router.get("/funding-events/{event_id}/versions")
def get_event_versions(
    event_id: str,
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(READER),
) -> dict[str, Any]:
    event = _get_event_or_404(session, event_id)
    versions = (
        session.execute(
            select(FundingEventVersion)
            .where(FundingEventVersion.event_id == event.id)
            .order_by(FundingEventVersion.version)
        )
        .scalars()
        .all()
    )
    return {
        "items": [
            {
                "version": v.version,
                "snapshot": v.snapshot,
                "createdBy": v.created_by,
                "changeReason": v.change_reason,
                "createdAt": v.created_at.isoformat() if v.created_at else None,
            }
            for v in versions
        ]
    }


@router.get("/funding-events/{event_id}/evidence")
def get_event_evidence(
    event_id: str,
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(READER),
) -> dict[str, Any]:
    event = _get_event_or_404(session, event_id)
    return {
        "items": [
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
        ]
    }


@router.post("/funding-events/{event_id}/review-actions", status_code=201)
def review_action(
    event_id: str,
    payload: dict[str, Any],
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles("analyst", "platform_admin")),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> dict[str, Any]:
    from financing_intelligence.domain.enums import ReviewActionType
    from financing_intelligence.services import alerts as alert_service

    event = _get_event_or_404(session, event_id)
    try:
        action = ReviewActionType(payload.get("action"))
    except ValueError:
        raise ValidationFailed("Invalid review action.") from None

    review = review_service.apply_review_action(
        session,
        event=event,
        action=action,
        actor_id=user.id,
        reason=payload.get("reason"),
        changes=payload.get("changes"),
        target_event_id=payload.get("targetEventId"),
        correlation_id=idempotency_key,
    )

    if event.publication_state == "published":
        alert_service.deliver_for_event(session, event)

    return {
        "id": review.id,
        "eventId": event.id,
        "action": review.action,
        "reason": review.reason,
        "before": review.before,
        "after": review.after,
        "reviewerId": review.reviewer_id,
        "createdAt": review.created_at.isoformat() if review.created_at else None,
    }


@router.post("/funding-events", response_model=FundingEventSummary, status_code=201)
def create_event(
    payload: dict[str, Any],
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles("analyst", "platform_admin")),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> dict[str, Any]:
    event = event_service.create_event_from_payload(session, payload, actor_id=user.id)
    record_audit(
        session,
        actor_id=user.id,
        action="create",
        resource_type="funding_event",
        resource_id=event.id,
        after=event_summary(event),
        reason="manual entry",
        correlation_id=idempotency_key,
    )
    return event_summary(event)


def _get_event_or_404(session: Session, event_id: str) -> FundingEvent:
    event = session.get(FundingEvent, event_id)
    if event is None:
        raise NotFoundError("Funding event not found.")
    return event


def _decode_cursor(cursor: str | None) -> int:
    if not cursor:
        return 0
    try:
        return int(base64.urlsafe_b64decode(cursor.encode()).decode())
    except Exception:  # noqa: BLE001
        return 0


def _encode_cursor(offset: int) -> str:
    return base64.urlsafe_b64encode(str(offset).encode()).decode()
