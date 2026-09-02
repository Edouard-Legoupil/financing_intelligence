"""Source run orchestration: idempotent retrieval and document capture (AC-02)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from financing_intelligence.connectors.base import Connector
from financing_intelligence.connectors.registry import get_connector
from financing_intelligence.connectors.rss import parse_feed
from financing_intelligence.db.base import utc_now
from financing_intelligence.db.models import (
    Document,
    DocumentVersion,
    Retrieval,
    Source,
    SourceRun,
)
from financing_intelligence.domain.enums import (
    DocumentStatus,
    ProcessingStatus,
    RetrievalStatus,
)


def test_source(source: Source) -> dict[str, object]:
    connector = get_connector(source.connector_type)
    result = connector.retrieve(source.base_url)
    return {
        "ok": result.ok,
        "statusCode": result.status_code,
        "error": result.error,
        "detail": result.content_type,
    }


def run_source(session: Session, source: Source, triggered_by: str | None = None) -> SourceRun:
    run = SourceRun(
        source_id=source.id,
        status=ProcessingStatus.RUNNING,
        triggered_by=triggered_by,
        started_at=utc_now(),
    )
    session.add(run)
    session.flush()

    try:
        connector: Connector = get_connector(source.connector_type)
        _ingest(session, source, run, connector)
        run.status = ProcessingStatus.COMPLETED
        source.last_success_at = utc_now()
        source.consecutive_failures = 0
    except Exception as exc:  # noqa: BLE001
        run.status = ProcessingStatus.FAILED
        run.error = str(exc)
        source.last_failure_at = utc_now()
        source.consecutive_failures += 1
    finally:
        run.finished_at = utc_now()

    session.flush()
    return run


def _ingest(session: Session, source: Source, run: SourceRun, connector: Connector) -> None:
    result = connector.retrieve(source.base_url)

    if source.connector_type in {"rss", "atom"} and result.ok and result.text is not None:
        _record_retrieval(session, run, source, result, RetrievalStatus.SUCCESS)
        for entry in parse_feed(result.text):
            doc = _document_for(
                session,
                source,
                canonical_url=entry.url,
                title=entry.title,
                content_hash=_hash(entry.url),
                content_type="text/html",
                size_bytes=0,
                published_at=entry.published_at,
            )
            if doc is not None:
                run.documents_discovered += 1
        return

    status = RetrievalStatus.SUCCESS if result.ok else RetrievalStatus.FAILED
    if result.status_code in {403, 404, 410, 429}:
        status = RetrievalStatus.BLOCKED
    _record_retrieval(session, run, source, result, status)

    if result.ok and result.content is not None:
        doc = _document_for(
            session,
            source,
            canonical_url=result.canonical_url or result.url,
            title=result.title,
            content_hash=result.content_hash or _hash(result.url),
            content_type=result.content_type,
            size_bytes=len(result.content),
        )
        if doc is not None:
            run.documents_discovered += 1


def _record_retrieval(
    session: Session,
    run: SourceRun,
    source: Source,
    result: object,
    status: RetrievalStatus,
) -> None:
    retrieval = Retrieval(
        source_run_id=run.id,
        url=result.url,  # type: ignore[attr-defined]
        canonical_url=result.canonical_url,  # type: ignore[attr-defined]
        status=status,
        status_code=result.status_code,  # type: ignore[attr-defined]
        content_hash=result.content_hash,  # type: ignore[attr-defined]
        headers=result.headers,  # type: ignore[attr-defined]
        error=result.error,  # type: ignore[attr-defined]
    )
    session.add(retrieval)


def _document_for(
    session: Session,
    source: Source,
    *,
    canonical_url: str,
    title: str | None,
    content_hash: str,
    content_type: str | None,
    size_bytes: int | None,
    published_at: str | None = None,
) -> Document | None:
    existing = session.execute(
        select(Document).where(
            Document.source_id == source.id, Document.content_hash == content_hash
        )
    ).scalar_one_or_none()
    if existing is not None:
        return None  # unchanged content; no duplicate document (AC-02)

    doc = Document(
        source_id=source.id,
        canonical_url=canonical_url,
        title=title,
        content_hash=content_hash,
        content_type=content_type,
        size_bytes=size_bytes,
        status=DocumentStatus.RETRIEVED,
        published_at=_parse_dt(published_at),
    )
    session.add(doc)
    session.flush()
    session.add(
        DocumentVersion(
            document_id=doc.id,
            version=1,
            storage_uri=f"documents/{doc.id}/v1",
            content_hash=content_hash,
        )
    )
    return doc


def _hash(text: str) -> str:
    import hashlib

    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    from email.utils import parsedate_to_datetime

    try:
        return parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
