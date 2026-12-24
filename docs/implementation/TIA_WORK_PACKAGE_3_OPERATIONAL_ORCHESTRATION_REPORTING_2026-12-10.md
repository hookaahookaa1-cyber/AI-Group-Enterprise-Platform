# TIA Work Package 3 — Operational Orchestration & Unified Reporting

**Status:** Implemented on main; concurrency recovery increment merged 15 December 2026 (PR #1562).  
**Dependency:** Work Package 2 / PR #1318, stacked on Work Package 1 / PR #1317.

## Scope delivered

- Adds immutable operational assessment records with a monotonically increasing version per request and Business.
- Persists input snapshots, all seven module readiness results, module fingerprints, a combined fingerprint, assessment timestamp and exact Group/Business scope.
- Adds a service that loads the request through the existing request repository, checks exact Business scope, assesses readiness and persists a new version only when a relevant module fingerprint changes.
- Fingerprints are module-local. A change to a shipping input does not force a landed-cost or tax module to be recalculated when their own relevant inputs and selection state are unchanged.
- Unchanged module results are carried forward from the preceding assessment version. The response identifies whether the assessment was reused and which modules changed.
- Exposes orchestration through the authenticated TIA application facade and a CSRF-protected API route:
  `POST /api/v1/tia/requests/{request_id}/operational-assessments?business_id=...`
- Allows the unified report service to include operational assessment history, readiness statuses, missing inputs, qualified-review flags and limitations when the optional operational repository is configured.

## Data and security boundaries

- Uses the existing `tia_trade_requests` repository as the request authority; does not create a parallel request registry.
- Assessment persistence is a reference SQLite adapter using caller-managed connections and exact Business filtering. Authorization remains in `TIAApplication` / Foundation.
- No D03 source/evidence records are copied or recreated. `source_reference` values remain references supplied by the caller; they are not treated as validated evidence.
- Legal/compliance, customs and tax statuses remain `REVIEW_REQUIRED` when their declared inputs are present. No clearance, tax base, tariff, HS classification, legal conclusion, route schedule, freight quote or insurance premium is inferred.
- The service stores readiness assessments, not operational calculations. The existing explicit-input landed-cost calculator remains separate and unchanged.
- This is not production wiring. The repository is a caller-managed reference adapter; no production database, identity, provider, or deployment activation is implied.

## Idempotency and incremental behavior

For each module, the fingerprint includes:
- Whether that module is selected on the request.
- Only the inputs declared by that module's readiness contract.
- Each included input's value, source reference and observation timestamp.

When all seven module fingerprints match the latest assessment, the service returns the previous record with `reused=true` and writes no duplicate history row. If one or more fingerprints change, a new version is persisted; only changed modules use fresh engine results, while unchanged module results are carried forward. Changes to unrelated, unused input keys do not trigger a rerun.

## Validation coverage added

The integrated acceptance test covers:
- First assessment persistence and version 1.
- Repeated identical inputs reuse the same assessment without a new history row.
- A shipping-only input change creates version 2 and identifies shipping as the only changed module.
- Unchanged landed-cost readiness is preserved.
- History round-trip and Business-scope isolation.

Tests have been added but are not claimed as passed until an execution result is available from CI or a verified local run.


## Concurrent assessment version handling — 15 December 2026

PR #1562 adds bounded collision recovery around the existing unique
`(business_id, request_id, version)` history constraint:

- After an `OperationalAssessmentAlreadyExists` collision, the service re-reads
  the latest Business-scoped assessment before deciding what to do.
- If the concurrent winner has identical module fingerprints, the caller
  reuses that immutable assessment and creates no duplicate history row.
- If the caller's module fingerprints differ, it recomputes changed modules
  against the winning version and attempts the next version.
- Retries are bounded to three attempts. Repeated collisions produce the
  explicit `OperationalAssessmentConcurrencyConflict`; the service does not
  blindly replay indefinitely.

Deterministic tests inject both identical-input and changed-input concurrent
winners. Exact-head PR #1562 validation:
- TIA Operational Acceptance: **46 passed** (run `49630286290`).
- PostgreSQL 17 persistence conformance: **504 passed** (run `49630286256`).
- Final Enterprise Batch Acceptance: **1,055 passed, 0 failures, 0 errors,
  0 skipped** (run `49630286225`).
- TIA DB2-L AST Census and Project Activity Ledger succeeded.

Merge commit: `b0804d8fe274f6165d793bb5cc77e29221715d4f`.

This proves bounded application-level recovery under deterministic injected
concurrency. It is not a load/stress test, a production runtime composition
proof, or acceptance of W1/#521, DB2-L/#1358 or TIA production/#455.


## Two-connection PostgreSQL concurrency verification — 15 December 2026

PR #1564 verifies the collision-recovery path against a disposable PostgreSQL 17
database using two independent psycopg connections. A barrier synchronizes both
callers after their initial request read and before their first assessment-history
read, so both initially observe an empty history. One commits version 1; the
other encounters the unique-version collision, re-reads the winner and returns
the same immutable assessment as reused. The test asserts one history row only.

The service now types its request dependency against the provider-neutral
`TradeRequestRepository` protocol rather than the SQLite implementation.

Exact-head evidence for PR #1564:
- PostgreSQL 17 persistence conformance: **505 passed** (run `49631176204`).
- TIA Operational Acceptance: success.
- Final Enterprise Batch Acceptance: success.
- TIA DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger: success.

Merge commit: `2c2e2ec75b40f49fecd3de308a511d5d19729223`.

This is a deterministic two-connection concurrency test, not a load/stress
test and not proof of production runtime composition or W1/DB2-L acceptance.


## Different-input PostgreSQL concurrency verification — 15 December 2026

PR #1566 adds a second real PostgreSQL 17 two-connection race using two distinct
cargo-quantity input fingerprints. Both callers complete their initial empty
history read before proceeding. The unique-version constraint serializes the
winner and loser; the loser re-reads the committed version 1 and creates
version 2 rather than overwriting or dropping the changed request.

The test verifies:
- Both calls return distinct, non-reused immutable assessment versions 1 and 2.
- Version 2 records only `SHIPPING_FEASIBILITY` as changed.
- The unchanged landed-cost result is carried forward from version 1.
- The database retains exactly two ordered history rows, matching both
  returned records and their respective input snapshots.

Exact-head CI for PR #1566 (commit `ebd9949312926ae4ce1d0b5d1048ff64ce30695d`):
- PostgreSQL 17 persistence conformance: success (run `49633183566`).
- Final Enterprise Batch Acceptance: success (run `49633183592`).
- TIA DB2-L AST Census: success (run `49633183649`).
- Project Activity Ledger / append-event checks: success (run `49633183542`).

Merge commit: `d17edcb7c7617c8ccb7bc94aea486796d8675aaa`.

Together with PR #1564, this covers same-input reuse and different-input
version advancement under deterministic two-connection PostgreSQL races. It
does not constitute load/stress testing, production runtime composition
acceptance, or closure of W1/#521, DB2-L/#1358 or TIA production/#455.


## Operational input source appraisal metadata — pending integrated acceptance

The current implementation extends the immutable `OperationalInput` snapshot without adding a parallel repository or database table:

- Declared origin: `unclassified` (legacy-safe default), `source_stated`, `owner_provided` or `analyst_assumption`.
- Verification/appraisal state: `unassessed` (legacy-safe default), `verified`, `unverified`, `conflicting`, `stale`, `not_found`, `inaccessible` or `not_stated`.
- Separate source publication, source observation, TIA collection and validity timestamps; exact source/evidence references; a narrative confidence note; and explicit assumption rationale.
- Source-stated inputs require a source reference, evidence reference(s), observation time and collection time. Analyst assumptions require an explicit rationale. Legacy inputs remain `unclassified/unassessed`; no provenance is inferred from a bare source URL/reference.
- `confidence_note` is descriptive text, not a numeric score or universal source ranking. `verification_state` is recorded appraisal metadata; it does not itself prove D03 policy approval, source permission, evidence integrity, independent corroboration or legal clearance.
- Every provenance field participates in the module-local fingerprint. A change to source/appraisal metadata reruns only modules that consume that input; unrelated module results remain carried forward.
- The authenticated assessment API and unified report expose the exact persisted provenance metadata. Historical JSON without the new fields remains readable through explicit defaults; no new table or migration is introduced.

This section describes the implementation under review; acceptance remains pending exact-head CI and merge. Synthetic test evidence is not live source verification.


## Operational input provenance/reporting — merged acceptance record

PR #2069 merged as `6113cbdd78cf7cc826cfab902f6134d39518d7d5` from exact head `f8516d917e5aab0a654fa19803fcbef9a5811f72`. Exact-head PostgreSQL Conformance, TIA Operational Acceptance, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger passed.

The merged implementation persists operational input origin, appraisal state, source/evidence references, publication/observation/collection/validity timestamps, narrative confidence notes and assumption rationale in the existing immutable assessment JSON. Metadata participates in module-local fingerprints and is exposed by the authenticated API and unified report. Legacy JSON defaults to `unclassified/unassessed`; no new table or migration was introduced. Verification labels and source references are descriptive metadata only, not proof of D03 authorization, source rights, evidence integrity, independent corroboration or legal clearance.

Next acceptance work: test one-module-only resumption and open-item recomputation, exact assessment-version/report provenance, and the composed authenticated PostgreSQL API journey with Business-scope isolation. Keep all production gates unchanged.
