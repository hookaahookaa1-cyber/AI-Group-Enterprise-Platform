# TIA DB2-L — PostgreSQL Participant and Transaction-Owner Matrix

**Evidence baseline:** current main `246ab8b517cc4abd62eb556e22ef82af83502945` (19 December 2026).  
**Purpose:** distinguish implemented PostgreSQL adapters, bounded connection-sharing guarantees, transaction ownership, and actual TIA Agent/Runtime composition.  
**Status:** source inventory and test evidence only. This is not DB2-L, W1, runtime, or production acceptance.

## 1. Executive findings

1. A PostgreSQL TIA **business HTTP composition factory** exists: `build_postgres_tia_composition`. It requires the exact same caller-managed psycopg connection as the supplied Foundation repository and constructs eleven TIA business repositories over that object. It does not migrate schemas, own connection lifetime, start workers, select models, or activate providers. Bounded code search found its source definition and test/documentation references, but no production source caller; external composition remains unproven.
2. The TIA **Agent Runtime builder remains SQLite-bound**. `build_tia_agent_runtime` accepts `SQLiteAgentTaskStore`, constructs `SQLiteModelUsageAuditOutboxRelay`, and imports SQLite invocation/model-ledger interfaces. It does not compose the PostgreSQL task, invocation, model-usage, reconciliation or Foundation workforce adapters.
3. PostgreSQL Agent/Runtime adapters exist individually. Some enforce exact connection identity at specific boundaries, but the adapters are not assembled by a PostgreSQL Agent Runtime root in source.
4. Foundation PostgreSQL workforce participants are composed over one exact connection by `PostgreSQLFoundationWorkforceRepository`. Foundation workload replay is a separate committed boundary before later identity/assignment/session work; it is not atomic with session creation.
5. The PostgreSQL model-usage audit relay is a two-stage cross-store protocol: the TIA outbox transaction is separate from Foundation append/confirmation; source ACK occurs only after exact Foundation event confirmation. This is not proof of independent failure domains or process-loss recovery.
6. Cross-store recovery, a complete participant/transaction-owner inventory for an activated Agent Runtime, backup/restore, and GAP-07 complete-history enumeration remain open.

## 2. Participant and transaction-owner matrix

| Participant | Connection ownership / sharing | Transaction boundary | What is established | What is not established |
|---|---|---|---|---|
| `PostgreSQLFoundationWorkforceRepository` | Caller-managed connection; constructs authorization, governance, evidence-governance, audit, provider-overrun, identity-binding and identity-session stores over the exact same object | `transaction()` delegates to the connection transaction; read helpers own a short transaction only when no caller transaction is active | One bounded Foundation repository participant set with shared connection identity | Production TIA Agent Runtime composition, independent database/failure domain, backup/restore acceptance |
| Foundation identity binding/session stores | Receive the repository connection | CRUD is caller-transaction-managed; binding `get()` owns a read transaction when idle and joins an active caller transaction | PR #1719 corrected the implicit-read transaction leak; session+audit can share Foundation UoW | Atomicity with the separate replay-marker transaction; all denial/ack-loss recovery paths |
| PostgreSQL workload replay store | Separate Foundation adapter over the same database connection supplied by FoundationApplication | `consume()` requires idle connection and owns its cleanup + unique insert commit boundary; migration schema is handled by shared checksummed runner | PR #1720 resolved migration ownership; replay identity is consumed exactly once in bounded tests | Atomicity with identity/assignment/session/audit; same-identity status recovery after later failure |
| `build_postgres_tia_composition` | Requires exact connection identity with `foundation_application.repository.connection`; verifies all eleven TIA business repositories retain that object | Caller owns schema preparation, connection lifecycle and transaction boundaries; factory does not commit/close/migrate | Test proves API routes and eleven TIA business repositories share the Foundation connection | Production source caller/deployment activation, Agent worker/runtime composition, external provider setup |
| `PostgreSQLAgentTaskStore` | Caller-managed connection; exposes its connection | Each enqueue/claim/renew/complete/retry/terminal operation uses a connection transaction | PostgreSQL task state adapter and fenced lease operations exist; integration tests exercise it | Source composition with a PostgreSQL worker/runtime root |
| `PostgreSQLTIAToolInvocationLedger` | Caller-managed connection; task-store validator must expose the exact same connection for fenced claims | Each invocation transition uses a connection transaction | Exact same-connection condition is documented and enforced at the fenced-claim boundary | A production factory binding task store, ledger, broker, worker and Foundation authorizer |
| `PostgreSQLModelInvocationLedger` | Caller-managed connection | Each model-invocation lifecycle operation uses a transaction; attempt creation uses transaction-scoped advisory locking | Standalone adapter and PostgreSQL tests exist | Composition with a PostgreSQL model executor/runtime and end-to-end recovery |
| `PostgreSQLModelUsageGuard` | Caller-managed connection | Business quota lock, reservation, lifecycle event and local audit-outbox row are committed atomically per public transition | Bounded local Business-scoped LOCAL/FREE guard behavior | PostgreSQL Agent Runtime composition; Foundation audit delivery by itself |
| `PostgreSQLModelUsageAuditOutboxRelay` (typed adapter: `postgres_model_usage_typed_audit.py`) | Receives the caller-owned TIA outbox connection and a separate FoundationAuditAppendPort connection; runtime builder checks exact connection separation | TIA outbox reads/state/ACK use source transactions; Foundation typed append and exact primary read-back occur outside the source transaction; source ACK follows FOUND_MATCH | Typed receipt, exact source-pair read-back, frozen actor, same-identity restart and source-ACK recovery are covered for D05 FOUNDATION_ONLY reservation_created/released_before_invocation outcomes | WITNESS_REQUIRED invocation_counted/invocation_outcome_uncertain remain pending for EC-10; independent production failure domains, scheduler/operational activation, W1/#521 and production runtime acceptance remain open |
| `PostgreSQLTIAReconciliationStore` | Enforces exact connection identity for invocation ledger, usage guard and optional Foundation approval revalidator | Reconciliation state, usage settlement and terminal TIA audit-outbox row share a local connection transaction | Bounded same-connection reconciliation participant composition | Full service-level audit sink coverage, cross-store atomicity, complete history, activated Agent Runtime |
| `PostgreSQLFoundationWorkforcePort` | Caller-managed Foundation connection | Read helpers own a short read transaction when idle and join caller transaction otherwise | PostgreSQL workforce read adapter exists and is used in disposable PostgreSQL integration tests | A source-wired PostgreSQL `build_tia_agent_runtime` or activated worker/API composition |

## 3. Composition roots: do not conflate business API and Agent Runtime

### 3.1 PostgreSQL TIA business HTTP composition

`src/tia/postgres_runtime.py` defines `build_postgres_tia_composition`. It:
- requires a psycopg-like connection and a Foundation application with a repository;
- rejects a Foundation repository whose `connection` is not the exact supplied object;
- constructs eleven TIA business repositories over that object and verifies each retained it;
- constructs business services and the TIA HTTP application;
- leaves schema preparation, migration, connection lifetime and caller transaction ownership to the deployment.

The bounded `tests/test_tia_application.py` composition test verifies the exact shared connection and HTTP route presence. This is a business API composition test, not an Agent Runtime/worker activation test. Bounded code search found no other source call site for the factory; external deployment composition is not proven.

### 3.2 TIA Agent Runtime

`src/tia/agents/runtime.py` defines `build_tia_agent_runtime`, typed to `SQLiteAgentTaskStore`. It imports and composes the SQLite model-usage relay and SQLite Foundation workforce adapter. It does not instantiate the PostgreSQL Agent task store, PostgreSQL tool/model invocation ledgers, PostgreSQL model-usage guard/relay, PostgreSQL reconciliation store, or PostgreSQL Foundation workforce port.

The PR #1728 DB2-L AST dependency census found the inspected PostgreSQL Agent/Runtime adapter constructor call sites in tests, not source; all eleven `build_tia_agent_runtime` call sites were in `tests/test_tia_runtime_composition.py`. The source builder remains SQLite-bound. This is bounded AST evidence, not proof against reflection, dynamic imports, runtime-generated factories or external repositories.

## 4. Cross-store transaction and recovery boundaries

- Foundation repository stores share one caller-managed connection within `PostgreSQLFoundationWorkforceRepository`.
- Workload replay consumption is a separate committed transaction before later identity binding/assignment/session+audit creation. A later failure does not roll the replay marker back.
- Foundation session and success audit can share a Foundation transaction. PR #1726's test-only commit-ack-loss injection proves that this transaction may commit while the application call raises before returning the trusted context/session ID. The replay marker remains consumed; a blind retry is denied. This is an UNKNOWN characterization, not a recovery implementation.
- TIA model-usage outbox delivery is deliberately two-stage: source outbox state is committed separately from Foundation append/confirmation. Source ACK follows exact event confirmation; ambiguous/conflicting outcomes are quarantined. Same-identity status resolution, process-loss recovery and independent failure-domain acceptance are not established by the existence of the relay.
- TIA reconciliation's local terminal outbox shares its connection with the invocation ledger and usage guard. That local atomicity does not make the separate service-level audit sink or Foundation delivery atomic.
- Exact-event lookup and point read-back are not GAP-07 complete-history enumeration. The current Foundation `list_audit_events` adapters do not provide pinned snapshots, authenticated cursors, high-water marks, ordered roots/counts and terminal completeness proof.

## 5. Relevant merged evidence (bounded)

| PR | Exact result | Correct interpretation |
|---|---|---|
| #1719 | PostgreSQL conformance: 538 passed | Binding-read transaction ownership correction |
| #1720 | PostgreSQL conformance: 542 passed | Workload replay migration runner ownership; replay remains a separate committed boundary |
| #1723 | PostgreSQL conformance: 547 passed | Bounded workload-auth denial/rollback characterization |
| #1726 | PostgreSQL conformance: 548 passed; Final Enterprise Batch/D01-D09 SUCCESS | Commit-ack-loss UNKNOWN characterization; no same-identity recovery implementation |
| #1728 | DB2-L AST census and Final Enterprise Batch SUCCESS | Bounded Agent/Runtime consumer inventory; no source PostgreSQL Agent Runtime root found |

These tests use synthetic credentials and disposable PostgreSQL CI databases. They do not prove production credentials, provider/key custody, deployment activation, complete authorization matrices, backup/restore, independent durability or W1/DB2-L acceptance.

## 6. Remaining DB2-L closure evidence

1. A complete source-to-runtime participant inventory covering every Agent/Runtime factory, connection, transaction owner, migration runner, worker, model executor, tool broker, audit sink and recovery operator.
2. An explicitly accepted PostgreSQL Agent Runtime composition contract after W1 Foundation conformance, including exact connection identity checks for every participant and a documented owner for each transaction.
3. End-to-end cross-store failure matrix for replay, identity binding, assignment resolution, session+audit, tool invocation, model invocation, usage reservation, Foundation audit append/confirmation, reconciliation and outbox ACK.
4. Typed UNKNOWN status and same-identity exact read-back/reconciliation, including process restart and lost-commit-ack tests; no blind retry or replacement identity.
5. Independent failure-domain evidence where claimed; shared connection/same database tests are not independent durability.
6. GAP-07 complete-history enumeration contract and per-source conformance (snapshot/high-water, deterministic order, authenticated cursor, counts/root, terminal proof, expiry/restart).
7. Backup/restore ownership, tested restore, cross-store consistency and post-restore reconciliation evidence.
8. Owner-approved deployment, credential/provider, permission, migration and production gates where applicable.

**Disposition:** PostgreSQL Foundation adapters and a bounded PostgreSQL TIA business API composition exist; PostgreSQL Agent/Runtime adapters also exist individually. A source-wired PostgreSQL TIA Agent Runtime and production activation are not evidenced. DB2-L/#1358 remains OPEN. W1/#521 remains OPEN/BLOCKING W2. Production/#455 remains gated. No schema migration/cutover, runtime activation, credential/provider, permission, external transfer or deployment is authorized by this inventory.


## Current-main addendum — PR #1817/#1818 and bounded census, 21 December 2026

- PR #1817 added the provider-neutral ModelUsageGuard contract and removed the executor's concrete SQLite guard-type dependency. The executor still requires the usage guard and invocation ledger to expose the exact same connection object. This updates the model-usage row above; it does not change the transaction-owner topology or create a runtime factory.
- PR #1818 proves two target-bound PostgreSQL lifecycle outcomes: exact pre-entry release from RESERVED, and ambiguous provider outcome retained as OUTCOME_UNCERTAIN with the provider request reference. The PostgreSQL persistence workflow and the other required PR checks passed on the exact PR head.
- AST census run 50718335561 on PR #1818 head reports 387 source files, 379 test/reference files, 413 indicator files and 82 source SQLite-import files across scanned Group/TIA roots (21 TIA, 8 TIA Agent/Runtime). It found no non-test source call-site construction for the inspected PostgreSQL Agent/Runtime adapter symbols; external host wiring and dynamic/reflection paths remain outside scanner proof.
- The TIA Agent Runtime builder remains SQLite-bound and source-composes SQLite task store/model-usage relay; the SQLite overrun helper composes SQLite reconciliation. PostgreSQL task/tool/model/reconciliation adapters remain individually implemented and tested, not wired by a complete source factory.

**Current disposition:** bounded PostgreSQL routed model usage integration is implemented/tested; full PostgreSQL Agent Runtime composition, Foundation W1 contracts, cross-store UNKNOWN recovery, independent failure domains, backup/restore and production acceptance remain open.