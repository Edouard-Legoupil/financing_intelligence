"""Controlled entity and taxonomy endpoints (spec 7.4)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from financing_intelligence.api.auth import CurrentUser
from financing_intelligence.api.deps import get_db, require_roles
from financing_intelligence.contracts.entities import (
    CrisisCreate,
    CrisisOut,
    DonorOut,
    EntityCreate,
    GeographyCreate,
    GeographyOut,
    SectorOut,
)
from financing_intelligence.db.models import Crisis, Donor, EntityAlias, Geography, Sector
from financing_intelligence.errors import NotFoundError
from financing_intelligence.services.entities import get_or_create_crisis, get_or_create_geography

router = APIRouter(tags=["entities"])

READER = require_roles("viewer", "analyst", "source_admin", "platform_admin", "auditor")
EDITOR = require_roles("analyst", "platform_admin")


@router.get("/donors", response_model=list[DonorOut])
def list_donors(
    q: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(READER),
) -> list[dict[str, object]]:
    stmt = select(Donor).order_by(Donor.canonical_name).limit(limit)
    donors = session.execute(stmt).scalars().all()
    return [
        _donor_dict(session, d) for d in donors if (not q or q.lower() in d.canonical_name.lower())
    ]


@router.get("/donors/{donor_id}", response_model=DonorOut)
def get_donor(
    donor_id: str,
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(READER),
) -> dict[str, object]:
    donor = session.get(Donor, donor_id)
    if donor is None:
        raise NotFoundError("Donor not found.")
    return _donor_dict(session, donor)


@router.post("/donors", response_model=DonorOut, status_code=201)
def create_donor(
    payload: EntityCreate,
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(EDITOR),
) -> dict[str, object]:
    from financing_intelligence.services.entities import get_or_create_donor

    donor = get_or_create_donor(session, payload.name, payload.aliases)
    session.flush()
    return _donor_dict(session, donor)


@router.get("/geographies", response_model=list[GeographyOut])
def list_geographies(
    limit: int = Query(default=200, ge=1, le=1000),
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(READER),
) -> list[Geography]:
    return list(
        session.execute(select(Geography).order_by(Geography.name).limit(limit)).scalars().all()
    )


@router.post("/geographies", response_model=GeographyOut, status_code=201)
def create_geography(
    payload: GeographyCreate,
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(EDITOR),
) -> Geography:
    return get_or_create_geography(session, payload.code, payload.codeSystem, payload.name)


@router.get("/crises", response_model=list[CrisisOut])
def list_crises(
    limit: int = Query(default=200, ge=1, le=1000),
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(READER),
) -> list[Crisis]:
    return list(session.execute(select(Crisis).order_by(Crisis.name).limit(limit)).scalars().all())


@router.post("/crises", response_model=CrisisOut, status_code=201)
def create_crisis(
    payload: CrisisCreate,
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(EDITOR),
) -> Crisis:
    return get_or_create_crisis(session, payload.name, payload.code)


@router.get("/sectors", response_model=list[SectorOut])
def list_sectors(
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(READER),
) -> list[Sector]:
    return list(session.execute(select(Sector).order_by(Sector.name)).scalars().all())


def _donor_dict(session: Session, donor: Donor) -> dict[str, object]:
    aliases = (
        session.execute(
            select(EntityAlias).where(
                EntityAlias.entity_type == "donor", EntityAlias.entity_id == donor.id
            )
        )
        .scalars()
        .all()
    )
    return {
        "id": donor.id,
        "name": donor.canonical_name,
        "aliases": [a.alias for a in aliases],
        "createdAt": donor.created_at.isoformat() if donor.created_at else None,
    }
