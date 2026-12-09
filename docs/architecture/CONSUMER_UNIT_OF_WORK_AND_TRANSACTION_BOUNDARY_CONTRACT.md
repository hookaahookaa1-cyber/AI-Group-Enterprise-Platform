# Consumer Unit of Work and Transaction Boundary Contract

## Purpose

A consumer handler must commit its application repository writes and its inbox deduplication marker as one atomic operation. Application handlers receive a repository-only unit of work, never a raw database connection.

## Provider-neutral ports

- `ConsumerUnitOfWorkPort.repository(name)` returns a named application repository participating in the active unit of work.
- `ConsumerUnitOfWorkFactoryPort.transaction()` opens the transaction and yields that unit of work.
- The handler must not control commit/rollback or access an ambient database connection through the unit-of-work object.
- Repositories used by one unit of work must not commit independently.
- External side effects are not performed inside the handler transaction. They are emitted through a transactional outbox and delivered after commit.

A future non-SQLite adapter must preserve atomicity between inbox deduplication and all participating repository writes, or provide an explicitly documented equivalent protocol. A shared interface alone does not prove cross-provider atomicity.

## SQLite reference adapter invariants

`SQLiteConsumerUnitOfWorkFactory` is a reference implementation, not a production database selection. It enforces:

1. The factory receives a caller-managed `sqlite3.Connection`.
2. Every registered repository exposes a `connection` attribute whose object identity is exactly the same connection passed to the factory. A separate connection to the same database file is not accepted.
3. The SQLite inbox and its unit-of-work factory must expose and use the exact same connection object. An inbox cannot insert its deduplication marker on one connection while the handler transaction runs on another.
4. A unit of work cannot begin inside an already active caller-owned transaction.
4. The factory owns `BEGIN IMMEDIATE`, commit on successful handler completion, and rollback on any exception.
5. The unit-of-work surface exposes only named repositories and does not expose the SQLite connection.
6. Inbox deduplication and handler repository writes use that same connection and transaction.

The exact-connection check is intentional: comparing database paths or connection strings would not prove shared transaction state.

## Acceptance coverage

The platform inbox tests prove:
- a duplicate event is processed once;
- distinct consumers can independently process the same event;
- handler failure rolls back both the effect and inbox marker;
- caller-owned transactions are not committed by the inbox;
- handlers receive a repository-only unit of work;
- repositories using another connection or exposing no connection contract are rejected;
- repositories bound to the exact shared connection are accepted;
- a SQLite inbox rejects a UoW factory bound to another connection or one that does not expose its connection identity.

## Explicit limits

This contract does not provide distributed transactions across independent databases, a production database adapter, schema migration governance, backup/restore guarantees, or production disaster recovery. Those remain part of the Group shared persistence and operational acceptance workstream under Issue #521.


## Platform-wide contract adoption — PR #585

The provider-neutral repository unit-of-work contract is now owned by `ai_group_platform.unit_of_work`:

- `RepositoryUnitOfWorkPort.repository(name)` exposes only a registered application repository.
- `UnitOfWorkFactoryPort.transaction()` owns the transaction lifecycle and yields the repository-only unit of work.
- `SQLiteRepositoryUnitOfWorkFactory` is the reference adapter. It checks exact connection object identity for each registered repository, begins with `BEGIN IMMEDIATE`, commits on success, rolls back on any exception (including cancellation-like `BaseException` paths), and rejects nested caller-owned transactions.
- Consumer-specific import names remain backward-compatible aliases in `consumer_uow.py`; the inbox and platform runtime now consume the shared contract.

PR [#585](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/585) merged at `b3550bea084bc18e26b17ec5e4a1ecadf060e0a4`; Enterprise Batch [46599125518](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46599125518) passed 842 tests with 0 failures/errors/skips.

This is a transaction-boundary foundation, not a complete persistence engine. Optimistic concurrency, repository idempotency, schema migration/version governance, cross-database atomicity, backup/restore acceptance and production storage remain separate work under Issue #521. No production database has been selected.


## Transaction identity and final outcome — additive contract extension

The repository-only unit-of-work view now exposes:
- `transaction_ref`: an opaque reference unique to this exact outer transaction. It is not an event ID, idempotency key, invocation ID or correlation ID.
- `outcome`: `ACTIVE` while the context is open; `COMMITTED` after the owner receives a successful commit acknowledgement; `ROLLED_BACK` only after rollback is confirmed; and `UNKNOWN` when commit/rollback completion cannot be proven (including a lost COMMIT acknowledgement after the database may have committed).

The unit-of-work factory remains the sole transaction owner. Repositories joining the transaction must use the exact shared connection and return only staged receipts bound to `transaction_ref`. After the context exits, the owner resolves those receipts from the final outcome. If the outcome is `UNKNOWN`, the receipt remains ambiguous until the repository performs exact-event read-back against an authoritative consistency boundary; a missing or stale lookup must not be treated as rejection.

The SQLite reference adapter exposes this contract for local conformance tests only. The transaction reference does not establish distributed transaction support, production durability, independent failure domains or a production database selection.
