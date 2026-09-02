# ADR-0003: Money and confidence as first-class domain types

- **Status:** Accepted
- **Date:** 2026-09-01
- **Deciders:** Data team (per spec 8.4, FR-EXT-007)

## Context

Funding amounts must never lose precision or be summed across currencies, and
confidence must be field-level as well as record-level.

## Decision

- Represent monetary values with `Decimal` and an explicit ISO 4217 currency
  code; never use binary floating point.
- Store separate confidence components (`model`, `evidence`,
  `entity_resolution`, `source`, `duplicate`, `overall`) from 0 to 1 and version
  the aggregation formula.
- Store date precision (`day`, `month`, `year`, `unknown`) alongside every date.

## Consequences

- Cross-currency aggregation requires an explicit dated exchange rate with
  provider and retrieval timestamp.
- Labels (`high`/`medium`/`low`) are derived, configurable, and not presented
  as objective truth.
