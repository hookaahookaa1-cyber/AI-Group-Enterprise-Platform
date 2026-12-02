# Foundation and TIA Cross-Store Persistence Register

**Status:** inventory checkpoint, 2026-12-02  
**Scope:** shared Foundation persistence and TIA infrastructure stores that interact with identity, audit, task execution, usage accounting, outboxes and evidence. This is not a complete inventory of every TIA business-domain repository (for example, trade requests, discovery and outreach adapters).

## 1. Shared Foundation registry

`SQLiteRegistryRepository` declares 24 tables in `src/group_foundation/sqlite_repository.py`. All 24 now have a checksummed migration/baseline verification path or an earlier dedicated migration. The current registry components include organization/workforce/assignment/identity/reporting, access-control catalogue and grants, approval authority and workflow records, provider usage-overrun artifacts, evidence metadata, governance records and audit events.

Key contracts:

- Foundation repository transactions own the shared `BEGIN IMMEDIATE` Unit-of-Work for record mutation plus `audit_events` append.
- Nested service calls join the repository transaction; rollback reloads the read model.
- Migration runner `apply` owns its own transaction and rejects caller-owned transactions. In a caller-owned transaction, components perform read-only `verify` only.
- `audit_events` v1 is a checksummed post-compatibility baseline. The existing additive `occurred_at`/`correlation_id` path and blank-time backfill remain unchanged. The baseline itself has no DDL or row mutation.
- SQLite is a reference/development adapter, not production persistence.

## 2. Identity and workload credential stores

| Store | Persistence | Schema/transaction boundary | Decision |
|---|---|---|---|
| `SQLiteIdentityBindingStore` | `external_identity_bindings` | Checksummed migration runner; exact composite issuer/subject PK and unique principal/employee bindings; apply before caller Unit-of-Work, verify read-only inside it | Migrated; keep identity resolution and link/revoke policy unchanged |
| `SQLiteIdentitySessionStore` | `identity_sessions` | Checksummed migration runner, including additive `csrf_token_digest`; session lifecycle and audit composition remain service-owned | Migrated; no session lifecycle or CSRF policy change |
| `SQLiteWorkloadCredentialReplayStore` | `workload_credential_replays` | Four columns; composite PK `(issuer, subject, credential_id)`; no secondary indexes/FKs/triggers. Constructor schema setup participates in a caller transaction and never commits/rolls it back. `consume` requires an idle connection, deletes expired markers, inserts the replay key, commits on success and rolls back uniqueness conflicts | Intentionally remains a separate inline initializer with no migration. A migration-runner first-time apply would conflict with its tested caller-transaction schema-setup contract. Preserve the independent consume commit boundary |

The replay store's expired-marker cleanup has a dedicated regression test. It does not change cleanup timing or replay semantics.

## 3. Separate audit systems

| Store | Persistence | Boundary | Decision |
|---|---|---|---|
| Foundation audit | `audit_events` in the 24-table registry | Append-only repository API; mutation + append join caller Unit-of-Work; rowid insertion order and chronological filtered listing are distinct contracts | Checksummed baseline adopted after legacy compatibility; no DB immutability trigger, hash chain, retention or tamper-proof claim |
| Group Tool audit | `group_tool_audit_events`, `group_tool_audit_outbox` plus three indexes | Separate metadata-only hash chain; legacy `prev_hash`/`event_hash` backfill; constructor commits; staged outbox/witness protocol and local append have their own durable steps; external witness and anchor workflows are separate | Keep separate from Foundation audit. Do not fold into Foundation migration runner or treat a second table/file under the same boundary as an independent witness |

Group Tool Audit's hash chain and external-witness protocol do not make Foundation `audit_events` hash-chained. The two audit systems have different schemas, readers, authority and durability contracts.

## 4. Provider and model usage accounting

| Store | Tables | Schema/transaction boundary | Relay |
|---|---|---|---|
| `SQLiteProviderUsageGuard` (`src/ai_group_platform/usage.py`) | `provider_usage_policies`, `provider_usage_reservations`, `provider_usage_audit_outbox` | Caller-managed connection; constructor DDL participates in caller transaction and does not commit. Policy registration commits independently. Reserve/settle own immediate transactions; usage state and corresponding outbox event are written atomically. | `ReconciliationOutboxRelay` transports pending provider-usage audit rows to Foundation using append-or-confirm, then acknowledges through the store |
| `SQLiteModelUsageGuard` (`src/tia/agents/model_usage_governance.py`) | `tia_model_usage_policies`, `tia_model_usage_reservations`, `tia_model_usage_audit_outbox`, `tia_model_usage_events` | Constructor creates tables/indexes, applies additive identity columns and commits. Reservation/event/outbox creation is atomic; reserve requires an independent transaction. | `SQLiteModelUsageAuditOutboxRelay` delivers to Foundation with append-or-confirm semantics |
| `SQLiteModelInvocationLedger` | `tia_model_invocations`, `tia_model_invocation_events` | Constructor creates tables/index and commits; each invocation lifecycle transition commits atomically. It is a separate effect ledger, not the usage quota ledger. | No Foundation audit outbox; it records model attempt lifecycle and uncertainty locally |
| `SQLiteTIAReconciliationStore` | `tia_reconciliation_cases`, `tia_reconciliation_audit_outbox` | Uses `executescript` during schema setup; SQLite implicitly commits pending work before executing the script. Case creation/resolution own explicit immediate transactions. Enforces exact connection identity with invocation ledger, usage guard and optional Foundation approval revalidator. | `ReconciliationOutboxRelay` appends/confirms the exact Foundation event before source acknowledgement |
| `SQLiteTIAUsageOverrunStore` | `tia_provider_usage_overruns`, shared `tia_reconciliation_audit_outbox` | Uses `executescript` during initialization; created by the reconciliation store with the same connection. Settlement owns explicit immediate transactions and revalidates Foundation approval in the transaction. | Same reconciliation outbox transport; it is not the provider-usage reservation ledger |

Do not merge provider usage accounting, LOCAL/FREE model quotas, model invocation effects and provider overrun reconciliation into one table or one transaction owner. Their policy, idempotency, uncertainty, approval and commit boundaries differ.

## 5. TIA agent task store

`SQLiteAgentTaskStore` owns `tia_agent_tasks` and `tia_agent_task_attempt_events`, plus ready/lease/attempt indexes. It supports additive `fencing_generation`, `selected_worker_id` and `last_attempt_id` columns. Its constructor commits schema setup. Task claims and lifecycle changes own their immediate transactions. Attempt history is protected by explicit no-update/no-delete triggers. Workforce capacity reservations are a separate joined store with its own authoritative resolver requirements.

Do not replace task lease/fencing/attempt-history transactions with the Foundation repository Unit-of-Work. Do not infer that task attempt events are Foundation audit events.

## 6. Evidence content storage

Foundation `evidence_records` stores metadata only. Bytes live behind the injected `EvidenceContentStore` adapter (in-memory test/development or filesystem reference implementation). Registration writes content before metadata/audit transaction and deletes the object as compensation if metadata/audit persistence fails. Integrity verification reads bytes, compares size/SHA-256, then updates only allowed metadata and audit within the repository transaction.

The SQLite schema migration never accesses the content store. A digest match proves byte integrity only; it does not prove evidence truth, authenticity, malware-free status, legal validity or production retention. No durable production content provider is selected.

## 7. TIA outbox relays are transport, not stores

- `ReconciliationOutboxRelay` reads `provider_usage_audit_outbox` from `SQLiteProviderUsageGuard` and reconciliation audit rows from their source store.
- `SQLiteModelUsageAuditOutboxRelay` reads `tia_model_usage_audit_outbox` from `SQLiteModelUsageGuard`.
- Relays deliver to Foundation `audit_events` using append-or-confirm semantics and preserve source outbox identity for retries.
- Relays do not own a new Foundation table. Their acknowledgement behavior belongs to the source store and must not be silently moved into Foundation transactions.

## 8. Constructor transaction-ownership risks

The following direct-schema constructors commit the caller-supplied connection: `SQLiteGroupToolAuditSink`, `SQLiteModelUsageGuard`, `SQLiteModelInvocationLedger` and `SQLiteAgentTaskStore`. `SQLiteTIAReconciliationStore` and `SQLiteTIAUsageOverrunStore` use `executescript`, which can implicitly commit a pending transaction.

The current composition paths inspected construct these stores during runtime/service setup, not inside an application Unit-of-Work. This supports, but does not replace, explicit tests. The proposed narrow guard is to reject an already-active connection before any schema mutation in these six constructors. **This is not approved or implemented**: it changes constructor behavior and requires explicit Owner approval plus sentinel-row tests proving the caller transaction remains active and rollbackable. Preserve the distinct `SQLiteWorkloadCredentialReplayStore` contract.

Wider platform stores (event outbox, consumer inbox, schedules, incidents/heartbeats and model configuration/catalog/report stores) also have constructor commits. They require a separate platform-wide inventory and are not silently included in the six-store TIA/Group Tool scope.

## 9. Migration and architecture policy

1. The 24-table Foundation registry inventory is complete; this does not imply that every SQLite table in the repository belongs to Foundation.
2. Keep stores with independent commit boundaries independent. A shared connection does not imply a shared Unit-of-Work.
3. Use the Foundation migration runner only where its runner-owned apply / read-only verify contract matches the store's initialization boundary.
4. If an external store schema evolves, design and test its migration at that store's own boundary. Do not centralize it by weakening caller transaction ownership or silently committing.
5. Preserve outbox idempotency, audit ordering, hash-chain/witness semantics, lease fencing, replay protection and evidence compensation.
6. Do not claim production readiness: paid API credits, live external providers, production database, production KMS/HSM, independent external audit witness deployment, durable evidence provider and production deployment remain separate approvals/gates.

## 10. Next review

Complete service-owned store inventory and CI/startup reconciliation. Then, subject to explicit Owner approval, implement and test the six-store active-transaction guard as an isolated change. Keep the wider platform-store review separate. Issue #521 and Phase 6 remain open until shared persistence and operational acceptance are independently satisfied.


## 5A. TIA reconciliation and usage-overrun case stores

These are two classes sharing one SQLite connection and part of one reconciliation transaction boundary; they are not part of the 24-table Foundation registry.

| Store | Tables | Constructor behavior | Operation boundary |
|---|---|---|---|
| `SQLiteTIAReconciliationStore` (`src/tia/agents/sqlite_reconciliation.py`) | `tia_reconciliation_cases`, `tia_reconciliation_audit_outbox` | Calls `connection.executescript` to create both tables, then constructs `SQLiteTIAUsageOverrunStore` on the same connection. `executescript` can implicitly commit a pending caller transaction. | `settle_both` coordinates case, invocation ledger, provider usage reservation and outbox in one explicit immediate transaction with commit/rollback. |
| `SQLiteTIAUsageOverrunStore` (`src/tia/agents/sqlite_usage_overrun.py`) | `tia_provider_usage_overruns` and the same `tia_reconciliation_audit_outbox` created by the reconciliation store | Also calls `executescript`; no explicit constructor commit, but pending caller transactions can still be implicitly committed. It can also be instantiated from the reconciliation store's constructor. | Owner-approved overrun resolution coordinates case, invocation, usage settlement and audit outbox in one explicit immediate transaction, with Foundation approval revalidation on the exact shared connection. |

Connection identity is enforced: invocation ledger, provider usage guard and optional Foundation approval repository must use the exact same `sqlite3.Connection`. The reconciliation store owns construction of the usage-overrun store. Both classes currently use inline DDL and have no Foundation migration-runner component. Do not split the shared outbox into separate tables or move either store's operation transaction into the Foundation registry.

### Shared TIA/Group Tool initializer transaction-safety proposal

The following six constructors are documented as transaction-risk initializers:

1. `SQLiteGroupToolAuditSink` — executes DDL/index creation, additive hash-column migration/backfill, then commits the supplied connection.
2. `SQLiteAgentTaskStore` — creates task/attempt tables, additive fencing/worker columns, indexes and append-only triggers, then commits.
3. `SQLiteModelInvocationLedger` — creates invocation/event tables and index, then commits.
4. `SQLiteModelUsageGuard` — creates policy/reservation/event/outbox tables, applies additive actor/target/contract/worker columns and indexes, then commits.
5. `SQLiteTIAReconciliationStore` — executes scripts that may implicitly commit; also initializes the overrun store.
6. `SQLiteTIAUsageOverrunStore` — executes scripts that may implicitly commit and shares the reconciliation audit outbox.

The proposed guard is an early `if connection.in_transaction: raise ...` before any DDL, ALTER, index, backfill, trigger or `executescript`. Its intended effect is fail-closed initialization only; idle startup and operation-level transaction boundaries would remain unchanged.

**This guard is not approved and is not implemented.** Explicit Owner approval is required before changing these six constructors. Before any implementation, verify every runtime composition initializes them only while idle, including `build_foundation_group_tool_broker`, caller construction of the TIA task/model stores, and `build_sqlite_tia_usage_overrun_service` (which creates the reconciliation/overrun stores). Existing tests exercise idle startup, reopen, operation atomicity, outbox idempotency and rollback, but do not yet prove sentinel-row preservation for all six constructors.

Required acceptance if approved:
- Start a caller transaction and insert a sentinel row.
- Invoke each constructor and assert it fails before target schema mutation.
- Assert the transaction remains active and rollback removes the sentinel.
- Explicitly cover `executescript` implicit-commit behavior.
- Retain idle startup/reopen, operation atomicity, outbox idempotency, retry and recovery tests.
- If a real call site intentionally constructs a store inside a transaction, stop and resolve composition rather than weakening the guard test.

Counterexamples that must remain unchanged:
- `SQLiteTIAToolInvocationLedger` uses individual `execute` DDL and does not commit in its constructor; its schema setup participates in the caller's transaction.
- `SQLiteProviderUsageGuard` also uses individual `execute` DDL without a constructor commit; its reserve/settle methods own their operation transactions.
- `SQLiteWorkloadCredentialReplayStore` deliberately joins caller transaction during schema setup, while `consume` requires an idle connection and owns its independent commit.
- Wider platform constructor-commit stores (`SQLiteEventOutbox`, `SQLiteConsumerInbox`, recurring schedule, incident/heartbeat, model configuration/catalog/report and model research source stores) are outside this six-store TIA/Group Tool scope and require a separate platform-wide review.

No constructor guard, migration or transaction behavior is changed by this register.


### Runtime composition callsite review (2026-12-02)

The source and test callsites were reviewed for all six proposed transaction-risk constructors:

| Constructor | Repository-owned construction path | Observed initialization order / active-transaction evidence |
|---|---|---|
| `SQLiteGroupToolAuditSink` | `build_foundation_group_tool_broker` in `src/group_operating_systems/tools/foundation_context.py` | Factory constructs it from caller-supplied `audit_connection`. The repository test supplies a fresh idle connection. No source-owned callsite starts a transaction around the factory; external callers remain unverified. |
| `SQLiteAgentTaskStore` | Passed into `build_tia_agent_runtime`; runtime builder does not construct it | Repository callsites construct it before runtime wiring. Tests use fresh idle connections; no active-transaction constructor test exists. |
| `SQLiteModelInvocationLedger` | Passed into `build_tia_agent_runtime` and the usage-overrun factory | Tests construct it before runtime wiring. Its constructor commits; no active-transaction constructor test exists. |
| `SQLiteModelUsageGuard` | Supplied to routed model executor and usage-overrun factory | Tests construct it before policy/reservation operations. Setup operations commit before the reconciliation factory is invoked; no active-transaction constructor test exists. |
| `SQLiteTIAReconciliationStore` | Constructed by `build_sqlite_tia_usage_overrun_service` in `src/tia/agents/runtime.py` | Factory receives the exact shared connection, invocation ledger and usage guard. The usage-overrun tests initialize the ledger/guard and commit policy/reservation setup before calling the factory. No test intentionally calls the factory inside a caller transaction. |
| `SQLiteTIAUsageOverrunStore` | Constructed internally by `SQLiteTIAReconciliationStore.__init__` | Nested initializer uses the same connection and shared outbox. No separate repository-owned construction path was found. |

`build_tia_agent_runtime` accepts preconstructed task/model stores and does not create them. `build_sqlite_tia_usage_overrun_service` is the only source-owned composition path for the reconciliation/overrun pair. The Group Tool broker factory is the only source-owned construction path found for Group Tool Audit.

**Finding:** no repository-owned callsite intentionally initializes one of the six stores inside a caller-owned transaction. Existing tests exercise idle startup and subsequent operation commits. However, the public constructors/factories accept caller-supplied connections, and no test currently proves fail-closed behavior for an active transaction. This is repository evidence, not a guarantee about external integrations.

The proposed active-transaction guard is therefore technically bounded but remains **unapproved**. Do not implement it without explicit Owner approval. If approval is granted, add one sentinel-row constructor test per store and verify all external composition callsites before changing code.
