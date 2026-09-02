"""Source management endpoints (spec 11.2)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from financing_intelligence.api.auth import CurrentUser
from financing_intelligence.api.deps import get_db, require_roles
from financing_intelligence.contracts.sources import (
    SourceCreate,
    SourceOut,
    SourceRunOut,
    SourceTestOut,
    SourceUpdate,
)
from financing_intelligence.db.models import Source, SourceRun
from financing_intelligence.domain.enums import ConnectorType, SourceTrustTier
from financing_intelligence.errors import NotFoundError, ValidationFailed
from financing_intelligence.services import sources as source_service
from financing_intelligence.services.audit import record_audit

router = APIRouter(tags=["sources"])

SOURCE_ADMIN = require_roles("source_admin", "platform_admin")


@router.get("/sources", response_model=list[SourceOut])
def list_sources(
    active: bool | None = Query(default=None),
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(
        require_roles("viewer", "analyst", "source_admin", "platform_admin", "auditor")
    ),
) -> list[Source]:
    stmt = select(Source).order_by(Source.name)
    if active is not None:
        stmt = stmt.where(Source.active.is_(active))
    return list(session.execute(stmt).scalars().all())


@router.post("/sources", response_model=SourceOut, status_code=201)
def create_source(
    payload: SourceCreate,
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(SOURCE_ADMIN),
) -> Source:
    _validate_source_payload(payload)
    source = Source(
        name=payload.name,
        base_url=payload.baseUrl,
        connector_type=ConnectorType(payload.connectorType),
        schedule=payload.schedule,
        trust_tier=SourceTrustTier(payload.trustTier),
        language_hints=payload.languageHints,
        rate_limit=payload.rateLimit,
        terms_notes=payload.termsNotes,
        active=payload.active,
    )
    session.add(source)
    session.flush()
    record_audit(
        session,
        actor_id=user.id,
        action="create",
        resource_type="source",
        resource_id=source.id,
        after={"name": source.name, "base_url": source.base_url},
    )
    return source


@router.get("/sources/{source_id}", response_model=SourceOut)
def get_source(
    source_id: str,
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(
        require_roles("viewer", "analyst", "source_admin", "platform_admin", "auditor")
    ),
) -> Source:
    return _get_source_or_404(session, source_id)


@router.patch("/sources/{source_id}", response_model=SourceOut)
def update_source(
    source_id: str,
    payload: SourceUpdate,
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(SOURCE_ADMIN),
) -> Source:
    source = _get_source_or_404(session, source_id)
    data = payload.model_dump(exclude_unset=True)
    if "trustTier" in data and data["trustTier"] is not None:
        data["trust_tier"] = SourceTrustTier(data.pop("trustTier"))
    for field, value in data.items():
        setattr(source, field, value)
    record_audit(
        session,
        actor_id=user.id,
        action="update",
        resource_type="source",
        resource_id=source.id,
        after={"fields": list(data.keys())},
    )
    return source


@router.post("/sources/{source_id}/test", response_model=SourceTestOut)
def test_source(
    source_id: str,
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(SOURCE_ADMIN),
) -> dict[str, object]:
    source = _get_source_or_404(session, source_id)
    return source_service.test_source(source)


@router.post("/sources/{source_id}/runs", response_model=SourceRunOut, status_code=202)
def trigger_source_run(
    source_id: str,
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(SOURCE_ADMIN),
) -> SourceRun:
    source = _get_source_or_404(session, source_id)
    return source_service.run_source(session, source, triggered_by=user.id)


@router.get("/source-runs/{run_id}", response_model=SourceRunOut)
def get_source_run(
    run_id: str,
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(
        require_roles("viewer", "analyst", "source_admin", "platform_admin", "auditor")
    ),
) -> SourceRun:
    run = session.get(SourceRun, run_id)
    if run is None:
        raise NotFoundError("Source run not found.")
    return run


def _get_source_or_404(session: Session, source_id: str) -> Source:
    source = session.get(Source, source_id)
    if source is None:
        raise NotFoundError("Source not found.")
    return source


def _validate_source_payload(payload: SourceCreate) -> None:
    from financing_intelligence.connectors.registry import supported_connector_types

    if payload.connectorType not in supported_connector_types():
        raise ValidationFailed(
            f"connectorType must be one of {', '.join(supported_connector_types())}."
        )
    try:
        SourceTrustTier(payload.trustTier)
    except ValueError:
        raise ValidationFailed("Invalid trustTier.") from None
