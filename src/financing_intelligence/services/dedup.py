"""Duplicate candidate generation against the operational repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from financing_intelligence.db.models import (
    DuplicateCandidate,
    FundingEvent,
)
from financing_intelligence.domain.dedup import (
    DuplicateScore,
    EventFingerprint,
    classify_duplicate,
    score_duplicate,
)
from financing_intelligence.domain.enums import DuplicateStatus


def _fingerprint(event: FundingEvent) -> EventFingerprint:
    donors = tuple(p.name for p in event.parties if p.role == "donor")
    return EventFingerprint(
        url=event.source_url,
        content_hash=None,
        title=event.title,
        announcement_date=event.announcement_date,
        amount_value=str(event.amount_value) if event.amount_value is not None else None,
        currency=event.currency,
        donor_names=donors,
    )


def generate_duplicate_candidates(
    session: Session, event: FundingEvent
) -> list[DuplicateCandidate]:
    others = (
        session.execute(select(FundingEvent).where(FundingEvent.id != event.id)).scalars().all()
    )

    fingerprint = _fingerprint(event)
    created: list[DuplicateCandidate] = []

    for other in others:
        if other.canonical_event_id is not None:
            continue  # non-canonical records are already merged
        score: DuplicateScore = score_duplicate(fingerprint, _fingerprint(other))
        classification = classify_duplicate(score)
        if classification == "ignore":
            continue

        # Avoid creating a second candidate for the same unordered pair.
        existing = session.execute(
            select(DuplicateCandidate).where(
                (
                    (DuplicateCandidate.event_a_id == event.id)
                    & (DuplicateCandidate.event_b_id == other.id)
                )
                | (
                    (DuplicateCandidate.event_a_id == other.id)
                    & (DuplicateCandidate.event_b_id == event.id)
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            continue

        status = (
            DuplicateStatus.LINKED if classification == "auto_link" else DuplicateStatus.PROPOSED
        )
        candidate = DuplicateCandidate(
            event_a_id=event.id,
            event_b_id=other.id,
            score=score.score,
            features=score.features.to_dict(),
            status=status,
        )
        session.add(candidate)
        created.append(candidate)

        if classification == "auto_link" and event.canonical_event_id is None:
            # Exact duplicates may be linked automatically (spec FR-DED-002).
            event.canonical_event_id = other.id
            from financing_intelligence.domain.enums import ReviewState

            event.review_state = ReviewState.SUPERSEDED

    return created
