# TIA DB2-L — Agent Runtime PostgreSQL Composition Matrix

**Document ID:** TIA-DB2L-AGENT-RUNTIME-COMPOSITION-MATRIX-001  
**Date:** 2026-12-18  
**Baseline:** restored `main` at `36c72f04ecc13e15b2d22696cc8cd2566838da3b`  
**Status:** SOURCE-RECONCILIATION / DESIGN INPUT ONLY — NOT ACCEPTED  
**Issue:** #1358; shared Foundation gate #521; TIA production gate #455

> This document records the remaining Agent/Runtime composition seams against the current source. It does not implement a factory, select a provider, define deployment configuration, migrate a schema, or authorize production activation.

## 1. Executive finding

The repository has substantial PostgreSQL Agent/Runtime adapters and bounded integration tests. The missing increment is not a second set of adapters or a new worker launcher. It is a reviewed, trusted composition boundary that connects the existing PostgreSQL participants to the Foundation workload identity/authorization boundary, routed model execution, ToolBroker audit, recovery and the existing portable worker lifecycle.

The current `build_tia_agent_runtime` is explicitly SQLite-bound. The existing PostgreSQL HTTP composition factory composes TIA business repositories and routes only; it is not an Agent Runtime factory. The portable worker runner deliberately delegates all dependency construction to `AI_GROUP_TIA_WORKER_FACTORY` and enforces only the managed `worker.run_once` / `close()` lifecycle contract.

**Disposition:** no production PostgreSQL Agent Runtime factory should be added until #521 and the unresolved #1358 transaction/audit/identity contracts are accepted. A local/test-only composition harness may be considered only as a separately bounded test artifact and must not be described as a production factory.

## 2. Source inventory and exact boundaries

| Concern | Current source | Established | Remaining composition/acceptance gap |
|---|---|---|---|
| Agent task persistence | `PostgreSQLAgentTaskStore` — `src/tia/agents/postgres_task_store.py` | Caller-owned PostgreSQL connection; governed candidate resolution, workforce revalidation, capability reservation, lease/fencing and attempt history join the task transaction in bounded tests. | No production Agent Runtime factory constructs it with all required participants. |
| Foundation workforce read port | `PostgreSQLFoundationWorkforcePort` — `src/tia/agents/postgres_foundation_workforce_port.py` | PostgreSQL workforce/assignment reads exist and have dedicated conformance tests. | Must be bound to the same exact connection and trusted Foundation application/authorization composition; no live identity issuance is implied. |
| Group capability repository | `PostgreSQLAgentCapabilityRepository` — `src/group_operating_systems/workforce/postgres_agent_repository.py` | PostgreSQL capability repository exists; governed task-store tests exercise it with Foundation workforce evidence. | No production composition root; it must not become a permission grant or bypass Foundation capability authorization. |
| Tool invocation lifecycle | `PostgreSQLTIAToolInvocationLedger` — `src/tia/agents/postgres_invocation_ledger.py` | Caller-owned PostgreSQL lifecycle store; fenced claim checks exact task-store connection identity and live worker/attempt/fence. | Needs composition with the matching PostgreSQL task store and accepted ToolBroker audit contract. |
| Discovery destination write | `PostgreSQLDiscoveryCandidateToolAdapter` | Explicit-injection adapter validates the live task/attempt/fence, started invocation and exact Business-scoped request before writing. | Not automatically installed by the runtime builder; no production registry/adapter composition is established. |
| Model invocation lifecycle | `PostgreSQLModelInvocationLedger` — `src/tia/agents/postgres_model_invocation_ledger.py` | PostgreSQL attempt lifecycle, task/idempotency serialization and no-blind-replay states exist. | `RoutedLLMRoleExecutor` is not currently compatible with it as a full PostgreSQL composition because of its SQLite-typed usage guard and SQLite connection assumptions. |
| Model usage quota | `PostgreSQLModelUsageGuard` — `src/tia/agents/postgres_model_usage_governance.py` | Business-scoped LOCAL/FREE reservation and lifecycle/outbox writes are atomic within its caller-owned PostgreSQL transaction. | The routed executor constructor and target-bound adapter are typed to `SQLiteModelUsageGuard`; a PostgreSQL guard cannot simply be substituted and called conformant. |
| Model usage audit relay | `PostgreSQLModelUsageAuditOutboxRelay` — `src/tia/agents/postgres_model_usage_typed_audit.py` | PostgreSQL runtime builder now composes the typed FoundationAuditAppendPort relay when a separate authoritative Foundation connection is explicitly injected; actor resolution is frozen before append; exact primary read-back precedes source ACK for the two D05 FOUNDATION_ONLY outcomes only. WITNESS_REQUIRED invocation_counted and invocation_outcome_uncertain remain pending and excluded from this relay. | Opt-in only; no hidden scheduler/worker, independent production failure-domain proof, or activated runtime. Legacy filtered-list adapter remains compatibility-only. Preserve D01 exact-record hold/quarantine; no cross-store atomicity claim. |
| ToolBroker audit | `FoundationRegistryToolAuditSink` / `ToolAuditSink` | Current ToolBroker sink protocol returns no typed receipt; the Foundation registry sink uses legacy append and fresh event IDs. | EC-08 D02/D04/D05 and #521 must settle stable event identity, typed append/read-back, actor/effect/scope provenance, transaction ownership and UNKNOWN handling before PostgreSQL runtime integration. |
| Foundation application | `FoundationApplication` + PostgreSQL workforce repository | Generic Foundation application can compose PostgreSQL identity-binding/session/replay stores when constructed over the PostgreSQL workforce repository; bounded integration tests cover workload authentication, scoped authorization/audit and session revocation. | Trusted non-test issuer/verifier/audience and credential-provider configuration, and complete TIA runtime binding, remain unestablished. Storage adapters are not a production identity service. |
| Routed model execution | `RoutedLLMRoleExecutor` — `src/tia/agents/model_provider_registry.py` | Existing routing, target binding, invocation lifecycle and LOCAL/FREE usage enforcement are implemented for the current SQLite guard composition. Paid targets remain explicitly disabled. | Constructor parameter and internal target-bound adapter use `SQLiteModelUsageGuard`; runtime enforces exact SQLite connection identity and builds the SQLite relay. No PostgreSQL conformance should be inferred. |
| Portable worker lifecycle | `src/tia/agents/worker_runner.py` | Requires explicit `AI_GROUP_TIA_WORKER_FACTORY`; validates `worker.run_once(limit, worker_id)` and `close()`; bounded polling and graceful cleanup are implemented. | It is intentionally a lifecycle shell, not a factory. Do not duplicate it or infer that a production factory exists. |
| TIA business HTTP composition | `build_postgres_tia_composition` — `src/tia/postgres_runtime.py` | Composes eleven TIA business repositories and API routes over the exact caller-owned PostgreSQL connection shared with Foundation. | This is not Agent/Runtime composition: it does not construct AgentTaskStore, ToolBroker, model executor, invocation ledgers, worker or worker lifecycle. |

## 3. Critical connection and transaction invariants

The following are source-derived requirements for any future composition proposal; they are not permission to implement it before gate acceptance.

1. **Task/workforce/capability/invocation boundary:** the governed PostgreSQL task store, Foundation workforce read port, Group capability repository and fenced ToolInvocationLedger must share the exact caller-owned connection object wherever their existing constructors/validators require it. A pool, second connection or same-database URL is not equivalent to exact object identity.
2. **Model lifecycle boundary:** the model invocation ledger and usage guard must share the exact persistence boundary required by the accepted transaction contract. Current routed executor checks that boundary against SQLite; no PostgreSQL substitution is currently supported by that executor.
3. **Model audit delivery:** source usage outbox state and Foundation audit destination have distinct durable commit boundaries. A destination append/confirm followed by source acknowledgement is a relay protocol, not a distributed transaction. Preserve exact identity, idempotent confirmation, UNKNOWN, quarantine and no-blind-replay.
4. **Tool activity audit:** do not substitute the model-usage relay for EC-08 ToolBroker audit. EC-08, EC-09, EC-10 and EC-12 remain distinct audit/policy classes.
5. **Foundation identity:** a database-backed identity/session repository is not a trusted production issuer, credential provider, token verifier, replay control, key-custody arrangement or approved workload grant.
6. **Connection lifecycle:** current PostgreSQL adapters are caller-managed. A future host must own connection acquisition, transaction boundaries, cleanup, health/readiness and restart/recovery explicitly. This document chooses none of those deployment mechanisms.

## 4. Composition readiness matrix

| Layer | Status | Evidence needed before acceptance |
|---|---|---|
| PostgreSQL task/workforce/capability/fenced invocation slice | IMPLEMENTED — BOUNDED TEST EVIDENCE | Re-run exact-head PostgreSQL 17 tests with disposable schema and prove exact connection identity across the composed participants. |
| PostgreSQL model invocation and usage stores | IMPLEMENTED — BOUNDED TEST EVIDENCE | Exact-head PostgreSQL lifecycle/quota tests, including concurrency, restart, UNKNOWN and reservation/outbox consistency. |
| PostgreSQL model usage relay | IMPLEMENTED — SEPARATE RELAY | Exact-head relay tests with Foundation typed append/read-back, commit-ack-loss and source-ack recovery; retain the quarantine/reconciliation limitations. |
| PostgreSQL routed executor integration | NOT IMPLEMENTED / BLOCKED | A separately reviewed provider-neutral usage-guard protocol/refactor and PostgreSQL conformance suite, with no change to paid-provider restrictions or no-blind-replay. |
| PostgreSQL ToolBroker audit integration | NOT ACCEPTED / BLOCKED | Accepted EC-08 D02/D04/D05 + Foundation typed append/UoW contract, stable event identity, exact primary lookup, actor/effect/scope provenance and complete failure/recovery tests. |
| Trusted PostgreSQL Foundation workload composition | PARTIAL — TESTED STORAGE/APP PATH, PRODUCTION WIRING OPEN | Accepted issuer/verifier/audience and credential provider, exact scope authorization, revocation/replay behavior, trusted non-test factory configuration and fail-closed outage evidence. |
| TIA Agent Runtime PostgreSQL composition root | NOT IMPLEMENTED | All prior dependencies accepted; one reviewed factory that composes existing adapters without duplicate stores, with caller-owned connection/transaction semantics explicit. |
| Worker factory and managed host integration | NOT ESTABLISHED | A non-test factory implementation with explicit resource ownership, shutdown, restart and failure handling; deployment configuration remains separately Owner-gated. |
| Production deployment / activation | OWNER-RESERVED / NOT AUTHORIZED | Explicit Owner decision after W1/#521, DB2-L/#1358, TIA/#455 and required deployment/security gates are accepted. |

## 5. Dependency-safe conformance sequence

The order below is a proposed evidence sequence, not a release plan or authorization.

### Stage A — preserve existing bounded slices

- Re-run existing PostgreSQL task/workforce/capability/invocation tests on the exact candidate head.
- Re-run model invocation, model usage guard and PostgreSQL model usage relay tests independently.
- Record DSN guard activation, PostgreSQL version, disposable schema isolation, counts and skipped tests.
- Do not claim one integrated Agent Runtime from independent adapter test suites.

### Stage B — settle contracts before integration

- Close W1/#521 persistence, workload identity, durable audit, witness/outbox, recovery and operator workflow requirements.
- Close #1358's exact Agent/Runtime participant inventory and source-to-Foundation transaction/failure matrix.
- Resolve EC-08 ToolBroker audit separately from EC-09 model-usage audit.
- Review the routed executor's SQLite-only type/connection assumptions before proposing any generalized guard contract.
- Define the trusted non-test Foundation credential provider and factory boundary without selecting or activating a paid provider.

### Stage C — bounded composition tests after acceptance

- Compose the already-existing PostgreSQL task/workforce/capability/invocation participants over one caller-owned connection and test success, denial, stale lease, retry, concurrency and restart.
- Add model invocation + usage only after the executor and guard contract is accepted; test pre-entry release, counted invocation, uncertain outcome, quota concurrency and no-blind-replay.
- Add the accepted model-usage relay and ToolBroker audit paths as separate destinations/classes with independent append/ack recovery tests.
- Exercise the existing worker runner using a managed factory test fixture; test close on normal stop and exceptional startup/run paths.
- Test API and worker composition independently; the business HTTP factory is not a substitute for the Agent Runtime factory.

### Stage D — acceptance handoff

Submit exact-head evidence and unresolved residuals to the accountable #521, #1358 and #455 gate owners. No package self-accepts its own W1, DB2-L or production gate.

## 6. Explicit stop conditions

Stop without implementation if any of the following remains unresolved:
- transaction ownership across Foundation and TIA participants;
- whether a receipt is staged or durably committed;
- exact primary read-back and completeness semantics;
- stable event identity and immutable content contract;
- UNKNOWN/quarantine/reconciliation handling;
- actor kind, trusted worker/principal provenance, exact scope ancestry or effect class;
- credential issuer/verifier/audience, revocation or replay behavior;
- routed executor compatibility with PostgreSQL usage guard;
- model/tool audit class separation;
- operator recovery authority or independent witness/failure-domain requirements.

Do not create a duplicate worker launcher, duplicate Foundation identity store, duplicate model-usage journal, second invocation ledger, or parallel TIA business repository set. Do not silently fall back to SQLite or weaken the existing lease, idempotency, authorization, usage or audit controls.

## 7. Source evidence snapshot

| Source | Blob SHA on baseline |
|---|---|
| `src/tia/agents/runtime.py` | `38b875e4d14a734725ca5a4d079140af7bec61ab` |
| `src/tia/agents/model_provider_registry.py` | `7d855cf1da9a7c6939a4208514b626a6e03f666a` |
| `src/tia/agents/worker_runner.py` | `c4b9f7dadcf6ee852bd9add716ecdfbf7a32e278` |
| `src/tia/postgres_runtime.py` | `378550b6be2b34b7dce108f144608afe503ed540` |
| `src/tia/agents/postgres_task_store.py` | `ea668a9d491b851e10da0d606f0277b8b9e2657b` |
| `src/tia/agents/postgres_invocation_ledger.py` | `38a41b42d74ae6b28a8108f79d60e21252bb2e1f` |
| `src/tia/agents/postgres_model_invocation_ledger.py` | `601539c15d68ec81c722fe0b4d3a5c21f400ad81` |
| `src/tia/agents/postgres_model_usage_governance.py` | `7300e99e2ec8759b45d7f1a7e1cbcd3e3272916e` |
| `src/tia/agents/postgres_model_usage_audit.py` | `d5138b3fd916233e6dbe2ece843724fcdff19f86` |

The source snapshot is bounded to the named files; it is not a complete generated dependency census or proof about external deployment configuration.

## 8. Gate status and non-authorization

- W1 / #521: OPEN / BLOCKING W2.
- TIA DB2-L / #1358: OPEN.
- TIA production integration / #455: GATED.
- PR #1710 and PR #1711 remain separate documentation work; neither is runtime acceptance.
- No tests were executed for this documentation-only matrix.
- No runtime/API/schema/migration/permission/credential/provider/transaction/retention/deployment/production changes were made.
- No external communication, paid usage, confidential transfer, production activation, cutover or gate waiver is authorized.

**Status: SOURCE-RECONCILIATION ONLY — POSTGRESQL TIA AGENT RUNTIME COMPOSITION REMAINS NOT ACCEPTED.**


## Current-main addendum — 19 December 2026

This 18 December matrix is retained as a dated source snapshot. The following later evidence should be read alongside, not retroactively projected into, its original baseline:

- PR #1728 merged a fresh bounded AST dependency census (run `50428274345`, head `03a4ec8ef93bc54cd7c5bcfd50d8160479a6832e)): 355 source Python files, 356 test/reference files, 410 connection/transaction/target-symbol indicator files (167 source, 243 tests).
- The census found no source call-site construction for the inspected PostgreSQL Agent/Runtime adapter symbols; observed constructor calls are test-only. `build_tia_agent_runtime` has 11 call sites, all tests; its source definition remains in `src/tia/agents/runtime.py`.
- The source runtime builder remains typed to `SQLiteAgentTaskStore` and directly composes `SQLiteModelUsageAuditOutboxRelay` and `SQLiteTIAReconciliationStore`. Existing PostgreSQL adapters remain separate from production runtime composition.
- PR #1723 added bounded PostgreSQL Foundation workload-auth denial/rollback tests (547 passed on exact head); PR #1726 added commit-ack-loss characterization (548 passed on exact head). The latter shows a committed session+success-audit can coexist with a caller error before context/session ID return; replay remains consumed and blind retry is denied. This is UNKNOWN characterization, not recovery.
- Replay schema migration ownership was resolved by PR #1720 using the shared checksummed migration runner; no production schema migration/cutover occurred.

**Current disposition:** no PostgreSQL TIA Agent/Runtime production composition or activation is evidenced. Complete participant/transaction-owner inventory, explicit UNKNOWN same-identity status/read-back and process-loss recovery, cross-store recovery, independent failure-domain evidence, GAP-07 enumeration, backup/restore and W1 conformance remain open. Runtime composition remains sequenced after W1 Foundation conformance under Option A. AST limitations remain: reflection, dynamic imports, runtime-generated factories and external repositories are not resolved; call-site presence/absence is not proof of production reachability.


## Current-main addendum — PR #1817/#1818 and AST census, 21 December 2026

The original 18 December source snapshot is retained. Apply these deltas when using the matrix against current code:

1. PR #1817 (555da93e197b07cc2c740591a99d12e57ecb1b65) introduced the provider-neutral ModelUsageGuard protocol. RoutedLLMRoleExecutor no longer requires the concrete SQLite guard type; it accepts SQLite or PostgreSQL guard implementations and still enforces exact Python connection-object identity with the model invocation ledger.
2. PR #1818 (f17c0d3c9acca762ac7a27f46270775a0935ae10) added disposable-PostgreSQL conformance for the actual _TargetBoundAdapter: confirmed pre-entry failure releases the exact RESERVED attempt; ambiguous provider outcome becomes OUTCOME_UNCERTAIN with provider request reference and remains quota-consuming.
3. Exact PR #1818-head AST census run 50718335561 succeeded. Its artifact reports 387 source files, 379 test/reference files, 413 indicator/consumer files; 82 source SQLite-import files across Group/TIA roots; 21 under src/tia; and 8 under src/tia/agents. The eight Agent modules are listed in the Owner Execution Checkpoint addendum.
4. The census found no source call-site construction for inspected PostgreSQL Agent/Runtime adapters. build_tia_agent_runtime has test-only call sites (11) and a source definition. Static analysis does not establish external factory wiring or resolve reflection/dynamic imports.
5. The earlier rows claiming that the routed executor is SQLite-typed are superseded by PR #1817. The runtime factory itself remains SQLite-bound and still constructs the SQLite model-usage relay; the separate SQLite overrun helper still constructs SQLiteTIAReconciliationStore. PR #1817/#1818 do not create or activate a PostgreSQL Agent Runtime.
6. ToolBroker audit remains a separate blocked contract: the current legacy ToolAuditSink has no typed append receipt/stable event identity/exact read-back integration. Foundation W1/#521 identity, transaction, D01 UNKNOWN and D02/D04/D05 audit contracts remain prerequisites.

**Updated disposition:** PostgreSQL routed model-usage adapter compatibility is IMPLEMENTED and TESTED at the bounded executor-constructor/target-bound lifecycle seam. Full PostgreSQL Agent Runtime composition remains NOT IMPLEMENTED / NOT ACCEPTED. No production factory, worker activation, migration, provider call or production release is authorized.


## Current-main addendum — PostgreSQL model-only worker composition, 21 December 2026

The original 18 December matrix and the 19/21 December historical addenda remain preserved as dated snapshots. Apply this addendum when reading the matrix against current main after PRs #1834–#1857.

### What changed

1. **A bounded PostgreSQL model-only Agent Runtime composition now exists:** `src/tia/agents/postgres_runtime.py::build_postgres_tia_agent_runtime`. It is separate from `src/tia/postgres_runtime.py::build_postgres_tia_composition`, which remains the business HTTP composition helper.
2. The new factory composes the PostgreSQL task store/worker, Foundation Workforce Port, Group capability repository, Foundation capability authorizer, PostgreSQL model invocation ledger, PostgreSQL model usage guard and injected executor. The TIA-side participants share the exact caller-owned psycopg connection; migrations, schema and connection lifecycle remain caller-owned.
3. The composition is deliberately **model-only**. It does not construct ToolBroker, tool invocation ledger, secret gateway, ToolAuditSink, external tool adapters, reconciliation/overrun service or a complete provider/deployment factory. EC-08 ToolBroker audit remains separately gated.
4. Optional FND-079 model-usage audit delivery can be injected through a separate Foundation audit repository/connection. Disposable PostgreSQL tests now cover the composed routed-model → source outbox → Foundation append-or-confirm → source ACK path, Foundation append-ack loss, source ACK transaction failure, exact read-back recovery and incomplete-lookup quarantine. This is a separate transaction/failure boundary, not cross-store atomicity.
5. The composed worker integration also proves governed task claim/completion, exact worker/task/attempt fencing, synthetic Foundation authorization, Business-scoped LOCAL usage, pre-entry quota denial and post-entry UNKNOWN handling. All provider adapters and identities in these tests are synthetic.

### Corrected composition status

| Boundary | Current evidence | Remaining gap |
|---|---|---|
| PostgreSQL model-only runtime composition | IMPLEMENTED / TESTED; non-activatable factory and disposable PostgreSQL 17 integration | Not the complete ToolBroker + model + reconciliation runtime required by #1358 |
| Foundation identity in composed worker tests | Synthetic Foundation authorization/credential ports; exact scope and worker binding tested | No trusted non-test issuer/verifier/audience configuration or production credential provider |
| FND-079 model-usage relay | Optional relay; separate Foundation connection; append-or-confirm, exact event lookup, source ACK-after-confirm and quarantine/recovery tests | No operator queue/SLA/alert/release acceptance; no independent production failure-domain proof; no automatic scheduler |
| Worker process integration | Existing `worker_runner.py` remains a lifecycle shell requiring `AI_GROUP_TIA_WORKER_FACTORY` and a runtime exposing `worker.run_once` plus `close()` | No concrete in-repository production factory; `PostgreSQLTIAAgentRuntime` is caller-owned and does not itself satisfy the managed close/factory contract |
| ToolBroker / EC-08 | Excluded from the new model-only factory | D01/D02/D04/D05 + Foundation/Architecture-Security acceptance remains prerequisite |
| DB3 resilience | Disposable PostgreSQL 17 tests only | Hosted Supabase/Neon integration, independent failover domain, backup/restore, measured RPO/RTO and failover/failback remain unverified |

### Exact merged evidence

- PR #1834 introduced the non-activatable PostgreSQL model-only runtime composition.
- PRs #1840/#1842/#1844/#1846 added real PostgreSQL governed worker lifecycle, synthetic routed model usage, ambiguous-outcome quarantine and quota-denial-before-adapter-entry tests.
- PR #1849 extended the composed path through the separate Foundation audit relay.
- PR #1851 added composed relay lost-append-ack recovery and incomplete-lookup quarantine.
- PR #1854 added the distinct source-ACK-failure-after-Foundation-commit recovery case.
- Exact-head PostgreSQL, Enterprise Acceptance, AST Census and Project Activity Ledger checks passed for the merged increments; the canonical Owner Execution Checkpoint records their individual run IDs and merge SHAs.

### Gate disposition

- W1 / #521: OPEN / BLOCKING W2.
- DB2-L / #1358: OPEN; the model-only composition closes one bounded engineering seam, not the complete participant/transaction/failure-domain acceptance.
- TIA production / #455: OPEN / GATED.
- Model routing / #417: still OPEN; invocation-count LOCAL/FREE governance is tested, but trusted provider receipt authenticity, token/cost settlement and production provider activation are not established.
- AI Group engine / #510: OPEN; TIA production remains sequenced after the Group engine gate.
- No live provider, real credential, paid usage, external data transfer/effect, worker scheduling, production deployment or production activation is authorized. Runtime remains `NON_ACTIVATABLE`.

**Updated disposition:** PostgreSQL model-only Agent Runtime composition is IMPLEMENTED and TESTED. Full PostgreSQL Agent/Runtime acceptance, production worker factory/host integration, independent Foundation/TIA failure domains and production readiness remain NOT ACCEPTED / NOT ESTABLISHED.


## 2026-12-26 model-usage event-class enforcement

The SQLite reference `SQLiteModelUsageAuditOutboxRelay` now filters ordinary delivery to D05 FOUNDATION_ONLY reservation_created/released_before_invocation and exposes WITNESS_REQUIRED invocation_counted/invocation_outcome_uncertain as a payload-free pending inventory. The opt-in PostgreSQL typed relay applies the same action boundary and adds typed append/exact read-back for the two FOUNDATION_ONLY outcomes. Neither path implements EC-10 witness delivery for the WITNESS_REQUIRED outcomes; the SQLite path remains legacy reference-only and the PostgreSQL path remains opt-in/non-production.
