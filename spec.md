# UNHCR Refugee Financing Intelligence Platform

## Implementation-Ready Product and Technical Specification

**Document status:** Revised MVP specification  
**Version:** 1.0  
**Primary audience:** Product owner, solution architect, engineering team, data team, AI engineering team, security reviewers, and coding agents  
**Target platform:** Microsoft Azure and Microsoft Fabric  

---

## 1. Purpose

The Refugee Financing Intelligence Platform is an AI-assisted intelligence system for discovering, structuring, validating, and distributing public information about humanitarian and refugee financing.

The platform continuously monitors approved external sources, identifies financing announcements, extracts normalized facts with supporting evidence, detects duplicates, supports human validation, and delivers searchable records, alerts, dashboards, and recurring intelligence digests.

Funding intelligence is the first use case. The architecture must remain modular so that future UNHCR and DER intelligence use cases can reuse the ingestion, evidence, entity resolution, review, search, alerting, and reporting capabilities.

### 1.1 Problem statement

Relevant financing information is distributed across donor websites, ReliefWeb, UN agency publications, PDF documents, RSS feeds, and news reporting. The same announcement may be republished in different languages and formats. Important fields are often incomplete, implicit, or inconsistent. This results in:

- Delayed awareness of funding announcements
- Duplicate or contradictory records
- High manual monitoring and verification effort
- Limited traceability from analysis back to primary evidence
- No consistently structured history for donor, crisis, country, and sector analysis
- Difficulty distinguishing pledges, commitments, contributions, allocations, and disbursements

### 1.2 Product vision

Create a trusted, evidence-first financing intelligence platform in which every material fact can be traced to source content and every AI-generated conclusion is clearly identified, scored, and reviewable.

### 1.3 Product principles

1. **Evidence before inference:** every extracted fact must reference exact source evidence.
2. **Human accountability:** AI proposes records; authorized users approve consequential changes.
3. **Primary-source preference:** authoritative donor and UN sources outrank secondary reporting.
4. **No silent merging:** duplicate records preserve source lineage and merge history.
5. **Explicit uncertainty:** confidence is field-level as well as record-level.
6. **Multilingual by design:** preserve original text while normalizing structured values.
7. **Secure by default:** least privilege, managed identities, encrypted storage, and auditable actions.
8. **Modular implementation:** connectors, extractors, classifiers, and delivery channels are replaceable.

---

## 2. Business Outcomes and Success Measures

### 2.1 Business objectives

#### BO-1: Improve donor intelligence

The platform should help users answer:

- What are donors funding?
- Which donor priorities are emerging?
- Which sectors and financing modalities are receiving attention?
- Which crises, countries, and regions are gaining or losing support?

#### BO-2: Improve opportunity awareness

The platform should help users identify:

- New, updated, and corrected funding announcements
- Calls for proposals and appeals when configured as supported event types
- Countries, crises, and sectors attracting increased donor attention
- Announcements requiring follow-up or clarification

#### BO-3: Improve executive situational awareness

The platform should show:

- Changes in donor activity over time
- Crises gaining or losing funding visibility
- Differences between announcement volume and announced value
- Potential financing risks, with transparent signal definitions

#### BO-4: Establish reusable intelligence infrastructure

Reusable capabilities include source monitoring, document capture, AI extraction, entity resolution, evidence management, human review, alerts, search, and digest generation.

### 2.2 MVP success metrics

The MVP is considered successful when it meets the following targets on an agreed evaluation set:

| Metric | MVP target | Measurement |
|---|---:|---|
| Source retrieval success | >= 95% | Successful scheduled fetches excluding valid 4xx blocks and planned downtime |
| Document processing completion | >= 90% | Retrieved documents reaching a terminal processed or rejected state |
| Funding-event precision | >= 90% | Human-confirmed events divided by all proposed events |
| Funding-event recall | >= 80% | Confirmed detected events divided by known events in evaluation set |
| Amount and currency exact match | >= 90% | On human-validated events where amount is explicitly stated |
| Evidence coverage | 100% | Published events with at least one evidence span and one source document |
| Duplicate-detection precision | >= 90% | Correct duplicate suggestions divided by all duplicate suggestions |
| Alert latency | <= 4 hours | From successful source retrieval to alert eligibility for high-confidence events |
| Review traceability | 100% | Reviewed records retaining reviewer, timestamp, action, before, and after values |
| API availability | >= 99.5% | Monthly availability, excluding approved maintenance |

Targets must be validated during pilot and may be recalibrated by the product owner before production acceptance.

---

## 3. Users, Roles, and Permissions

### 3.1 Personas

- **Intelligence analyst:** reviews extracted events, resolves duplicates, searches evidence, and produces intelligence briefs.
- **Resource mobilization officer:** monitors donors, countries, crises, and sectors; subscribes to alerts.
- **Country or regional user:** monitors announcements relevant to an operation or region.
- **Executive viewer:** consumes dashboards and published digests without editing records.
- **Source administrator:** configures source connectors, schedules, and source trust levels.
- **Platform administrator:** manages users, taxonomies, feature flags, operational settings, and retention policies.
- **Auditor:** has read-only access to provenance, review history, and system activity.

### 3.2 Role-based access control

| Capability | Viewer | Analyst | Source Admin | Platform Admin | Auditor |
|---|---:|---:|---:|---:|---:|
| View published events and dashboards | Yes | Yes | Yes | Yes | Yes |
| Search evidence | Yes | Yes | Yes | Yes | Yes |
| Create and manage personal alerts | Yes | Yes | Yes | Yes | No |
| Review or edit proposed events | No | Yes | No | Yes | No |
| Resolve duplicate suggestions | No | Yes | No | Yes | No |
| Configure sources | No | No | Yes | Yes | No |
| Manage taxonomies and users | No | No | No | Yes | No |
| View immutable audit log | No | Limited | Limited | Yes | Yes |

Authentication must use Microsoft Entra ID. Authorization must be enforced by the backend, not only in the frontend.

---

## 4. Scope

### 4.1 MVP in scope

#### Source monitoring

- Configurable connectors for HTML pages, RSS or Atom feeds, PDFs, press releases, and supported news pages
- Initial source groups:
  - Selected donor websites
  - ReliefWeb
  - Selected UN agency websites or feeds
  - GDELT-derived media indicators, subject to a separately configured ingestion contract
- Scheduled retrieval, manual re-fetch, retry with backoff, and connector health monitoring
- Respect for source terms, robots directives where applicable, rate limits, and approved allowlists

#### Document processing

- Store original bytes or immutable snapshots
- Compute content hashes
- Capture retrieval metadata and HTTP metadata
- Extract text from HTML and text-based PDFs
- Reject or route unsupported, encrypted, corrupted, or image-only files to a defined failure state
- Detect document language
- Preserve original text and a normalized processing representation

#### Funding-event extraction

Extract when explicitly available or strongly supported:

- Announcement date
- Effective date
- Donor
- Recipient or implementing partner
- Beneficiary country or geography
- Crisis or refugee situation
- Amount and original currency
- Normalized amount in USD, if a dated exchange rate is available
- Funding lifecycle status
- Funding modality
- Sector or sectors
- Event type
- Source URL and source identity
- Exact evidence spans
- Field-level confidence and record-level confidence

#### Quality and review

- Deterministic schema validation
- Entity normalization
- Duplicate candidate generation
- Human review queue
- Approve, reject, edit, merge, split, and request-reprocessing actions
- Complete audit trail and model-run provenance

#### Repository and delivery

- Searchable operational repository
- Full-text and faceted search
- Event detail with source and evidence traceability
- Donor, crisis, country, and sector views
- Configurable alerts
- Weekly digest generation with analyst approval
- Power BI semantic model or curated export for dashboards

### 4.2 Phase 1 non-goals

- Predictive donor forecasting
- Automated funding-gap recommendations presented as facts
- Fully autonomous publication without review controls
- Full graph database or advanced graph analytics
- OCR and general multimodal extraction for scanned documents
- Social-media monitoring
- Personalized recommender systems
- Automated donor outreach
- Processing of non-public or personal donor information
- Guarantee of exhaustive coverage of the open web

### 4.3 Future-ready, not MVP

Data contracts should allow later addition of OCR, calls for proposals, appeal tracking, richer media signals, knowledge graph projections, forecasting, and early-warning models. These features must not delay MVP delivery.

---

## 5. Core Domain Definitions

### 5.1 Funding event

A **funding event** is a source-supported statement indicating a financing action or change involving one or more donors, recipients, crises, geographies, sectors, or modalities.

A single document may describe multiple funding events. Multiple documents may provide evidence for the same event.

### 5.2 Funding lifecycle status

Use a controlled taxonomy. Do not collapse these terms into a generic funded state:

- `announced`: public statement without sufficient evidence of formal commitment
- `pledged`: stated intention to provide funds
- `committed`: formal commitment or signed allocation
- `allocated`: earmarked or assigned to a purpose or recipient
- `contributed`: funds recorded as provided, when the source uses this terminology
- `disbursed`: funds transferred or paid
- `received`: recipient confirms receipt
- `cancelled`: previously announced financing withdrawn
- `revised`: material change to amount, scope, timing, or status
- `unknown`: insufficient evidence to classify

Store the source wording separately from the normalized value.

### 5.3 Event type

MVP event types:

- `new_funding`
- `funding_update`
- `funding_correction`
- `funding_cancellation`
- `multi_donor_package`
- `appeal_or_request`, disabled by default unless enabled for a source group
- `other`

### 5.4 Source authority

Configurable source trust tiers:

1. `primary_authoritative`: donor, recipient, government, or UN primary publication
2. `institutional_secondary`: ReliefWeb or another approved institutional aggregator
3. `media_secondary`: established news publication
4. `signal_only`: GDELT or another discovery signal not sufficient by itself for publication

Trust tier contributes to source confidence but must not replace evidence quality assessment.

---

## 6. End-to-End Workflows

### 6.1 Scheduled ingestion workflow

1. Scheduler identifies due active sources.
2. Connector retrieves content using source-specific rate limits and credentials.
3. System records a retrieval attempt, status code, headers, timestamp, and error details.
4. Content hash and canonical URL are checked for unchanged or previously processed content.
5. New or changed content is stored in Blob Storage and a document record is created.
6. Text extraction and language detection run.
7. Funding relevance classification runs.
8. Relevant documents are passed to structured extraction.
9. Schema, evidence, currency, date, and entity validations run.
10. Duplicate candidates are generated.
11. The event is placed into an auto-publish, review-required, or rejected state according to policy.
12. Eligible events trigger subscriptions and become available to downstream analytics.

### 6.2 Human review workflow

1. Analyst opens a queue sorted by priority and uncertainty.
2. UI displays source content, highlighted evidence, extracted fields, validation warnings, and duplicate candidates.
3. Analyst approves, edits, rejects, merges, splits, or requests reprocessing.
4. Backend records the action, reason, field changes, user, and timestamp.
5. Approved records receive a published version.
6. Material post-publication changes generate a revision and may trigger correction notifications.

### 6.3 Alert workflow

1. A newly published or materially revised event is evaluated against active subscriptions.
2. Filters are applied by donor, geography, crisis, sector, event type, status, minimum amount, and confidence.
3. The system prevents repeated alerts for the same event version and user or channel.
4. Notifications contain a concise summary, confidence label, source names, and a deep link.
5. Delivery result and errors are recorded.

### 6.4 Weekly digest workflow

1. System selects published events in the reporting window.
2. Events are grouped and ranked using deterministic metrics.
3. AI drafts a narrative based only on selected records and cited evidence.
4. Analyst reviews and edits the draft.
5. Approved digest is versioned and distributed.
6. Recipients and delivery outcomes are recorded.

---

## 7. Functional Requirements

Requirement identifiers are stable and should be referenced in issues, tests, and pull requests.

### 7.1 Source management

- **FR-SRC-001:** Administrators can create, edit, disable, and test a source definition.
- **FR-SRC-002:** A source includes name, base URL, connector type, schedule, trust tier, language hints, rate limit, terms notes, and active status.
- **FR-SRC-003:** Secrets are stored in Azure Key Vault and referenced, never persisted in application configuration or logs.
- **FR-SRC-004:** The system records connector health, last success, last failure, consecutive failures, and documents discovered.
- **FR-SRC-005:** Connectors implement idempotent retrieval and retry with exponential backoff plus jitter.
- **FR-SRC-006:** Admins can manually trigger a source run without creating duplicate documents.

### 7.2 Document ingestion

- **FR-DOC-001:** Every retrieved artifact receives an immutable document ID and retrieval record.
- **FR-DOC-002:** Original content is stored in Blob Storage with checksum, content type, size, and retrieval timestamp.
- **FR-DOC-003:** Canonical URL, published date if available, title, language, and source are recorded.
- **FR-DOC-004:** Extraction errors use machine-readable error codes and human-readable details.
- **FR-DOC-005:** Reprocessing creates a new processing run without overwriting earlier outputs.
- **FR-DOC-006:** HTML snapshots remove executable content before analyst display.

### 7.3 Relevance and extraction

- **FR-EXT-001:** The classifier returns `relevant`, `not_relevant`, or `uncertain`, with confidence and rationale for review.
- **FR-EXT-002:** Extraction output must conform to a versioned JSON schema.
- **FR-EXT-003:** Every non-null extracted field includes one or more evidence span references when evidence exists in the source.
- **FR-EXT-004:** Exact source wording is retained for status, amount, donor, recipient, geography, crisis, and sector.
- **FR-EXT-005:** The system may produce multiple funding-event candidates from one document.
- **FR-EXT-006:** Dates are stored as ISO 8601 values plus precision: `day`, `month`, `year`, or `unknown`.
- **FR-EXT-007:** Monetary values use decimal types, never binary floating point.
- **FR-EXT-008:** If an amount is a range, store lower and upper bounds separately.
- **FR-EXT-009:** If a document states a package total and component amounts, preserve their relationship and avoid summing both in analytics.
- **FR-EXT-010:** Missing values remain null. The system must not fabricate values.

### 7.4 Entity resolution and classification

- **FR-ENT-001:** Donors, recipients, crises, geographies, and sectors reference controlled entity records.
- **FR-ENT-002:** Each entity can have multilingual aliases, source-specific names, and external identifiers.
- **FR-ENT-003:** Automatic entity matches above a configurable threshold may be accepted; lower-confidence matches enter review.
- **FR-ENT-004:** Analysts can create a new entity, link to an existing entity, or mark an entity mention unresolved.
- **FR-ENT-005:** UN M49 or ISO codes should be used for geography where applicable; the chosen code system must be stored explicitly.
- **FR-ENT-006:** Sector classification uses a versioned controlled taxonomy and supports multiple sectors with optional weights.

### 7.5 Deduplication

- **FR-DED-001:** Candidate generation uses canonical URLs, content hashes, normalized entities, amount and currency, date proximity, text similarity, and source relationships.
- **FR-DED-002:** Exact content duplicates may be linked automatically.
- **FR-DED-003:** Semantic duplicate suggestions must expose a score and matching features.
- **FR-DED-004:** Merging preserves all documents, evidence, extraction runs, and prior event identifiers.
- **FR-DED-005:** Analysts can undo a merge through a recorded corrective action.
- **FR-DED-006:** Analytics count the canonical event once unless a metric explicitly counts source coverage.

### 7.6 Review and publication

- **FR-REV-001:** Event states are `proposed`, `needs_review`, `approved`, `rejected`, `published`, `superseded`, and `withdrawn`.
- **FR-REV-002:** State transitions are enforced by the backend.
- **FR-REV-003:** Review queues can be filtered by source, confidence, language, age, amount, donor, geography, crisis, and validation error.
- **FR-REV-004:** Each review action requires an action type; rejection, merge, withdrawal, and material edits require a reason.
- **FR-REV-005:** Published events are versioned. API clients can retrieve current and historical versions.
- **FR-REV-006:** Auto-publication, if enabled, is limited to policy-approved source tiers and confidence thresholds and remains auditable.

### 7.7 Search and exploration

- **FR-SCH-001:** Users can search titles, normalized entities, source text, and evidence text.
- **FR-SCH-002:** Facets include date range, donor, recipient, geography, crisis, sector, currency, status, modality, source, source tier, confidence, and review state.
- **FR-SCH-003:** Results support stable pagination, deterministic sorting, and export subject to authorization.
- **FR-SCH-004:** Event details show source documents, highlighted evidence, linked entities, revisions, and duplicate relationships.
- **FR-SCH-005:** Search must distinguish no results from service failure.

### 7.8 Alerts and digests

- **FR-ALT-001:** Users can create, update, pause, test, and delete alert subscriptions.
- **FR-ALT-002:** Supported MVP delivery channels are selected from email and Microsoft Teams according to deployment configuration.
- **FR-ALT-003:** Alert delivery is idempotent by event version, subscription, and channel.
- **FR-ALT-004:** Users can choose immediate or daily-summary frequency.
- **FR-DIG-001:** Authorized analysts can generate a draft digest for a date range and audience.
- **FR-DIG-002:** Every factual statement in an AI-generated digest must reference platform event IDs and evidence.
- **FR-DIG-003:** Digests require approval before external distribution.

### 7.9 Administration and audit

- **FR-ADM-001:** Admins can manage taxonomies, thresholds, feature flags, and source trust tiers.
- **FR-ADM-002:** Configuration changes are versioned and audited.
- **FR-AUD-001:** Audit records are append-only from the application perspective.
- **FR-AUD-002:** Sensitive tokens, credentials, and full authorization headers must never appear in logs.

---

## 8. AI Processing Specification

### 8.1 Pipeline stages

Use a deterministic workflow orchestrator rather than unconstrained agent-to-agent delegation for the MVP:

1. Document preprocessing
2. Funding relevance classification
3. Structured extraction
4. Entity resolution
5. Taxonomy classification
6. Deterministic validation
7. Duplicate candidate scoring
8. Confidence aggregation
9. Review routing
10. Alert and digest eligibility

Each stage must accept and return versioned data contracts. A failed stage must be retryable without rerunning completed stages unless inputs changed.

### 8.2 Model requirements

- Models are accessed through Azure OpenAI.
- Deployment names are configuration values and must not be hard-coded.
- Structured model output must use JSON schema constrained output when supported.
- Prompts, model deployment, model parameters, response, latency, token usage, and status are recorded for each run, subject to data-retention policy.
- Prompts must explicitly prohibit invented facts and require null for unsupported fields.
- Model upgrades require regression evaluation before production rollout.

### 8.3 Evidence span model

An evidence span contains:

```json
{
  "document_id": "uuid",
  "page_number": 2,
  "block_id": "block-0042",
  "start_offset": 318,
  "end_offset": 407,
  "quote": "The donor announced EUR 25 million for...",
  "language": "en"
}
```

For HTML, `page_number` is null and `block_id` identifies a stable extracted block. Offsets apply to the stored normalized text version. Evidence quotes must be short enough for review and must match stored source text exactly.

### 8.4 Confidence model

Store separate values from 0 to 1:

- `model_confidence`
- `evidence_confidence`
- `entity_resolution_confidence`
- `source_confidence`
- `duplicate_confidence`
- `overall_confidence`

The aggregation formula is versioned and configurable. Confidence thresholds must not be presented as objective truth. Suggested labels:

- `high`: >= 0.85
- `medium`: >= 0.65 and < 0.85
- `low`: < 0.65

Thresholds are initial defaults and must be calibrated against the evaluation set.

### 8.5 Validation rules

At minimum:

- Currency must be a recognized ISO 4217 code or `unknown`.
- Amount must be non-negative unless representing an explicit correction delta.
- Announcement date cannot be materially later than retrieval date without a warning.
- Evidence offsets must resolve to the stored text.
- Normalized entities must exist or be marked unresolved.
- USD normalization requires exchange-rate date, provider, rate, and calculation timestamp.
- Component and package amounts must be related to prevent double counting.
- A published record requires at least one source and evidence span.

### 8.6 Prompt-injection and untrusted-content controls

Retrieved content is untrusted data. The system must:

- Separate system instructions from source content
- Treat instructions found in documents as content, not commands
- Restrict model tools to the minimum required for each stage
- Prevent model output from directly executing code, queries, or network requests
- Validate all structured output before persistence
- Sanitize rendered HTML
- Use allowlisted outbound endpoints for connectors

---

## 9. Data Architecture

### 9.1 Architecture decision

Use **Azure Database for PostgreSQL** as the operational transactional repository and **Microsoft Fabric OneLake/Lakehouse** as the analytical and historical data plane.

- PostgreSQL: application state, normalized entities, events, evidence metadata, reviews, subscriptions, and publication versions
- Azure Blob Storage: immutable source files, HTML snapshots, extracted-text artifacts, and optional screenshots
- Fabric Lakehouse and OneLake: bronze, silver, and gold analytical datasets, event history, media signals, aggregated measures, and Power BI consumption
- Search: begin with PostgreSQL full-text and indexed filters; add Azure AI Search only if pilot performance or semantic-search requirements justify it

### 9.2 Core relational tables

Minimum tables:

- `sources`
- `source_runs`
- `retrievals`
- `documents`
- `document_versions`
- `processing_runs`
- `model_runs`
- `funding_events`
- `funding_event_versions`
- `funding_event_parties`
- `funding_event_geographies`
- `funding_event_crises`
- `funding_event_sectors`
- `funding_event_relations`
- `donors`
- `recipients`
- `entity_aliases`
- `crises`
- `geographies`
- `sectors`
- `evidence_spans`
- `duplicate_candidates`
- `reviews`
- `review_changes`
- `alert_subscriptions`
- `alert_deliveries`
- `digests`
- `digest_versions`
- `audit_events`
- `taxonomy_versions`
- `exchange_rates`

### 9.3 Key funding event fields

```yaml
id: uuid
canonical_event_id: uuid | null
current_version: integer
event_type: enum
announcement_date: date | null
announcement_date_precision: enum
effective_date: date | null
effective_date_precision: enum
amount_value: decimal | null
amount_min: decimal | null
amount_max: decimal | null
currency: string | null
amount_usd: decimal | null
exchange_rate_id: uuid | null
status_normalized: enum
status_source_text: string | null
modality_normalized: string | null
modality_source_text: string | null
review_state: enum
publication_state: enum
overall_confidence: decimal
created_at: timestamp with timezone
updated_at: timestamp with timezone
published_at: timestamp with timezone | null
```

Many-to-many relationships must be used for donors, recipients, geographies, crises, and sectors. Do not place these as single scalar foreign keys on the event table.

### 9.4 Provenance

Every published value must be attributable to:

- One or more source documents
- One or more evidence spans, when text evidence exists
- The extraction or user action that produced it
- Prompt and model version when AI-generated
- Reviewer and change reason when human-edited
- Taxonomy version used for normalization

### 9.5 Retention and deletion

Retention periods must be configuration-driven and approved before production. Deleting a source configuration must not automatically delete historical evidence. Legal or policy deletion must produce a tombstone and audit event while removing inaccessible content from user-facing systems.

---

## 10. System Architecture

### 10.1 Logical components

```text
Approved External Sources
        |
        v
Source Connectors and Scheduler
        |
        v
Blob Storage + Retrieval Metadata
        |
        v
Document Processing Pipeline
        |
        v
AI Extraction and Validation Workflow
        |
        +----> Human Review UI
        |
        v
Azure Database for PostgreSQL
        |
        +----> FastAPI REST API and MCP Server
        |             |
        |             +----> React Web Application
        |             +----> Alerts and Digest Delivery
        |
        v
Fabric Lakehouse / OneLake
        |
        v
Power BI Semantic Model and Reports
```

### 10.2 Deployment decision

Do not require long-running crawling, document processing, and AI orchestration to execute inside the synchronous FastAPI request process.

Recommended MVP deployment:

- **Frontend:** React/Vite static assets served through Azure Static Web Apps, Azure App Service, or the FastAPI deployment if a single artifact is mandatory
- **API:** FastAPI on Azure Container Apps or Azure App Service
- **Scheduled and asynchronous jobs:** Azure Functions or Container Apps Jobs
- **Workflow state and messaging:** Azure Service Bus plus Durable Functions, or another approved durable workflow mechanism
- **Operational database:** Azure Database for PostgreSQL Flexible Server
- **Object storage:** Azure Blob Storage
- **Secrets:** Azure Key Vault
- **Monitoring:** Azure Monitor and Application Insights
- **Analytics:** Microsoft Fabric and Power BI

If organizational policy mandates Azure Functions for FastAPI, the implementation must validate package size, cold-start behavior, request duration, streaming, concurrency, and static-file hosting before committing to that pattern.

### 10.3 Queue topics or work items

Suggested work-item types:

- `source.fetch.requested`
- `document.retrieved`
- `document.text_extraction.requested`
- `document.ai_processing.requested`
- `event.validation.requested`
- `event.review.requested`
- `event.published`
- `alert.delivery.requested`
- `digest.generation.requested`

Messages contain identifiers, schema version, correlation ID, causation ID, attempt number, and timestamp. Large content must remain in storage and be referenced by URI.

---

## 11. REST API Specification

### 11.1 API conventions

- Base path: `/api/v1`
- JSON request and response bodies
- OpenAPI generated by FastAPI and committed as a build artifact
- OAuth 2.0 / OpenID Connect via Microsoft Entra ID
- UUID identifiers
- Timestamps in UTC using ISO 8601
- Cursor-based pagination for high-volume endpoints
- RFC 7807-compatible problem details for errors
- `Idempotency-Key` supported for event creation, review actions, reprocessing, and alert tests
- Optimistic concurrency through an entity version or `ETag`
- Correlation ID accepted and returned in headers

### 11.2 Required endpoint groups

```text
GET    /api/v1/health/live
GET    /api/v1/health/ready

GET    /api/v1/sources
POST   /api/v1/sources
GET    /api/v1/sources/{source_id}
PATCH  /api/v1/sources/{source_id}
POST   /api/v1/sources/{source_id}/test
POST   /api/v1/sources/{source_id}/runs
GET    /api/v1/source-runs/{run_id}

GET    /api/v1/documents
GET    /api/v1/documents/{document_id}
POST   /api/v1/documents/{document_id}/reprocess
GET    /api/v1/documents/{document_id}/content

GET    /api/v1/funding-events
GET    /api/v1/funding-events/{event_id}
GET    /api/v1/funding-events/{event_id}/versions
GET    /api/v1/funding-events/{event_id}/evidence
POST   /api/v1/funding-events/{event_id}/review-actions

GET    /api/v1/review-queue
GET    /api/v1/duplicate-candidates
POST   /api/v1/duplicate-candidates/{candidate_id}/resolve

GET    /api/v1/donors
GET    /api/v1/donors/{donor_id}
GET    /api/v1/crises
GET    /api/v1/geographies
GET    /api/v1/sectors

GET    /api/v1/alert-subscriptions
POST   /api/v1/alert-subscriptions
PATCH  /api/v1/alert-subscriptions/{subscription_id}
DELETE /api/v1/alert-subscriptions/{subscription_id}
POST   /api/v1/alert-subscriptions/{subscription_id}/test

GET    /api/v1/digests
POST   /api/v1/digests
GET    /api/v1/digests/{digest_id}
POST   /api/v1/digests/{digest_id}/approve
POST   /api/v1/digests/{digest_id}/publish
```

### 11.3 Example funding-event response

```json
{
  "id": "20e0bc3f-6721-4d78-8ac0-0ea0e96188a0",
  "version": 3,
  "eventType": "new_funding",
  "announcementDate": {
    "value": "2026-08-28",
    "precision": "day"
  },
  "donors": [
    {
      "id": "bf8438c8-16c8-4bc2-9351-c42982fbb68d",
      "name": "Example donor",
      "role": "donor"
    }
  ],
  "amount": {
    "value": "25000000.00",
    "currency": "EUR",
    "amountUsd": "29100000.00",
    "exchangeRateDate": "2026-08-28"
  },
  "status": {
    "normalized": "committed",
    "sourceText": "committed"
  },
  "geographies": [],
  "crises": [],
  "sectors": [],
  "confidence": {
    "overall": 0.92,
    "label": "high"
  },
  "reviewState": "approved",
  "publicationState": "published",
  "evidenceCount": 2,
  "publishedAt": "2026-08-28T14:42:12Z"
}
```

---

## 12. MCP Interface

The MCP server is an authenticated adapter over approved platform capabilities. It must not bypass API authorization or audit controls.

### 12.1 MVP tools

- `search_funding_events`
- `get_funding_event`
- `search_donors`
- `get_evidence`
- `generate_digest_draft`

### 12.2 Tool behavior

Each tool must define:

- Versioned JSON input and output schemas
- Maximum page size and response size
- Required authorization scopes
- Timeout behavior
- Machine-readable errors
- Citation or evidence fields in results
- Audit logging requirements

Read tools return only records the caller is authorized to view. Write or generation tools must require explicit scopes and must not publish content automatically.

---

## 13. Frontend Specification

### 13.1 Application shell

- React, TypeScript, Vite, TanStack Query, and Material UI
- Responsive layout supporting desktop and tablet
- Authentication through Microsoft Entra ID
- Route-level authorization
- Accessible keyboard navigation and visible focus indicators
- Loading, empty, partial-error, permission-denied, and service-error states

### 13.2 Dashboard

Widgets:

- New published announcements in selected period
- Total announced value by original currency and optional USD normalization
- Donor activity trend
- Crisis and geography activity
- Sector distribution
- Items awaiting review
- Source and pipeline health for administrators

All widgets must display time range, applied filters, metric definition, last refresh time, and whether values include only approved events.

### 13.3 Search

- Keyword search
- Faceted filters
- Saved searches
- Sort by relevance, announcement date, publication date, amount, and confidence
- Result cards with donor, amount, status, geography, source count, evidence count, and confidence
- Export CSV for authorized roles, with applied filters and generated-at timestamp

### 13.4 Funding Explorer

- Canonical event summary
- Event version and status
- Parties, geography, crisis, sectors, modality, and amount
- Source list ordered by authority
- Evidence viewer with exact highlights
- Timeline of revisions
- Duplicate and related-event links
- Review controls for authorized analysts

### 13.5 Review Workbench

- Side-by-side source and structured fields
- Field-level evidence navigation
- Validation warnings
- Entity match alternatives
- Duplicate comparison
- Keyboard-efficient approve, edit, reject, merge, and split actions
- Unsaved-change protection

### 13.6 Donor Intelligence

- Donor identity and aliases
- Funding-event history
- Activity by period, sector, geography, crisis, modality, and status
- Source coverage and confidence filters
- No unsupported narrative inference presented as fact

### 13.7 Alerts

- Subscription builder with preview of matching historical events
- Immediate or daily delivery frequency
- Channel selection subject to deployment settings
- Pause, resume, test, and delete
- Delivery history and failure status

### 13.8 Accessibility and localization

- Target WCAG 2.1 AA
- UI strings externalized for translation
- Dates, numbers, and currencies formatted by user locale
- Original evidence language preserved
- Right-to-left rendering supported when source text requires it

---

## 14. Reporting and Analytics

### 14.1 Curated products

#### Weekly Donor Intelligence Brief

Audience: DER and resource mobilization teams  
Content: approved new announcements, donor activity, emerging sector or geographic patterns, and analyst-authored engagement observations.

#### Country Funding Alert

Audience: representatives and country operations  
Content: event summary, amount and status, confidence, authoritative sources, and evidence link.

#### Regional Bureau Financing Digest

Audience: regional directors and bureau teams  
Content: donor activity, financing evolution by operation, newly identified opportunities, and analyst-reviewed risk signals.

#### Executive Financing Dashboard

Audience: senior leadership  
KPIs: approved events by donor, crisis, geography, sector, lifecycle status, period, and value. Pledges and commitments must be reported separately unless a user deliberately combines them.

### 14.2 Metric rules

- Count canonical events, not source documents.
- Avoid summing currencies without an explicit conversion method.
- Display original-currency values alongside converted values where practical.
- Exclude rejected and superseded versions.
- Separate package totals from component amounts.
- Label incomplete periods and late-arriving data.
- Store semantic-model measure definitions in version control.

### 14.3 Early-warning limitation

The MVP may display descriptive signals such as declining announcement count or media volume, but must not label a crisis as a funding risk without a documented, reviewable methodology and analyst validation. Predictive early warning remains outside MVP scope.

---

## 15. Non-Functional Requirements

### 15.1 Performance

- Standard read API p95 latency <= 800 ms under agreed pilot load, excluding large document content.
- Search p95 latency <= 2 seconds for agreed MVP data volume.
- Review action p95 latency <= 1.5 seconds, excluding asynchronous reprocessing.
- UI initial application shell load <= 3 seconds on the agreed enterprise network profile.

### 15.2 Scalability

Initial sizing assumptions must be configuration values and validated during discovery. The system should support horizontal scaling of connectors and processing workers. No job may depend on local ephemeral files after completion of its processing step.

### 15.3 Reliability

- At-least-once message delivery with idempotent consumers
- Dead-letter queues for exhausted retries
- Point-in-time restore for PostgreSQL
- Blob versioning or immutability policy where approved
- Recovery runbooks and tested restoration procedure

Target values:

- API availability: 99.5% monthly
- Recovery time objective: 4 hours
- Recovery point objective: 1 hour

These targets require owner approval before production.

### 15.4 Security

- Microsoft Entra ID authentication
- Backend-enforced RBAC
- Managed identities for service-to-service access
- Secrets in Azure Key Vault
- TLS in transit and platform encryption at rest
- Private endpoints and network restrictions where required
- Dependency, container, and secret scanning in CI
- Rate limiting and request-size limits
- Content-type checking and malware scanning for stored files where required by policy
- Audit of data changes, configuration changes, and privileged actions

### 15.5 Privacy and responsible AI

- Process public institutional information by default.
- Do not intentionally collect unnecessary personal data.
- Redact personal contact details from model prompts or user displays if not required.
- Clearly label AI-generated summaries and confidence.
- Make source evidence available to reviewers.
- Maintain evaluation by language, source type, and document format to identify systematic performance gaps.

### 15.6 Observability

Use structured logs, metrics, and distributed traces with a shared correlation ID.

Required dashboards and alerts:

- Source success and failure rate
- Retrieval latency and blocked sources
- Queue depth and oldest-message age
- Processing throughput and failure rate by stage
- Model latency, token usage, schema failures, and cost estimate
- Review queue age and volume
- API latency, errors, and availability
- Alert and digest delivery failures

### 15.7 Maintainability

- Strict TypeScript and Python type checking
- Automated formatting and linting
- Database migrations under version control
- OpenAPI and JSON schemas under version control
- Architectural decision records for material choices
- No environment-specific constants in source code
- Minimum supported test coverage threshold defined in CI policy

---

## 16. Testing and Evaluation

### 16.1 Test layers

- Unit tests for parsing, normalization, validation, permissions, and scoring
- Connector contract tests using stored fixtures
- API integration tests against an ephemeral database
- Queue and workflow integration tests
- Frontend component and accessibility tests
- End-to-end tests for ingest, review, publish, search, alert, and digest flows
- Security tests for authorization boundaries and untrusted content
- Load tests for search, review queue, and concurrent processing
- Disaster-recovery test

### 16.2 AI evaluation set

Create an expert-labeled, versioned evaluation set stratified by:

- Source type
- Language
- PDF versus HTML
- Single versus multiple events
- Single versus multiple currencies
- Package and component amounts
- Ambiguous status wording
- Duplicate and multilingual republication cases
- Negative documents with financing-related vocabulary but no event

Track precision, recall, exact field match, evidence-span validity, entity-link accuracy, calibration, and cost per processed document.

### 16.3 Regression gate

A model or prompt change cannot be promoted if it causes:

- More than 2 percentage points decline in event precision or recall
- More than 3 percentage points decline in amount or currency exact match
- Any evidence coverage below 100% for publishable records
- Material cost or latency increase without explicit approval

Exact thresholds may be adjusted after baseline measurement but must remain explicit and versioned.

---

## 17. DevOps and Environments

### 17.1 Environments

- `local`: developer services and fixtures
- `dev`: shared integration environment
- `test`: automated and user-acceptance testing
- `prod`: production

Production data must not be copied into lower environments unless approved and sanitized.

### 17.2 Infrastructure as code

All cloud resources and configuration must be reproducible using the organization-approved infrastructure-as-code tool. Include:

- Resource groups and resource naming
- Network configuration
- Managed identities and role assignments
- Key Vault
- Blob Storage
- PostgreSQL
- Compute and job services
- Service Bus or workflow resources
- Monitoring and alerts
- Deployment slots or revision strategy

### 17.3 CI/CD gates

1. Formatting and linting
2. Type checking
3. Unit tests
4. Dependency and secret scanning
5. Build frontend and backend artifacts
6. Generate and validate OpenAPI
7. Integration tests
8. Infrastructure plan
9. Deploy to non-production
10. Smoke and end-to-end tests
11. Manual production approval
12. Post-deployment health verification

Database migrations must be backward compatible during rolling deployments or use an explicit maintenance procedure.

---

## 18. Suggested Repository Structure

```text
/
├── apps/
│   ├── api/                 # FastAPI application
│   ├── web/                 # React/Vite frontend
│   ├── workers/             # Asynchronous processing workers
│   └── mcp-server/          # MCP adapter, if deployed separately
├── packages/
│   ├── contracts/           # JSON schemas, generated clients, shared types
│   ├── domain/              # Domain rules and taxonomies
│   ├── connectors/          # Source connector SDK and implementations
│   ├── ai-pipelines/        # Prompts, evaluators, extraction workflows
│   └── observability/       # Shared logging and tracing
├── data/
│   ├── fixtures/            # Safe test fixtures
│   ├── taxonomies/          # Versioned controlled vocabularies
│   └── evaluations/         # Evaluation manifests, labels stored securely
├── infra/                   # Infrastructure as code
├── migrations/              # Database migrations
├── docs/
│   ├── adr/                 # Architecture decision records
│   ├── api/                 # API guidance
│   ├── operations/          # Runbooks
│   └── product/             # Product specifications
├── tests/
│   ├── integration/
│   ├── e2e/
│   └── performance/
├── .github/ or .azuredevops/
├── Makefile
├── pyproject.toml
├── package.json
└── README.md
```

---

## 19. Coding-Agent Implementation Rules

The coding agent should follow these rules unless superseded by an approved architecture decision record:

1. Implement vertical slices that include migration, domain logic, API contract, authorization, tests, and UI when applicable.
2. Do not invent credentials, endpoints, source terms, taxonomy values, or data-retention periods.
3. Represent money with decimal values and currency codes.
4. Store all timestamps in UTC and format them only at presentation boundaries.
5. Use UUIDs for externally visible IDs.
6. Make asynchronous consumers idempotent.
7. Treat retrieved documents as untrusted input.
8. Never let model output directly write to published tables without validation and policy checks.
9. Preserve original source values alongside normalized values.
10. Include provenance and audit records in the same transaction as consequential state changes.
11. Generate database migrations rather than modifying production schemas manually.
12. Add tests for success, failure, authorization, idempotency, and retry behavior.
13. Update OpenAPI, JSON schemas, and documentation with every contract change.
14. Prefer configuration and feature flags over environment-specific branches.
15. Raise an explicit implementation question when a required business rule is undefined. Do not silently choose a consequential policy.

### 19.1 Definition of done for a feature

A feature is done only when:

- Acceptance criteria pass
- Authorization is enforced and tested
- Observability is included
- Failure and retry behavior are defined
- API and data contracts are documented
- Database migration is included when needed
- Unit and integration tests pass
- Accessibility is checked for UI changes
- Security and privacy implications are reviewed
- Operational documentation is updated

---

## 20. MVP Delivery Plan

### Milestone 0: Discovery and foundations

- Confirm source allowlist, terms, volume assumptions, and languages
- Approve operational and analytical data architecture
- Define taxonomies and lifecycle-status rules
- Establish environments, identity, networking, and CI/CD
- Create evaluation set and baseline

**Exit criteria:** approved architecture decisions, source inventory, data contracts, evaluation protocol, and deployable application skeleton.

### Milestone 1: Ingestion and evidence

- Source registry
- Two representative connectors, one feed and one HTML or PDF source
- Blob storage and document metadata
- Text extraction and language detection
- Operational monitoring

**Exit criteria:** repeatable, idempotent retrieval with inspectable stored evidence and connector health.

### Milestone 2: Extraction and review

- Relevance classification
- Structured extraction
- Entity and taxonomy linking
- Confidence and deterministic validation
- Review queue and funding-event detail

**Exit criteria:** analysts can process source documents into approved, evidence-backed events.

### Milestone 3: Deduplication, search, and donor views

- Duplicate candidate generation and resolution
- Full-text and faceted search
- Donor, geography, crisis, and sector exploration
- Event version history

**Exit criteria:** canonical records are searchable without double counting and remain fully traceable.

### Milestone 4: Alerts, digests, and analytics

- Alert subscriptions and delivery
- Analyst-reviewed weekly digest
- Fabric synchronization
- Power BI semantic model and initial dashboards

**Exit criteria:** approved intelligence reaches target users through configured channels and reconciles with the operational repository.

### Milestone 5: Hardening and pilot

- Performance, security, accessibility, and recovery testing
- AI regression evaluation
- Operational runbooks and support model
- Pilot feedback and prioritized remediation

**Exit criteria:** all MVP acceptance criteria pass and product owner approves production release.

---

## 21. MVP Acceptance Scenarios

### AC-01: New authoritative announcement

**Given** an active authoritative source publishes a supported financing announcement  
**When** the scheduled connector retrieves it  
**Then** the platform stores the original document, extracts one or more event candidates, attaches exact evidence, validates the schema, and routes the candidate according to confidence policy.

### AC-02: Unchanged content

**Given** a source page has already been processed and its relevant content has not changed  
**When** it is retrieved again  
**Then** no duplicate document or funding event is created, and the retrieval is recorded as unchanged.

### AC-03: Multiple events in one document

**Given** a document describes distinct allocations to multiple countries or recipients  
**When** extraction completes  
**Then** the platform creates separately reviewable event candidates while retaining their relationship to the common document and any package total.

### AC-04: Duplicate republication

**Given** the same financing action appears on a donor website and ReliefWeb  
**When** both documents are processed  
**Then** the platform proposes a duplicate relationship, preserves both sources, and counts the canonical event once after resolution.

### AC-05: Ambiguous lifecycle status

**Given** a source mentions financing without enough evidence to determine whether it is pledged or disbursed  
**When** extraction completes  
**Then** the normalized status is `unknown` or the item is routed for review, and the system does not fabricate a more specific status.

### AC-06: Evidence failure

**Given** a model returns a fact whose evidence quote does not match stored text  
**When** validation runs  
**Then** the field fails evidence validation and the event cannot auto-publish.

### AC-07: Analyst correction

**Given** an analyst edits an extracted amount and approves the event  
**When** the transaction commits  
**Then** the published version contains the corrected amount and the audit trail records old value, new value, user, timestamp, reason, and supporting evidence.

### AC-08: Alert idempotency

**Given** a published event matches a subscription  
**When** alert delivery is retried after a transient failure  
**Then** the user receives at most one notification for that event version and channel.

### AC-09: Unauthorized action

**Given** a viewer attempts to approve an event  
**When** the API receives the request  
**Then** it returns an authorization error and does not change state, regardless of frontend behavior.

### AC-10: Model upgrade regression

**Given** a proposed prompt or model version  
**When** the evaluation suite runs  
**Then** deployment is blocked if regression thresholds are exceeded.

---

## 22. Open Decisions Required Before Production

These items should become tracked decisions rather than implicit coding-agent assumptions:

1. Approved source inventory, retrieval permissions, and per-source schedules
2. Initial languages and whether machine translation is required for MVP display
3. Authoritative donor, crisis, country, recipient, modality, and sector taxonomies
4. Exchange-rate provider, conversion date rule, and historical correction policy
5. Auto-publication policy, if any
6. Alert channels and approved distribution lists
7. Retention and deletion periods for source files, prompts, model responses, and audit records
8. Whether Azure AI Search is required at MVP volumes
9. Final compute choice for API, workers, and schedulers
10. Network isolation and private endpoint requirements
11. Exact RTO, RPO, availability, and support hours
12. Power BI workspace, refresh method, row-level security, and ownership
13. GDELT ingestion contract, permitted usage, aggregation rules, and signal definitions
14. Definition and governance of any financing-gap or early-warning signal
15. Pilot countries, donors, source types, and named acceptance-test owners

---

## 23. Final MVP Release Criteria

The MVP may be released when:

- All critical acceptance scenarios pass
- Evaluation metrics meet approved thresholds
- Published events have complete evidence provenance
- Security and privacy reviews are complete
- RBAC and audit controls are tested
- Backup and restoration are tested
- Monitoring and operational alerts are active
- Source terms and retrieval permissions are documented
- Runbooks, ownership, and escalation paths are approved
- Product owner signs off on known limitations and deferred scope


## 24. Frontend attributes

The UI follows the UNHCR visual identity: primary blue `#0072BC`, navy
`#18375F`, white surfaces, neutral greys (`#666666` / `#CCCCCC` / `#E6E6E6`),
and restrained accents (green `#00B398`, red `#EF4A60`, yellow `#FAEB00`).
Type is `Proxima Nova → Lato → Arial`, with accessibility built in (skip link,
semantic landmarks, focus rings, 44px targets, reduced-motion support).