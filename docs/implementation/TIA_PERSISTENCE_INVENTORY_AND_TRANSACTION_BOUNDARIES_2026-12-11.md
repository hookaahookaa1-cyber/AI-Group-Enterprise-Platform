# TIA PostgreSQL Rollout — Persistence Inventory and Transaction Boundaries

**Date:** 2026-12-11  
**Tracking work package:** #1329  
**Status:** Initial source-backed inventory checkpoint; not a complete repository census or PostgreSQL acceptance  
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

**Gap:** the inspected module contains only the SQLite reference implementation. It does not establish PostgreSQL Unit-of-Work behavior, nor does it establish that every TIA application repository and Foundation audit repository is composed on one PostgreSQL connection.

### 2.2 Schema migrations

src/ai_group_platform/schema_migrations.py defines immutable SchemaMigration descriptors, SchemaMigrationRunnerPort, checksums, ordered contiguous versions, history-ahead/drift rejection, atomic runner-owned apply, and read-only verify. SQLiteSchemaMigrationRunner is the implemented reference runner.

**Gap:** the existing runner uses SQLite-specific transaction handling, catalog queries and SQL binding. A PostgreSQL implementation must be separately implemented and tested; SQLite migration SQL/verification queries cannot be assumed portable.

### 2.3 Accepted Trade Request adapter

PR #1328 added the driver-independent TradeRequestRepository port, SQLite/PostgreSQL request adapters, a versioned PostgreSQL request migration, and shared SQLite/PostgreSQL conformance tests. It is the accepted first business repository slice only.

## 3. TIA business repository inventory

The following paths are explicitly identified in the current work-package source inventory and/or current source imports. This is a bounded inventory, not yet a complete AST/call-site census.

| Capability | Current source path | Current evidence / migration status |
|---|---|---|
| Trade Requests | src/tia/requests/repository.py, sqlite_repository.py, postgres_repository.py | Provider-neutral port and both adapters implemented in #1328; accepted first slice. |
| Counterparties | src/tia/companies/sqlite_repository.py | SQLite adapter uses shared checksummed SQLiteSchemaMigrationRunner and verifies exact legacy schema; no PostgreSQL adapter accepted. |
| TIA evidence associations | src/tia/evidence/sqlite_repository.py | SQLite repository identified; these are TIA associations/references, not D03 evidence masters. |
| Discovery candidates | src/tia/discovery/sqlite_repository.py | SQLite repository identified. |
| Supplier offers | src/tia/offers/sqlite_repository.py | SQLite repository identified; includes uniqueness by Business/request/counterparty/source and optimistic version update. |
| RFQ lifecycle | src/tia/outreach/sqlite_repository.py | SQLite repository identified. External dispatch remains separately gated. |
| Commercial analysis | src/tia/analysis/repository.py | SQLite repository identified. |
| Risk reviews | src/tia/analysis/risk_repository.py | SQLite repository identified. |
| Reports | src/tia/reporting/sqlite_repository.py | SQLite repository identified. |
| Verification checks | src/tia/verification/sqlite_repository.py | SQLite repository imported by reporting/service and used by TIA workflows. |
| Operational assessments | src/tia/analysis/operational_repository.py | SQLite operational-assessment repository is composed by TIA acceptance fixtures; confirm exact production composition and full method contract during census. |
| D03 project-version links | src/tia/research_integration/link_repository.py | TIA-owned immutable link only. D03 remains canonical for ResearchSource/Project/Evidence/Finding/Report. |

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

1. Complete repository, direct sqlite3 consumer, constructor-DDL and composition inventory; identify all connection identities and transaction owners.
2. Define provider-neutral TIA persistence composition and transaction contracts, reusing the existing platform ports where they fit.
3. Implement and test PostgreSQL Unit of Work and migration runner against disposable PostgreSQL, including commit-acknowledgement uncertainty.
4. Migrate the remaining business repositories in dependency order: counterparties, discovery, TIA evidence associations, offers, RFQ, commercial analysis, risk reviews, reports, verification/operational assessment and TIA D03-version links.
5. Migrate TIA agent/runtime stores separately according to their own outbox, lease, idempotency and recovery contracts; do not treat them as ordinary CRUD repositories.
6. Run shared conformance suites per repository on SQLite and disposable PostgreSQL; test migrations from empty and legacy schemas, drift, rollback, restart, concurrency and safe repeat.
7. Prove Foundation audit consistency using the exact single-store transaction or the explicit outbox/reconciliation protocol before accepting the relevant application mutation path.

## 7. Explicit open items

- The inventory is not yet a complete AST/static-analysis census; direct sqlite3 consumers, all constructor DDL and all runtime composition roots still need classification.
- No PostgreSQL Unit-of-Work implementation has been accepted.
- No PostgreSQL migration runner has been accepted.
- No complete migration set exists for the remaining TIA repositories.
- No repository-wide shared conformance suite exists yet.
- TIA persistence ↔ Foundation audit atomicity is not established across all application/runtime compositions.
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
