# W1 1A — Cross-Store Atomicity Boundary Review

**Status:** Assistant source-backed review draft; documentation only  
**Review date:** 2026-12-03
**Revalidation snapshot:** `main` at `12224c7a1db7f45a4519b02f25bd7632a1f3ace8` (2026-12-03)  
**Scope:** Provider-neutral repository Unit-of-Work port, SQLite reference Unit-of-Work, and TIA reconciliation/usage-overrun SQLite reference adapters.  
**Not an approval:** This review is not a production adapter certification, distributed transaction design approval, or Owner acceptance.

## 1. Executive finding

The reviewed code demonstrates a deliberately narrow atomicity boundary: a set of TIA reconciliation records can be coordinated inside one SQLite database connection and one local transaction. The reconciliation case, invocation ledger state, provider usage reservation, and TIA audit outbox are checked/updated together in the named reference paths. The adapter enforces exact connection identity for the invocation ledger and usage guard, and for the optional Foundation approval repository.

This does **not** establish atomicity across independently committed databases, a remote commercial/provider operation, an independent audit witness, or production persistence. The current Unit-of-Work implementation itself is explicitly a single-connection SQLite reference adapter. No production multi-database transaction coordinator or distributed commit protocol is present in the reviewed sources.

## 2. Source-backed boundaries

### 2.1 Provider-neutral Unit-of-Work port and SQLite reference

`src/ai_group_platform/unit_of_work.py` declares:
- `RepositoryUnitOfWorkPort` for named repository access within an active transaction.
- `UnitOfWorkFactoryPort` for transaction lifecycle ownership.
- `SQLiteRepositoryUnitOfWorkFactory`, which accepts one `sqlite3.Connection`, verifies every registered repository exposes that exact connection, rejects a caller-owned active transaction, starts `BEGIN IMMEDIATE`, commits on success, and rolls back on `BaseException` while a transaction remains active.
- Its module/class documentation explicitly calls this a SQLite reference adapter and says participating repositories share the exact connection.

The provider-neutral interface does not itself specify how a future adapter spans multiple databases or how an unknown commit outcome is reconciled across them.

### 2.2 TIA reconciliation adapter

`src/tia/agents/sqlite_reconciliation.py` explicitly describes the case, invocation and usage control records as sharing one caller-managed SQLite connection and labels the adapter deterministic test/reference only.

Constructor checks:
- The invocation ledger must expose the exact same connection.
- The usage guard must use the exact same connection.
- If supplied, the Foundation approval repository behind the revalidator must also use that exact connection.
- The constructor rejects an already-active transaction before schema initialization.

The `_resolve` path:
1. Rejects nested/caller-owned transaction state and validates the verified evidence against the immutable case identity.
2. Starts `BEGIN IMMEDIATE`.
3. Re-reads and verifies the stored case, invocation ledger state and usage reservation.
4. Uses compare-and-set updates for usage reservation, invocation status and case status.
5. Inserts the TIA reconciliation audit-outbox event in the same transaction.
6. Commits once; on `BaseException`, rolls back if the transaction remains active and re-raises.

The method also recognizes a repeated identical terminal resolution (same target status/action, evidence digest and actor) and returns the already-resolved result; a conflicting resolution is rejected.

This is meaningful local atomicity evidence for the named records on one SQLite connection. It is not a distributed transaction.

### 2.3 TIA usage-overrun adapter

`src/tia/agents/sqlite_usage_overrun.py` applies the same exact-connection checks for invocation ledger, usage guard and optional Foundation approval repository. Its `create_open` path starts a local immediate transaction and validates the unknown invocation outcome and exact usage reservation/overrun receipt binding before inserting the case and audit-outbox event.

The adapter's docstring identifies it as a SQLite reference implementation. It does not create a transaction spanning independent providers or stores.

### 2.4 Audit outbox is a separate delivery boundary

The reconciliation result and its TIA audit-outbox row are committed together locally. Delivery/acknowledgement of that outbox is a later operation: `acknowledge_audit_outbox` opens its own `BEGIN IMMEDIATE` transaction and marks a specific event delivered.

Therefore, local transaction atomicity proves that the reconciliation result and *pending audit event* are recorded together; it does not prove that an independent Foundation audit destination or witness has durably accepted the event at the same commit instant. The relay/destination boundary needs its own durable retry, receipt, and unknown-outcome contract.

## 3. External effects and unknown outcomes

The commercial/provider action is not part of the SQLite transaction. The source uses invocation states such as `outcome_unknown`, then requires evidence-based reconciliation before changing usage reservation, invocation and case state. This is the correct separation to preserve: a database rollback cannot undo a remote provider operation that may already have completed.

The following failure windows require explicit contracts and conformance tests:

1. **Provider success, response lost:** retain the exact attempt identity; do not blindly issue a new commercial action or silently substitute a new idempotency key.
2. **Provider response received, local commit outcome unknown:** after process/connection failure, reconcile the exact attempt and transaction result before repeating a terminal action.
3. **Local commit succeeds, caller response lost:** retry must discover the same immutable terminal resolution without creating a second settlement or audit event.
4. **Outbox relay accepted remotely, acknowledgement lost:** retry must be safe at the destination using a stable event identity and payload digest; the source must not infer delivery from a timeout.
5. **Witness accepts an event, response lost:** use a stable witness request identity/fingerprint and status/reconciliation operation; do not create a second logical checkpoint or lower a trusted high-water mark.
6. **Stores have different recovery points:** restore must reconcile the local TIA ledger, usage records, audit outbox, Foundation destination and witness history without silently treating one store's state as proof of another's commit.

## 4. Gaps in the provider-neutral contract

Before production adapter design, Architecture/Security/Operations should decide and specify:

- Whether a production deployment will require one transactional database for the entire local TIA settlement boundary, or permit separate stores with an explicit saga/outbox protocol.
- Which records are authoritative for attempt identity, provider outcome, usage reservation/settlement, reconciliation decision and audit delivery.
- Stable idempotency identity, canonical payload/claims fingerprint, deduplication retention and conflict semantics across retries and recovery.
- The distinction between transaction committed, transaction definitely aborted, and commit outcome unknown.
- Read-after-unknown-commit reconciliation requirements and the minimum consistency guarantees of each selected adapter.
- Outbox destination idempotency, authenticated delivery receipt, stable relay request identity and acknowledgement reconciliation.
- Recovery-point compatibility and restore ordering when stores are backed up independently.
- Conformance behavior under concurrent settlement, cancellation before/during/after commit, process termination, network partition, lost response and replay after restore.

Do not infer that implementing a generic two-phase commit coordinator is necessarily required. The approved architecture may instead preserve a single transactional boundary and use durable outbox/saga contracts for external effects. That is an Architecture/Owner decision, not established by the current reference implementation.

## 5. Minimum conformance scenarios

For each production adapter and composition, define tests that prove:

- Exact connection/transaction ownership and rejection of accidental nested transactions.
- All local state changes plus local outbox append either commit together or roll back together.
- Concurrent identical settlement returns one stable terminal result; conflicting evidence/action is rejected.
- Lost response after commit is reconciled by stable request identity without duplicate settlement/outbox creation.
- Unknown commit outcome is not treated as either success or failure until authoritative readback resolves it.
- Outbox destination duplicate delivery is harmless and payload/identity mismatch is rejected.
- Lost acknowledgement after destination acceptance is reconciled without event loss or duplicate logical effects.
- Independent database failure and restore-point skew are detected and routed to explicit reconciliation, not silently papered over.
- Restore preserves monotonic attempt identities, audit references and witness high-water marks.

## 6. Disposition

- Single-connection SQLite Unit-of-Work semantics: **demonstrated by the named reference implementation**.
- TIA case/invocation/usage/outbox local atomicity: **demonstrated by the reviewed reference code path**.
- External provider operation included in the local database transaction: **not true / not established**.
- Independent audit destination or witness included in the same local transaction: **not established**.
- Production multi-database atomicity, distributed commit and recovery: **not established**.
- W1 1A and Issue #521: **remain open**.
- No runtime API, schema, provider, distributed transaction mechanism, credential, key or deployment change is proposed. SQLite remains reference/development/test-only.

This review should be reconciled with the Cross-Store Persistence Register §25, W1 1B history-proof review, W1 1C workload credential reconciliation reviews, and W1 1D operations reviews before any runtime or provider decision.

## 7. Revalidation and review disposition — 2026-12-03

Re-read the current-main implementation and test paths before refreshing this review:

- `src/ai_group_platform/unit_of_work.py` — the provider-neutral port is implemented by a single-connection SQLite reference factory; registered repositories must expose the exact same connection, the factory owns `BEGIN IMMEDIATE`/commit/rollback, and a caller-owned active transaction is rejected.
- `src/tia/agents/sqlite_reconciliation.py` and `src/tia/agents/sqlite_usage_overrun.py` — the named TIA reconciliation/overrun records and local audit-outbox row share one SQLite connection and local transaction in the reviewed reference paths.
- The TIA audit-outbox acknowledgement is a later transaction. A successful local commit therefore proves local settlement plus pending outbox persistence, not independent Foundation destination or witness acceptance.
- Provider/commercial side effects remain outside the local SQLite transaction. `outcome_unknown` and evidence-based reconciliation are necessary; a database rollback cannot undo a remote provider action.
- Existing provider-neutral schema migration and recovery contracts continue to leave production cross-database orchestration and distributed atomicity unresolved.

**Disposition remains unchanged:** the named single-connection reference behavior is demonstrated; production multi-database atomicity, remote provider effects, independent audit/witness durability and cross-store restore consistency are not established. This document is a source-backed technical review, not independent assurance, formal Architecture/Security approval, or Owner acceptance. W1 1A and Issue #521 remain open. No production adapter, distributed transaction protocol, provider, runtime API, schema, credential, key or deployment change is proposed.
