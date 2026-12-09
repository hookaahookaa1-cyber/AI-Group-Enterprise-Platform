# D02-W1-FND055-001 — Nested SQLite Reference Transaction Semantics

**Decision date:** 2026-12-09  
**Department:** D02 Technology & AI Systems  
**Authority:** DEC-AUTH-001 as clarified by DEC-AUTH-002; D02 remit under DEC-W1-001  
**Status:** APPROVED — bounded SQLite reference-adapter transaction behavior  
**Related:** Issue #521; FND-055; `src/group_foundation/sqlite_repository.py`; `tests/test_decision_policy_governance.py`.

## 1. Decision

Within the existing SQLite reference adapter, every nested `SQLiteRegistryRepository.transaction()` scope MUST use an isolating SQLite SAVEPOINT rather than silently joining the outer transaction without a nested rollback boundary.

- The outermost repository transaction continues to own `BEGIN IMMEDIATE`, `COMMIT` and full `ROLLBACK`.
- A nested scope creates a unique savepoint. On success it releases that savepoint; it does not commit the outer transaction.
- On nested failure it rolls back to and releases only that savepoint, then reloads the in-memory read model from the connection's current transaction view.
- Earlier successful outer work remains pending in the outer transaction and may be committed by its owner. Failed nested writes and their audit append must not survive merely because the outer caller catches the nested exception.
- A caller-owned SQLite transaction receives the same nested savepoint isolation; the repository must not commit or roll back the caller's outer transaction.

## 2. Rationale and bounded scope

The prior implementation detected an already-active SQLite transaction and simply joined it. If a nested governance service mutated a record, its audit append then raised, and the outer caller caught that exception, the outer transaction could exit normally and commit the mutation without its paired audit event. A SAVEPOINT makes the nested service's mutation-plus-audit unit independently rollbackable while preserving the outer transaction owner's control.

This decision applies only to `SQLiteRegistryRepository`, the local/reference adapter. It does not select SQLite for production, define distributed or cross-database transactions, or establish a platform-wide production Unit-of-Work contract.

## 3. Required conformance evidence

1. Fault-inject append-then-error inside a nested governance service; verify both the decision/policy mutation and inserted audit event are rolled back from the nested savepoint.
2. Catch that nested failure inside an outer repository transaction; verify unrelated earlier outer work can commit and the failed nested work does not.
3. Verify successful nested work is still rolled back if the outer transaction later fails.
4. Verify a caller-owned connection transaction remains open after nested service success and is committed only by its owner; inject a nested append-then-error, catch it, and prove the savepoint rolls back while the caller-owned outer transaction remains usable.
5. Verify the in-memory read model is refreshed after nested rollback and agrees with the current connection transaction view.

## 4. Explicit non-decisions

This decision does not define rollback-to/release cleanup failure handling, outer rollback-only or connection-quarantine semantics, read-model invalidation after cleanup failure, caller-visible original-vs-cleanup error precedence, typed COMMITTED / REJECTED / UNKNOWN acknowledgements, lost-COMMIT-ack recovery, stable audit event identity, same-event retry/read-back, actor/principal mapping, D04 reason-field treatment, independent witness durability, production database conformance, schema migration, provider selection, permissions, retention, deployment or production operation. Those remain separately gated under W1 / Issue #521.

FND-055 therefore remains PARTIAL / OPEN after the nested SQLite failure-isolation increment. D05 EC-03/EC-04 policy boundaries are unchanged; AD-040 independent assurance remains NOT ASSIGNED / NOT STARTED.


## 5. Post-decision cleanup-failure evidence — 2026-12-09

The approved D02-W1-FND055-001 decision covers normal nested SAVEPOINT creation, success release, failure rollback/release and read-model reload when those cleanup statements succeed. It does not approve behavior when ROLLBACK TO SAVEPOINT or RELEASE SAVEPOINT itself fails.

PR #1236 adds `test_nested_savepoint_cleanup_failure_can_be_caught_and_committed`. It proves that an injected ROLLBACK TO failure masks the original nested audit-append exception; the outer caller can catch the cleanup error and commit, persisting the nested Company/Business/provisioning/audit writes. This is a demonstrated failure mode, not an extension or amendment of D02-W1-FND055-001.

A separate D02 decision is required for rollback-only propagation, connection quarantine/read-model invalidation, caller-visible error precedence and RELEASE SAVEPOINT failure handling. No runtime remediation is authorized by this addendum.


## 5. Supplemental decision — 2026-12-09

D02-W1-FND055-002 separately defines the failure policy when SAVEPOINT cleanup itself fails. It adopts rollback-only/quarantine for the SQLite reference adapter, blocks public repository reads/writes while quarantined, rolls back repository-owned outer transactions, preserves caller ownership of externally managed transactions, and defines bounded cleanup-failure metadata. See [D02-W1-FND055-002](W1_D02_FND055_SAVEPOINT_CLEANUP_QUARANTINE_DECISION_2026-12-09.md). The original decision's normal nested SAVEPOINT semantics remain unchanged.
