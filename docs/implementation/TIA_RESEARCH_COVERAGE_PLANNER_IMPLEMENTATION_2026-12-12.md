# TIA country/product research coverage planner — bounded implementation

**Date:** 2026-12-12  
**Issue:** #1413  
**Scope:** TIA-side deterministic, in-memory plan draft only.

## Delivered

- Added an immutable plan draft bound to one exact TradeRequest ID, version and Group/Company/Business scope.
- Preserved geography roles separately: target market, supplier, origin, buyer, destination and transit.
- Generated one D03 SourceCoverageQuery per exact (role, country) pair using only the explicit request product name.
- Deduplicated exact duplicate values within the same role while retaining the same country in distinct roles.
- Returned a blocking gap when no geography is supplied; no default country is inserted.
- Kept every coverage result UNKNOWN with no selected source IDs.

## Deliberate limits

This is not a persisted research plan/run, a source selector, a coverage taxonomy, or a provider workflow. It does not query D03, infer source coverage, normalize country aliases, infer HS codes, determine legal activity jurisdiction, or construct trade routes. D03 remains the sole owner of approved source coverage and evidence. A future source selection step requires governed D03 coverage metadata and complete authorized read results.

No D03 schema or runtime change, permission expansion, live search/browser provider, paid use, external data transfer, supplier outreach, production composition or deployment is included. W0/W1 gates remain unchanged; W1 still blocks W2.
