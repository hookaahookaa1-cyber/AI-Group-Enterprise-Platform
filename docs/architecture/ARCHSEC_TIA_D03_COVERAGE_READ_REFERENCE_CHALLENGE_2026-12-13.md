# Internal Architecture/Security challenge — TIA D03 coverage-read reference slice

**Date:** 2026-12-13  
**Status:** REVIEWED-WITH-CONDITIONS — read-only reference implementation only  
**Related:** D05-W1-EC05-002; D04-TIA-D03-C-001; D02-TIA-D03-C-001

## Findings

1. The new action must be exactly `research.source.coverage.read` / `research_source_coverage_collection`; the existing generic `research.read` permission remains unchanged.
2. Only a verified TrustedRequestContext employee may read. Exact Group/Company/Business Scope, source status/version, assertion status/version and evidence-reference scope must be checked.
3. A coverage assertion must carry an explicit `SUPPORTED` or `EXPLICITLY_EXCLUDED` disposition. Absence of an assertion is UNKNOWN, never NO_MATCH.
4. MATCH requires an approved assertion, approved taxonomy reference/version, acceptable freshness, same-source evidence and complete read. NO_MATCH requires an explicit reviewed exclusion with the same proof. No taxonomy/freshness profile means no MATCH/NO_MATCH claim.
5. The current generic D03 audit sink is untyped. The new read must use a dedicated Foundation typed append adapter and exact COMMITTED receipt; no successful page is returned without confirmation.
6. Purpose text, source identifiers/versions, claim labels, evidence IDs, URLs and payloads must not be copied into the AuditEvent. Only the approved D04 metadata tuple is persisted.
7. The new D03 service operation is read-only. No assertion create/review/approve method, TIA write-through, external research provider, outbound contact, source selection or production persistence is added.
8. TIA AgentTask and Group Task/Research records remain distinct; the adapter may map read results but cannot treat TIA task identity as Group task identity.
9. The reference repository is SQLite-only. No PostgreSQL or production durability inference is permitted.
10. An audit append failure after a COMPLETE read must suppress the items and return UNKNOWN. DENIED/NOT_FOUND/INCOMPLETE outcomes remain unchanged and never return usable items.

## Disposition

The bounded D03 read-only reference slice is REVIEWED-WITH-CONDITIONS after D05/D04/D02 decisions. Require exact-source tests for all status paths, same-scope evidence references, explicit exclusion semantics, invalid metadata pre-adapter rejection, typed receipt mismatch, audit outage suppression, denial preservation and no raw-data leakage. This is not independent assurance, production acceptance or W1/W7 closure.
