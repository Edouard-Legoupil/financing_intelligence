"""Deterministic digest drafting and publication (spec 6.4, 7.8, FR-DIG-*)."""

from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from financing_intelligence.db.models import Digest, DigestVersion, FundingEvent
from financing_intelligence.domain.enums import AuditAction, DigestStatus, PublicationState
from financing_intelligence.errors import NotFoundError, ValidationFailed
from financing_intelligence.services.audit import record_audit


def _select_events(session: Session, date_from: date, date_to: date) -> list[FundingEvent]:
    return list(
        session.execute(
            select(FundingEvent).where(
                FundingEvent.publication_state == PublicationState.PUBLISHED,
                FundingEvent.announcement_date >= date_from,
                FundingEvent.announcement_date <= date_to,
            )
        )
        .scalars()
        .all()
    )


def _draft_content(events: list[FundingEvent]) -> tuple[str, list[dict[str, object]]]:
    lines: list[str] = []
    references: list[dict[str, object]] = []
    for event in sorted(events, key=lambda e: (e.announcement_date or date.min, e.title or "")):
        donors = (
            ", ".join(p.name for p in event.parties if p.role == "donor") or "Unspecified donor"
        )
        amount = ""
        if event.amount_value is not None and event.currency:
            amount = f" {event.amount_value} {event.currency}"
        title = event.title or "Funding announcement"
        announcement = event.announcement_date or date.min
        lines.append(f"{announcement.isoformat()}: {donors} — {title}{amount} [event:{event.id}]")
        references.append(
            {
                "eventId": event.id,
                "evidenceSpanIds": [span.id for span in event.evidence_spans],
            }
        )
    if not lines:
        lines.append("No published funding events in the selected period.")
    return "\n".join(lines), references


def generate_digest_draft(
    session: Session,
    *,
    title: str,
    date_from: date,
    date_to: date,
    audience: str | None,
    actor_id: str,
) -> Digest:
    if date_to < date_from:
        raise ValidationFailed("dateTo must be on or after dateFrom.")

    events = _select_events(session, date_from, date_to)
    content, references = _draft_content(events)

    digest = Digest(
        title=title,
        date_from=date_from,
        date_to=date_to,
        audience=audience,
        status=DigestStatus.DRAFT,
        created_by=actor_id,
    )
    session.add(digest)
    session.flush()
    session.add(
        DigestVersion(
            digest=digest,
            version=1,
            content=content,
            references=references,
            created_by=actor_id,
        )
    )
    session.flush()
    record_audit(
        session,
        actor_id=actor_id,
        action=AuditAction.CREATE,
        resource_type="digest",
        resource_id=digest.id,
        after={"title": title, "date_from": date_from.isoformat(), "date_to": date_to.isoformat()},
    )
    return digest


def approve_digest(session: Session, digest: Digest, actor_id: str) -> Digest:
    if digest.status != DigestStatus.DRAFT:
        raise ValidationFailed("Only draft digests can be approved.")
    digest.status = DigestStatus.APPROVED
    digest.approved_by = actor_id
    from financing_intelligence.db.base import utc_now

    digest.approved_at = utc_now()
    record_audit(
        session,
        actor_id=actor_id,
        action=AuditAction.APPROVE,
        resource_type="digest",
        resource_id=digest.id,
        reason="digest approval",
    )
    return digest


def publish_digest(session: Session, digest: Digest, actor_id: str) -> Digest:
    if digest.status != DigestStatus.APPROVED:
        raise ValidationFailed("Digest must be approved before it can be published.")
    digest.status = DigestStatus.PUBLISHED
    from financing_intelligence.db.base import utc_now

    digest.published_at = utc_now()
    record_audit(
        session,
        actor_id=actor_id,
        action=AuditAction.PUBLISH,
        resource_type="digest",
        resource_id=digest.id,
        reason="digest publication",
    )
    return digest


def get_digest_or_404(session: Session, digest_id: str) -> Digest:
    digest = session.get(Digest, digest_id)
    if digest is None:
        raise NotFoundError("Digest not found.")
    return digest
