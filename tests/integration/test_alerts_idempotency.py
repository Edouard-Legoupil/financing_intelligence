"""Integration tests for alert idempotency (AC-08)."""

from __future__ import annotations

from sqlalchemy import select

from financing_intelligence.db.models import AlertDelivery, FundingEvent
from financing_intelligence.db.session import new_session
from financing_intelligence.services import alerts as alert_service


def _create_and_publish(client, analyst_headers) -> str:
    resp = client.post(
        "/api/v1/funding-events",
        json={
            "eventType": "new_funding",
            "title": "Germany commits EUR 10 million for health",
            "announcementDate": "2026-08-29",
            "amountValue": "10000000",
            "currency": "EUR",
            "statusNormalized": "committed",
            "donors": ["Germany"],
            "sectors": ["health"],
        },
        headers=analyst_headers,
    )
    event_id = resp.json()["id"]
    client.post(
        f"/api/v1/funding-events/{event_id}/review-actions",
        json={"action": "approve"},
        headers=analyst_headers,
    )
    return event_id


def test_alert_delivery_is_idempotent(client, analyst_headers):
    client.post(
        "/api/v1/alert-subscriptions",
        json={
            "name": "Health funding",
            "frequency": "immediate",
            "channels": ["email", "teams"],
            "filters": {"sector": "health"},
        },
        headers=analyst_headers,
    )
    event_id = _create_and_publish(client, analyst_headers)

    session = new_session()
    try:
        event = session.get(FundingEvent, event_id)
        first = alert_service.deliver_for_event(session, event)
        session.commit()
        assert len(first) == 2  # email + teams

        # Re-deliver the same event version: at most one notification per channel.
        event = session.get(FundingEvent, event_id)
        second = alert_service.deliver_for_event(session, event)
        session.commit()

        deliveries = (
            session.execute(select(AlertDelivery).where(AlertDelivery.event_id == event_id))
            .scalars()
            .all()
        )
        assert len(deliveries) == 2
        assert len(second) == 2
    finally:
        session.close()
