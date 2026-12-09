# W1 D02 — FND-055 SAVEPOINT Cleanup-Failure Remediation Proposal

**Date:** 2026-12-09  
**Status:** DRAFT — FOR D02 / OWNER REVIEW; NOT APPROVED  
**Related:** FND-055; D02-W1-FND055-001; PR #1236; Issue #521; `sqlite_repository.py`; `test_nested_savepoint_cleanup_failure_can_be_caught_and_committed`.

## 1. Problem and verified evidence

Normal nested SAVEPOINT behavior is implemented under D02-W1-FND055-001. PR #1236 adds a test-only fault injection showing that when `ROLLBACK TO SAVEPOINT` itself fails:

1. The nested audit append raises its original operation error.
2. Cleanup raises a second OperationalError before rollback executes, masking the original error.
3. The nested context does not mark the outer transaction rollback-only or quarantine the connection.
4. The outer caller catches the cleanup error and commits normally.
5. Nested Company/Business/provisioning/audit writes persist alongside unrelated outer work, confirmed through a fresh file-backed connection.

This is a demonstrated hazard, not accepted behavior. RELEASE SAVEPOINT failure and outer ROLLBACK failure remain untested.

## 2. Desired safety invariant

If a nested SAVEPOINT cannot be rolled back or released, the connection's transaction state must not be treated as cleanly usable. No caller may catch the cleanup error and then successfully commit uncertain nested writes. The repository's in-memory read model must not be treated as authoritative until the transaction outcome is confirmed and the model is reloaded from the durable connection state.

## 3. Options for D02 decision

| Option | Behavior | Assessment |
|---|---|---|
| **A — rollback-only + quarantine (recommended)** | Any ROLLBACK TO or RELEASE failure marks the connection's outer transaction rollback-only and quarantines the repository. Further repository operations and outer COMMIT are rejected. The outer owner must perform a full ROLLBACK; read-model state is invalid until rollback is confirmed and reloaded. | Strongest protection against catch-and-commit of uncertain nested writes while preserving the outer transaction owner's responsibility for final rollback. Requires explicit per-connection transaction state and tests. |
| B — force full outer rollback from nested scope | The nested context immediately rolls back the entire connection transaction and invalidates all outer work. | Fail-closed but violates normal outer transaction ownership and can surprise callers; D02 must explicitly approve this semantic change if selected. |
| C — propagate cleanup exception only | The nested context raises the cleanup error and leaves outer transaction state usable. | Insufficient; PR #1236 demonstrates the caller can catch it and commit nested writes. |
| D — retry cleanup automatically | The repository retries ROLLBACK TO / RELEASE after an initial failure. | Not recommended without a defined transient-error model; repeated cleanup can further obscure transaction state and error precedence. |

**Recommendation:** Option A. Do not implement until D02/Owner approves the state model and caller-visible error contract.

## 4. Required behavior if Option A is approved

1. Store rollback-only/quarantine state per SQLite connection/outer transaction, not as a process-global flag.
2. On any ROLLBACK TO or RELEASE failure, atomically mark the transaction frame rollback-only and the repository unavailable for further reads/writes/commit.
3. When the outer owner exits, force full ROLLBACK regardless of whether the nested cleanup error was caught. If full rollback fails, close/quarantine the connection and classify transaction outcome UNKNOWN; never reuse it.
4. Do not reload or expose the in-memory read model while transaction state is uncertain. Reload only after confirmed full rollback; otherwise retain quarantined state and require a fresh connection.
5. Preserve a bounded failure descriptor for the original operation and cleanup operation. Do not persist raw exception objects, messages, args, causes, context, tracebacks or arbitrary metadata.
6. D02 must decide caller-visible precedence: cleanup failure as primary (recommended because the connection is unusable) with a closed descriptor for the original operation failure, or another explicitly specified contract. No implicit raw exception chaining policy is assumed.

## 5. Required test matrix

- Existing nested failure with successful ROLLBACK TO + RELEASE: outer caller catches; unrelated outer work commits; nested work/audit absent.
- ROLLBACK TO fails before execution: outer caller catches; outer COMMIT is rejected and full outer ROLLBACK occurs; nested and outer writes absent.
- RELEASE fails after successful ROLLBACK TO: connection is still quarantined; outer COMMIT is rejected; no nested writes persist.
- Cleanup error escapes outer caller: full rollback still occurs; error precedence and descriptor are exact.
- Full outer ROLLBACK fails: connection is closed/quarantined; subsequent operations rejected; outcome remains UNKNOWN.
- Read-model access while quarantined is rejected; after confirmed rollback and fresh reload it matches durable state.
- Multiple nested SAVEPOINT levels: inner cleanup failure quarantines the entire outer transaction.
- Nested success followed by outer rollback and nested failure with successful cleanup followed by outer commit continue to satisfy D02-W1-FND055-001.

## 6. Non-authorization

This is a proposal only. It does not approve or implement runtime behavior, schema/API changes, connection wrappers, new exception types, audit events, production settings or deployment. D02/Owner must approve the failure-state semantics, caller-visible precedence and test matrix before implementation. FND-055 remains PARTIAL / OPEN; W1/#521 remains OPEN / BLOCKING W2.


## 7. Decision outcome — 2026-12-09

This proposal was superseded by approved D02 decision **D02-W1-FND055-002**, which adopts Option A with a bounded caller-visible failure descriptor, repository-owned outer rollback, public repository quarantine, caller-owned transaction preservation and explicit full-rollback-failure handling. See [the approved decision](W1_D02_FND055_SAVEPOINT_CLEANUP_QUARANTINE_DECISION_2026-12-09.md) and Master Execution Plan §17.118. This historical proposal is retained for its alternatives and rationale; its NOT APPROVED status applies only as of its creation.
