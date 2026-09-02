# ADR-0001: PostgreSQL operational store with Fabric analytical plane

- **Status:** Accepted
- **Date:** 2026-09-01
- **Deciders:** Solution architecture (per spec 9.1)

## Context

The platform needs (a) a transactional repository for application state,
normalized entities, events, evidence metadata, reviews, and subscriptions, and
(b) a historical/analytical plane for reporting and Power BI consumption.

## Decision

Use **Azure Database for PostgreSQL Flexible Server** as the operational
transactional repository and **Microsoft Fabric OneLake/Lakehouse** as the
analytical and historical data plane. Original bytes and extracted-text
artifacts live in **Azure Blob Storage**.

Search begins with PostgreSQL full-text and indexed filters; Azure AI Search is
added only if pilot performance or semantic requirements justify it.

## Consequences

- One authoritative operational source of truth with ACID guarantees.
- Analytical workloads do not compete with the transactional path.
- Provenance (documents, evidence, model runs) remains queryable in the
  operational store while history scales independently in the lakehouse.
- Adds an explicit sync/export step from PostgreSQL to Fabric.
