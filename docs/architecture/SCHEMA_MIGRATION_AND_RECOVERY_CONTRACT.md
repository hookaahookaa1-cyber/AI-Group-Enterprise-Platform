# Schema Migration and Recovery Contract

Status: provider-neutral platform contract with a SQLite reference runner. This is not a production database selection or a claim that every existing repository has been migrated to the runner.

## 1. Purpose

Every persistence adapter must expose an explicit, ordered schema evolution path. A migration is an immutable versioned change whose identity is checked before it is skipped. A database must fail closed if its applied history is ahead of the deployed code or if an already-applied migration differs from the current migration plan.

The platform contract is provider-neutral. The current `SQLiteSchemaMigrationRunner` is a local/reference implementation only.

## 2. Contract

- Each component owns a migration sequence beginning at version 1.
- Versions are unique, ordered and contiguous. Migration names are unique within a component.
- Each migration is an immutable tuple of single SQL statements plus optional scalar `SELECT` verification queries. Its SHA-256 checksum is derived from the version, name, ordered statements and verification queries.
- The runner verifies every previously applied version against the supplied plan before applying any new version. Post-migration verification queries must each return exactly one scalar value equal to 1, and are re-run on every `apply` call to detect later schema drift.
- An unknown database version, history gap, name change or checksum drift fails closed.
- Every apply batch runs inside one runner-owned transaction. SQLite uses `BEGIN IMMEDIATE`; all DDL, data changes and migration-history rows commit together or roll back together.
- The runner rejects execution inside a caller-owned transaction. It never commits or rolls back unrelated caller work. A separate read-only `verify` operation checks a fully-applied plan and its schema assertions without taking transaction ownership; it can be used by repositories constructed inside an existing unit of work.
- Concurrent runners against the same SQLite file serialize at the write transaction boundary. The second runner observes the committed history and skips already-applied versions.
- The runner never closes the caller-owned connection.

## 3. SQLite reference history

The reference adapter records:

- component;
- migration version;
- immutable migration name;
- SHA-256 content checksum;
- UTC application timestamp.

The primary key is component + version; component + name is also unique. Independent components may use the same version numbers without sharing migration history.

## 4. Failure behavior

- Invalid or non-contiguous plans are rejected before a transaction begins.
- A database history that is ahead of the supplied code plan is rejected; the runner does not downgrade or delete history.
- A changed checksum or name for an applied version is rejected; historical migrations must not be edited in place.
- A failed SQL statement or failed verification query rolls back the full apply batch, including earlier DDL/DML statements and migration-history writes.
- A caller-owned transaction is left untouched when the runner rejects it.

## 5. Adoption boundary

This increment adds the platform-owned `SchemaMigrationRunnerPort`, immutable `SchemaMigration` descriptor, result/error types, and `SQLiteSchemaMigrationRunner` with both atomic `apply` and read-only `verify` operations. It includes idempotency, checksum-drift, history-ahead, rollback, caller-transaction and independent-connection concurrency tests.

A baseline migration can use `CREATE TABLE IF NOT EXISTS` plus read-only verification queries over the existing schema. A matching legacy schema is adopted without rewriting existing rows; a mismatched schema fails closed and no migration-history row is recorded. Verification queries are included in the immutable migration checksum and re-run on subsequent startup/apply calls to detect drift.

It does not yet:
- convert every existing Foundation, workforce, TIA or departmental repository's inline `CREATE TABLE IF NOT EXISTS` / additive `ALTER TABLE` setup into versioned migration plans;
- define cross-database migration orchestration;
- define production migration locking, online/zero-downtime migration strategy, operator approval or rollback/forward-fix policy;
- implement backup retention, encryption, restore-point objectives or production disaster recovery;
- select a production database or prove production multi-process semantics.

Adoption should proceed component-by-component. Each repository must expose the exact migration runner/connection boundary, ship its complete historical plan, and prove fresh-install, upgrade, checksum-drift, interrupted-upgrade, restart and backup/restore behavior before being considered migrated.

## 6. Acceptance evidence

The reference suite verifies:
- ordered apply and idempotent repeat;
- component isolation;
- checksum drift, history-ahead rejection and checksum-bound verification queries;
- safe baseline adoption of a matching legacy schema and fail-closed rejection of a mismatched legacy schema;
- invalid version gaps and duplicate names;
- atomic rollback of DDL, data and history;
- caller-owned transaction protection and read-only verification within a caller-owned transaction;
- timezone-aware UTC timestamps;
- two independent SQLite connections racing the same migration, with exactly one application.

Passing these tests proves only the local SQLite reference adapter. Production persistence, key custody, external audit anchoring, retention and operational recovery remain governed by #510, #521 and #455.
