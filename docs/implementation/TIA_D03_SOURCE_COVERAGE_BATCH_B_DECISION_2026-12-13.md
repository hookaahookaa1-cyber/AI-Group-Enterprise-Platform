# D03/D02 bounded design disposition — versioned source coverage assertions

**Date:** 2026-12-13  
**Status:** ACCEPT-WITH-BOUNDS — Batch-B contract and test planning only  
**Authority:** Temporary D03/D02 technical decision-surrogate under the Owner-approved parallel delivery charter and project delegation  
**Related:** TIA_D03_RESEARCH_COVERAGE_CURRENT_MAIN_RECONCILIATION_2026-12-13.md; TIA_D03_SOURCE_COVERAGE_CONTRACT_PROPOSAL_2026-12-13.md; ARCHSEC_TIA_D03_COVERAGE_CONTRACT_CHALLENGE_2026-12-13.md

## Disposition

Accept the versioned child-assertion design for the next planning step, subject to the internal Architecture/Security conditions. D03 remains sole owner of source coverage and evidence. Assertions are subordinate to exact `source_id + source_version`, exact source scope, supporting D03 evidence references and D03 lifecycle/audit. TIA remains a read-only consumer through the D03 application service.

The outcome vocabulary is MATCH, PARTIAL, NO_MATCH and UNKNOWN. Only MATCH is eligible for automated candidate selection. NO_MATCH requires a complete authoritative read and an explicit reviewed exclusion; absence is UNKNOWN. PARTIAL/UNKNOWN must expose gaps and never silently promote a source.

## Scope accepted

- Batch B contract and test planning only.
- No new taxonomy master; unresolved product/country/industry/category references remain descriptive and non-matchable.
- No universal freshness window; freshness without an approved profile remains UNKNOWN.
- No change to D03 source/project/evidence lifecycle or project allowlist.
- No change to ActivityJurisdictionContext or legal/commercial decisions.
- No schema migration, runtime code, permission, provider, persistent TIA write or production composition in this decision.

## Next step

Prepare Batch C's concrete D03 record/migration/read-service design for a separate technical review. Before any implementation PR, include exact migration runner/transaction/audit composition, immutable source-version binding, reviewer separation, evidence provenance, per-dimension matching and complete-page semantics. Batch C requires a separate acceptance; this disposition is not that approval.

W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED. TIA remains non-production.
