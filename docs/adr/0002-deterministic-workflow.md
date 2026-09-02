# ADR-0002: Deterministic workflow orchestrator, not agent delegation

- **Status:** Accepted
- **Date:** 2026-09-01
- **Deciders:** AI engineering (per spec 8.1)

## Context

The MVP must turn untrusted retrieved content into reviewable, evidence-backed
records without an uncontrolled agent loop.

## Decision

Use a **deterministic workflow orchestrator** with fixed stages:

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

Each stage accepts and returns versioned data contracts. A failed stage is
retryable without rerunning completed stages unless inputs changed. Model
output never writes to published tables without validation and policy checks.

## Consequences

- Predictable, observable, and auditable processing.
- Easier regression evaluation of individual stages.
- No free-form agent-to-agent delegation in the MVP; complex reasoning is
  confined to clearly bounded model calls.
