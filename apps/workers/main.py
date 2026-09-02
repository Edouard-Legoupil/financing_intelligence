"""Processing worker entrypoint (spec 10.3).

For local development this drains one processing run; in production it is
replaced by an Azure Service Bus consumer (or durable-function trigger) that
dispatches `document.ai_processing.requested` messages idempotently.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[2] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from financing_intelligence.db.session import init_db, new_session  # noqa: E402
from financing_intelligence.workers.pipeline_worker import process_document  # noqa: E402


def main() -> None:
    init_db()
    session = new_session()
    try:
        from sqlalchemy import select

        from financing_intelligence.db.models import ProcessingRun
        from financing_intelligence.domain.enums import ProcessingStatus

        run = (
            session.execute(
                select(ProcessingRun)
                .where(ProcessingRun.status == ProcessingStatus.PENDING)
                .order_by(ProcessingRun.created_at)
            )
            .scalars()
            .first()
        )
        if run is None:
            print("No pending processing runs.")
            return
        process_document(session, run.id)
        session.commit()
        print(f"Processed run {run.id}")
    finally:
        session.close()


if __name__ == "__main__":
    main()
