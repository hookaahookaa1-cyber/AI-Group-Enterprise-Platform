# TIA Work Package 4 — End-to-End Operational Acceptance

**Status:** Integrated acceptance coverage is on main; PR #1562 exact-head TIA Operational Acceptance passed (46 tests), Final Enterprise Batch passed (1,055 tests), and PostgreSQL conformance passed (504 tests).  
**Dependency:** WP3 PR branch `feat/tia-operational-orchestration-reporting`, stacked on WP2 and WP1.

## Integration coverage

The API acceptance suite now composes the real TIA request repository, operational assessment repository/service, report service, TIA application facade and FastAPI routes using the existing in-memory Foundation test boundary.

It verifies:
- The operational assessment endpoint requires CSRF and a trusted session.
- The TIA application authorizes the operation against the requested Business and records both new assessments and idempotent reuses in the audit trail.
- An assessment is persisted and returned with module-local readiness, missing inputs, changed modules and version/fingerprint metadata.
- Identical inputs reuse the previous assessment without creating another version.
- A different Business cannot read or assess the request.
- The unified report endpoint includes assessment history, module statuses and input source references when the operational repository is wired.
- Tax readiness remains incomplete when its declared tax inputs/evidence are absent, without blocking the independent shipping readiness result.

## Pilot archetypes

The API acceptance suite creates and assesses the three configured pilot request types:
1. Crude fish oil cross-trade (supplier markets Peru, Morocco and Mauritania; buyer/destination China; Shenzhen/Shanghai ports).
2. Egyptian coal export discovery (grade, end-use, volume and destination remain unspecified).
3. Polish apples import discovery (Poland to Egypt; product specifications remain unspecified).

The test confirms all three requests can be created and assessed progressively with missing operational inputs reported as module-local incompleteness. It does not invent missing commercial specifications or turn incomplete operational modules into an intake blocker.

## Additional correctness fix

Module fingerprints now ignore supplied inputs for modules that are not selected. This prevents a change to a shared field (for example cargo quantity) from marking an unselected freight/insurance module as changed and causing an unnecessary re-assessment. Selecting that module later changes its selection fingerprint and includes its current declared inputs.

The report service also validates every stored operational assessment against the exact TradeRequest Group/Company/Business scope before including it.

## Explicit non-goals

- No live freight, carrier, tariff, customs, sanctions, tax or licensing lookup.
- No legal, customs, tax or compliance clearance.
- No provider activation, external outreach, Telegram, production wiring or D03 changes.
- No inference of grade, HS code, tax base, freight, duty, insurance, FX or Incoterm inclusions.
- No change to the Egypt Group default jurisdiction policy.

## Validation status

Tests added/extended:
- `tests/test_api_tia_requests.py`: authenticated API, persisted/idempotent operational assessment, unified report integration, and all three pilot archetypes.
- Existing WP2/WP3 suites remain in place for engine and incremental persistence behavior.

No test is described as passing until an actual local or CI execution result is available.


## API-level progressive assessment history acceptance — 15 December 2026

PR #1568 adds an authenticated API-to-report regression for a request whose
operational input changes after its first assessment. The test creates version
1 with a 500 MT cargo quantity, then submits a 750 MT quantity through the
same CSRF-protected assessment endpoint.

The acceptance asserts:
- The API returns version 1 and then version 2, without treating the changed
  input as an idempotent reuse.
- Only `shipping_feasibility` is identified as changed.
- Both immutable versions remain queryable, each with its own exact
  `cargo_quantity` snapshot and source reference.
- The unified report includes both assessment IDs/versions and both source
  references, rather than silently replacing the earlier history.

Exact-head PR #1568 checks all succeeded:
- TIA Operational Acceptance: success (run `49634399229`).
- Final Enterprise Batch Acceptance: success (run `49634399537`).
- TIA DB2-L AST Census: success (run `49634399274`).
- Project Activity Ledger / append-event: success (run `49634399380`).

Merge commit: `849a8fa57fd8c4de9cc9c8312d1b796c708c450d`.

This verifies the authenticated API and unified-report path against the
in-memory Foundation/SQLite test composition. PostgreSQL persistence race
semantics are covered separately by PRs #1564 and #1566. It is not proof of
production application composition or live external commercial data.


## Audit linkage for progressive assessment versions — 15 December 2026

PR #1570 extends the API-level progressive-history test to assert that each
created immutable assessment version has a corresponding completed
`tia.operational_analysis.run` audit event. The test checks both exact
assessment resource IDs, `operational_assessment` resource type, the exact
Business scope key, and completed outcome.

Exact-head PR #1570 checks succeeded:
- TIA Operational Acceptance (run `49634802245`).
- Final Enterprise Batch Acceptance (run `49634802275`).
- TIA DB2-L AST Census (run `49634802460`).
- Project Activity Ledger / append-event (run `49634802281`).

Merge commit: `d009fb1da57323c3e6b1286d332ab7f487f245bd`.

This verifies audit linkage in the in-memory Foundation/SQLite acceptance
composition. It does not close the separate W1/#521 durable Foundation audit,
identity, permission or production composition gates.
