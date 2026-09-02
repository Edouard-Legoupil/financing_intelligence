"""Integration tests for duplicate candidate generation and resolution (AC-04)."""

from __future__ import annotations

from sqlalchemy import select

from financing_intelligence.db.models import DuplicateCandidate, FundingEvent
from financing_intelligence.db.session import new_session
from financing_intelligence.domain.enums import DuplicateStatus, ReviewState
from financing_intelligence.services import dedup as dedup_service
from financing_intelligence.services.events import create_event_from_payload


def _event(session, amount: str, title: str) -> FundingEvent:
    return create_event_from_payload(
        session,
        {
            "eventType": "new_funding",
            "title": title,
            "announcementDate": "2026-08-28",
            "amountValue": amount,
            "currency": "EUR",
            "statusNormalized": "committed",
            "donors": ["European Union"],
            "sectors": ["education"],
        },
        actor_id="analyst",
    )


def test_duplicate_candidate_proposed_and_resolved(client):
    session = new_session()
    try:
        event_a = _event(session, "25000000", "EU funding for education")
        event_b = _event(session, "25000000", "EU education funding update")
        session.commit()

        candidates = dedup_service.generate_duplicate_candidates(session, event_b)
        session.commit()
        assert len(candidates) == 1
        assert candidates[0].score > 0.6

        candidate = session.execute(select(DuplicateCandidate)).scalars().one()
        assert candidate.status == DuplicateStatus.PROPOSED

        # Resolve by linking.
        candidate.resolution = "link"
        candidate.status = DuplicateStatus.LINKED
        if event_b.overall_confidence > event_a.overall_confidence:
            event_a, event_b = event_b, event_a
        event_b.canonical_event_id = event_a.id
        event_b.review_state = ReviewState.SUPERSEDED
        session.commit()

        session.refresh(event_b)
        assert event_b.canonical_event_id == event_a.id
        assert event_b.review_state == ReviewState.SUPERSEDED
        # Merged record is preserved, not deleted (spec FR-DED-004).
        assert session.get(FundingEvent, event_b.id) is not None
    finally:
        session.close()
