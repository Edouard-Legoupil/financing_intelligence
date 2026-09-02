# Open decisions required before production

These items from spec section 22 are deliberate open decisions, not implicit
coding-agent assumptions:

1. Approved source inventory, retrieval permissions, and per-source schedules.
2. Initial languages and whether machine translation is required for MVP display.
3. Authoritative donor, crisis, country, recipient, modality, and sector taxonomies.
4. Exchange-rate provider, conversion date rule, and historical correction policy.
5. Auto-publication policy, if any (feature flag `FEATURE_AUTO_PUBLISH` is off by default).
6. Alert channels and approved distribution lists.
7. Retention and deletion periods for source files, prompts, model responses, and audit records.
8. Whether Azure AI Search is required at MVP volumes.
9. Final compute choice for API, workers, and schedulers.
10. Network isolation and private endpoint requirements.
11. Exact RTO, RPO, availability, and support hours.
12. Power BI workspace, refresh method, row-level security, and ownership.
13. GDELT ingestion contract, permitted usage, aggregation rules, and signal definitions.
14. Definition and governance of any financing-gap or early-warning signal.
15. Pilot countries, donors, source types, and named acceptance-test owners.

Each must become a tracked decision with an owner before production release.
