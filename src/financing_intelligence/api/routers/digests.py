"""Digest endpoints (spec 6.4, FR-DIG-*)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from financing_intelligence.api.auth import CurrentUser
from financing_intelligence.api.deps import get_db, require_roles
from financing_intelligence.contracts.digests import DigestCreate, DigestDetail, DigestOut
from financing_intelligence.db.models import Digest
from financing_intelligence.services import digests as digest_service

router = APIRouter(tags=["digests"])

ANALYST = require_roles("analyst", "platform_admin")


@router.get("/digests", response_model=list[DigestOut])
def list_digests(
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(
        require_roles("viewer", "analyst", "source_admin", "platform_admin", "auditor")
    ),
) -> list[Digest]:
    return list(session.execute(select(Digest).order_by(Digest.created_at.desc())).scalars().all())


@router.post("/digests", response_model=DigestDetail, status_code=201)
def create_digest(
    payload: DigestCreate,
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(ANALYST),
) -> dict[str, object]:
    digest = digest_service.generate_digest_draft(
        session,
        title=payload.title,
        date_from=payload.dateFrom,
        date_to=payload.dateTo,
        audience=payload.audience,
        actor_id=user.id,
    )
    return _digest_detail(digest)


@router.get("/digests/{digest_id}", response_model=DigestDetail)
def get_digest(
    digest_id: str,
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(
        require_roles("viewer", "analyst", "source_admin", "platform_admin", "auditor")
    ),
) -> dict[str, object]:
    digest = digest_service.get_digest_or_404(session, digest_id)
    return _digest_detail(digest)


@router.post("/digests/{digest_id}/approve", response_model=DigestOut)
def approve_digest(
    digest_id: str,
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(ANALYST),
) -> Digest:
    digest = digest_service.get_digest_or_404(session, digest_id)
    return digest_service.approve_digest(session, digest, actor_id=user.id)


@router.post("/digests/{digest_id}/publish", response_model=DigestOut)
def publish_digest(
    digest_id: str,
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(ANALYST),
) -> Digest:
    digest = digest_service.get_digest_or_404(session, digest_id)
    return digest_service.publish_digest(session, digest, actor_id=user.id)


def _digest_detail(digest: Digest) -> dict[str, object]:
    return {
        "id": digest.id,
        "title": digest.title,
        "dateFrom": digest.date_from.isoformat(),
        "dateTo": digest.date_to.isoformat(),
        "audience": digest.audience,
        "status": digest.status,
        "createdBy": digest.created_by,
        "approvedBy": digest.approved_by,
        "approvedAt": digest.approved_at.isoformat() if digest.approved_at else None,
        "publishedAt": digest.published_at.isoformat() if digest.published_at else None,
        "createdAt": digest.created_at.isoformat() if digest.created_at else None,
        "updatedAt": digest.updated_at.isoformat() if digest.updated_at else None,
        "versions": [
            {
                "version": v.version,
                "content": v.content,
                "references": v.references,
                "createdBy": v.created_by,
                "createdAt": v.created_at.isoformat() if v.created_at else None,
            }
            for v in digest.versions
        ],
    }
