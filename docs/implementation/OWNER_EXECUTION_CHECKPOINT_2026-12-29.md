# Owner Execution Checkpoint — 29 December 2026

## Current mainline

- Research Run Coverage implementation PR #2260 merged by squash as `78f15144cbfc0239a6cc51a61cacd858bc5d9704`.
- Exact tested PR head: `cbb8b74ac912b033c05ecc3e6cab6b97368cfc17`.
- Follow-up documentation commits: `994d46c0e1b6f594a2c15a9eb34c13955962b3dd`, `a20668d1e3a0dadc69363b022edbaaf42223f556`, `be3844625f1a57db24f44f10ad548870241fcac3`.

## Delivered

- Payload-free `TIAResearchRunCoverage` immutable record.
- SQLite and PostgreSQL repositories with append/idempotency semantics and exact Business-scoped readback.
- Records bind Business scope, request ID/version, plan and payload digests, query coverage sets, provider/service/version, opaque usage reservation references, run status and timestamp.
- TIAApplication persists coverage after governed Research Desk execution and exposes `run_id` and `coverage_persistence_status` through the API.
- Search results remain available when coverage persistence is unavailable; the application does not issue a run ID in that case.
- PostgreSQL TIA composition and ordered migration plan include the new component. The coverage table migration precedes Business RLS enablement; a regression test protects this ordering.

## Exact-head validation

All checks passed on `cbb8b74ac912b033c05ecc3e6cab6b97368cfc17`:
- TIA PostgreSQL Persistence Conformance
- Final Enterprise Batch Acceptance
- TIA Operational Acceptance
- TIA Async Provider Usage
- TIA Adaptive Country Intelligence Integration
- TIA D03 Research Integration Contract Tests
- TIA Discovery and Website Provider Tests
- TIA Trade Discovery Evidence Chain Acceptance
- TIA DB2-L AST Census
- W1 D05 AST Census
- Project Activity Ledger

Post-merge Project Activity Ledger passed on merge commit `78f15144cbfc0239a6cc51a61cacd858bc5d9704`.

## Boundaries

- No raw query text, snippets, result titles/URLs, provider response bodies or secrets are persisted in Research Run Coverage.
- No provider accounts/credentials were created; no provider was activated; no live provider call, credit consumption, paid usage, target-site retrieval, model transfer, supplier communication, production migration application or deployment occurred.
- Run Coverage persistence is not the same as exact subset-retry execution or complete production acceptance.
- A missing run ID means subset retry cannot claim server-proven eligibility.

## Next execution

Implement authenticated, persisted-run-bound exact subset retry:
1. Load prior coverage by exact Business and run ID.
2. Verify same request ID/version, current plan digest and payload digest.
3. Accept only query IDs in the server-recorded incomplete/not-started sets; never replay completed IDs.
4. Reject cross-Business access, changed request/version/payload, arbitrary IDs, duplicate IDs, missing persistence and ambiguous timeouts.
5. Prepare a separate exact-subset disclosure bound to the exact subset request.
6. Reserve and settle a distinct provider usage record/receipt for the subset; retain prior-run linkage and idempotency.
7. Test partial provider success, provider failover, retries, duplicate prevention, authorization, PostgreSQL persistence and API behavior.

Continue the production-first TIA trade desk path. Provider activation, credentials, live external operations, paid services and deployment remain separately Owner-gated.
