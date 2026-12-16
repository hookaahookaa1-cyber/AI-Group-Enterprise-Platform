# TIA DB3 — Supabase / Neon Resilience & Adapter Closure

**Date:** 2026-12-15  
**Tracking:** #1529  
**Related blockers:** #1358 (TIA Agent/Runtime persistence and cross-store audit), #521 (Group Foundation persistence/audit/workload identity)  
**Status:** Disposable PostgreSQL 17 logical-replication mechanics implemented and revalidated on current main via PR #1590. Hosted Supabase/Neon integration, recovery and failover/failback remain NOT IMPLEMENTED / NOT VERIFIED  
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

### 2.2 Replication mechanism — native logical replication candidate

The first mechanism to prove in disposable CI is **native PostgreSQL logical replication from Supabase (publisher) to Neon (subscriber)**. This reuses PostgreSQL's publisher/subscriber protocol rather than adding a second application persistence adapter or writing each business transaction independently to both databases.

Provider documentation supports this direction:

- Supabase documents publication + replication-slot setup on its database and `CREATE SUBSCRIPTION` on an external PostgreSQL destination. It requires a direct source connection (not a Supavisor pooler) and IPv6 support at the destination, or the Supabase IPv4 add-on: [Supabase external Postgres replication](https://supabase.com/docs/guides/database/postgres/setup-replication-external).
- Neon documents replication from another PostgreSQL provider into Neon using the native publisher/subscriber model. The destination schema must exist before subscription creation: [Neon Postgres-to-Neon replication](https://github.com/neondatabase/website/blob/main/content/docs/guides/logical-replication-postgres-to-neon.md).
- PostgreSQL documents ordered transactional application within one subscription and the limitations below: [logical replication](https://www.postgresql.org/docs/18/logical-replication.html), [restrictions](https://www.postgresql.org/docs/18/logical-replication-restrictions.html), and [conflicts](https://www.postgresql.org/docs/18/logical-replication-conflicts.html).

This is a **candidate for the data-copy/streaming layer**, not a complete HA or failover product. Important constraints:

- DDL/schema definitions are not replicated. The same compatible schema must be deployed to Neon through the governed migration process before new rows/columns are published; schema evolution needs an ordered, tested rollout.
- Sequence state is not replicated. Before Neon accepts writes after promotion, every owned sequence must be reseeded safely above the replicated data high-water mark.
- Replication conflicts can stop the apply worker and require explicit resolution. Neon must remain read-only for application traffic while it is a subscriber.
- Replication slots retain source WAL while the subscriber is behind. Lag/slot-WAL monitoring and a bounded recovery/resnapshot procedure are required to prevent unbounded source storage growth.
- Supabase's direct replication connection, network/IPv6 reachability, role grants, publication table selection and provider-specific slot limits must be proven in a separately approved hosted exercise.
- A one-way subscription does not itself promote Neon, fence Supabase, route application connections, or safely reverse replication for failback.

The disposable CI test added with this package proves only the native PostgreSQL mechanics: initial snapshot, ordered INSERT/UPDATE/DELETE delivery, pause/resume catch-up after subscriber lag, and the non-replication of identity-sequence state; it also rehearses sequence reseeding before a promotion-style write. It does not prove Supabase/Neon service compatibility or automated failover.

Do not represent independent commits to two PostgreSQL servers as one distributed transaction.

## 3. Existing implementation baseline

The repository already contains substantial PostgreSQL work that must be reused rather than rebuilt:

- TIA business repository families have provider-neutral ports and PostgreSQL implementations recorded as accepted through #1360.
- PostgreSQL Agent/Runtime adapters now exist for task/lease persistence, tool invocation fencing, model invocation lifecycle, Business-scoped model usage guard, model-usage audit relay, provider reconciliation/usage overruns, and the governed Discovery Candidate destination. The bounded PostgreSQL task → workforce/capability claim → invocation → ToolBroker → Discovery write path has dedicated integration coverage.
- The PostgreSQL migration runner and Repository Unit of Work exist. The UoW verifies exact physical connection identity and reports COMMITTED / ROLLED_BACK / UNKNOWN.
- The latest recorded PostgreSQL Persistence Conformance result on the #1521 exact head was **492 passed**; the PR record also reports TIA Agent Runtime and Final Enterprise Batch success.

This does **not** prove that all Foundation audit/identity/session/permission participants are accepted in one production runtime composition, close the remaining indirect SQLite consumer census, or provide hosted replication/failover.

## 4. Remaining blockers and explicit non-claims

### 4.1 TIA Agent/Runtime

Issue #1358 remains open, but the main remaining risk is no longer simply the absence of PostgreSQL adapters. The remaining work is to finish the complete direct/indirect SQLite connection-consumer census, reconcile every transaction owner, and prove the Foundation/TIA identity, authorization, workforce, approval, audit and runtime composition boundary. The SQLite runtime builder remains a reference composition; the PostgreSQL adapters are still explicit-injection components rather than an accepted production runtime.

Preserve lease fencing, idempotency, no-blind-replay, exact Group/Company/Business scope, provider usage approvals and audit redaction. Do not activate a runtime composition until the required Foundation participants and W1 gates are accepted.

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
| Logical replication | initial snapshot; ordered INSERT/UPDATE/DELETE; subscription health; slot/lag visibility; schema mismatch; apply-worker conflict; sequence state not replicated | disposable publisher/subscriber CI report; no hosted provider claim |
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


## 9. Native logical replication — implementation checkpoint

**Selected for disposable CI validation:** PostgreSQL 17 publisher → PostgreSQL 17 subscriber using a dedicated replication role, publication, replication slot and subscription. The publisher service starts with `wal_level=logical`, bounded replication slots and WAL senders. The test uses synthetic data only.

The test asserts:
- the initial snapshot reaches the subscriber;
- subsequent INSERT, UPDATE and DELETE operations arrive in publisher order;
- a paused subscription catches up after writes accumulate at the publisher;
- the subscriber's identity sequence remains at its local start value;
- reseeding that sequence above the publisher's last allocated value allows the next promotion-style insert to use a safe new value.

The workflow change adds a second disposable PostgreSQL service and the test module to the existing PostgreSQL Persistence Conformance workflow. It does not touch Supabase or Neon hosted projects.

**Exact-head CI evidence (code/test commit `834289607b22b791f1d2ef70e1af8f070c54c26b`):**
- TIA PostgreSQL Persistence Conformance: workflow run [49409157101](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49409157101) — **495 passed**, including snapshot, DML, pause/resume catch-up and sequence-boundary coverage.
- Final Enterprise Batch Acceptance: workflow run [49409157100](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49409157100) — **1,055 passed, 0 failures, 0 errors, 0 skips**.
- Project Activity Ledger: workflow run [49409157099](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49409157099) — success.

These are disposable PostgreSQL/SQLite and repository regression results only. They do not prove managed Supabase → Neon compatibility or an operational failover.

**Provider-specific validation still required:** verify Supabase publisher privileges/settings/IPv6/slot behavior and Neon subscriber permissions/connection behavior in a separately authorized non-production hosted exercise. Do not activate logical replication on the connected Neon project: Neon documents that enabling logical replication on a Neon project is an irreversible setting change and may restart computes; for this publisher-to-Neon-subscription direction, the Neon destination is the subscriber and its destination setup does not require enabling Neon as a publisher.



## 10. Historical connected hosted-provider snapshot — read-only, 15 Dec 2026

This is a dated read-only snapshot from 15 December 2026, not a claim that provider settings were rechecked on 16 December.

The connected projects were re-inspected read-only after the disposable CI test passed.

| Provider | Selected resource | Engine/version | Current application state | Recovery-readiness note |
|---|---|---|---|---|
| Supabase | `AI-Group-Enterprise-Platform` (`tlgdzpxafariqvpbfnxo`) | PostgreSQL 17.12 | Healthy; no application tables in `public`; no application migrations reported | Selected primary target; schema not yet installed |
| Supabase | `AI-Group-W1-Test` (`vbecvsoguniwydhselvt`) | PostgreSQL 17.12 | Separate W1 test project | Not repurposed as TIA MVP or DB3 replica |
| Neon | Project `Ai-group` (`patient-mud-91971111`), branch `production` (`br-fragrant-darkness-bhz5s5yv`) | PostgreSQL 18 | Branch Ready; no application tables | Branch protection is currently disabled |

PostgreSQL native logical replication supports cross-major-version publisher/subscriber configurations, and the proposed PG17 publisher → PG18 subscriber direction is technically plausible. This does not replace a hosted integration test against the actual managed services.

**Readiness disposition:**
- There is no existing TIA application schema or data to mirror today.
- The reviewed TIA migration manifest must first be applied in an isolated disposable environment to both sides, with schema compatibility checked before subscription creation.
- The W1 test project remains separate and is not used as a shortcut for the selected TIA MVP target.
- The connected Neon `production` branch is not yet an accepted protected recovery target while branch protection is disabled.
- No hosted branch protection, schema, migration, publication, replication slot, subscription, credential or data was changed.

A dedicated disposable Supabase publisher and Neon destination (or another explicitly approved isolated hosted environment) is required for the next provider-specific exercise. Resource provisioning, branch protection changes, replication activation and any production cutover remain separate Owner-approved actions.


## 11. Fresh-main logical replication acceptance — 16 December 2026

The bounded logical-replication test/workflow slice was ported from stale PR #1530 onto current main 206581505442e7d34ced1b91f4d38e26b8fd31af in PR #1590, avoiding the old branch's 81-commit divergence.

Exact-head results on 9f8e29fc72711ccb3e80dac589bfbdccebf3e824:
- TIA PostgreSQL Persistence Conformance #49685394678 — PASS, 507 tests, including the new publisher/subscriber test.
- Final Enterprise Batch Acceptance #49685394731 — PASS, 1,055 tests, 0 failures, 0 errors, 0 skipped.
- TIA DB2-L AST Census #49685394778 — PASS.
- Project Activity Ledger #49685394759 — PASS.

The new test proves only disposable PostgreSQL 17 mechanics: initial snapshot, ordered DML, paused-subscription catch-up, local identity sequence non-replication and a promotion-style sequence reseed. It does not prove hosted Supabase-to-Neon connectivity, provider limits, production schema rollout, single-writer fencing, measured RPO/RTO, automated failover/failback or operational acceptance. No hosted provider configuration or data was changed.
