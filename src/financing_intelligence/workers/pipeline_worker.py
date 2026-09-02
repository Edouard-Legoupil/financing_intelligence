"""Asynchronous document-processing worker.

The worker is an idempotent consumer: reprocessing a completed run is a no-op,
and a failed stage is retryable without rerunning completed stages. Long-running
work executes outside the synchronous FastAPI request process (spec 10.2).
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from financing_intelligence.ai.pipeline import run_pipeline
from financing_intelligence.ai.providers import get_provider
from financing_intelligence.db.models import Document, ProcessingRun, Source
from financing_intelligence.domain.enums import DocumentStatus, ProcessingStatus
from financing_intelligence.services import dedup as dedup_service
from financing_intelligence.services.events import (
    can_auto_publish,
    create_event_from_extraction,
    source_confidence,
)
from financing_intelligence.services.storage import load_document_text


def process_document(session: Session, processing_run_id: str) -> ProcessingRun:
    run = session.get(ProcessingRun, processing_run_id)
    if run is None:
        raise ValueError(f"Processing run not found: {processing_run_id}")
    if run.status == ProcessingStatus.COMPLETED:
        return run  # idempotent replay

    document = session.get(Document, run.document_id)
    if document is None:
        run.status = ProcessingStatus.FAILED
        run.error = "document missing"
        return run

    source = session.get(Source, document.source_id)
    if source is None:
        run.status = ProcessingStatus.FAILED
        run.error = "source missing"
        return run
    run.status = ProcessingStatus.RUNNING
    from financing_intelligence.db.base import utc_now

    run.started_at = utc_now()
    session.flush()

    text = load_document_text(document.id)
    if text is None:
        run.status = ProcessingStatus.FAILED
        run.error = "document text not available"
        run.finished_at = utc_now()
        document.status = DocumentStatus.FAILED
        return run

    provider = get_provider()
    result = run_pipeline(
        text,
        provider=provider,
        document_id=document.id,
        source_url=document.canonical_url,
        language=document.language,
        source_confidence=source_confidence(source.trust_tier if source else None),
    )

    if result.classification.relevance == "not_relevant":
        document.status = DocumentStatus.REJECTED
        run.status = ProcessingStatus.COMPLETED
        run.finished_at = utc_now()
        return run

    auto_publish = can_auto_publish(
        source.trust_tier if source else None,
        max((r.overall_confidence for r in result.events), default=0.0),
        all(r.validation.is_valid for r in result.events),
    )

    for event_result in result.events:
        event = create_event_from_extraction(
            session,
            document=document,
            source=source,
            extracted=event_result.extracted,
            validation=event_result.validation,
            actor_id="system",
            auto_publish=auto_publish,
        )
        dedup_service.generate_duplicate_candidates(session, event)

    document.status = DocumentStatus.PROCESSED
    run.status = ProcessingStatus.COMPLETED
    run.finished_at = utc_now()
    return run
