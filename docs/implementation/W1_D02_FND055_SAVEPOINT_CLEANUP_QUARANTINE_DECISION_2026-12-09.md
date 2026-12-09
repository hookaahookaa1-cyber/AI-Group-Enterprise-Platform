# D02-W1-FND055-002 — SQLite SAVEPOINT Cleanup-Failure Quarantine

**Decision date:** 2026-12-09  
**Department:** D02 Technology & AI Systems  
**Authority:** DEC-AUTH-001 as clarified by DEC-AUTH-002; D02 remit under DEC-W1-001  
**Status:** APPROVED — bounded SQLite reference-adapter failure policy  
**Related:** D02-W1-FND055-001; Issue #521; FND-055; PRs #1236–#1238; `src/group_foundation/sqlite_repository.py`.

## 1. Decision

Adopt **Option A — rollback-only plus repository/connection quarantine** from the D02 remediation proposal.

A failure while cleaning up a nested `SQLiteRegistryRepository.transaction()` SAVEPOINT is a fatal transaction-integrity failure, not an ordinary nested operation failure. The repository MUST:

1. Quarantine the repository/connection binding if `ROLLBACK TO SAVEPOINT`, `RELEASE SAVEPOINT`, or the required post-cleanup read-model refresh fails.
2. Reject all subsequent public repository reads and writes while quarantined. Only the transaction guard (which rejects use) and `close()` remain callable.
3. Prevent an outer repository-owned transaction from committing after a nested cleanup failure, even if the nested error was caught.
4. Keep the in-memory read model unavailable until a full rollback is confirmed and the model is successfully reloaded.
5. Expose only a closed failure descriptor: cleanup stage and bounded exception type names. Do not expose or persist raw exception messages, arguments, SQL parameters, causes, context or tracebacks.

The state is held by the single `SQLiteRegistryRepository` instance bound to a Foundation SQLite connection. Composed domain stores may share that raw connection; they must not create a second Foundation registry adapter for the same connection.

## 2. Outer transaction ownership

### Repository-owned outer transaction

If the failed nested scope is inside an outer transaction owned by the repository:

- The outer transaction becomes rollback-only.
- On outer-context exit, whether the nested error was propagated or caught, the repository attempts a full outer `ROLLBACK`. Earlier unrelated writes in that outer unit are intentionally lost because transaction integrity is uncertain.
- Only after the rollback succeeds may the repository reload its in-memory read model and become usable again.
- If full rollback or read-model recovery fails, the repository remains quarantined. If it owns the SQLite connection, it closes it; otherwise it leaves connection disposal to its owner.
- If the nested error was caught, outer-context exit raises `SQLiteTransactionAbortedError`, not success.

### Caller-owned outer transaction

If the SQLite connection was already in a transaction before the repository context was entered:

- The repository MUST NOT commit or roll back that caller-owned transaction. This preserves D02-W1-FND055-001.
- The repository remains quarantined and rejects public reads/writes and further transaction use.
- The external transaction owner must explicitly roll back and discard the connection/repository. It must not commit or reuse a transaction whose SAVEPOINT cleanup failed.

This is a caller contract boundary: the repository cannot prevent an external owner from issuing raw SQLite statements directly on a caller-owned connection. Such direct commit/reuse after quarantine is outside the supported contract.

## 3. Normal behavior remains unchanged

- A nested operation failure whose SAVEPOINT rollback, release and read-model refresh all succeed remains isolated to that SAVEPOINT; unrelated outer work may still commit.
- Successful nested work releases only its SAVEPOINT; the outer owner still controls COMMIT.
- A RELEASE failure after nested success is also a cleanup failure and quarantines the transaction.
- This decision applies only to the existing SQLite development/reference adapter; it does not define a production database or platform-wide Unit-of-Work contract.

## 4. Caller-visible failure descriptor

`SQLiteTransactionCleanupError` exposes:
- `stage`: `rollback_to`, `release`, or `read_model_refresh`;
- `operation_error_type`: bounded exception type name for the failed nested operation, if one existed;
- `cleanup_error_type`: bounded exception type name for the cleanup/recovery failure.

The cleanup failure is the caller-visible primary error. The original nested operation error is represented only by its bounded type name in this descriptor. Raw exception chaining/context is suppressed. `SQLiteTransactionAbortedError` identifies a repository-owned outer rollback after a caught cleanup error. `SQLiteRepositoryQuarantinedError` rejects use while the repository remains quarantined.

## 5. Required conformance evidence

- Inject `ROLLBACK TO SAVEPOINT` failure and prove a caught nested error cannot lead to a successful outer repository commit.
- Inject `RELEASE SAVEPOINT` failure after a successful rollback-to and prove the outer repository transaction is rolled back.
- Prove unrelated outer writes are also rolled back after cleanup failure.
- Prove all public repository reads/writes and further transaction use are rejected while quarantined.
- Prove a caller-owned outer transaction remains open and is not committed or rolled back by the repository; its owner explicitly rolls it back and discards the repository.
- Inject full outer `ROLLBACK` failure and prove the repository remains quarantined and the connection is not reused.
- Preserve the existing normal nested-savepoint and successful-COMMIT/lost-ack regressions.

## 6. Boundaries

This decision does not select SQLite for production, add schema/API/permissions, create an independent audit witness, resolve typed append acknowledgement or exact-event read-back, authorize provider/credential/key selection, or change W0/W1/W2–W7 acceptance gates. FND-055 remains PARTIAL / OPEN pending the other D02, D04, D05 and independent durability requirements. No production activation is authorized.
