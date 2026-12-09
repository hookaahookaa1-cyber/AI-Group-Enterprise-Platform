# D02-W1-FND055-002 — SQLite SAVEPOINT Cleanup-Failure Quarantine

**Decision date:** 2026-12-09  
**Department:** D02 Technology & AI Systems  
**Authority:** DEC-AUTH-001 as clarified by DEC-AUTH-002; D02 remit under DEC-W1-001  
**Status:** APPROVED — bounded SQLite reference-adapter failure policy  
**Related:** D02-W1-FND055-001; Issue #521; FND-055; PR #1236; `src/group_foundation/sqlite_repository.py`.

## 1. Decision

A failure while cleaning up a nested `SQLiteRegistryRepository.transaction()` SAVEPOINT is a fatal transaction-integrity failure, not an ordinary nested operation failure.

The repository MUST:

1. Mark itself quarantined immediately if `ROLLBACK TO SAVEPOINT`, `RELEASE SAVEPOINT`, or the required post-cleanup read-model refresh fails.
2. Surface a dedicated cleanup error. The cleanup failure must not be silently treated as a successful nested rollback. The original nested operation failure remains available in the exception context chain; arbitrary exception payloads are not persisted.
3. Reject subsequent repository transaction scopes while quarantined.
4. Never present a read model refreshed from an unverified transaction state as authoritative.

## 2. Outer transaction ownership

### Repository-owned outer transaction

If the failed nested scope is inside an outer transaction owned by the repository:

- The outer transaction becomes rollback-only.
- On outer-context exit, whether the inner error was propagated or caught, the repository rolls back the entire outer transaction. Earlier unrelated writes in that outer unit are intentionally lost because transaction integrity is uncertain.
- The read model is reloaded only after the full rollback succeeds.
- If rollback or read-model recovery fails, the repository remains quarantined and the connection must be discarded.
- If the caller caught the nested cleanup error, outer-context exit raises an explicit transaction-aborted error rather than silently returning success.

### Caller-owned outer transaction

If the SQLite connection was already in a transaction before the repository context was entered:

- The repository MUST NOT commit or roll back that caller-owned transaction. This preserves D02-W1-FND055-001.
- The repository instance is quarantined and rejects further repository transaction use.
- The external transaction owner must explicitly roll back and discard the connection/repository instance. It must not commit or reuse a transaction whose SAVEPOINT cleanup failed.

This is a caller contract boundary: the repository cannot prevent an external owner from issuing raw SQLite statements directly on a caller-owned connection. Such direct commit/reuse after quarantine is outside the supported contract.

## 3. Normal behavior remains unchanged

- A nested operation failure whose SAVEPOINT rollback, release and read-model refresh all succeed remains isolated to that SAVEPOINT; unrelated outer work may still commit.
- Successful nested work releases only its SAVEPOINT; the outer owner still controls COMMIT.
- This decision does not change transaction behavior for other database adapters or define a production Unit-of-Work contract.

## 4. Caller-visible errors

- `SQLiteTransactionCleanupError`: nested SAVEPOINT cleanup or read-model recovery failed; active transaction integrity is uncertain.
- `SQLiteTransactionAbortedError`: a repository-owned outer transaction was rolled back because nested cleanup failed and the inner error had been caught.
- `SQLiteRepositoryQuarantinedError`: further repository transaction use is rejected, or rollback recovery itself failed.

Do not serialize raw exception messages, causes, stack traces, SQL parameters or provider payloads into audit records.

## 5. Required conformance evidence

- Inject `ROLLBACK TO SAVEPOINT` failure and prove a caught nested error cannot lead to a successful outer repository commit.
- Inject `RELEASE SAVEPOINT` failure after a successful rollback-to and prove the outer repository transaction is rolled back.
- Prove unrelated outer writes are also rolled back after cleanup failure.
- Prove the repository rejects further transaction use while quarantined.
- Prove a caller-owned outer transaction remains open and is not committed or rolled back by the repository; its owner explicitly rolls it back and discards the repository.
- Preserve the existing normal nested-savepoint and successful-COMMIT/lost-ack regressions.

## 6. Boundaries

This decision applies only to the existing SQLite development/reference adapter. It does not select SQLite for production, add schema/API/permissions, create an independent audit witness, resolve typed append acknowledgement or exact-event read-back, authorize provider/credential/key selection, or change W0/W1/W2–W7 acceptance gates. FND-055 remains PARTIAL / OPEN pending the other D02, D04, D05 and independent durability requirements. No production activation is authorized.
