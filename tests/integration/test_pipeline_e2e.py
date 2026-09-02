"""End-to-end pipeline tests: document -> event -> evidence (AC-01, AC-03)."""

from __future__ import annotations

import hashlib

from sqlalchemy import select

from financing_intelligence.db.models import (
    Document,
    EvidenceSpan,
    FundingEvent,
    ProcessingRun,
    Source,
)
from financing_intelligence.db.session import new_session
from financing_intelligence.domain.enums import (
    ConnectorType,
    DocumentStatus,
    ProcessingStatus,
    SourceTrustTier,
)
from financing_intelligence.services.storage import save_document_text
from financing_intelligence.workers.pipeline_worker import process_document

ANNOUNCEMENT = (
    "The European Union committed EUR 25 million for education on 2026-08-28. "
    "The funding will support refugee and host-community children across the Sahel."
)


def _seed_document(session, text: str) -> tuple[str, str]:
    source = Source(
        name="EC Press Corner",
        base_url="https://ec.europa.eu/",
        connector_type=ConnectorType.HTML,
        trust_tier=SourceTrustTier.PRIMARY_AUTHORITATIVE,
        active=True,
    )
    session.add(source)
    session.flush()

    doc = Document(
        source_id=source.id,
        canonical_url="https://ec.europa.eu/example",
        title="EU commits funding",
        language="en",
        content_hash=hashlib.sha256(text.encode()).hexdigest(),
        content_type="text/plain",
        size_bytes=len(text.encode()),
        status=DocumentStatus.RETRIEVED,
    )
    session.add(doc)
    session.flush()
    save_document_text(doc.id, text)

    run = ProcessingRun(document_id=doc.id, status=ProcessingStatus.PENDING, pipeline_version="1.0")
    session.add(run)
    session.flush()
    return doc.id, run.id


def test_document_produces_event_with_evidence(client):
    session = new_session()
    try:
        doc_id, run_id = _seed_document(session, ANNOUNCEMENT)
        session.commit()

        process_document(session, run_id)
        session.commit()

        event = session.execute(select(FundingEvent)).scalars().one()
        assert event.amount_value == 25_000_000
        assert event.currency == "EUR"
        assert event.review_state == "needs_review"

        spans = (
            session.execute(select(EvidenceSpan).where(EvidenceSpan.funding_event_id == event.id))
            .scalars()
            .all()
        )
        assert len(spans) >= 1
        assert all(s.document_id == doc_id for s in spans)

        doc = session.get(Document, doc_id)
        assert doc.status == DocumentStatus.PROCESSED
    finally:
        session.close()


def test_processing_is_idempotent(client):
    session = new_session()
    try:
        _, run_id = _seed_document(session, ANNOUNCEMENT)
        session.commit()

        process_document(session, run_id)
        session.commit()
        process_document(session, run_id)  # replay
        session.commit()

        events = session.execute(select(FundingEvent)).scalars().all()
        assert len(events) == 1
    finally:
        session.close()


def test_document_dedup_prevents_duplicate_rows(client):
    """AC-02: identical content hash does not create a second document."""
    from financing_intelligence.services.sources import _document_for

    session = new_session()
    try:
        source = Source(
            name="S",
            base_url="https://example.org",
            connector_type=ConnectorType.HTML,
            trust_tier=SourceTrustTier.MEDIA_SECONDARY,
            active=True,
        )
        session.add(source)
        session.flush()

        first = _document_for(
            session,
            source,
            canonical_url="https://example.org/a",
            title="t",
            content_hash="abc",
            content_type="text/html",
            size_bytes=10,
        )
        second = _document_for(
            session,
            source,
            canonical_url="https://example.org/a",
            title="t",
            content_hash="abc",
            content_type="text/html",
            size_bytes=10,
        )
        assert first is not None
        assert second is None
    finally:
        session.close()
