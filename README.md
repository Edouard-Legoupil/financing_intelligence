# UNHCR Refugee Financing Intelligence Platform

An evidence-first intelligence system for discovering, structuring, validating,
and distributing public information about humanitarian and refugee financing.

This repository implements the revised MVP described in
[`spec.md`](./spec.md): an AI-assisted pipeline that monitors approved sources,
extracts normalized financing facts with exact evidence, detects duplicates,
supports human validation, and delivers searchable records, alerts, and
analyst-reviewed digests.

> **Status:** runnable MVP reference implementation. Model access, delivery
> channels, and cloud resources are configured behind interfaces; production
> wiring to Azure OpenAI, Entra ID, Service Bus, Blob Storage, and Fabric is a
> deployment concern, not a code concern. See
> [docs/product/open-decisions.md](docs/product/open-decisions.md).

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Zero-config local run (SQLite + deterministic offline AI provider)
make seed        # create fixtures and process a sample document end-to-end
make test        # run the suite
make run-api     # build the UI, then serve it at http://localhost:8000/
```

The FastAPI server serves the built React frontend from `/` (the build step
runs automatically via `make run-api` and requires Node.js + npm). The API
remains available at `/api/v1`, with OpenAPI at `/docs` and `/openapi.json`.
Auth defaults to `dev` mode: pass `X-Test-User` and `X-Test-Roles` headers to
assume a role.

```bash
curl -s http://localhost:8000/api/v1/health/ready | python3 -m json.tool
curl -s http://localhost:8000/api/v1/funding-events \
  -H 'X-Test-Roles: viewer' | python3 -m json.tool
```

## Repository layout

```
apps/api          FastAPI entrypoint
apps/workers      asynchronous processing worker entrypoint
apps/mcp-server   standalone MCP adapter entrypoint
apps/web          React + Vite frontend (built into apps/web/dist and served by the API)
src/financing_intelligence/
  api/            FastAPI app, auth/RBAC, routers
  domain/         enums, taxonomies, validation, confidence, entity/dedup rules
  contracts/      versioned Pydantic/JSON data contracts
  connectors/     source connector SDK + HTML/RSS/PDF implementations
  ai/             pipeline stages + offline and Azure OpenAI providers
  services/       provenance, review, alerts, digests, entity/storage services
  db/             SQLAlchemy models + sessions
  observability/  structured logging + correlation ids
  mcp/            MCP tool adapter
  workers/        idempotent pipeline consumer
migrations/       Alembic migrations
data/             fixtures and versioned taxonomies
infra/            Azure infrastructure as code (Bicep)
docs/             ADRs, API guidance, operations, product
tests/            unit and integration tests
```

## Documentation

- **[User manual](docs/user-manual.md)** — end-to-end setup, usage, roles, and workflows.
- [API guidance](docs/api/overview.md) — endpoints, authentication, and role matrix.
- [Operations runbook](docs/operations/runbook.md) — migrations, workers, recovery, observability.
- [Product decisions](docs/product/open-decisions.md) — open product and deployment choices.
- [Architecture decision records](docs/adr/) — design rationale.

## What is implemented

- **Source management**: CRUD, trust tiers, connector registry, idempotent
  retrieval with backoff/jitter, unchanged-content detection (AC-02).
- **Document ingestion**: immutable IDs, content hashes, versions, reprocessing.
- **AI pipeline**: deterministic stage sequence (spec 8.1), relevance
  classification, structured extraction, deterministic validation, confidence
  aggregation. A `fake` provider runs offline; `azure_openai` is the production
  provider.
- **Evidence model**: exact offsets and quotes validated against stored text
  (AC-06), field-level spans.
- **Entity resolution & dedup**: controlled donors/recipients/crises/
  geographies/sectors with aliases; transparent duplicate scoring.
- **Review & publication**: enforced state machine, versioned snapshots,
  audit trail in the same transaction, analyst corrections (AC-07), RBAC
  enforced by the backend (AC-09).
- **Search**: keyword + faceted listing with cursor pagination.
- **Alerts**: subscription CRUD, matching, idempotent delivery (AC-08).
- **Digests**: deterministic draft generation with event/evidence citations,
  approve-then-publish workflow.
- **MCP**: authenticated tools (`search_funding_events`, `get_funding_event`,
  `search_donors`, `get_evidence`, `generate_digest_draft`).
- **Tests**: unit and integration coverage including acceptance scenarios.

## Configuration

All settings are environment variables (see [`.env.example`](.env.example)).
Notable values:

- `DATABASE_URL` — SQLite for local; PostgreSQL for deployed environments.
- `AUTH_MODE` — `dev` (local) or `azure` (Entra ID).
- `AI_PROVIDER` — `fake` (offline) or `azure_openai`.
- `FEATURE_AUTO_PUBLISH` — policy gate for auto-publication.
- Confidence/threshold knobs for entities, duplicates, and confidence labels.

## Testing

```bash
make test
```

The suite covers success, failure, authorization, idempotency, and retry
behavior per spec 19.12, including the acceptance scenarios AC-02, AC-04,
AC-06, AC-07, AC-08, and AC-09.

## Security notes

- Retrieved documents are treated as untrusted input (spec 8.6).
- Model output is validated before persistence and can never write directly to
  published tables without policy checks.
- RBAC is enforced in backend dependencies, not the frontend.
- Audit records are written atomically with state changes and never contain
  credentials or full authorization headers.
- Production secrets belong in Azure Key Vault; the code only reads environment
  configuration.
