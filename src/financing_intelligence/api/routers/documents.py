"""Document endpoints (spec 11.2)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from financing_intelligence.api.auth import CurrentUser
from financing_intelligence.api.deps import get_db, require_roles
from financing_intelligence.contracts.documents import (
    DocumentContentOut,
    DocumentOut,
    ReprocessOut,
)
from financing_intelligence.db.models import Document, ProcessingRun
from financing_intelligence.domain.enums import ProcessingStatus
from financing_intelligence.errors import NotFoundError
from financing_intelligence.services.storage import load_document_text

router = APIRouter(tags=["documents"])

READER = require_roles("viewer", "analyst", "source_admin", "platform_admin", "auditor")


@router.get("/documents", response_model=list[DocumentOut])
def list_documents(
    source_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(READER),
) -> list[Document]:
    stmt = select(Document).order_by(Document.created_at.desc()).limit(limit)
    if source_id:
        stmt = stmt.where(Document.source_id == source_id)
    if status:
        stmt = stmt.where(Document.status == status)
    return list(session.execute(stmt).scalars().all())


@router.get("/documents/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: str,
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(READER),
) -> Document:
    return _get_document_or_404(session, document_id)


@router.get("/documents/{document_id}/content", response_model=DocumentContentOut)
def get_document_content(
    document_id: str,
    session: Session = Depends(get_db),
    _user: CurrentUser = Depends(READER),
) -> dict[str, object]:
    document = _get_document_or_404(session, document_id)
    text = load_document_text(document.id) or ""
    return {
        "id": document.id,
        "contentHash": document.content_hash,
        "text": text,
        "storageUri": f"documents/{document.id}/text",
    }


@router.post("/documents/{document_id}/reprocess", response_model=ReprocessOut, status_code=202)
def reprocess_document(
    document_id: str,
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(require_roles("analyst", "source_admin", "platform_admin")),
) -> dict[str, str]:
    document = _get_document_or_404(session, document_id)
    run = ProcessingRun(
        document_id=document.id,
        status=ProcessingStatus.PENDING,
        pipeline_version="1.0",
    )
    session.add(run)
    session.flush()
    return {"processingRunId": run.id, "status": run.status}


def _get_document_or_404(session: Session, document_id: str) -> Document:
    document = session.get(Document, document_id)
    if document is None:
        raise NotFoundError("Document not found.")
    return document
