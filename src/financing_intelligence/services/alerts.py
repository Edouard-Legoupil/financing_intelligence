"""Alert subscription matching and idempotent delivery (spec 7.8, AC-08)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from financing_intelligence.config import get_settings
from financing_intelligence.db.models import (
    AlertDelivery,
    AlertSubscription,
    FundingEvent,
)
from financing_intelligence.domain.enums import DeliveryChannel, DeliveryStatus


class DeliveryTransport:
    """Pluggable delivery channel.

    The MVP ships a no-op transport that records success without external side
    effects. Production deployments plug in email and Microsoft Teams adapters
    behind the same interface (spec 8.1: replaceable delivery channels).
    """

    def send(self, channel: str, subscription: AlertSubscription, event: FundingEvent) -> bool:
        del channel, subscription, event
        return True


def match_event(subscription: AlertSubscription, event: FundingEvent) -> bool:
    filters = subscription.filters or {}
    if not filters:
        return True

    donor_names = {p.name.lower() for p in event.parties if p.role == "donor"}
    sector_names = {
        s.sector.name.lower() if s.sector else (s.source_text or "").lower() for s in event.sectors
    }
    geography_names = {
        g.geography.name.lower() if g.geography else (g.source_text or "").lower()
        for g in event.geographies
    }
    crisis_names = {
        c.crisis.name.lower() if c.crisis else (c.source_text or "").lower() for c in event.crises
    }

    def _any(values: set[str], wanted: Any) -> bool:
        if not wanted:
            return True
        if isinstance(wanted, str):
            wanted = [wanted]
        return any(w.lower() in values for w in wanted)

    if not _any(donor_names, filters.get("donor")):
        return False
    if not _any(sector_names, filters.get("sector")):
        return False
    if not _any(geography_names, filters.get("geography")):
        return False
    if not _any(crisis_names, filters.get("crisis")):
        return False

    def _wanted_list(wanted: Any) -> list[str]:
        if not wanted:
            return []
        if isinstance(wanted, str):
            return [wanted]
        return list(wanted)

    event_types = _wanted_list(filters.get("eventType"))
    if event_types and event.event_type not in event_types:
        return False
    statuses = _wanted_list(filters.get("status"))
    if statuses and event.status_normalized not in statuses:
        return False
    if filters.get("minAmount") is not None:
        amount = event.amount_value
        if amount is None or amount < Decimal(str(filters["minAmount"])):
            return False
    if filters.get("minConfidence") is not None:
        return event.overall_confidence >= float(filters["minConfidence"])
    return True


def find_matching_subscriptions(session: Session, event: FundingEvent) -> list[AlertSubscription]:
    subscriptions = (
        session.execute(select(AlertSubscription).where(AlertSubscription.active.is_(True)))
        .scalars()
        .all()
    )
    return [s for s in subscriptions if match_event(s, event)]


def deliver_for_event(
    session: Session,
    event: FundingEvent,
    transport: DeliveryTransport | None = None,
) -> list[AlertDelivery]:
    transport = transport or DeliveryTransport()
    settings = get_settings()
    deliveries: list[AlertDelivery] = []

    for subscription in find_matching_subscriptions(session, event):
        for channel in subscription.channels or []:
            if channel not in settings.alert_channels:
                continue
            idempotency_key = f"{subscription.id}:{event.id}:{event.current_version}:{channel}"
            existing = session.execute(
                select(AlertDelivery).where(AlertDelivery.idempotency_key == idempotency_key)
            ).scalar_one_or_none()
            if existing is not None:
                deliveries.append(existing)
                continue

            delivery = AlertDelivery(
                subscription_id=subscription.id,
                event_id=event.id,
                event_version=event.current_version,
                channel=DeliveryChannel(channel),
                status=DeliveryStatus.PENDING,
                idempotency_key=idempotency_key,
            )
            session.add(delivery)
            session.flush()

            ok = transport.send(channel, subscription, event)
            delivery.status = DeliveryStatus.DELIVERED if ok else DeliveryStatus.FAILED
            delivery.delivered_at = datetime.now(timezone.utc) if ok else None
            deliveries.append(delivery)

    return deliveries


def test_subscription(session: Session, subscription: AlertSubscription) -> tuple[int, list[str]]:
    published = (
        session.execute(select(FundingEvent).where(FundingEvent.publication_state == "published"))
        .scalars()
        .all()
    )
    matched = [e for e in published if match_event(subscription, e)]
    channels = list(subscription.channels or [])
    return len(matched), channels
