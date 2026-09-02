"""Append-only audit logging (spec FR-AUD-001).

Audit records must be written in the same transaction as the consequential
state change (spec 19.10). Never log credentials or full authorization headers
(spec FR-AUD-002) — callers pass only opaque actor identifiers.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from financing_intelligence.db.models import AuditEvent
from financing_intelligence.domain.enums import AuditAction


def record_audit(
    session: Session,
    *,
    actor_id: str,
    action: AuditAction | str,
    resource_type: str,
    resource_id: str | None = None,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    reason: str | None = None,
    correlation_id: str | None = None,
) -> AuditEvent:
    event = AuditEvent(
        actor_id=actor_id,
        action=AuditAction(action) if isinstance(action, str) else action,
        resource_type=resource_type,
        resource_id=resource_id,
        before=before,
        after=after,
        reason=reason,
        correlation_id=correlation_id,
    )
    session.add(event)
    return event


def serialize_event_for_snapshot(event: Any) -> dict[str, Any]:
    """Build a stable snapshot of a funding event for versioning/audit."""
    return {
        "id": event.id,
        "event_type": event.event_type,
        "title": event.title,
        "announcement_date": event.announcement_date.isoformat()
        if event.announcement_date
        else None,
        "announcement_date_precision": event.announcement_date_precision,
        "effective_date": event.effective_date.isoformat() if event.effective_date else None,
        "amount_value": str(event.amount_value) if event.amount_value is not None else None,
        "amount_min": str(event.amount_min) if event.amount_min is not None else None,
        "amount_max": str(event.amount_max) if event.amount_max is not None else None,
        "currency": event.currency,
        "status_normalized": event.status_normalized,
        "modality_normalized": event.modality_normalized,
        "review_state": event.review_state,
        "publication_state": event.publication_state,
        "overall_confidence": event.overall_confidence,
    }
