# W1 A10 — Foundation append and denial-preservation current-main revalidation

**Date:** 2026-12-09  
**Baseline:** `main` at `587fb0582ad90142b2a3e73f023ec3c0aa596708`  
**Review type:** Read-only source and existing-test revalidation  
**Scope:** Foundation scoped/legacy authorization denial preservation and generic audit append acknowledgement/read-back contract. No runtime acceptance or implementation authorization.

## 1. Executive determination

The older A10 denial-preservation reconciliation on the stale PR #1067 describes a pre-fix behavior and must not be merged unchanged.

Current main now routes the inspected scoped Group/Company/Business and legacy Business authorization denial paths through `ScopedAccessMixin._append_denial_audit`. That helper catches an append exception, emits only a fixed diagnostic message plus a fixed failure code and exception type, and also swallows a diagnostic logger failure. The authorization method then raises its intended `AccessDeniedError` or `RecordNotFoundError`.

This is **bounded caller-result preservation**, not durable exception recording or proof that the denial event was persisted. The generic Foundation append acknowledgement and same-event resolution contract remains open.

## 2. Exact current-main source evidence

| Source | Current-main blob SHA | Revalidated fact |
|---|---|---|
| `src/group_foundation/scoped_access.py` | `1e7d4f7e26d07f1a93a80c2fcdec26aa67b4d748` | `_append_denial_audit` catches repository append exceptions; emits fixed `authorization_denial_audit_append_failed` and exception type; swallows logger-handler failure. `require_scope` uses the helper before raising denial/not-found. |
| `src/group_foundation/access_control.py` | `33c03729b86a7256a9b84586ca99ec4678a035a3` | Legacy `AccessController.require` routes observed Business-not-found, permission, employee, assignment, role-permission, identity, grant and Owner-approval denials through the same helper. |
| `src/group_foundation/repository.py` | `af4ec7413a4a4f634fe77f022322256adea49528` | Generic Protocol remains `append_audit(event) -> None`; list filters only by correlation ID, resource type and resource ID. No typed append result or exact event-ID lookup is declared. |
| `src/group_foundation/sqlite_repository.py` | `2f162280d7d5aad8142144e84b4416258752330c` | SQLite append inserts the row then updates the in-memory read model; method returns no receipt and does not itself own/commit a transaction. Filtered reads order by `occurred_at, rowid`, without a pinned snapshot/completeness result. |
| `tests/test_scoped_access_control.py` | `10ea8c12351a836bd1da52e823009e523d868afc` | Current tests include scoped denial append failure, missing-scope append failure, legacy Business-not-found append failure, and diagnostic logger failure. |

The in-memory adapter remains a unit-test/reference implementation, not durable production storage. SQLite remains a development/reference adapter; this review selects no production persistence provider.

## 3. What is implemented and what is not

### 3.1 Implemented in the inspected authorization paths

- A failed denial-audit append no longer replaces the intended scoped or legacy Business denial/not-found result.
- The local diagnostic allowlist is bounded to a fixed message, fixed failure code and exception type name; raw exception text, actor ID and scope ID are not intentionally included.
- A diagnostic logger-handler failure is swallowed so it does not replace the primary denial.
- Existing focused tests assert representative scoped and legacy not-found behavior and a scoped denial where the append and logger fail.

### 3.2 Coverage limitations

- The tests do not individually inject append failure into every denial branch in `require_scope` and legacy `AccessController.require`; source inspection shows the branches share the helper, but branch-exhaustive fault coverage is not claimed.
- The inspected legacy test covers Business-not-found; it does not by itself prove each legacy permission/employee/assignment/identity/grant/Owner-approval branch.
- These tests establish caller-result preservation under a test double that raises. They do not model commit-then-lost-ack, durable exception capture, alert delivery, notification acknowledgement, operator receipt or an independent failure domain.
- Allowed-path audit append failure is separate and is not resolved by the denial helper.

## 4. Generic Foundation append acknowledgement remains open

Current main retains these constraints:

1. `RegistryRepository.append_audit(event) -> None` provides no typed `COMMITTED / REJECTED / UNKNOWN` result.
2. `AuditEvent.event_id` is caller-supplied, but the Protocol does not define stable identity derivation/reuse across retries or same-ID conflict semantics.
3. `list_audit_events` has no event-ID filter, pinned snapshot, cursor, high-water mark, count, terminal proof or completeness assertion.
4. A normal return does not state whether append committed independently or joined a caller-owned transaction.
5. An exception does not prove non-commit. An empty filtered read does not prove non-commit without an accepted consistency/completeness contract. Duplicate identity alone does not prove equal immutable content.
6. Selected TIA reconciliation/model-usage relays implement narrower deterministic-ID append-or-confirm behavior and exact immutable-field comparison. Those producer-specific paths are not a generic Foundation conformance guarantee.

Required future contract decisions remain: stable event identity, append outcome semantics, transaction ownership/commit boundary, exact same-event resolution and consistency, immutable-field comparison, adapter conformance, exact-scope history access, source/action coverage, and D01 handling of UNKNOWN without blind retry or false acknowledgement.

## 5. Required follow-up evidence

- Add branch-specific denial append-failure tests for all scoped and legacy denial branches, or document a justified parameterized proof that exercises each branch while asserting no protected operation occurs.
- Keep allowed-evaluation append failures separate from denial tests.
- Define Foundation-specific commit/acknowledgement and same-event resolution semantics before attempting a generic commit-then-lost-ack conformance test.
- Test caller-owned transaction rollback, standalone append commit boundary, duplicate same-ID/same-content, same-ID/conflicting-content, unavailable read-back and restart/reopen for every supported adapter.
- Preserve `UNKNOWN` when commit/read-back is ambiguous; no blind retry with a new event ID and no source-outbox acknowledgement on an unresolved result.
- Establish the governed operational exception channel separately; local logging is not durable incident or notification delivery.

## 6. Status and authorization boundary

This packet revalidates source and existing test definitions only. No application tests were run by this review; no test pass is claimed from this increment.

- Scoped and legacy denial preservation: **IMPLEMENTED for inspected paths; representative fault tests exist; branch-exhaustive evidence remains incomplete.**
- Generic Foundation append acknowledgement / transaction ownership / same-event resolution: **OPEN / NOT ESTABLISHED.**
- GAP-07 complete history enumeration: **OPEN.**
- Durable independent exception/notification channel: **OPEN / NOT PROVEN.**
- A10 remains OPEN pending generic append contract and required coverage.
- A9 remains OPEN / NOT PROVEN; D01/D02/D04 and Architecture/Security acceptance remain open.
- W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 NOT ACCEPTED; mandatory production gates NOT PROVEN; TIA production integration remains after accepted W7.

No runtime, test, schema, API, permission, provider, credential, key, telemetry, retention, export, replay, restore, deployment or production behavior changed.
