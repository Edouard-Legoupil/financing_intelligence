# Operations runbook

## Local startup

```bash
pip install -e ".[dev]"
make migrate      # or rely on init_db() for local SQLite
make seed
make run-api
```

## Database migrations

Migrations live in `migrations/` and are generated with Alembic:

```bash
DATABASE_URL=sqlite:///./data/app.db alembic upgrade head
alembic revision --autogenerate -m "describe change"
```

Production migrations must be backward compatible during rolling deployments or
use an explicit maintenance procedure (spec 17.3).

## Processing workers

The worker drains a single pending `ProcessingRun` for local development:

```bash
python apps/workers/main.py
```

In production, workers consume `document.ai_processing.requested` messages from
Azure Service Bus with at-least-once delivery and idempotent consumers. Dead
letters go to a dead-letter queue after exhausted retries.

## Recovery

- PostgreSQL: point-in-time restore.
- Blob Storage: versioning/immutability where approved.
- Restore procedure: restore PostgreSQL, re-run downstream analytics export,
  verify `/health/ready` and search indexes, then resume workers.

Targets (require owner approval): availability 99.5% monthly, RTO 4 hours,
RPO 1 hour.

## Observability

Structured JSON logs with `correlation_id`. Required dashboards and alerts
(spec 15.6):

- Source success/failure rate
- Retrieval latency and blocked sources
- Queue depth and oldest-message age
- Processing throughput and failure rate by stage
- Model latency, token usage, schema failures, cost
- Review queue age and volume
- API latency, errors, availability
- Alert and digest delivery failures
