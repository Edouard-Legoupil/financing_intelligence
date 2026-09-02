"""Entity resolution and creation against the operational repository."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from financing_intelligence.db.models import (
    Crisis,
    Donor,
    EntityAlias,
    Geography,
    Recipient,
    Sector,
)
from financing_intelligence.domain.entity_resolution import EntityCandidate, resolve_entity


def _entity_candidates(session: Session, entity_type: str) -> list[EntityCandidate]:
    if entity_type == "donor":
        rows: list[Any] = list(session.execute(select(Donor)).scalars().all())
    elif entity_type == "recipient":
        rows = list(session.execute(select(Recipient)).scalars().all())
    else:
        return []
    candidates: list[EntityCandidate] = []
    for row in rows:
        aliases = (
            session.execute(
                select(EntityAlias).where(
                    EntityAlias.entity_type == entity_type, EntityAlias.entity_id == row.id
                )
            )
            .scalars()
            .all()
        )
        candidates.append(
            EntityCandidate(row.id, row.canonical_name, tuple(a.alias for a in aliases))
        )
    return candidates


def resolve_party_name(session: Session, name: str, entity_type: str) -> tuple[str | None, float]:
    """Resolve a source party mention; returns (entity_id, score)."""
    match = resolve_entity(name, _entity_candidates(session, entity_type))
    return match.entity_id, match.score


def get_or_create_donor(session: Session, name: str, aliases: list[str] | None = None) -> Donor:
    donor = session.execute(select(Donor).where(Donor.canonical_name == name)).scalar_one_or_none()
    if donor is None:
        donor = Donor(canonical_name=name)
        session.add(donor)
        session.flush()
    if aliases:
        for alias in aliases:
            if alias != name and not _alias_exists(session, "donor", donor.id, alias):
                session.add(EntityAlias(entity_type="donor", entity_id=donor.id, alias=alias))
    return donor


def get_or_create_recipient(
    session: Session, name: str, aliases: list[str] | None = None
) -> Recipient:
    recipient = session.execute(
        select(Recipient).where(Recipient.canonical_name == name)
    ).scalar_one_or_none()
    if recipient is None:
        recipient = Recipient(canonical_name=name)
        session.add(recipient)
        session.flush()
    if aliases:
        for alias in aliases:
            if alias != name and not _alias_exists(session, "recipient", recipient.id, alias):
                session.add(
                    EntityAlias(entity_type="recipient", entity_id=recipient.id, alias=alias)
                )
    return recipient


def get_or_create_geography(session: Session, code: str, code_system: str, name: str) -> Geography:
    geo = session.execute(
        select(Geography).where(Geography.code == code, Geography.code_system == code_system)
    ).scalar_one_or_none()
    if geo is None:
        geo = Geography(code=code, code_system=code_system, name=name)
        session.add(geo)
        session.flush()
    return geo


def get_or_create_crisis(session: Session, name: str, code: str | None = None) -> Crisis:
    crisis = session.execute(select(Crisis).where(Crisis.name == name)).scalar_one_or_none()
    if crisis is None:
        crisis = Crisis(name=name, code=code)
        session.add(crisis)
        session.flush()
    return crisis


def get_or_create_sector(session: Session, name: str, taxonomy_version: str = "1.0") -> Sector:
    sector = session.execute(select(Sector).where(Sector.name == name)).scalar_one_or_none()
    if sector is None:
        sector = Sector(name=name, taxonomy_version=taxonomy_version)
        session.add(sector)
        session.flush()
    return sector


def _alias_exists(session: Session, entity_type: str, entity_id: str, alias: str) -> bool:
    return (
        session.execute(
            select(EntityAlias).where(
                EntityAlias.entity_type == entity_type,
                EntityAlias.entity_id == entity_id,
                EntityAlias.alias == alias,
            )
        ).scalar_one_or_none()
        is not None
    )
