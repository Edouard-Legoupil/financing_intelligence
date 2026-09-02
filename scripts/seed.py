"""Seed local development data and process a fixture document end-to-end."""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from sqlalchemy import select

from financing_intelligence.db.models import (
    Document,
    ProcessingRun,
    Source,
)
from financing_intelligence.db.session import init_db, new_session
from financing_intelligence.domain.enums import (
    ConnectorType,
    DocumentStatus,
    ProcessingStatus,
    SourceTrustTier,
)
from financing_intelligence.services.entities import get_or_create_donor, get_or_create_geography
from financing_intelligence.services.storage import save_document_text
from financing_intelligence.workers.pipeline_worker import process_document


def main() -> None:
    init_db()
    session = new_session()
    try:
        _seed(session)
        session.commit()
    finally:
        session.close()


def _seed(session) -> None:
    if session.execute(select(Source)).scalars().first() is None:
        session.add(
            Source(
                name="European Commission - Press Corner",
                base_url="https://ec.europa.eu/commission/presscorner/home/en",
                connector_type=ConnectorType.HTML,
                schedule="0 */6 * * *",
                trust_tier=SourceTrustTier.PRIMARY_AUTHORITATIVE,
                language_hints=["en"],
                active=True,
            )
        )
        session.add(
            Source(
                name="ReliefWeb Updates",
                base_url="https://reliefweb.int/updates/rss.xml",
                connector_type=ConnectorType.RSS,
                schedule="0 */2 * * *",
                trust_tier=SourceTrustTier.INSTITUTIONAL_SECONDARY,
                language_hints=["en"],
                active=True,
            )
        )
        session.flush()

    for name in ["European Union", "Germany", "Sweden", "Norway"]:
        get_or_create_donor(session, name)
    for code, name in [("MLI", "Mali"), ("BFA", "Burkina Faso"), ("NER", "Niger"), ("TCD", "Chad")]:
        get_or_create_geography(session, code, "ISO3166-1", name)

    source = (
        session.execute(select(Source).where(Source.connector_type == ConnectorType.HTML))
        .scalars()
        .first()
    )

    fixture = Path(__file__).resolve().parents[1] / "data/fixtures/sample_announcement.txt"
    text = fixture.read_text(encoding="utf-8")
    import hashlib

    content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()

    existing = session.execute(
        select(Document).where(Document.content_hash == content_hash)
    ).scalar_one_or_none()
    if existing is None:
        doc = Document(
            source_id=source.id,
            canonical_url="https://ec.europa.eu/commission/presscorner/detail/en/example-2026",
            title="European Union commits EUR 25 million for education in the Sahel",
            language="en",
            content_hash=content_hash,
            content_type="text/plain",
            size_bytes=len(text.encode("utf-8")),
            status=DocumentStatus.RETRIEVED,
        )
        session.add(doc)
        session.flush()
        save_document_text(doc.id, text)
        run = ProcessingRun(
            document_id=doc.id,
            status=ProcessingStatus.PENDING,
            pipeline_version="1.0",
        )
        session.add(run)
        session.flush()
        process_document(session, run.id)
        print(f"Created document {doc.id} and processed into events.")
    else:
        print("Fixture already seeded.")


if __name__ == "__main__":
    main()
