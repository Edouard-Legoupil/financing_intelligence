"""Duplicate candidate endpoints (spec 7.5)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from financing_intelligence.api.auth import CurrentUser
from financing_intelligence.api.deps import get_db, require_roles
from financing_intelligence.db.models import DuplicateCandidate, FundingEvent
from financing_intelligence.domain.enums import AuditAction, DuplicateStatus, ReviewState
from financing_intelligence.errors import NotFoundError, ValidationFailed
from financing_intelligence.services.audit import record_audit

router = APIRouter(tags=["duplicates"])

RESOLVER = require_roles("analyst", "platform_admin")


@router.get("/duplicate-candidates")
def list_duplicate_candidates(
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(RESOLVER),
) -> dict[str, Any]:
    stmt = select(DuplicateCandidate).order_by(DuplicateCandidate.score.desc()).limit(limit)
    if status:
        stmt = stmt.where(DuplicateCandidate.status == status)
    candidates = session.execute(stmt).scalars().all()
    return {
        "items": [
            {
                "id": c.id,
                "eventAId": c.event_a_id,
                "eventBId": c.event_b_id,
                "score": c.score,
                "features": c.features,
                "status": c.status,
                "createdAt": c.created_at.isoformat() if c.created_at else None,
            }
            for c in candidates
        ]
    }


@router.post("/duplicate-candidates/{candidate_id}/resolve")
def resolve_duplicate(
    candidate_id: str,
    payload: dict[str, Any],
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(RESOLVER),
) -> dict[str, Any]:
    candidate = session.get(DuplicateCandidate, candidate_id)
    if candidate is None:
        raise NotFoundError("Duplicate candidate not found.")

    resolution = payload.get("resolution")
    if resolution not in {"link", "reject"}:
        raise ValidationFailed("resolution must be 'link' or 'reject'.")

    candidate.resolution = resolution
    candidate.resolved_by = user.id
    from financing_intelligence.db.base import utc_now

    candidate.resolved_at = utc_now()

    if resolution == "link":
        candidate.status = DuplicateStatus.LINKED
        event_a = session.get(FundingEvent, candidate.event_a_id)
        event_b = session.get(FundingEvent, candidate.event_b_id)
        if event_a and event_b:
            # Preserve the higher-confidence record as canonical; never delete
            # the other record or its evidence (spec FR-DED-004).
            if event_b.overall_confidence > event_a.overall_confidence:
                event_a, event_b = event_b, event_a
            event_b.canonical_event_id = event_a.id
            event_b.review_state = ReviewState.SUPERSEDED
    else:
        candidate.status = DuplicateStatus.REJECTED

    record_audit(
        session,
        actor_id=user.id,
        action=AuditAction.MERGE if resolution == "link" else AuditAction.UPDATE,
        resource_type="duplicate_candidate",
        resource_id=candidate.id,
        before={"status": DuplicateStatus.PROPOSED.value},
        after={"status": candidate.status.value},
        reason=payload.get("reason"),
    )
    return {"id": candidate.id, "status": candidate.status, "resolution": resolution}
