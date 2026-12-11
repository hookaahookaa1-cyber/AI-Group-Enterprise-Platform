# TIA PostgreSQL Rollout — Persistence Inventory and Transaction Boundaries

**Date:** 2026-12-11  
**Tracking work package:** #1329  
**Status:** TIA business-repository PostgreSQL rollout accepted through #1360; Agent/Runtime and cross-store audit boundary remain open; complete static/call-site census not yet accepted  
**Scope:** TIA-owned persistence and the shared Foundation transaction/audit boundary

## 1. Purpose and decision

This document records the first current-main inventory checkpoint for #1329. It prevents the Trade Request adapter accepted in #1328 from being mistaken for a complete TIA PostgreSQL migration.

The rollout is incremental and store-specific:

1. Keep each store's current ownership, scope, idempotency, concurrency, retention and commit semantics explicit.
2. Use provider-neutral ports where application behavior needs to be independent of the driver.
3. Reuse the existing platform SchemaMigration descriptor and SchemaMigrationRunnerPort contract where compatible, but do not assume the SQLite runner is a PostgreSQL runner.
4. Use one Unit of Work only for repositories proven to participate in the same physical database transaction and exact connection.
5. For independent stores (especially TIA data and Foundation audit), use a durable source outbox plus append-or-confirm/acknowledgement and reconciliation unless a single atomic transaction is explicitly proven.
6. Keep D03 research masters in D03; TIA migrates only its own immutable request/project-version link references.
7. Do not apply migrations to Supabase, change W1, introduce paid services, or perform a production cutover under this work package.

## 2. Existing reusable platform contracts

### 2.1 Unit of Work

src/ai_group_platform/unit_of_work.py already defines provider-neutral RepositoryUnitOfWorkPort, UnitOfWorkFactoryPort and UnitOfWorkOutcome (ACTIVE, COMMITTED, ROLLED_BACK, UNKNOWN). Its SQLite reference factory verifies exact shared-connection identity for registered repositories, rejects an already-active caller transaction, begins BEGIN IMMEDIATE, owns commit/rollback and reports UNKNOWN when the final outcome cannot be proven.

**Progress:** PR #1336 added and CI-accepted `PostgresRepositoryUnitOfWorkFactory`, exact-connection repository registration, and explicit COMMITTED / ROLLED_BACK / UNKNOWN outcomes. This proves PostgreSQL UoW behavior for repositories sharing one physical PostgreSQL connection. **Remaining gap:** it does not establish that Foundation identity/authorization/audit and every TIA application/runtime repository share one PostgreSQL connection, nor solve cross-database atomicity.

### 2.2 Schema migrations

src/ai_group_platform/schema_migrations.py defines immutable SchemaMigration descriptors, SchemaMigrationRunnerPort, checksums, ordered contiguous versions, history-ahead/drift rejection, atomic runner-owned apply, and read-only verify. SQLiteSchemaMigrationRunner is the implemented reference runner.

**Progress:** PR #1333 added and CI-accepted a separate PostgreSQL schema migration runner with ordered/checksummed history, drift/ahead detection, atomic application and verification. Migration SQL and catalog checks remain store-specific; SQLite SQL is not assumed portable.

### 2.3 Accepted Trade Request adapter

PR #1328 added the driver-independent TradeRequestRepository port, SQLite/PostgreSQL request adapters, a versioned migration and shared conformance. Subsequent slices #1339, #1342, #1345, #1347, #1349, #1351, #1353, #1355, #1357 and #1360 completed the currently inventoried TIA business repository families, including verification.

## 3. TIA business repository inventory

The following paths are explicitly identified in the current work-package source inventory and/or current source imports. This is a bounded inventory, not yet a complete AST/call-site census.

| Capability | Current source path | Current evidence / migration status |
|---|---|---|
| Trade Requests | src/tia/requests/repository.py, sqlite_repository.py, postgres_repository.py | Provider-neutral port and both adapters implemented in #1328; accepted first slice. |
| Counterparties | src/tia/companies/sqlite_repository.py, repository.py, postgres_repository.py | Provider-neutral port, SQLite/PostgreSQL adapters and shared conformance accepted in #1339. |
| TIA evidence associations | src/tia/evidence/sqlite_repository.py, repository.py, postgres_repository.py | Provider-neutral port, SQLite/PostgreSQL adapters and conformance accepted in #1345; these are TIA associations/references, not D03 evidence masters. |
| Discovery candidates | src/tia/discovery/sqlite_repository.py, repository.py, postgres_repository.py | Provider-neutral port, SQLite/PostgreSQL adapters and conformance accepted in #1342. |
| Supplier offers | src/tia/offers/sqlite_repository.py, repository.py, postgres_repository.py | Provider-neutral port, SQLite/PostgreSQL adapters and conformance accepted in #1347; preserves source identity uniqueness and optimistic versioning. |
| RFQ lifecycle | src/tia/outreach/sqlite_repository.py, repository.py, postgres_repository.py | Provider-neutral port, SQLite/PostgreSQL draft adapters and conformance accepted in #1349. External dispatch remains separately gated. |
| Commercial analysis | src/tia/analysis/repository.py, repository_port.py, postgres_repository.py | Provider-neutral port, shared codec, SQLite/PostgreSQL adapters and conformance accepted in #1351. |
| Risk reviews | src/tia/analysis/risk_repository.py, risk_repository_port.py, postgres_repository.py | Provider-neutral port, shared codec, SQLite/PostgreSQL adapters and conformance accepted in #1351; disposition remains human-entered. |
| Reports | src/tia/reporting/sqlite_repository.py, repository.py, postgres_repository.py | Provider-neutral port, full report codec, SQLite/PostgreSQL adapters and conformance accepted in #1353. |
| Verification checks | src/tia/verification/sqlite_repository.py, repository.py, postgres_repository.py | Provider-neutral port, shared codec, SQLite/PostgreSQL adapters and conformance accepted in #1360; remains a human-reviewed criterion-level evidence record. |
| Operational assessments | src/tia/analysis/operational_repository.py, operational_repository_port.py, operational_postgres_repository.py | Provider-neutral port, shared codec, SQLite/PostgreSQL adapters and conformance accepted in #1355; readiness does not imply legal/customs/tax clearance. |
| D03 project-version links | src/tia/research_integration/link_repository.py, link_repository_port.py, postgres_link_repository.py | Provider-neutral port and PostgreSQL adapter accepted in #1357. SQLite adapter preserves caller transaction ownership. TIA stores references only; D03 remains canonical for research masters. |

## 4. TIA agent/runtime persistence that must not be collapsed into business repositories

The shared cross-store register identifies additional TIA operational stores with distinct effects and transaction boundaries:

| Store / source | Observed responsibility | Boundary to preserve |
|---|---|---|
| SQLiteModelUsageGuard — src/tia/agents/model_usage_governance.py | Model policy, reservations, usage events and audit outbox | Reservation/event/outbox atomicity; Foundation relay acknowledgement is a separate operation. |
| SQLiteModelInvocationLedger | Model invocation lifecycle and uncertainty | Separate effect ledger; not the model quota ledger. |
| SQLiteTIAReconciliationStore — src/tia/agents/sqlite_reconciliation.py | Reconciliation cases and shared reconciliation audit outbox | Explicit case/invocation/usage/outbox settlement transaction; executescript initialization has SQLite implicit-commit behavior. |
| SQLiteTIAUsageOverrunStore — src/tia/agents/sqlite_usage_overrun.py | Provider usage-overrun cases sharing the reconciliation outbox | Same exact SQLite connection and settlement boundary as the reconciliation store; do not split its shared outbox. |
| SQLiteAgentTaskStore | TIA agent task and append-only attempt history | Lease/fencing/attempt history has its own authoritative transaction semantics. |
| SQLiteModelUsageAuditOutboxRelay | Delivery of model-usage events to Foundation | Append-or-confirm, then source acknowledgement; relay is transport, not a new master store. |

Provider usage guard and Group Tool audit are shared platform stores, not TIA business repositories. Their records, authority and transaction ownership must remain distinct.

## 5. Foundation audit and TIA application transaction boundary

src/tia/application.py wraps many business mutations in foundation.repository.transaction() and calls foundation.repository.append_audit(...) inside that block. The TIA repository dependencies are separately injected into TIAApplication; the constructor does not itself prove that each injected repository shares the Foundation repository's physical connection.

Some current test fixtures compose multiple TIA repositories on one SQLite connection. That is test evidence only; it does not establish every application/runtime composition or future PostgreSQL topology.

Therefore, **do not claim cross-store atomicity yet**. Before migration, inventory every protected mutation and prove one of:

- **Single-store atomicity:** the TIA repository and Foundation audit repository use the exact same transaction owner and connection; or
- **Independent-store protocol:** TIA business state and a durable TIA outbox event commit together, then Foundation delivery uses append-or-confirm and source acknowledgement with explicit PENDING / DELIVERED / UNKNOWN recovery behavior.

A lost commit acknowledgement must remain UNKNOWN until exact reconciliation. Never blindly replay a non-idempotent write. Do not route unrelated audit streams through one generic outbox or merge the separate Foundation, model-usage, provider-usage, reconciliation and Group Tool event classes.

## 6. Initial migration order

This is a dependency order for implementation planning, not an assertion that all listed work is complete:

1. **Completed:** PostgreSQL migration runner (#1333) and PostgreSQL Unit of Work (#1336) accepted with disposable PostgreSQL CI.
2. **Completed:** business repository adapters and shared conformance for requests, counterparties, discovery, evidence associations, offers, RFQ drafts, commercial analysis, risk reviews, reports, verification, operational assessments and TIA-owned D03 version links (#1328, #1339–#1360).
3. **Open:** complete direct SQLite consumer/constructor-DDL/runtime-composition census, including Agent/Runtime stores.
4. **Open:** migrate TIA Agent/Runtime stores separately according to their outbox, lease, idempotency and recovery contracts; do not treat them as ordinary CRUD repositories.
5. **Open:** prove Foundation audit consistency using one exact shared transaction or an explicit source outbox / append-or-confirm / acknowledgement / reconciliation protocol before accepting affected mutation paths.
6. Continue PostgreSQL 17 conformance per remaining slice; migrations remain unapplied to Supabase/production.

## 7. Explicit open items

- The inventory is not yet a complete AST/static-analysis census; direct sqlite3 consumers, all constructor DDL and all runtime composition roots still need classification.
- PostgreSQL Unit of Work and migration runner are accepted (#1336 and #1333), but do not prove one Foundation+TIA transaction topology.
- TIA business repository families in §3 have PostgreSQL adapters and CI conformance; Agent/Runtime stores remain on their reference persistence and are not migrated.
- TIA persistence ↔ Foundation audit atomicity is not established across all application/runtime compositions; #1358 tracks Agent/Runtime and cross-store audit boundaries.
- No TIA migrations have been applied to Supabase or production.
- This document does not close #1329, W0, W1 or #521 and does not grant production, paid-provider, external-data, outreach or Telegram approval.

## 8. Source basis

- src/ai_group_platform/unit_of_work.py
- src/ai_group_platform/schema_migrations.py
- src/tia/application.py
- src/tia/companies/sqlite_repository.py
- src/tia/offers/sqlite_repository.py
- docs/implementation/TIA_POSTGRES_PERSISTENCE_WORK_PACKAGE_2026-12-11.md
- docs/implementation/FOUNDATION_CROSS_STORE_PERSISTENCE_REGISTER.md
- docs/implementation/W1_1A_CROSS_STORE_ATOMICITY_BOUNDARY_REVIEW.md
- docs/architecture/SCHEMA_MIGRATION_AND_RECOVERY_CONTRACT.md
