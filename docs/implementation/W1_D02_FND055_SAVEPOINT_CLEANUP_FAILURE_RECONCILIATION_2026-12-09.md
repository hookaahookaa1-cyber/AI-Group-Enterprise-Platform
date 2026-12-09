# W1 D02 — FND-055 Nested SAVEPOINT Cleanup-Failure Reconciliation

**Date:** 2026-12-09  
**Baseline:** `main` at `435fa9022d3050fbef5cce352242942a4438b78f` (post-PR #1236)  
**Status:** BOUNDED SOURCE / TEST REVIEW — NORMAL SAVEPOINT ISOLATION IMPLEMENTED; ROLLBACK-TO CLEANUP-FAILURE HAZARD CHARACTERIZED; D02 REMEDIATION DECISION OPEN  
**Related:** Issue #521; FND-055; D02-W1-FND055-001; PR #1171; `src/group_foundation/sqlite_repository.py`; `tests/test_decision_policy_governance.py`; `W1_FND055_NESTED_TRANSACTION_FAILURE_PROPAGATION_D02_PROPOSAL_2026-12-08.md`.

## 1. Scope

This review examines only failures while the SQLite reference repository is trying to clean up a nested SAVEPOINT after the nested operation itself has already failed. It does not reverse the approved SAVEPOINT behavior, claim an observed production incident, or authorize a runtime change.

## 2. Established normal behavior

PR #1171 (`b6efc8e7de7a0db11802ef748c50f19ffe1b61de`) implemented D02-W1-FND055-001:

- The outermost `SQLiteRegistryRepository.transaction()` owns `BEGIN IMMEDIATE`, `COMMIT` and full `ROLLBACK`.
- A nested scope creates a unique SAVEPOINT.
- Nested success releases the SAVEPOINT without committing the outer transaction.
- A nested operation exception attempts `ROLLBACK TO SAVEPOINT`, then `RELEASE SAVEPOINT`, then reloads the in-memory read model from the connection's current transaction view.
- Existing regressions prove ordinary append-then-error isolation for the four GovernanceService audit callers, nested-success/outer-rollback behavior, caller-owned connection transaction ownership, and FND-074 Company Factory nested provisioning failure isolation.

The PR's exact-head Final Enterprise Batch run `48219556091` and Project Activity Ledger run `48219665091` succeeded. This is reference SQLite evidence only.

## 3. Current cleanup implementation boundary

Current `SQLiteRegistryRepository.transaction()` uses this ordering on a nested exception:

1. If a SAVEPOINT exists and the connection reports an active transaction, execute `ROLLBACK TO SAVEPOINT {savepoint}`.
2. Execute `RELEASE SAVEPOINT {savepoint}`.
3. Call `_load_records()` to refresh the in-memory read model.
4. Re-raise the original nested operation exception.

The cleanup statements are not wrapped in a separate recovery boundary. The repository has no explicit `rollback_only`, `transaction_poisoned` or equivalent state checked by the outer transaction before commit. If either cleanup statement raises, control exits before `_load_records()` and before the original nested exception is re-raised. The cleanup exception becomes caller-visible.

The source does not prove that SQLite will always remain in a particular state after an I/O/cleanup failure. It does establish that the repository has no explicit contract that the connection is quarantined, the outer transaction is forced to roll back, or a caller is prevented from catching the cleanup error and later attempting to commit.

## 4. Missing conformance evidence

The earlier FND-055 D02 proposal's fault matrix includes:

> Nested savepoint rollback fails — ROLLBACK TO / RELEASE fails — outer transaction must not be reported as cleanly usable; mark/quarantine connection state and surface explicit failure.

Current focused tests inject failures from the audit append after a successful insert. They do not inject failure from the SAVEPOINT cleanup SQL itself. Bounded source search found no test for failed `ROLLBACK TO SAVEPOINT` or failed `RELEASE SAVEPOINT`, and no rollback-only/poisoned transaction state in the inspected Foundation SQLite repository.

Therefore:

- Normal nested operation failure isolation: IMPLEMENTED / TESTED for the inspected SQLite reference paths.
- Failure of `ROLLBACK TO SAVEPOINT`: UNKNOWN / NOT_PROVEN.
- Failure of `RELEASE SAVEPOINT`: UNKNOWN / NOT_PROVEN.
- Outer transaction quarantine/forced rollback after cleanup failure: NOT ESTABLISHED.
- In-memory read-model consistency after cleanup failure: NOT ESTABLISHED.

This is a source/test evidence gap, not a claim that a real cleanup failure has occurred.

## 5. Recommended closure evidence (not an accepted implementation choice)

1. Define whether any nested cleanup failure poisons the entire outer transaction and prevents further repository operations/commit.
2. Inject `ROLLBACK TO SAVEPOINT` failure and `RELEASE SAVEPOINT` failure separately using a controlled connection/fault adapter.
3. Prove that an outer caller cannot catch the cleanup exception and commit partial nested mutation/audit state.
4. Prove how the connection is rolled back, quarantined or disposed when its transactional state is uncertain.
5. Prove the in-memory read model is not presented as authoritative after cleanup failure; refresh only after a verified rollback boundary.
6. Preserve the original operation failure and cleanup failure as distinct, bounded diagnostics under the applicable D01/D02 exception policy. Do not retain arbitrary exception objects, messages, causes or provider payloads in durable records.

No runtime implementation is authorized by this review. Any change to transaction semantics must follow the accepted D02 contract and existing Owner/architecture guardrails.

## 6. Disposition and non-authorization

**FND-055 remains PARTIAL / OPEN.** D02-W1-FND055-001 closes ordinary nested SAVEPOINT behavior for the SQLite reference adapter only. PR #1236 adds a test-only characterization proving that a failure of ROLLBACK TO SAVEPOINT can mask the original nested audit-append failure and permit nested writes to persist if the outer caller catches the cleanup error and commits. This is a demonstrated hazard, not an accepted behavior or remediation.

The RELEASE SAVEPOINT failure branch, outer rollback-only/quarantine semantics, read-model invalidation, caller-visible error precedence, typed Foundation audit acknowledgement, stable event identity, actor/principal mapping, D04 reason treatment, independent witness durability, production database conformance and AD-040 remain open.

PR #1236 changed tests only; no local tests were run. No runtime, schema, API, permission, provider, credential, key, telemetry, retention/export, deployment or production setting changed. W1 / Issue #521 remains OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED; W2–W7 remain NOT ACCEPTED.


## 7. ROLLBACK TO SAVEPOINT cleanup-failure characterization — 2026-12-09

PR #1236 adds `test_nested_savepoint_cleanup_failure_can_be_caught_and_committed` to `tests/test_strategy_company_provisioning.py`:

1. A test-only SQLite connection subclass injects an OperationalError **before** executing `ROLLBACK TO SAVEPOINT`.
2. The Company Factory nested operation first inserts Company/Business/provisioning/audit rows; the test audit wrapper then raises the original append error.
3. The nested transaction cleanup attempts `ROLLBACK TO SAVEPOINT`, but the injected cleanup error replaces/masks the original append error. No rollback-only marker or connection quarantine is set.
4. The outer caller catches the cleanup error and exits its own transaction normally. The outer COMMIT persists the nested Company, Business, provisioning record and audit event alongside an unrelated outer employee write.
5. A fresh file-backed connection confirms the persisted state.

This demonstrates the exact hazard: **nested cleanup failure can defeat savepoint isolation if the outer caller catches the cleanup exception and commits.** The test uses a synthetic fault injection, not a real disk/device failure. It does not test RELEASE SAVEPOINT failure. The result must not be treated as acceptable transaction behavior.

**D02 decision required before remediation:** decide whether cleanup failure marks the outer transaction rollback-only, quarantines the connection and invalidates the in-memory read model; define caller-visible precedence for original-operation vs cleanup failure; and add separate RELEASE-failure coverage. No runtime fix is authorized by this characterization.


## 8. D02 remediation proposal — 2026-12-09

A separate proposal, `W1_D02_FND055_SAVEPOINT_CLEANUP_FAILURE_REMEDIATION_PROPOSAL_2026-12-09.md`, recommends per-connection rollback-only/quarantine after any ROLLBACK TO or RELEASE SAVEPOINT cleanup failure. It would prevent outer COMMIT, block further repository operations, invalidate the in-memory read model until rollback is confirmed, and define closed failure descriptors. Caller-visible error precedence and descriptor shape remain explicit D02/Owner decisions. This proposal is not approved and authorizes no runtime change.


## 7. Remediation decision and implementation checkpoint — 2026-12-09

D02-W1-FND055-002 approves rollback-only/quarantine for the SQLite reference adapter. The implementation branch `fix/w1-fnd055-savepoint-cleanup-quarantine-20261209-r2` adds bounded failure descriptors, blocks public repository reads/writes while quarantined, rolls back repository-owned outer transactions, preserves caller-owned transaction control, and keeps the repository quarantined when full rollback/reload fails. Separate ROLLBACK TO, RELEASE and full outer ROLLBACK fault tests are included. Application/test head `fc03791a1c6ddecfc58f8679c699521bf1e6701c` passed Final Enterprise Batch run #48381388101 (1,016 passed, 0 failures/errors/skips), including the focused 302-test Foundation persistence step; Activity Ledger #48381388068 succeeded. Documentation-only head `80b29b543516a4e4769b4de9a7b8b013223b8f97` also passed Final Enterprise Batch run [#48381715947](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48381715947) (1,016 passed, 0 failures/errors/skips); Activity Ledger #48381715931 succeeded. Further closeout edits in this PR are documentation-only and will be validated by required PR checks before merge. This is PR validation evidence, not yet merged or accepted implementation evidence. FND-055 remains PARTIAL / OPEN for the independent acknowledgement, identity, actor, D04 and durability gaps.
