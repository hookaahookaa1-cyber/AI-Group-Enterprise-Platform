# TIA DB2-L — Transaction Ownership and Operational Recovery Review

**Date:** 21 December 2026  
**Repository:** `hookaahookaa1-cyber/AI-Group-Enterprise-Platform`  
**Baseline:** current `main` at branch creation; refresh before implementation  
**Issue:** #1358  
**Disposition:** bounded source/test review; no runtime or policy change

## 1. Purpose and method

This review follows the complete direct-SQLite inventory and the PR #1877–#1879 COMMIT-acknowledgement tests. It inspects the PostgreSQL runtime factories, task worker lifecycle shell, model-usage relay, reconciliation store and fenced Discovery destination adapter. It distinguishes:

- a transaction boundary proven by source and disposable tests;
- a connection-identity constraint;
- a process/resource lifecycle contract;
- a cross-store operational control that remains unaccepted.

This is not a production deployment inspection, a live database-role inspection, a complete dynamic call-graph proof, or an Architecture/Security/Foundation approval.

## 2. Transaction ownership matrix

| Slice | Transaction owner and participants | Established behavior | Remaining boundary |
|---|---|---|---|
| TIA business HTTP composition | Caller owns the PostgreSQL connection, schema preparation, migration and process lifecycle. TIA business repositories and the supplied Foundation repository must retain the exact same connection object. | Factory does not commit, close or migrate. D03 project/evidence persistence remains outside the TIA/Foundation transaction. | No accepted production API factory or database-role/tenant-context contract. Same connection does not itself prove every service operation's atomicity or RLS isolation. |
| PostgreSQL model-only worker composition | Caller owns the TIA connection. Task store, model invocation ledger, model usage guard, capability repository and workforce port are checked against the exact same connection. | Factory composes a bounded model-only worker and performs no SQL, migration, credential request or activation. Optional model-usage audit relay requires a distinct Foundation audit connection. | Not a complete Agent Runtime: ToolBroker, tool invocation, secret gateway, EC-08 ToolAuditSink and reconciliation/overrun are excluded. |
| Task claim / workforce eligibility | Task store owns the claim transaction; Foundation workforce read port and Group capability repository participate on the exact same TIA connection. | Eligibility, capacity, lease/fence and attempt state are coordinated in the bounded claim path. | Disposable integration evidence is not a production-reachable Foundation worker factory or live identity/grant proof. |
| Fenced Discovery destination write | Destination adapter opens one transaction on the exact connection shared by task store, tool invocation ledger, TradeRequest repository and candidate repository. | It locks/revalidates task, worker, attempt, fencing generation, invocation digest and request state before candidate insertion. A lost destination COMMIT acknowledgement must not trigger blind replay. | This does not solve the separate ToolBroker EC-08 typed-audit contract or provide a complete worker composition. |
| Model invocation lifecycle | Model invocation ledger owns its local transactions; task/idempotency serialization uses a transaction-scoped advisory lock. | Attempt history is separate from quota accounting; uncertain provider entry blocks blind retry. | No complete production composition proves all model lifecycle participants and external provider lifecycle together. |
| LOCAL/FREE model usage reservation | Model usage guard owns each reservation/lifecycle/event/source-outbox transaction on the TIA connection. | Reservation state, usage event and source outbox are committed atomically within TIA. This is not provider billing or final cost settlement. | Foundation delivery occurs later in a separate transaction/domain. |
| Model-usage Foundation audit relay (FND-079) | Source outbox read, actor freeze and source ACK are separate TIA transactions. Foundation exact lookup/append uses a distinct connection between those source transactions. | Stable source event identity, append-or-confirm, exact immutable event comparison and source ACK-after-confirm are implemented. Lost source-ACK response can be recovered by confirming Foundation before repeating the source ACK. | Two connections in one disposable database do not prove independent failure domains. The relay is opt-in and requires an external caller/scheduler. |
| Provider reconciliation | Reconciliation store owns one TIA transaction across reconciliation case, tool invocation state, provider usage reservation and one TIA reconciliation audit outbox event. | Exact-connection checks and coordinated read-back/commit-loss behavior are tested. Identical resolution/evidence does not create a duplicate event. | Foundation destination delivery is a later boundary; this transaction is not a distributed transaction. |
| Usage overrun settlement | PostgreSQL overrun store coordinates the TIA invocation/usage records and requires a live Foundation approval revalidator on the exact settlement connection. | Missing or mismatched approval participant fails closed. | Owner approval/settlement and operational acceptance remain gated; no production approval path is inferred. |

## 3. COMMIT-acknowledgement evidence — precise scope

The following merged tests add TIA-owned fault-injection evidence:

- **PR #1877:** Tool Invocation Ledger first claim and completed-result persistence. Read-back distinguishes a durable started invocation from a completed result; ordinary retry remains blocked where reconciliation is required.
- **PR #1878:** one coordinated reconciliation transaction across case, usage reservation, invocation state and one TIA audit outbox event. Read-back confirms all participants committed together after simulated acknowledgement loss.
- **PR #1879:** source-side reconciliation outbox `delivered_at` acknowledgement. Read-back confirms the source ACK committed despite the caller-visible acknowledgement loss; repeating the ACK is a no-op.

These are not interchangeable with one another. In particular, PR #1879 concerns the TIA reconciliation outbox and does not prove FND-079 Foundation delivery, Foundation witness durability, EC-08 typed audit acceptance or production relay operation.

The existing FND-079 test suite separately covers append-or-confirm, source ACK failure, terminal quarantine and real PostgreSQL Foundation-store integration. Its terminal quarantine behavior is intentional: no automatic unquarantine, new identity or blind replay is permitted.

## 4. Operational lifecycle and recovery gaps

### 4.1 Managed worker resource lifecycle

`worker_runner.py` requires the configured worker factory to return both `worker.run_once` and a callable `close()`, and it calls `close()` during shutdown. The current `PostgreSQLTIAAgentRuntime` dataclass exposes the worker and caller-owned participants but no `close()` method. Therefore the current model-only composition is not directly a managed worker-runner factory result.

**Required before operational acceptance:** a concrete, production-reachable factory/owner that defines who opens and closes each TIA and Foundation connection, pool checkout/check-in, cancellation/shutdown ordering, and cleanup when factory validation or worker execution fails. Do not make the bounded composition silently close caller-owned resources.

### 4.2 Relay scheduling, health and escalation

The model-only factory composes the FND-079 relay only when a separate Foundation audit repository is injected. It does not start a scheduler or background delivery loop. The relay exposes pending/delivered/quarantined counts and oldest-pending age, plus quarantined-record inspection.

**Not established:** a production scheduler/caller, cadence and bounded retry policy, alert transport, operational owner/on-call target, escalation thresholds, runbook, or evidence that relay health is consumed by the hosted health system. Do not infer operational monitoring from the existence of a snapshot method.

### 4.3 Quarantine handling

FND-079 quarantines unknown, conflicting, rejected or incomplete Foundation outcomes. The source tests confirm that quarantined records are excluded from pending delivery and cannot be reset to PENDING through ordinary SQL because of the immutability guard.

This is a deliberate fail-closed boundary, not a missing retry loop. The accepted handling principle is no blind retry/new identity/replay/release; any same-identity resolution requires the applicable evidence and fresh authorization under the relevant Foundation/W1 decision. This review does not authorize a release API or mutation of quarantined records.

**Not established:** an operational escalation/ownership path and an independently accepted same-identity resolution procedure for this specific TIA source class.

### 4.4 Independent failure domains and disaster recovery

Current integration evidence uses separate Foundation/TIA connection objects, but tests may share one disposable PostgreSQL server/database. It does not prove independent storage, administrative or failure domains; backup/restore ordering; recovery after server/storage loss; replication/failover; or measured RPO/RTO.

### 4.5 Schema, role and tenant context

The business migration plan does not establish the full Agent/Runtime schema migration and deployment owner. Separately, RLS is enabled on thirteen TIA business tables and the migration ledger, but the production application role, owner/BYPASSRLS posture, tenant-context lifecycle and table policy matrix remain UNKNOWN / NOT ACCEPTED. No policy, grant, role or tenant-context change is authorized by this review.

## 5. Bounded acceptance checklist

Before DB2-L can be considered operationally accepted, evidence is still required for:

1. A concrete production-reachable PostgreSQL worker factory and a managed `close()` contract with explicit connection/pool ownership.
2. The complete runtime participant graph, including ToolBroker/EC-08 and reconciliation/overrun, using only approved Foundation contracts.
3. A named and tested relay scheduler/caller, health integration, alerting/escalation ownership and runbook for pending/quarantined events.
4. The approved same-identity quarantine-resolution procedure, without automatic replay or weakening D01/W1 controls.
5. Independent Foundation/TIA failure-domain evidence and restart/recovery tests across actual process/database failure boundaries.
6. Agent/Runtime migration ownership, backup/restore ordering, retention and measured recovery objectives.
7. Architecture/Security disposition of the exact database role, BYPASSRLS/owner posture, tenant context and per-table policy matrix, followed by tests under the approved role.
8. Exact-head PostgreSQL 17 conformance and enterprise acceptance for every implementation increment.

## 6. Current disposition and guardrails

- W0: ACTIVE / NOT CLOSED.
- W1: OPEN / BLOCKING W2.
- DB2-L #1358: OPEN / GATED.
- TIA Production #455: OPEN / GATED.
- Full PostgreSQL Agent Runtime: NON-ACTIVATABLE.
- EC-08 typed ToolAuditSink and RLS runtime-role changes remain behind explicit Foundation and Architecture/Security gates.
- No production database, credential, role, provider, deployment, external communication or live runtime was changed or inspected in this review.

**Conclusion:** TIA-owned transaction coordination and selected COMMIT-loss recovery paths are materially better characterized, but the remaining blocker is no longer simply repository adapter coverage. It is the production-reachable composition, managed resource lifecycle, approved cross-store recovery operations, independent failure-domain evidence and operational ownership/monitoring.


## Addendum — PR #1881 worker-runner cleanup hardening (21 December 2026)

PR #1881 merged as `e54211de6bb9b0dd4f91afacd5db61e95d6d8e23`. The generic `run_worker_loop` now best-effort closes a runtime when direct-loop managed-contract validation fails; asynchronous close is awaited, and cleanup exceptions are logged without replacing the original configuration error. Tests also cover awaited async close on normal shutdown.

Exact-head Portable Runtime lifecycle/OCI build, TIA Agent Runtime, Enterprise Batch Acceptance, Census and Project Activity Ledger checks all succeeded. This is runner-shell hardening only. It does not create a PostgreSQL worker factory or alter ownership of PostgreSQL/Foundation connections. The managed production factory and connection-owner gap in Section 4.1 remains OPEN; DB2-L #1358 remains OPEN/GATED and runtime remains NON_ACTIVATABLE.



## Addendum — PR #1883 worker cancellation cleanup characterization (21 December 2026)

PR #1883 merged as `7dffa1ae7f4363ddc003e55478d53b1b5710d59a`. A test-only failure-injection case cancels the worker-loop task while a batch is awaiting completion, verifies that `asyncio.CancelledError` is propagated, and verifies that the managed runtime's asynchronous `close()` completes. Exact-head TIA Portable Runtime (including lifecycle tests and OCI build), TIA DB2-L AST Census, Project Activity Ledger and Final Enterprise Batch Acceptance all succeeded.

This closes a narrow test-coverage gap in the generic runner's cancellation/finally cleanup boundary only. It does not establish cancellation behavior of concrete database/provider implementations, cross-store rollback, deployed signal handling, or production connection ownership.

The factory-construction boundary remains distinct: if resource acquisition or composition fails before a runtime is returned, the factory must clean up the resources it acquired. The runner cannot close an object it never received. Once returned, the managed runtime's `close()` contract must release only resources owned by that runtime. The current `PostgreSQLTIAAgentRuntime` remains caller-composed and caller-owned; do not add a misleading close method or silently close injected shared connections.

Section 4.1's managed production factory/connection-owner acceptance gap remains OPEN. No production source, schema, migration, credential, role, policy, scheduler, provider or activation behavior changed. DB2-L #1358 remains OPEN/GATED; full PostgreSQL Agent Runtime remains NON_ACTIVATABLE.



## Addendum — PR #1885 primary-error preservation during worker cleanup (21 December 2026)

PR #1885 merged as `826567f1a6e8bf3d12b7438a9294d7c93ba479b1`. The generic worker loop now preserves an already-active batch exception or `asyncio.CancelledError` if managed-runtime `close()` also raises an ordinary exception; the cleanup failure is logged separately. On a normal loop exit, a cleanup-only exception continues to propagate. Failure-injection tests cover both batch-error and cancellation precedence.

Exact-head Portable Runtime (including lifecycle tests and OCI build), TIA Agent Runtime Tests, Final Enterprise Batch Acceptance, TIA DB2-L AST Census, W1 D05 AST Audit Producer Census and Project Activity Ledger all succeeded on `aaaffee2ff65bd317c2bdc75630e703be31cfabd`.

This change preserves observability of the primary failure; it does not prove that cleanup succeeded or that resources were released when `close()` failed. The process supervisor, factory/runtime resource owner and operational recovery procedure must still own that residual condition. No PostgreSQL factory or connection-ownership behavior was added; Section 4.1 remains OPEN and DB2-L #1358 remains OPEN/GATED.



## Addendum — PR #1887 cleanup-only failure visibility (21 December 2026)

PR #1887 merged as `08f5346f7a977114a7f12e7755c0b41c758b2e8b`. A test-only case verifies that when a worker batch completes normally and the stop condition is reached, an exception raised by managed-runtime `close()` is propagated. This complements PR #1885's preservation of a primary batch exception or cancellation when cleanup also fails.

Exact-head TIA Portable Runtime (including lifecycle tests and OCI build), DB2-L AST Census, Project Activity Ledger and Final Enterprise Batch Acceptance all succeeded on `1beea08940837502c4a7c0ea7bd12fbc1512b6be`.

The runner now has focused evidence for both cleanup-error precedence branches, but an exception being surfaced is not evidence that the underlying resource was released. The process supervisor and resource owner still need an operational response to cleanup failure. Factory construction failures before runtime return remain the factory's cleanup responsibility. No production factory, database resource ownership or activation behavior was added; Section 4.1 remains OPEN and DB2-L #1358 remains OPEN/GATED.


## Addendum — PR #1889 factory-composition rollback boundary (21 December 2026)

PR #1889 merged as `8b98902e26bcfa26a4c383238b449eb03045d594`. The PostgreSQL model-only composition helper previously configured the injected task store before validating/constructing the optional FND-079 Foundation relay. A late validation failure could therefore raise while leaving the caller-owned store partially configured. The only store mutation is now deferred until all other composition steps complete. Two failure-injection tests verify unchanged resolver/policy state after (a) source/Foundation connection identity rejection and (b) missing exact event-ID lookup support.

Exact-head TIA Agent Runtime `50859033850`, PostgreSQL Persistence `50859034056`, Final Enterprise Batch `50859033780`, DB2-L AST Census `50859033791`, W1 D05 AST Census `50859033745` and Project Activity Ledger `50859033872` all succeeded.

**Ownership clarification:** `build_postgres_tia_agent_runtime` accepts an existing caller-owned connection and injected persistence participants; it does not acquire or close database resources. The defect was partial in-memory mutation, not a connection leak. A future outer factory that acquires connections/pools before invoking this helper must close/rollback every resource it acquired if it fails before returning a managed runtime. The worker runner cannot clean up resources from a factory invocation that raises without returning an object. Do not retrofit `close()` onto the model-only runtime if that would close injected shared connections. Section 4.1 remains OPEN; #1358 remains OPEN/GATED; full runtime NON-ACTIVATABLE.


## Addendum — outer factory acquisition ownership audit (21 December 2026)

A bounded reinspection of `worker_runner.main`, `load_factory`, `build_postgres_tia_agent_runtime` and repository source call sites confirms that the runner invokes a synchronous configured factory before it receives a runtime object. If factory construction raises, the runner cannot close resources that were acquired inside that call.

The current PostgreSQL model-only composition helper receives a caller-owned psycopg connection and injected persistence participants. It does not acquire a connection, create a pool, run migrations or close any injected resource. The default Foundation workforce port is also constructed over the supplied connection. Bounded source searches found no concrete non-test `AI_GROUP_TIA_WORKER_FACTORY` caller, no source-side psycopg pool implementation, and no existing `ExitStack` / `AsyncExitStack` acquisition owner in the inspected source. Test-only connection creation does not establish production ownership; external host wiring remains UNKNOWN.

**Future contract (not yet implemented or approved for production):** every acquired resource is registered for cleanup immediately after acquisition; failed construction unwinds only resources acquired by that factory, in reverse order; pool close is distinguished from returning a checked-out connection; the original construction exception or cancellation remains primary if cleanup also fails; and ownership transfers exactly once to a returned managed wrapper. That wrapper's `close()` releases only resources it owns and is responsible for orderly worker shutdown. The model-only composition object must not close injected shared resources.

No speculative resource helper, concrete factory, role/policy, schema, migration, credential, provider, scheduler or deployment behavior is introduced. Section 4.1 remains OPEN; #1358 remains OPEN/GATED; full runtime remains NON-ACTIVATABLE.


## Addendum — PR #1892 PostgreSQL usage-overrun settlement conformance (21 December 2026)

PR #1892 merged as `946fdcea04a3bfd91f35866a597c93ba1b300e1b`. Test-only PostgreSQL coverage exercises `PostgreSQLTIAUsageOverrunStore.settle_overrun` with a synthetic exact-connection revalidator. The positive path verifies atomic state transition of the usage reservation, invocation and overrun case, one terminal TIA reconciliation outbox event, and idempotent retry without duplicate event or repeated revalidation. The negative path verifies a rejected live revalidation leaves the reservation in `RECONCILIATION_REQUIRED`, invocation `outcome_unknown`, case `OPEN`, and no terminal settlement event.

Exact-head checks all succeeded: Final Enterprise Batch Acceptance `50864664925`, Project Activity Ledger `50864664904`, TIA DB2-L AST Census `50864664983`, and TIA PostgreSQL Persistence Conformance `50864664884`.

**Evidence boundary:** the revalidator is synthetic test infrastructure, not the authoritative Foundation approval registry/verifier or production identity proof. This does not establish EC-08 typed audit acceptance, independent failure domains, backup/restore/RPO/RTO or production settlement readiness. No production behavior, schema, migration, role, RLS, policy, credential, provider, scheduler or activation change. Section 4.1 remains OPEN; #1358 remains OPEN/GATED; full runtime remains NON-ACTIVATABLE.


## Addendum — PR #1893 COMMIT acknowledgement-loss conformance (21 December 2026)

PR #1893 merged as `7e6da543995f360bed69830eb3983c91fc15c737`. Test-only coverage forces COMMIT acknowledgement loss during PostgreSQL usage-overrun settlement, verifies atomic committed state across reservation, invocation and overrun case plus exactly one TIA source outbox event, and verifies same-approval/actor retry confirms the result without repeated revalidation or duplicate event.

Exact-head checks all succeeded: TIA DB2-L AST Census `50866329028`; Project Activity Ledger `50866328879`; Final Enterprise Batch Acceptance `50866328928`; TIA PostgreSQL Persistence Conformance `50866328971`.

Evidence remains synthetic exact-connection revalidator conformance only. It does not prove Foundation destination delivery, independent witness durability, EC-08 typed audit acceptance, production approval identity or production relay operation. No production runtime, schema, role, RLS, policy, credential, provider, scheduler, deployment or activation change. Section 4.1 remains OPEN; #1358/#455 remain OPEN/GATED; full runtime remains NON-ACTIVATABLE.

**Execution direction:** prioritize end-to-end MVP integration and operational blockers over further isolated conformance additions. Required next tracks are the real Foundation identity/audit/destination-delivery contract, Architecture/Security RLS and runtime-role decisions, and externally owned worker-factory/resource lifecycle. No speculative implementation or activation before its explicit gates are satisfied.


## Addendum — EC-08 ToolBroker typed-audit integration blocker (21 December 2026)

Current-main review confirms `FoundationRegistryToolAuditSink` still uses legacy `append_audit`, allocates a fresh UUID on each call, collapses exact scope into one `scope_key`, stores metadata in free-form `reason`, and returns no typed append receipt or exact read-back. `FoundationAuditAppendPort` exists as a provider-neutral contract, but the current PostgreSQL Foundation audit store does not implement it; the SQLite reference adapter's separate table is not the authoritative PostgreSQL audit store.

The EC-08 D05 decision classifies `tia.tool.invoke` and identifies the ToolBroker role-ID versus application employee-ID actor distinction, but does not select the producer's stable event identity/preimage, immutable projection, actor binding or cross-domain transaction mapping. The existing typed-port gap review explicitly bars a speculative adapter/parallel table before producer-specific D02, D04, D01 and Foundation/Architecture-Security acceptance.

The proposed dependency order is recorded on #521 comment `7922422037`: D02 producer identity/projection and typed API mapping; D04 minimization/provenance/retention; D01 UNKNOWN/CONFLICT hold and quarantine; D05 actor/scope attribution; Foundation + Architecture/Security authoritative PostgreSQL store, exact primary lookup and UoW ownership; then one integrated adapter + TIA sink migration with PostgreSQL failure/recovery conformance. No source/schema/runtime change was made. W1 remains OPEN/BLOCKING W2; #1358/#455 remain OPEN/GATED.
