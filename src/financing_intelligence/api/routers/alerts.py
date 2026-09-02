"""Alert subscription endpoints (spec 7.8)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from financing_intelligence.api.auth import CurrentUser
from financing_intelligence.api.deps import get_db, get_settings_dep, require_roles
from financing_intelligence.config import Settings
from financing_intelligence.contracts.alerts import (
    AlertSubscriptionCreate,
    AlertSubscriptionOut,
    AlertSubscriptionUpdate,
    AlertTestOut,
)
from financing_intelligence.db.models import AlertSubscription
from financing_intelligence.domain.enums import SubscriptionFrequency
from financing_intelligence.errors import NotFoundError
from financing_intelligence.services import alerts as alert_service
from financing_intelligence.services.audit import record_audit

router = APIRouter(tags=["alerts"])

MANAGER = require_roles("viewer", "analyst", "source_admin", "platform_admin")


@router.get("/alert-subscriptions", response_model=list[AlertSubscriptionOut])
def list_subscriptions(
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(MANAGER),
) -> list[AlertSubscription]:
    return list(
        session.execute(
            select(AlertSubscription)
            .where(AlertSubscription.user_id == user.id)
            .order_by(AlertSubscription.created_at.desc())
        )
        .scalars()
        .all()
    )


@router.post("/alert-subscriptions", response_model=AlertSubscriptionOut, status_code=201)
def create_subscription(
    payload: AlertSubscriptionCreate,
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(MANAGER),
) -> AlertSubscription:
    sub = AlertSubscription(
        user_id=user.id,
        name=payload.name,
        frequency=SubscriptionFrequency(payload.frequency),
        channels=payload.channels,
        filters=payload.filters,
        active=payload.active,
    )
    session.add(sub)
    session.flush()
    record_audit(
        session,
        actor_id=user.id,
        action="create",
        resource_type="alert_subscription",
        resource_id=sub.id,
        after={"name": sub.name},
    )
    return sub


@router.patch("/alert-subscriptions/{subscription_id}", response_model=AlertSubscriptionOut)
def update_subscription(
    subscription_id: str,
    payload: AlertSubscriptionUpdate,
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(MANAGER),
) -> AlertSubscription:
    sub = _get_subscription_or_404(session, subscription_id, user.id)
    data = payload.model_dump(exclude_unset=True)
    if "frequency" in data and data["frequency"] is not None:
        data["frequency"] = SubscriptionFrequency(data["frequency"])
    for field, value in data.items():
        setattr(sub, field, value)
    return sub


@router.delete("/alert-subscriptions/{subscription_id}", status_code=204)
def delete_subscription(
    subscription_id: str,
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(MANAGER),
) -> Response:
    sub = _get_subscription_or_404(session, subscription_id, user.id)
    session.delete(sub)
    return Response(status_code=204)


@router.post("/alert-subscriptions/{subscription_id}/test", response_model=AlertTestOut)
def test_subscription(
    subscription_id: str,
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(MANAGER),
    settings: Settings = Depends(get_settings_dep),
) -> dict[str, object]:
    sub = _get_subscription_or_404(session, subscription_id, user.id)
    matched_count, channels = alert_service.test_subscription(session, sub)
    invalid = [c for c in channels if c not in settings.alert_channels]
    return {
        "ok": not invalid,
        "matchedEventCount": matched_count,
        "channels": channels,
        "error": f"Unsupported channels: {', '.join(invalid)}" if invalid else None,
    }


def _get_subscription_or_404(
    session: Session, subscription_id: str, user_id: str
) -> AlertSubscription:
    sub = session.get(AlertSubscription, subscription_id)
    if sub is None or sub.user_id != user_id:
        raise NotFoundError("Alert subscription not found.")
    return sub
