"""Human review workflow (spec 6.2, 7.6, AC-07)."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from financing_intelligence.db.models import (
    FundingEvent,
    FundingEventRelation,
    FundingEventVersion,
    Review,
    ReviewChange,
)
from financing_intelligence.domain.enums import (
    AuditAction,
    PublicationState,
    ReviewActionType,
    ReviewState,
)
from financing_intelligence.domain.review import action_allowed, reason_required
from financing_intelligence.errors import IllegalTransition, ValidationFailed
from financing_intelligence.services.audit import record_audit, serialize_event_for_snapshot
from financing_intelligence.services.serialization import event_summary


def apply_review_action(
    session: Session,
    *,
    event: FundingEvent,
    action: ReviewActionType,
    actor_id: str,
    reason: str | None = None,
    changes: dict[str, Any] | None = None,
    target_event_id: str | None = None,
    correlation_id: str | None = None,
) -> Review:
    current = ReviewState(event.review_state)

    if not action_allowed(current, action):
        raise IllegalTransition(
            f"Action '{action.value}' is not allowed in state '{current.value}'."
        )
    if reason_required(action) and not (reason or "").strip():
        raise ValidationFailed(f"Action '{action.value}' requires a reason.")

    before = event_summary(event)
    before_snapshot = serialize_event_for_snapshot(event)
    changes = changes or {}

    if action == ReviewActionType.APPROVE:
        _do_approve(event)
    elif action == ReviewActionType.REJECT:
        event.review_state = ReviewState.REJECTED
    elif action == ReviewActionType.EDIT:
        _apply_changes(event, changes)
        _bump_version(session, event, actor_id, reason or "edit")
        if event.review_state == ReviewState.PUBLISHED:
            # Material post-publication changes generate a revision (spec 6.2).
            event.review_state = ReviewState.PUBLISHED
    elif action == ReviewActionType.MERGE:
        _do_merge(session, event, target_event_id)
    elif action == ReviewActionType.SPLIT:
        _do_split(session, event, changes, actor_id)
    elif action == ReviewActionType.WITHDRAW:
        event.review_state = ReviewState.WITHDRAWN
        event.publication_state = PublicationState.WITHDRAWN
    elif action == ReviewActionType.REQUEST_REPROCESSING:
        event.review_state = ReviewState.NEEDS_REVIEW
    elif action == ReviewActionType.UNDO_MERGE:
        if event.canonical_event_id is None:
            raise ValidationFailed("Event is not merged; cannot undo merge.")
        event.canonical_event_id = None
        event.review_state = ReviewState.NEEDS_REVIEW

    after = event_summary(event)
    review = Review(
        event_id=event.id,
        action=action,
        reason=reason,
        before=before,
        after=after,
        reviewer_id=actor_id,
    )
    session.add(review)
    session.flush()

    if action == ReviewActionType.EDIT:
        for field, new_value in changes.items():
            session.add(
                ReviewChange(
                    review_id=review.id,
                    field_name=field,
                    old_value=_stringify(before_snapshot.get(field)),
                    new_value=_stringify(new_value),
                )
            )

    record_audit(
        session,
        actor_id=actor_id,
        action=_audit_action(action),
        resource_type="funding_event",
        resource_id=event.id,
        before=before,
        after=after,
        reason=reason,
        correlation_id=correlation_id,
    )
    return review


def _do_approve(event: FundingEvent) -> None:
    event.review_state = ReviewState.PUBLISHED
    event.publication_state = PublicationState.PUBLISHED
    from financing_intelligence.db.base import utc_now

    event.published_at = utc_now()


def _do_merge(session: Session, event: FundingEvent, target_event_id: str | None) -> None:
    if not target_event_id:
        raise ValidationFailed("Merge requires a targetEventId.")
    if target_event_id == event.id:
        raise ValidationFailed("Cannot merge an event into itself.")
    target = session.get(FundingEvent, target_event_id)
    if target is None:
        from financing_intelligence.errors import NotFoundError

        raise NotFoundError("Merge target event not found.")
    # Preserve all documents, evidence, and prior identifiers on the merged
    # event; analytics count the canonical event once (spec FR-DED-004/006).
    event.canonical_event_id = target.id
    event.review_state = ReviewState.SUPERSEDED
    session.add(
        FundingEventRelation(
            event_id=target.id,
            related_event_id=event.id,
            relation_type="supersedes",
        )
    )


def _do_split(
    session: Session, event: FundingEvent, changes: dict[str, Any], actor_id: str
) -> None:
    if not changes:
        raise ValidationFailed("Split requires fields for the newly split event.")
    new_event = FundingEvent(
        event_type=event.event_type,
        title=changes.get("title", event.title),
        announcement_date=event.announcement_date,
        announcement_date_precision=event.announcement_date_precision,
        amount_value=_decimal(changes.get("amount_value", event.amount_value)),
        amount_min=_decimal(changes.get("amount_min", event.amount_min)),
        amount_max=_decimal(changes.get("amount_max", event.amount_max)),
        currency=changes.get("currency", event.currency),
        status_normalized=event.status_normalized,
        modality_normalized=event.modality_normalized,
        review_state=ReviewState.NEEDS_REVIEW,
        publication_state=PublicationState.DRAFT,
        overall_confidence=event.overall_confidence,
        model_confidence=event.model_confidence,
        evidence_confidence=event.evidence_confidence,
        entity_resolution_confidence=event.entity_resolution_confidence,
        source_confidence=event.source_confidence,
        source_url=event.source_url,
    )
    session.add(new_event)
    session.flush()
    session.add(
        FundingEventRelation(
            event_id=event.id, related_event_id=new_event.id, relation_type="component_of"
        )
    )
    event.review_state = ReviewState.NEEDS_REVIEW
    session.add(
        FundingEventVersion(
            event_id=new_event.id,
            version=1,
            snapshot=serialize_event_for_snapshot(new_event),
            created_by=actor_id,
            change_reason="split",
        )
    )


def _apply_changes(event: FundingEvent, changes: dict[str, Any]) -> None:
    editable = {
        "title",
        "announcement_date",
        "effective_date",
        "amount_value",
        "amount_min",
        "amount_max",
        "currency",
        "status_normalized",
        "modality_normalized",
        "event_type",
        "source_url",
    }
    for field, value in changes.items():
        if field not in editable:
            raise ValidationFailed(f"Field '{field}' cannot be edited.")
        setattr(event, field, _coerce(field, value))


def _bump_version(session: Session, event: FundingEvent, actor_id: str, reason: str) -> None:
    event.current_version += 1
    session.add(
        FundingEventVersion(
            event_id=event.id,
            version=event.current_version,
            snapshot=serialize_event_for_snapshot(event),
            created_by=actor_id,
            change_reason=reason,
        )
    )


def _audit_action(action: ReviewActionType) -> AuditAction:
    mapping = {
        ReviewActionType.APPROVE: AuditAction.APPROVE,
        ReviewActionType.REJECT: AuditAction.REJECT,
        ReviewActionType.EDIT: AuditAction.UPDATE,
        ReviewActionType.MERGE: AuditAction.MERGE,
        ReviewActionType.SPLIT: AuditAction.SPLIT,
        ReviewActionType.WITHDRAW: AuditAction.WITHDRAW,
        ReviewActionType.REQUEST_REPROCESSING: AuditAction.UPDATE,
        ReviewActionType.UNDO_MERGE: AuditAction.UNDO_MERGE,
    }
    return mapping[action]


def _stringify(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, dict | list):
        import json

        return json.dumps(value, default=str)
    return str(value)


def _decimal(value: Any) -> Any:
    if value is None or value == "":
        return None
    from decimal import Decimal

    return Decimal(str(value))


def _coerce(field: str, value: Any) -> Any:
    if value == "":
        return None
    if field in {"announcement_date", "effective_date"}:
        if value is None:
            return None
        from datetime import date

        return date.fromisoformat(str(value))
    if field in {"amount_value", "amount_min", "amount_max"}:
        return _decimal(value)
    if field == "currency" and value is not None:
        return str(value).upper()
    if field == "status_normalized" and value is not None:
        from financing_intelligence.domain.enums import LifecycleStatus

        try:
            return LifecycleStatus(str(value))
        except ValueError:
            raise ValidationFailed(f"Invalid status_normalized value '{value}'") from None
    if field == "event_type" and value is not None:
        from financing_intelligence.domain.enums import EventType

        try:
            return EventType(str(value))
        except ValueError:
            raise ValidationFailed(f"Invalid event_type value '{value}'.") from None
    return value
