# W1 A10 — Foundation denial preservation reconciliation

**Date:** 2026-12-08  
**Status:** Bounded source and test-evidence reconciliation — OPEN; no runtime fix or acceptance  
**Inspected revision:** `c9fd5f86e00d94ad4dab6c1d6f56d8a4bae897c4`  
**Related:** EC-01/EC-02 exact source maps; W1_EC01_EC02_DENIAL_APPEND_FAULT_TEST_INVENTORY_2026-12-07.md; ARCHSEC_W1_EC12_TECHNICAL_REVIEW.md; D01 operational exception-channel constraints.

## 1. Purpose and evidence rule

A10 asks whether a Foundation authorization denial remains the caller-visible denial when its audit append fails. A normal denial test is not a fault test. A test that deliberately injects append failure and observes a different exception characterizes a defect; it is not a passing regression.

This record distinguishes source-confirmed behavior, bounded test inventory, required tests and unresolved operational evidence. No test was run for this increment.

## 2. Source-confirmed denial/append sequence

### 2.1 Group / Company / Business scoped authorization

In `src/group_foundation/scoped_access.py`, `ScopedAccessMixin._audit_scope_denial` constructs a Foundation `AuditEvent` with outcome `denied` and calls `repository.append_audit` directly.

`require_scope` invokes that helper before raising the intended exception on each observed denial branch:
- nonexistent or inconsistent Group/Company/Business scope → `RecordNotFoundError`;
- missing/inactive permission catalogue entry → `AccessDeniedError`;
- actor not registered as an employee → `AccessDeniedError`;
- no active assignment covering the requested scope → `AccessDeniedError`;
- no active role-permission mapping → `AccessDeniedError`;
- no active subject permission grant → `AccessDeniedError`;
- linked workforce identity not Active → `AccessDeniedError`;
- missing explicit Owner approval for Owner-reserved action → `AccessDeniedError`.

If `append_audit` raises, control does not reach the intended raise statement. The append exception therefore replaces the authorization denial or not-found result. This is a source-confirmed failure mode, not a hypothetical concern.

### 2.2 Legacy Business authorization

In `src/group_foundation/access_control.py`, `AccessController.require` similarly appends a denied Foundation event inline before raising on missing Business, inactive/missing permission, unknown employee, missing assignment, missing role-permission mapping and other denial branches in the method.

The same structural risk exists: an append exception can replace the intended `AccessDeniedError` or `RecordNotFoundError`. The bounded fault-test inventory did not locate an equivalent injected-append test for this legacy path; absence outside that search is not claimed.

### 2.3 Allowed-path audit failures are distinct

Successful authorization also appends an `allowed` event before returning. Failure of that append is an evidence/availability failure on an allowed evaluation, not an authorization denial. It must not be relabelled as DENIED, and it must not be interpreted as proof that the allowed result was durably recorded. A10's denial-preservation result does not settle allowed-path semantics.

## 3. Existing test evidence

The bounded inventory identifies:

- `tests/test_scoped_access_control.py::test_denial_audit_append_failure_replaces_scoped_access_denial`: explicitly injects append failure and observes RuntimeError replacing AccessDeniedError. **Defect characterization only.**
- Normal allow/deny/scope tests: exercise ordinary authorization, not append-failure behavior.
- `tests/test_foundation.py` AccessController tests: ordinary Business authorization; no equivalent injected append-failure case was found in the bounded search.
- Selected session/revocation/inventory transaction tests: successful mutation/session paths, not Foundation denial-preservation paths.

The inventory itself states that no tests were executed for that review. No tests were run in this A10 increment either.

## 4. Required conformance matrix before closure

| Source path | Injected failure | Required caller-visible result | Required side-effect/evidence assertions |
|---|---|---|---|
| `require_scope`: permission/assignment/grant/identity/Owner denial | definite append rejection | original `AccessDeniedError` | no protected operation; no allow; exact requested scope unchanged; append failure separately classified |
| `require_scope`: missing/inconsistent scope | definite append rejection | original `RecordNotFoundError` | not relabelled as authorization denial; no scope widening or protected operation |
| `AccessController.require`: Business authorization denial | definite append rejection | original `AccessDeniedError` | no protected operation; actor and Business scope unchanged |
| `AccessController.require`: missing Business | definite append rejection | original `RecordNotFoundError` | not relabelled as authorization denial |
| Both paths | commit may have occurred but acknowledgement is lost | original authorization result remains stable; audit append state is UNKNOWN | same-event identity resolution; no blind duplicate append; no fabricated durable acknowledgement |
| Both paths | exception wrapper/logging | original exception semantics preserved | no raw sensitive reason/credential data leaked; operational failure separately represented |
| Allowed evaluation | append rejection or lost acknowledgement | source-specific allowed-evaluation failure contract | never mislabel as DENIED; do not claim durable allowed evidence |

These are required tests and assertions, not tests claimed to exist or pass. The matrix must be implemented against an accepted source-specific contract and exact adapter semantics.

## 5. Exception-channel and operational boundary

D01 evidence does not establish a trusted exact-scope incident-creation API, stable idempotent incident identity, trusted notification creation/acknowledgement API or external delivery receipt for this failure.

Therefore this reconciliation does not:
- call low-level incident or inbox persistence as a trusted substitute;
- introduce a parallel exception queue or second effect journal;
- claim alert delivery, paging or human acknowledgement;
- turn a missing exception channel into a reason to grant access or suppress the original denial.

Until a governed operational channel and its acknowledgement are proven, the audit/exception evidence state remains UNKNOWN / NOT_PROVABLE while the original denial remains the caller-visible result.

## 6. Scope and disposition

**A10: SOURCE MAPPED; DENIAL-APPEND FAILURE DEFECT CHARACTERIZED FOR SCOPED PATH; LEGACY PATH FAULT COVERAGE NOT PROVEN; FIX, REGRESSION TESTS AND EXCEPTION EVIDENCE OPEN.**

No runtime fix, API, schema, permission, provider, credential, key, exception queue, incident/notification API, retention rule, replay/restore action, deployment or production behavior is approved. This is documentation/source reconciliation only.

Preserve routine authorized Group-wide commercial reads, research, verification, comparison and coordination as low-friction. Audit witness eligibility and audit-history completeness are not access-control gates.

W0 ACTIVE / NOT CLOSED. W1/#521 OPEN / BLOCKING W2. W2–W7 NOT ACCEPTED. Three mandatory production gates NOT PROVEN. TIA production integration remains after accepted W7. PR #1067 remains Draft and must not be merged automatically.
