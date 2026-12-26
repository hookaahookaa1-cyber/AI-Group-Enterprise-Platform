# TIA DB2-L — Direct SQLite Agent/Runtime Module Classification

**Date:** 21 December 2026  
**Baseline:** main `3128008f14cf6a10ef1f1d7a2fd6545e2c6155a9`  
**Evidence:** DB2-L AST census run `50718335561` (PR #1818 head `10c95fad33402279427b547ffc8385e3835bf038`); source inspection refreshed through PR #1820.

## Purpose and limits

This classifies the eight modules under `src/tia/agents` that directly import `sqlite3` in the bounded census. It distinguishes SQLite reference adapters from the actual runtime composition, identifies PostgreSQL counterparts, and records transaction/connection ownership.

This is not a complete dependency graph. Static imports and constructor-call searches do not resolve reflection, dynamic imports, external host factories, deployment configuration or production reachability. It does not authorize production activation, migrations, credentials, provider calls or release.

## Eight-module classification

| Direct SQLite module | Responsibility / state | Transaction and connection ownership | PostgreSQL counterpart | Current runtime disposition |
|---|---|---|---|---|
| `invocation_ledger.py` | `SQLiteTIAToolInvocationLedger`: tool-effect idempotency, payload/scope binding, completion, NOT_EXECUTED and UNKNOWN. | Caller-owned connection. Fenced claim requires exact same connection object as task store and validates worker/attempt/fence in the claim transaction. UNKNOWN uses exact read-back; no blind replay. | `postgres_invocation_ledger.py` — `PostgreSQLTIAToolInvocationLedger`. | Adapter exists/tested; no full production runtime factory constructs it. ToolBroker audit remains a separate Foundation blocker. |
| `model_invocation_ledger.py` | `SQLiteModelInvocationLedger`: model attempt identity, lifecycle and append-only events; separate from quota accounting. | Caller-owned connection; attempt creation and each transition have local transactions. Attempts that may have entered a provider block blind retry. | `postgres_model_invocation_ledger.py` — `PostgreSQLModelInvocationLedger`; task/idempotency serialization uses transaction-scoped advisory lock. | Adapter exists/tested; no complete PG runtime root binds all participants. |
| `model_usage_audit.py` | `SQLiteModelUsageAuditOutboxRelay`: delivers only D05 FOUNDATION_ONLY reservation_created/released_before_invocation through the local reference Foundation adapter. | Source outbox transaction and Foundation append are separate boundaries. Actor is frozen before append; legacy exact list/append confirms before source ACK. WITNESS_REQUIRED invocation_counted/invocation_outcome_uncertain remain PENDING and are exposed through a payload-free witness_required inventory. | `postgres_model_usage_typed_audit.py` — typed `PostgreSQLModelUsageAuditOutboxRelay`, opt-in. | PG typed relay exists/tested for the two FOUNDATION_ONLY outcomes only; the SQLite runtime builder remains reference-only. Neither adapter implements the EC-10 witness path or production runtime acceptance. |
| `model_usage_governance.py` | `SQLiteModelUsageGuard`: Business-scoped LOCAL/FREE quota, reservation, usage lifecycle, append-only events and model-usage outbox. | Caller-owned connection. Reservation/lifecycle, event and source outbox commit atomically in TIA store; Foundation delivery is a later boundary. | `postgres_model_usage_governance.py` — `PostgreSQLModelUsageGuard`. | PR #1817 made `RoutedLLMRoleExecutor` depend on provider-neutral `ModelUsageGuard`, retaining exact connection-object identity with model invocation ledger. Bounded PG tests exist; not full runtime composition. |
| `runtime.py` | `build_tia_agent_runtime` composes worker, ToolBroker, authorizer and optional model-usage relay; `build_sqlite_tia_usage_overrun_service` constructs SQLite reconciliation/overrun. | Builder is explicitly typed to `SQLiteAgentTaskStore`; it enforces exact SQLite connection identity across Foundation/workforce/capability, task, tool invocation and model usage/invocation participants. It constructs `SQLiteModelUsageAuditOutboxRelay`. Overrun helper constructs `SQLiteTIAReconciliationStore`. | No equivalent PostgreSQL Agent Runtime composition root. Separate PostgreSQL TIA business API composition is not a substitute. | **Primary missing composition seam.** Census found only test call sites for builder; no non-test source construction of full PG participant set. `worker_runner.py` is only a lifecycle shell requiring external `AI_GROUP_TIA_WORKER_FACTORY`. |
| `sqlite_reconciliation.py` | `SQLiteTIAReconciliationStore`: provider invocation reconciliation case, coordinated terminal resolution and shared reconciliation outbox. | Exact same caller-owned SQLite connection as tool invocation ledger and provider usage guard (and optional Foundation approval revalidator). Case/invocation/usage/outbox terminal changes commit in one TIA transaction; Foundation relay is later/separate. | `postgres_reconciliation.py` — `PostgreSQLTIAReconciliationStore` and nested `PostgreSQLTIAUsageOverrunStore`. | PG adapter exists/tested; not composed by a full Agent Runtime factory. |
| `sqlite_usage_overrun.py` | `SQLiteTIAUsageOverrunStore`: Owner-approved provider-usage overrun case and settlement; shares reconciliation outbox. | Same exact SQLite connection and coordinated settlement boundary as reconciliation store; revalidates live Foundation Owner approval in settlement transaction. | `PostgreSQLTIAUsageOverrunStore` in `postgres_reconciliation.py`. | Component of reconciliation composition, not a second quota ledger or relay. PG counterpart exists; full runtime binding absent. |
| `task_store.py` | `SQLiteAgentTaskStore`: task envelope/result, leases, fencing, worker capacity, retries, dead-letter/NEEDS_REVIEW and append-only attempt history. | Caller-owned SQLite connection; task claim/lease/state/history transitions have explicit store transactions. Fenced tool invocation shares connection with invocation ledger. | `postgres_task_store.py` — `PostgreSQLAgentTaskStore`; durable claim intents migration 0017 and restart-stable supervisor cursor migration 0018. | PG store exists/tested. PR #1820 verifies actual worker supervisor path: ACKNOWLEDGED before executor entry, exact policy-bound employee/attempt/fence, completion and capacity release. SQLite reference adapter lacks durable supervisor cursor. |

## Cross-module conclusions

1. Seven modules are reference adapters/components with corresponding PostgreSQL implementations. The module defining the Agent Runtime composition root (`runtime.py`) still selects SQLite task storage and SQLite model-usage relay. Replacing isolated adapter types does not supply a production composition root.
2. Task store, tool-effect ledger, model invocation ledger and model usage guard own distinct state. Sharing a physical connection does not make their lifecycle records interchangeable or imply one global transaction.
3. Model usage outbox, reconciliation outbox and Foundation audit append are distinct event classes. Source ACK follows exact Foundation append/confirmation; no distributed atomic transaction is implied.
4. `FoundationRegistryToolAuditSink` remains a legacy ToolBroker sink whose `record_attempt` returns no typed append receipt and creates a fresh event ID. It is not the model-usage relay. Stable event identity, typed receipt, exact lookup, actor/action/scope mapping and UNKNOWN handling remain Foundation W1/#521 blockers.
5. `TIAAgentTaskWorker` and `worker_runner.py` are not composition roots. Runner loads an externally supplied factory and closes resources; it does not create stores, Foundation identity, permissions, audit sinks or adapters.
6. PR #1770/#1774 already implement PostgreSQL caller-correlated claim intents and restart-stable supervisor cursor. PR #1820 verifies the PostgreSQL task-store/worker seam on disposable DB using synthetic authorizer/workforce ports and in-test executor; this is not production identity/deployment.
7. No source call-site construction was found for inspected PG Agent/Runtime adapters in bounded census. Reflection, dynamic import, external factory and deployment wiring remain outside scanner proof.

## Remaining blockers

- **#521 / Foundation W1:** workload identity and credential/session lifecycle; replay-to-attempt binding and exact recovery; typed audit append receipt and exact-event read-back; actor/action/scope mapping; UNKNOWN/quarantine/hold/release; transaction ownership and restart recovery.
- **#1358 / DB2-L:** one production-reachable PostgreSQL Agent Runtime composition using accepted Foundation contracts; each participant's physical connection, transaction owner, schema/migration owner, audit path, failure boundary, retry/UNKNOWN and recovery semantics; backup/restore and cross-store consistency.
- **#455 / production:** remains gated until DB2-L and Foundation controls are accepted and separately approved by Owner.

Do not create a parallel runtime, duplicate worker launcher, new repository for an existing state domain, or production activation merely to bypass these dependencies.

## Status

- **Implemented/Tested:** individual PostgreSQL task, tool invocation, model invocation, model usage, model usage audit, reconciliation and overrun adapters; PostgreSQL worker supervisor-claim integration seam.
- **Not Implemented/Not Tested:** a single full PostgreSQL Agent Runtime composition root with all required Foundation/TIA participants.
- **Not Operationally Accepted/Not Production Ready:** no verified production factory, worker deployment, production credential/permission binding, live provider or external retrieval activation.



## Current-main correction — PostgreSQL model-only runtime, 21 December 2026

The classification table above is retained as the direct-SQLite inventory snapshot. Its `runtime.py` row is now partially superseded: PR #1834 added the separate model-only composition root `src/tia/agents/postgres_runtime.py::build_postgres_tia_agent_runtime`, with subsequent PRs #1840/#1842/#1844/#1846/#1849/#1851/#1854 adding disposable PostgreSQL worker, routed-model, quota, relay and recovery evidence.

This does **not** replace `build_tia_agent_runtime` or make it PostgreSQL-backed. The original SQLite builder remains the SQLite reference composition. The new PostgreSQL factory is model-only and explicitly excludes ToolBroker/tool invocation, secret gateway, ToolAuditSink/EC-08, reconciliation/overrun and production worker lifecycle.

**Corrected disposition of the runtime row:**
- PostgreSQL model-only worker composition: IMPLEMENTED / TESTED.
- Complete PostgreSQL Agent Runtime with every #1358 participant: NOT IMPLEMENTED / NOT ACCEPTED.
- Concrete `AI_GROUP_TIA_WORKER_FACTORY` and managed `close()` lifecycle binding: NOT ESTABLISHED.
- Production credentials, live provider, independent Foundation/TIA failure domains, hosted DB3 backup/restore/RPO/RTO and production activation: NOT ESTABLISHED / NOT AUTHORIZED.

The exact current-main evidence and remaining gates are recorded in `TIA_DB2L_AGENT_RUNTIME_COMPOSITION_MATRIX_2026-12-18.md` and `TIA_DB2L_CURRENT_MAIN_DELTA_RECONCILIATION_2026-12-18.md` current-main addenda. Do not infer full DB2-L acceptance from the model-only integration tests.


## Expanded repository-wide direct-SQLite inventory — 21 December 2026

The earlier table is the eight-module Agent/Runtime subset. The current bounded scan found 21 direct-SQLite imports across `src/tia/`: 12 business-domain repository modules and nine Agent/Runtime/tool-execution modules. The ninth Agent/Runtime row is `src/tia/discovery/tool_adapter.py`, whose PostgreSQL counterpart is `src/tia/discovery/postgres_tool_adapter.py::PostgreSQLDiscoveryCandidateToolAdapter`. The complete 21-row mapping, current PostgreSQL counterpart, test evidence and limitations are in `TIA_DB2L_COMPLETE_DIRECT_SQLITE_CONSUMER_INVENTORY_2026-12-21.md`.

This expands the source inventory only. It does not establish complete dynamic/reachability coverage, adapter parity, full Agent Runtime composition or production acceptance. All 21 rows have a PostgreSQL counterpart in source, but test/conformance coverage is uneven; `src/tia/agents/runtime.py` maps only partially to the model-only non-activatable PostgreSQL runtime.
