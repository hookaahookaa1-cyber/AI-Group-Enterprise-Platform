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

The replay store's expired-marker cleanup now has a dedicated test. It does not change cleanup timing or replay semantics.

## 3. Separate audit systems

| Store | Persistence | Boundary | Decision |
|---|---|---|---|
| Foundation audit | `audit_events` in the 24-table registry | Append-only repository API; mutation + append join caller Unit-of-Work; rowid insertion order and chronological filtered listing are distinct contracts | Checksummed baseline adopted after legacy compatibility; no DB immutability trigger, hash chain, retention or tamper-proof claim |
| Group Tool audit | `group_tool_audit_events`, `group_tool_audit_outbox` plus three indexes | Separate metadata-only hash chain; legacy `prev_hash`/`event_hash` backfill; constructor commits; staged outbox/witness protocol and local append have their own durable steps; external witness and anchor workflows are separate | Keep separate from Foundation audit. Do not fold into Foundation migration runner or treat a second table/file under the same boundary as an independent witness |

Group Tool Audit's hash chain and external-witness protocol do not make Foundation `audit_events` hash-chained. The two audit systems have different schemas, readers, authority and durability contracts.

## 4. Provider and model usage accounting

| Store | Tables | Schema/transaction boundary | Relay |
|---|---|---|---|
| `SQLiteProviderUsageGuard` (`src/ai_group_platform/usage.py`) | `provider_usage_policies`, `provider_usage_reservations`, `provider_usage_audit_outbox` | Caller-managed connection; constructor DDL participates in caller transaction. Policy registration commits independently. Reserve/settle own immediate transactions; usage state and corresponding outbox event are written atomically. | `ReconciliationOutboxRelay` transports pending provider-usage audit rows to Foundation using append-or-confirm, then acknowledges through the store |
| `SQLiteModelUsageGuard` (`src/tia/agents/model_usage_governance.py`) | `tia_model_usage_policies`, `tia_model_usage_reservations`, `tia_model_usage_audit_outbox`, `tia_model_usage_events` | Constructor creates tables/indexes, applies additive identity columns and commits. Reservation/event/outbox creation is atomic; reserve requires an independent transaction. | `SQLiteModelUsageAuditOutboxRelay` delivers to Foundation with append-or-confirm semantics |
| `SQLiteModelInvocationLedger` | `tia_model_invocations`, `tia_model_invocation_events` | Constructor creates tables/index and commits; each invocation lifecycle transition commits atomically. It is a separate effect ledger, not the usage quota ledger. | No Foundation audit outbox; it records model attempt lifecycle and uncertainty locally |

Do not merge provider usage accounting, LOCAL/FREE model quotas, and model invocation effects into one table or one transaction owner. Their policy, idempotency, uncertainty and commit boundaries differ.

## 5. TIA agent task store

`SQLiteAgentTaskStore` owns `tia_agent_tasks` and `tia_agent_task_attempt_events`, plus ready/lease/attempt indexes. It supports additive `fencing_generation`, `selected_worker_id` and `last_attempt_id` columns. Its constructor commits schema setup. Task claims and lifecycle changes own their immediate transactions. Attempt history is protected by explicit no-update/no-delete triggers. Workforce capacity reservations are a separate joined store with its own authoritative resolver requirements.

Do not replace task lease/fencing/attempt-history transactions with the Foundation repository Unit-of-Work. Do not infer that task attempt events are Foundation audit events.

## 6. Evidence content storage

Foundation `evidence_records` stores metadata only. Bytes live behind the injected `EvidenceContentStore` adapter (in-memory test/development or filesystem reference implementation). Registration writes content before metadata/audit transaction and deletes the object as compensation if metadata/audit persistence fails. Integrity verification reads bytes, compares size/SHA-256, then updates only allowed metadata and audit within the repository transaction.

The SQLite schema migration never accesses the content store. A digest match proves byte integrity only; it does not prove evidence truth, authenticity, malware-free status, legal validity or production retention. No durable production content provider is selected.

## 7. TIA outbox relays are transport, not stores

- `ReconciliationOutboxRelay` reads `provider_usage_audit_outbox` from `SQLiteProviderUsageGuard`.
- `SQLiteModelUsageAuditOutboxRelay` reads `tia_model_usage_audit_outbox` from `SQLiteModelUsageGuard`.
- Both relay to Foundation `audit_events` using append-or-confirm semantics and preserve source outbox identity for retries.
- Neither relay owns a new table. Their acknowledgement behavior belongs to the source store and must not be silently moved into Foundation transactions.

## 8. Migration and architecture policy

1. The 24-table Foundation registry inventory is complete; this does not imply that every SQLite table in the repository belongs to Foundation.
2. Keep stores with independent commit boundaries independent. A shared connection does not imply a shared Unit-of-Work.
3. Use the Foundation migration runner only where its runner-owned apply / read-only verify contract matches the store's initialization boundary.
4. If an external store schema evolves, design and test its migration at that store's own boundary. Do not centralize it by weakening caller transaction ownership or silently committing.
5. Preserve outbox idempotency, audit ordering, hash-chain/witness semantics, lease fencing, replay protection and evidence compensation.
6. Do not claim production readiness: paid API credits, live external providers, production database, production KMS/HSM, independent external audit witness deployment, durable evidence provider and production deployment remain separate approvals/gates.

## 9. Next review

Continue cross-store reconciliation by mapping each store's exact schema, migration/version mechanism, startup ordering, transaction owner, rollback/reopen tests, operational workflow and CI gate. Prioritize explicit compatibility tests over forcing all stores into one migration framework. Issue #521 and Phase 6 remain open until shared persistence and operational acceptance are independently satisfied.
