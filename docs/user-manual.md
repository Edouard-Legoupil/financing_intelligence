# UNHCR Refugee Financing Intelligence Platform — User Manual

This manual explains how to install, run, and use the platform end to end. It
covers the web application, the API, the background processing worker, and the
MCP adapter.

The platform is an evidence-first intelligence system that discovers,
structures, validates, and distributes public information about humanitarian
and refugee financing. It monitors approved sources, extracts normalized
financing facts with exact evidence, detects duplicates, supports human review,
and delivers searchable records, alerts, and analyst-reviewed digests.

---

## 1. How the platform works

The data flows through a fixed pipeline:

```text
Sources ──retrieve──▶ Documents ──AI pipeline──▶ Funding events ──review──▶ Published
                                                      │
                                                      ├──▶ Duplicates (link/reject)
                                                      └──▶ Alerts (match + deliver)
Published events ──▶ Search / Dashboard / Digests
```

1. **Sources** are the approved websites or feeds to monitor. Each source has a
   connector type (HTML, RSS, Atom, PDF, press release) and a trust tier.
2. **Documents** are immutable snapshots of retrieved content, identified by a
   content hash so unchanged content is never ingested twice.
3. **The AI pipeline** classifies relevance, extracts structured financing
   facts, validates them against controlled vocabularies, and computes a
   confidence score. Deterministic validation runs before anything is stored.
4. **Funding events** are the structured facts (donor, recipient, amount,
   currency, geography, crisis, sector, modality, evidence spans). They enter a
   review state machine before publication.
5. **Analysts review and publish** events. Every decision is recorded in an
   audit trail, in the same transaction as the state change.
6. Published events feed **search**, **alerts**, and **digests**.

Authorization is enforced by the backend on every request; the frontend only
hides controls that the current role cannot use.

---

## 2. Prerequisites

- **Python 3.10 or newer** (runtime and API).
- **Node.js 18+ and npm** (builds the web frontend).
- `make` (recommended) — all convenience commands are Makefile targets.
- For local development, nothing else is required: SQLite and a deterministic
  offline AI provider are the defaults.

Production deployments add Azure resources (PostgreSQL Flexible Server, Entra
ID, Azure OpenAI, Service Bus, Blob Storage, Fabric). Those are deployment
concerns configured through environment variables — see
[`docs/product/open-decisions.md`](product/open-decisions.md) and
[`docs/operations/runbook.md`](operations/runbook.md).

---

## 3. Installation

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install the backend and development tools
pip install -e ".[dev]"

# 3. (optional but recommended) install the frontend dependencies
make web-install
```

`make web-install` runs `npm --prefix apps/web install`. `make run-api` runs it
automatically, so this step is only needed if you prefer to prepare it up
front.

---

## 4. First run

```bash
# Create fixtures and process a sample document end to end
make seed

# Build the UI and start the API server
make run-api
```

Then open:

- **Web application:** <http://localhost:8000/>
- **OpenAPI documentation:** <http://localhost:8000/docs>
- **Health check:** <http://localhost:8000/api/v1/health/ready>

`make seed` creates two example sources, four donors, four geographies, and a
sample announcement, then processes it into at least one funding event you can
review.

---

## 5. Running the components

| Command | What it does |
| --- | --- |
| `make seed` | Seed local data and process a fixture document end to end |
| `make run-api` | Build the frontend, then run the FastAPI server (serves the UI at `/`) |
| `make run-worker` | Run one pending document-processing job (`apps/workers/main.py`) |
| `make run-mcp` | Run the standalone MCP adapter on port 8001 |
| `make migrate` | Apply Alembic migrations (or rely on `init_db()` for local SQLite) |
| `make test` | Run the test suite |
| `make lint` | Run ruff |
| `make typecheck` | Run mypy |
| `make openapi` | Regenerate the committed `data/openapi.json` artifact |

The API serves the compiled frontend from `/` when
`apps/web/dist/index.html` exists. `make run-api` builds it automatically; if
the build is missing, the API still starts and serves only the API.

### Hot-reloading frontend (optional)

For frontend-only development you can run Vite directly:

```bash
cd apps/web && npm run dev
```

Vite proxies `/api` and `/mcp` to `http://localhost:8000`, so the backend must
already be running (`make run-api`). Open <http://localhost:5173/>.

---

## 6. Configuration

All settings are environment variables. See [`.env.example`](../.env.example)
for the full annotated list. The most important values:

- `DATABASE_URL` — SQLite for local (`sqlite:///./data/financing_intelligence.db`);
  PostgreSQL for deployed environments.
- `AUTH_MODE` — `dev` (local header-based identity) or `azure` (Entra ID OIDC).
- `AI_PROVIDER` — `fake` (offline, deterministic) or `azure_openai`.
- `FEATURE_AUTO_PUBLISH` — `true` allows eligible events to publish without
  manual approval; `false` (default) requires analyst review.
- `FEATURE_APPEAL_OR_REQUEST` — enables the `appeal_or_request` event type.
- `ALERT_CHANNELS` — comma-separated delivery channels (default `email,teams`).
- `DUPLICATE_AUTO_LINK_THRESHOLD` (0.98) and `DUPLICATE_REVIEW_THRESHOLD` (0.80).
- `ENTITY_AUTO_MATCH_THRESHOLD` (0.95) and `ENTITY_REVIEW_THRESHOLD` (0.85).
- `CONFIDENCE_HIGH` (0.85) and `CONFIDENCE_MEDIUM` (0.65).

Copy `.env.example` to `.env` to override local defaults.

---

## 7. Roles and permissions

In local `dev` mode, identity comes from the `X-Test-User` and `X-Test-Roles`
request headers. The web UI has a role switcher in the top-right header that
persists the selected role and reloads the application.

The five roles are `viewer`, `analyst`, `source_admin`, `platform_admin`, and
`auditor`. Higher roles inherit lower capabilities:

| Capability | Viewer | Analyst | Source admin | Platform admin | Auditor |
| --- | :---: | :---: | :---: | :---: | :---: |
| View published events | ✓ | ✓ | ✓ | ✓ | ✓ |
| Manage personal alert subscriptions | ✓ | ✓ | ✓ | ✓ | — |
| Review, edit, and publish events | — | ✓ | — | ✓ | — |
| Resolve duplicate candidates | — | ✓ | — | ✓ | — |
| Manage entities/taxonomies | — | ✓ | — | ✓ | — |
| Configure sources and trigger runs | — | — | ✓ | ✓ | — |
| View audit log | — | limited | limited | ✓ | ✓ |

For `curl`, assume a role with headers:

```bash
curl -s http://localhost:8000/api/v1/funding-events \
  -H 'X-Test-User: analyst@example.com' \
  -H 'X-Test-Roles: analyst'
```

In production these headers are ignored and an Entra ID bearer token is
required instead.

---

## 8. Core concepts and vocabulary

### Objects

- **Source** — an approved website/feed with a connector type, trust tier, and
  schedule.
- **Document** — immutable retrieved content with a content hash and version.
- **Processing run** — a unit of AI pipeline work for one document.
- **Funding event** — normalized financing fact (who, what, how much, where,
  when, modality, sectors) with evidence spans and confidence.
- **Evidence span** — an exact quote plus document/page/offsets that proves a
  field was extracted from the source text.
- **Duplicate candidate** — a proposed match between two events with a
  transparent score and features.
- **Alert subscription** — a saved filter plus delivery channels.
- **Digest** — an analyst-reviewed narrative with event and evidence citations.

### Review states

An event moves through one of these states:

- `proposed` — initial candidate.
- `needs_review` — extracted but not yet accepted.
- `approved` — accepted but not yet published.
- `published` — visible to viewers.
- `rejected` — declined; can be sent back for reprocessing.
- `superseded` — merged into another (canonical) event.
- `withdrawn` — removed from publication.

### Review actions by state

| State | Available actions |
| --- | --- |
| `proposed` | approve, reject, edit, request reprocessing, withdraw |
| `needs_review` | approve, reject, edit, merge, split, request reprocessing, withdraw |
| `approved` | approve, reject, withdraw |
| `published` | edit, withdraw |
| `rejected` | request reprocessing |
| `superseded` / `withdrawn` | none (terminal) |

Actions that require a reason (recorded in the audit trail): `reject`, `merge`,
`withdraw`, `edit`, and `undo_merge`. The reference UI exposes
approve/reject/edit/merge/request-reprocessing/withdraw; `split` and
`undo_merge` are available through the API.

### Other vocabularies

- **Lifecycle status** (`status`): `announced`, `pledged`, `committed`,
  `allocated`, `contributed`, `disbursed`, `received`, `cancelled`, `revised`,
  `unknown`.
- **Event type**: `new_funding`, `funding_update`, `funding_correction`,
  `funding_cancellation`, `multi_donor_package`, `appeal_or_request`, `other`.
- **Confidence label**: `high` (≥ 0.85), `medium` (≥ 0.65), `low` (below).
- **Document status**: `retrieved`, `text_extracted`, `processed`, `failed`,
  `rejected`.
- **Digest status**: `draft`, `approved`, `published`.
- **Duplicate status**: `proposed`, `linked`, `rejected`.

---

## 9. Using the web UI

The top navigation adapts to your role. The pages are:

### Dashboard

A landing overview with counters (total events, published, awaiting review,
sources, digests) and previews of recently updated events, the review queue,
and the latest digests.

### Events

Search and filter all funding events. Filters include free text, donor,
event type, lifecycle status, review state, currency, and minimum confidence.
The list uses cursor pagination ("Load more").

### Event detail

Shows everything extracted for one event: key facts, parties (donors,
recipients, implementing partners), geographies, crises, sectors, evidence
spans, and version history. Analysts see the review action bar here.

### Review queue

Lists events in `proposed` or `needs_review` state. Approve directly, or reject
with a required reason. Open an event for the full set of actions.

### Duplicates

Lists proposed duplicate pairs with their score. "Link" marks one event as the
canonical record and supersedes the other (both records and their evidence are
preserved); "Reject" closes the candidate.

### Alerts

Manage your own subscriptions: create, pause/resume, test, and delete. Filters
include donor, sector, geography, crisis, event type, status, minimum amount,
and minimum confidence. Delivery channels are email and/or Microsoft Teams.

### Digests

List existing digests and generate a draft for a date range. Open a digest to
read its content, see cited events, and — as an analyst — approve and publish
it.

### Sources

List registered sources with trust tier, connector type, schedule, and
retrieval health (last success/failure, consecutive failures). Source admins
can add sources, test them, trigger a run, and pause/resume them.

### Documents

List retrieved documents with status, language, content type, size, and source.
View the extracted text, and (as analyst/source admin) reprocess a document
through the AI pipeline.

### Entities

Reference vocabularies for entity resolution: donors (with aliases),
geographies, crises, and sectors. Analysts can add donors, geographies, and
crises; sectors are read-only taxonomies.

---

## 10. Common workflows

### 10.1 First-time setup

```bash
make seed && make run-api
```

Open <http://localhost:8000/> and switch the role to **analyst** to see the
review queue populated with the sample event.

### 10.2 Add and run a source

1. Switch to a role that can configure sources (`source_admin` or
   `platform_admin`).
2. Go to **Sources → Add source**.
3. Enter a name, base URL, connector type (e.g. `rss`), trust tier, and
   optionally a schedule, language hints, rate limit, and terms notes.
4. Click **Test** to validate retrieval.
5. Click **Run** to ingest the source now. New content appears in **Documents**.

Retrieval is idempotent: unchanged content is not stored twice.

### 10.3 Process documents with the AI pipeline

Source runs retrieve documents but do not process them. To run the AI pipeline:

1. In **Documents**, click **Reprocess** on a retrieved document (this queues a
   processing run).
2. Run the worker:

   ```bash
   make run-worker
   ```

   The local worker drains one pending processing run per invocation. Repeat
   for each queued document, or invoke it in a loop/scheduler in production.

3. The pipeline classifies relevance, extracts and validates facts, creates
   funding events, and generates duplicate candidates. Non-relevant documents
   are marked `rejected`; others become `processed`.

### 10.4 Review and publish a candidate

1. Switch to an analyst role and open **Review**.
2. Open a candidate to inspect its evidence spans and confidence.
3. **Approve** to publish it, or **Reject** with a reason. Use **Request
   reprocessing** to send a rejected candidate back through the pipeline.

With `FEATURE_AUTO_PUBLISH=true`, only high-trust, high-confidence, valid
events are auto-published; everything else still requires review.

### 10.5 Correct an event

From an event's detail page, click **Edit**, change the title, amount,
currency, status, or event type, and provide a reason. The change bumps the
event version, stores a snapshot, and records an audit entry.

### 10.6 Resolve a duplicate

1. Open **Duplicates**.
2. For a proposed pair, click **Link** to mark the higher-confidence event as
   canonical (the other becomes `superseded`), or **Reject** if it is a false
   match.

### 10.7 Search and filter events

Use **Events** with any combination of filters. For example, search for
`education`, set currency `EUR`, review state `published`, and minimum
confidence `≥ 65%`.

### 10.8 Create an alert subscription

1. Open **Alerts → New subscription**.
2. Name it, choose a frequency (`immediate` or `daily_summary`), and select
   channels.
3. Optionally add filters (donor, sector, geography, crisis, event type,
   status, minimum amount, minimum confidence).
4. Click **Test** to see how many published events match before relying on it.

Deliveries are idempotent: each subscription/event/version/channel combination
is delivered at most once.

### 10.9 Generate, approve, and publish a digest

1. Open **Digests → New digest** and choose a title, date range, and audience.
2. The platform generates a deterministic draft with event and evidence
   citations.
3. Review the content, then **Approve**.
4. **Publish** the approved digest.

### 10.10 Manage entities and aliases

Open **Entities** to add donors (with comma-separated aliases), geographies
(code + code system), and crises. Aliases improve entity resolution and reduce
false duplicates.

---

## 11. Using the API directly

The base path is `/api/v1`. Responses are JSON; errors use RFC 7807 problem
details. High-volume endpoints use cursor pagination, and
`Idempotency-Key` is supported on event creation and review actions.

Examples:

```bash
# Health
curl -s http://localhost:8000/api/v1/health/ready

# List published events as a viewer
curl -s 'http://localhost:8000/api/v1/funding-events?review_state=published&limit=5' \
  -H 'X-Test-Roles: viewer'

# Review queue as an analyst
curl -s http://localhost:8000/api/v1/review-queue \
  -H 'X-Test-Roles: analyst'

# Approve an event
curl -s -X POST http://localhost:8000/api/v1/funding-events/<event-id>/review-actions \
  -H 'X-Test-Roles: analyst' \
  -H 'Content-Type: application/json' \
  -d '{"action": "approve"}'

# Create a digest draft
curl -s -X POST http://localhost:8000/api/v1/digests \
  -H 'X-Test-Roles: analyst' \
  -H 'Content-Type: application/json' \
  -d '{"title": "Weekly roundup", "dateFrom": "2026-08-01", "dateTo": "2026-08-31"}'
```

See [docs/api/overview.md](api/overview.md) for the endpoint groups and the
live `/docs` page for the complete contract.

---

## 12. MCP adapter

The platform exposes an authenticated MCP (Model Context Protocol) tool surface
with these tools:

- `search_funding_events`
- `get_funding_event`
- `search_donors`
- `get_evidence`
- `generate_digest_draft`

The adapter is mounted inside the API at `/mcp` (JSON-RPC endpoint `/mcp/rpc`),
so it is available whenever `make run-api` is running. To run it as a separate
process instead:

```bash
make run-mcp   # serves the same surface on port 8001
```

---

## 13. Troubleshooting

**The UI shows a blank page or 404.**
Run `make web-build` to ensure `apps/web/dist` exists, then restart the API. If
`npm install` fails, confirm Node.js and npm are installed and available on
`PATH`.

**A page reports a service error or 403.**
Check the role switcher in the header. Endpoints are role-gated by the backend;
a `viewer` cannot open the review queue, for example.

**The worker prints "No pending processing runs."**
Reprocess a document (Documents → Reprocess) or run `make seed`, then run the
worker again.

**A source run fails.**
Check the source's base URL and connector type, then use **Test**. Status codes
`403`, `404`, `410`, and `429` are recorded as `blocked`.

**Duplicate or confidence behavior seems off.**
Adjust the thresholds in configuration (see Section 6) and re-run the affected
documents.

**Port 8000 is already in use.**
Stop the existing server or run `uvicorn` on another port; remember to update
the Vite proxy target in `apps/web/vite.config.ts` only if you are using the
separate Vite dev server.

---

## 14. Related documentation

- [`docs/api/overview.md`](api/overview.md) — API guidance, roles, endpoints.
- [`docs/operations/runbook.md`](operations/runbook.md) — operational runbook,
  migrations, recovery, observability.
- [`docs/product/open-decisions.md`](product/open-decisions.md) — open product
  and deployment decisions.
- [`docs/adr/`](adr/) — architecture decision records.
- [`spec.md`](../spec.md) — the product specification and acceptance criteria.
- [`.env.example`](../.env.example) — full configuration reference.
