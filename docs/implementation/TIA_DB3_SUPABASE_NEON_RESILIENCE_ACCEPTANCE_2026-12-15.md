# TIA DB3 — Supabase / Neon Resilience & Adapter Closure

**Date:** 2026-12-15  
**Tracking:** #1529  
**Related blockers:** #1358 (TIA Agent/Runtime persistence and cross-store audit), #521 (Group Foundation persistence/audit/workload identity)  
**Status:** Proposed execution baseline; implementation and acceptance tests not yet run  
**Target topology:** Supabase Primary; Neon Secondary / controlled recovery target  
**Scope:** Non-production design, code, and disposable PostgreSQL CI only

## 1. Purpose

Close the remaining TIA database-adapter work as one integrated package: complete the PostgreSQL persistence boundary, prove the existing adapter contracts, and prepare a safe Supabase–Neon replication/recovery design.

This document does not claim that the two hosted projects are currently synchronized, that production failover exists, or that the adapter work is fully closed.

## 2. Architecture decision boundary

### 2.1 Intended roles

- **Supabase — Primary writer and normal operating database.** It remains authoritative while healthy and is the default application read/write target.
- **Neon — Secondary replica and controlled failover target.** It receives a recoverable copy through a separately engineered replication/synchronization mechanism.
- **One writer at a time.** The application must never independently dual-write business transactions to both providers and assume atomicity.
- **Failover:** promote Neon only after primary health/failure conditions, replication freshness, and writer fencing are established.
- **Failback:** after Supabase recovery, reconcile Neon-originated writes, validate data and schema, fence the old writer, then switch authority in a controlled sequence.

Supabase is not the recovery source for a Supabase outage. In that scenario Neon is the candidate recovery target. Conversely, Neon failure or corruption is recovered from the authoritative Supabase primary while Supabase remains healthy.

### 2.2 Replication mechanism remains an implementation decision

Reuse the existing provider-neutral PostgreSQL adapter, migration descriptors/runner and Unit-of-Work contracts. Select and implement the least-complex safe replication mechanism after validating provider capabilities and failure semantics. The design must support:

- initial consistent snapshot/bootstrap;
- ordered change delivery or equivalent consistency guarantees;
- stable event/transaction identity and idempotent apply;
- retry/reconciliation without blind replay;
- replication lag and last-confirmed watermark visibility;
- schema-version compatibility and controlled resnapshot/rebuild;
- explicit handling of partial writes and ambiguous commit outcomes.

Do not represent independent commits to two PostgreSQL servers as one distributed transaction.

## 3. Existing implementation baseline

The repository already contains substantial PostgreSQL work that must be reused rather than rebuilt:

- TIA business repository families have provider-neutral ports and PostgreSQL implementations recorded as accepted through #1360 in the persistence inventory.
- The provider-neutral schema migration contract and PostgreSQL migration runner exist; migration ordering, checksums, drift/ahead checks and runner-owned transaction behavior are the required contract.
- PostgreSQL Repository Unit of Work exists and checks exact physical connection identity for registered repositories; it reports COMMITTED / ROLLED_BACK / UNKNOWN.
- Shared repository conformance and disposable PostgreSQL 17 CI were used for accepted DB2 slices.

This does **not** close the remaining Agent/Runtime inventory, prove that all Foundation and TIA participants share one PostgreSQL transaction, or provide a replication/failover service.

## 4. Remaining blockers and explicit non-claims

### 4.1 TIA Agent/Runtime

Issue #1358 remains open. The inventory must classify every direct SQLite consumer, including:

- agent task store and attempt history;
- tool invocation ledger;
- model invocation ledger;
- model usage guard and lifecycle events;
- model usage audit outbox and relay;
- reconciliation and usage-overrun stores;
- remaining runtime-local persistence.

Preserve lease fencing, idempotency, no-blind-replay, exact Group/Company/Business scope, provider usage approvals and audit redaction. Do not migrate a runtime store until its transaction participants and Foundation dependencies are proven.

### 4.2 Foundation

Issue #521 remains an upstream P0 blocker. No claim of W0/W1/W2 completion, production persistence acceptance, independent audit witness, or Foundation/TIA cross-store atomicity follows from this package.

### 4.3 Hosted projects

No hosted schema migration, production replication configuration, live data copy, credential change, provider activation, production cutover or paid-plan change is included. All tests must use disposable PostgreSQL 17 instances and synthetic data.

A PostgreSQL replica alone is not a full Supabase project backup. Auth, Storage, Edge Functions, secrets, project settings and other separately managed resources require their own recovery inventory and procedures.

## 5. Integrated acceptance test matrix

The implementation PR must add or extend automated tests for the following. Each test must run against disposable PostgreSQL 17, with SQLite reference conformance retained where applicable.

| Area | Required cases | Evidence required |
|---|---|---|
| Migration | empty database; ordered apply; repeat apply; checksum drift; history ahead of code; failed migration rollback | migration ledger + assertions |
| Repository conformance | CRUD round-trip; exact Business isolation; uniqueness; optimistic concurrency; deterministic ordering; hostile input parameterization | shared contract suite for SQLite and PostgreSQL |
| Unit of Work | commit; rollback; nested/active transaction rejection; BaseException; exact connection identity; independent-connection concurrency | durable row visibility and outcome assertions |
| Ambiguous commit | lost COMMIT acknowledgement; outcome UNKNOWN; read-back/reconciliation; no blind non-idempotent retry | injected failure test + final state assertions |
| Runtime persistence | task leases/fencing; invocation idempotency; reservation lifecycle; outbox atomicity; restart/reopen | #1358 inventory and failure matrix |
| Replication | initial snapshot; duplicate delivery; out-of-order delivery; retry after crash; partial batch; poison event; schema mismatch | stable watermarks, idempotent final state |
| Recovery | restore from verified checkpoint; checksum/count comparison; application invariants; stale checkpoint rejection | restore report and mismatch rejection |
| Failover | primary unavailable; lag above threshold; stale primary write rejection; promotion; exactly-one-writer invariant | state-machine trace and RPO measurement |
| Failback | primary returns; reconcile secondary-originated writes; fence secondary; validate; switch writer | state-machine trace and no split-brain proof |
| Security/isolation | wrong Group/Company/Business; revoked authority; credential/config unavailable; audit unavailable | fail-closed assertions and redacted logs |
| Regression | full TIA acceptance + Enterprise Batch + relevant Foundation suites | exact CI workflow/run IDs and tested commit SHA |

Do not invent RPO/RTO targets. Measure achievable values in repeatable tests, then propose operational objectives for Owner approval.

## 6. Completion gates

The database/adapter package can be marked **code-complete** only when:

1. The complete TIA persistence inventory is classified.
2. Every migrated repository passes shared SQLite/PostgreSQL conformance.
3. PostgreSQL 17 migration and UoW suites pass from clean state and repeat execution.
4. #1358 runtime persistence work is either completed with evidence or explicitly retained as a blocker; it cannot be silently treated as done.
5. Replication, recovery, failover and failback state-machine tests pass with single-writer fencing.
6. Full regression and Enterprise Batch pass on the exact PR head.
7. Documentation includes runbooks, measured lag/RPO/RTO, recovery evidence and unresolved defects.

The package can be marked **operationally accepted** only after a separate Owner-approved non-production hosted integration exercise and independent operational review. Production cutover remains a separate Owner decision.

## 7. Execution sequence

1. Reconcile current main and open issues/PRs; update the bounded TIA persistence inventory.
2. Finish #1358 runtime/cross-store semantics without weakening Foundation gates.
3. Add the integrated disposable PostgreSQL 17 conformance and failure-window tests.
4. Implement the selected replication/recovery protocol behind the existing provider-neutral boundaries.
5. Add deterministic failover/failback controller/state-machine tests.
6. Run focused PostgreSQL tests, TIA acceptance, security/regression and Enterprise Batch.
7. Publish evidence, defects and runbooks; request the required reviews.
8. Keep Supabase and Neon hosted projects untouched until separately approved.

## 8. Current evidence status

| Item | Status at document creation |
|---|---|
| TIA business PostgreSQL repository rollout | Recorded accepted through #1360 in the current persistence inventory |
| PostgreSQL migration runner | Implemented / CI-accepted in DB2 records |
| PostgreSQL Unit of Work | Implemented / CI-accepted; same-connection scope only |
| TIA Agent/Runtime PostgreSQL persistence | OPEN under #1358 |
| Foundation persistence/audit/workload identity | OPEN under #521 |
| Supabase–Neon live replication | NOT IMPLEMENTED / NOT VERIFIED |
| Automated failover/failback | NOT IMPLEMENTED / NOT VERIFIED |
| Current DB3 acceptance suite | NOT RUN |
| Production readiness | NOT CLAIMED |

**Evidence rule:** a document, design, or passing SQLite test is not proof of hosted PostgreSQL behavior. Record exact commit SHA, CI run, database version, environment isolation, test results and defects for every acceptance claim.
