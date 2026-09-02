"""Review queue endpoints (spec 7.6, FR-REV-003)."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from financing_intelligence.api.auth import CurrentUser
from financing_intelligence.api.deps import get_db, require_roles
from financing_intelligence.db.models import FundingEvent
from financing_intelligence.domain.enums import ReviewState

router = APIRouter(tags=["review"])


@router.get("/review-queue")
def review_queue(
    source_id: str | None = Query(default=None),
    confidence_min: float | None = Query(default=None),
    review_state: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(require_roles("analyst", "platform_admin")),
) -> dict[str, object]:
    states = {ReviewState.PROPOSED, ReviewState.NEEDS_REVIEW}
    stmt = select(FundingEvent).where(FundingEvent.review_state.in_([s.value for s in states]))
    if review_state:
        stmt = stmt.where(FundingEvent.review_state == review_state)
    if confidence_min is not None:
        stmt = stmt.where(FundingEvent.overall_confidence >= confidence_min)

    events = list(session.execute(stmt.limit(limit)).scalars().all())

    now = datetime.now(timezone.utc)
    items = []
    for event in events:
        if source_id and not any(
            span.document.source_id == source_id for span in event.evidence_spans
        ):
            continue
        age_hours = None
        if event.created_at:
            age_hours = round((now - event.created_at).total_seconds() / 3600, 2)
        items.append(
            {
                "eventId": event.id,
                "title": event.title,
                "reviewState": event.review_state,
                "confidence": event.overall_confidence,
                "announcementDate": event.announcement_date.isoformat()
                if event.announcement_date
                else None,
                "amountValue": str(event.amount_value) if event.amount_value is not None else None,
                "currency": event.currency,
                "donorNames": [p.name for p in event.parties if p.role == "donor"],
                "validationErrors": [
                    (e or {}).get("code") for e in (event.validation_errors or [])
                ],
                "ageHours": age_hours,
                "sourceId": event.evidence_spans[0].document.source_id
                if event.evidence_spans
                else None,
            }
        )
    return {"items": items}
