# W1 D02 — B0 Existing TIA Worker Attempt ID Reconciliation

**Date:** 2026-12-19  
**Status:** Source-grounded design reconciliation; candidate only; not selected or accepted.  
**Related:** PR #1756, decision matrix §21; T2 lifecycle plan; R2 atomicity/UNKNOWN reconciliation.

## 1. Question

Can the existing TIA worker task-attempt identity serve as the B0 workload-auth attempt handle without adding a parallel attempt registry?

## 2. Current-main source facts

### 2.1 Durable attempt creation

The SQLite `AgentTaskStore.claim()` generates a new attempt ID and claim token inside its `BEGIN IMMEDIATE` transaction, writes the attempt ID to `tia_agent_tasks.last_attempt_id`, appends a `claimed` attempt event and commits before returning an `AgentTaskLease` containing the attempt ID. Source: `src/tia/agents/task_store.py:537-701`.

The PostgreSQL `PostgreSQLAgentTaskStore.claim()` has the same essential shape: it creates the token/attempt pair, updates the task row, appends the attempt event and returns the lease after the transaction context exits. Source: `src/tia/agents/postgres_task_store.py:191-343`.

The task store exposes `get(task_id)`, `is_attempt_current(task_id, worker_id, attempt_id, fencing_generation)` and bounded `list_attempt_events(task_id, attempt_id, limit)`. SQLite task-attempt events are append-only at the database level. The task row keeps only the latest attempt ID; earlier attempts live in the event stream. Source: `src/tia/agents/task_store.py:449-494, 889-940`; PostgreSQL equivalents: `src/tia/agents/postgres_task_store.py:458-524`.

### 2.2 Flow into worker authorization

The worker passes the lease's worker ID, attempt ID and fencing generation to `AgentExecutionService.execute()`. Source: `src/tia/agents/worker.py:187-190`.

The execution service invokes worker-specific authorization before creating the execution context. Source: `src/tia/agents/execution.py:86-160`.

However, `FoundationAgentCapabilityAuthorizer.authorize_for_worker()` currently receives task, role and worker ID only. It obtains a worker-specific credential and calls `FoundationApplication.authenticate_virtual_agent(credential, role_id, scope)`; the attempt ID and fencing generation are not passed into Foundation authentication. Source: `src/tia/agents/foundation_authorizer.py:78-134`; Foundation API: `src/group_foundation/application.py`.

## 3. What this establishes

For the normal worker path **after the lease response has been received**, TIA already has a durable attempt identity created before Foundation authentication begins. Reusing this ID as the candidate B0 handle is preferable to inventing a second attempt identity or a parallel task-attempt registry.

This is a source-level candidate, not proof of a completed B0 protocol. The worker path must still bind the exact attempt, worker and fencing generation to the auth request and its terminal outcome.

## 4. Lost claim acknowledgement is not solved

The attempt ID is generated inside `claim()`; it is not supplied by the caller before the claim transaction. If the database COMMIT succeeds but the acknowledgement/response is lost, the caller can know the task ID but may not know which generated attempt ID and claim token belong to that invocation.

The current `get(task_id)` and bounded `list_attempt_events()` APIs are not a typed, caller-correlated claim-reconciliation contract. The mutable `last_attempt_id` may be replaced by a later claim. Under concurrent workers, inferring that the latest attempt belongs to the caller is unsafe. The claim token is also not returned when the response is lost.

Therefore:

- Do not identify a lost claim by reading “latest attempt” under concurrency.
- Do not treat task ID or task idempotency key as an auth attempt ID without D02/D04 approval.
- Do not mint a replacement auth attempt after ambiguous claim acknowledgement.
- Treat unresolved claim acknowledgement as UNKNOWN until an authoritative same-claim reconciliation contract exists.

## 5. Lease expiry and stale attempt

A later claim creates a new attempt ID and increments the fencing generation. The prior attempt must not be rebound to the new lease. If Foundation authentication, replay binding or audit/session finalization is unresolved when the lease expires, D02 must define whether the old attempt can still be reconciled and which terminal writes are fenced. A local `is_attempt_current()` check is a freshness check; it is not by itself a cross-store atomic fence for Foundation's independent transaction.

## 6. Distinct identities remain distinct

The candidate worker attempt ID is not any of the following:

- task ID or task idempotency key;
- worker ID or fencing generation;
- credential replay identity;
- semantic audit event ID (which must be stable per semantic action before append);
- Foundation session ID;
- append receipt or outer transaction outcome.

Threading an attempt ID into the current authorizer alone would not implement stable event IDs, R2 replay binding, typed UNKNOWN, session recovery or D01 operational hold/release.

## 7. Required decisions and tests

| Area | Required proof / decision | Owner |
|---|---|---|
| Claim registration | Caller-correlated claim intent/receipt or authoritative same-claim reconciliation after COMMIT-ack loss | D02 + Architecture/Security |
| Attempt binding | Exact task + attempt + worker + fencing generation to auth envelope and terminal status | D02 |
| Replay | Same-attempt binding and uniqueness; no blind credential retry | D02 |
| Records lifecycle | Minimum linkage fields, sensitivity, retention, deletion, legal hold, restore and access | D04 |
| Audit attribution | Exact actor/resource/scope per semantic action | D05 |
| UNKNOWN operations | Owner, queue/hold, alert, escalation, resolution and release authority | D01 |
| Security | Concurrency, cross-namespace enumeration, stale lease, restore and authoritative read threats | Architecture/Security |
| Conformance | SQLite/PostgreSQL parity; lost ack and process restart; concurrent claim; lease expiry; no stale completion/session | D02 + Architecture/Security |

## 8. Disposition / authorization

**B0 candidate found, contract incomplete.** Reuse of the existing TIA worker attempt ID is preferred for further review over a second task-attempt registry, but it is not selected or authorized. It solves the pre-auth identity gap only after successful lease delivery; it does not solve lost claim acknowledgement or later D02/D01 recovery gaps.

This is documentation-only. No source, tests, schema, migration, API, credential, replay, retention, runtime, permission, incident/hold, deployment or production behavior changed. No tests were run for this reconciliation. W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED.


## 9. Current-main reconciliation after PRs #1770 and #1774 — 20 December 2026

The 19 December claim-recovery conclusion above is superseded for the PostgreSQL TIA worker supervisor path by two subsequently merged increments:

- **PR #1770** (merge commit `0ffa0f44160e366f00aff3bad9dd395f91356dcf`) added durable caller-correlated claim intents. A caller-supplied stable intent is persisted before claim; the task store binds one lease to that intent; repeating an unacknowledged intent recovers the exact active lease receipt; acknowledgement is persisted before task execution; an acknowledged intent cannot be delivered again.
- **PR #1774** (merge commit `4015c5cd2912154e52ddcb3160e27a4aab6866f1`) added a PostgreSQL-backed, restart-stable supervisor cursor. `TIAAgentTaskWorker.run_once(supervisor_id=...)` resolves the durable intent for the stable supervisor/worker pair. PENDING and active CLAIMED intents are reused across restart; acknowledged, expired or stale intents rotate without replay. Supervisor mode enforces one lease per run and batch size 1.
- The exact-head PR #1774 checks passed: PostgreSQL Persistence Conformance (558 passed), TIA Agent Runtime Tests, TIA Portable Runtime, Final Enterprise Batch, TIA DB2-L AST Census, W1 D05 AST Audit Producer Census and Project Activity Ledger. Post-merge main Project Activity Ledger, TIA Portable Runtime and W1 D05 AST Census also succeeded.

**Updated disposition:** the earlier statement that no durable caller-correlated claim-intent source exists is no longer current for PostgreSQL TIA supervisor mode. The claim COMMIT-ack-loss recovery gap is materially addressed for that path. This is not SQLite parity and does not establish a production supervisor deployment or factory; the portable launcher still requires a stable unique `AI_GROUP_TIA_WORKER_SUPERVISOR_ID` and a trusted runtime factory, neither of which is a production deployment authorization.

**The remaining workload-authentication gap is downstream of claim recovery:** the current `FoundationAgentCapabilityAuthorizer` calls `authenticate_virtual_agent(credential, role_id, scope)` without passing the worker attempt ID/supervisor correlation into Foundation. `FoundationApplication.authenticate_virtual_agent()` still generates random per-call event IDs for workload-auth failure, principal denial, assignment denial and success. Thus #1770/#1774 do not yet provide same-attempt Foundation authentication recovery, stable semantic audit-event identity, typed authentication UNKNOWN/read-back, session recovery, D01 quarantine/incident operations, D04 attempt-linkage/retention approval, D05 actor/scope mapping, or complete GAP-07 witness/history proof.

The implementation sources on current main are `src/tia/agents/worker.py` (supervisor/claim-intent resolution before claim), `src/tia/agents/postgres_task_store.py` (`get_or_create_supervisor_claim_intent`, `prepare_claim_intent`, `acknowledge_claim_intent`) and `src/group_foundation/application.py` (`authenticate_virtual_agent` still has no attempt-handle parameter and creates random event IDs). The exact current-main source signature and event construction were rechecked at `f1a3c3e47ed75d358e02595f5181f2e3e27b5c0c`.

**Next D02 work is therefore not another claim-intent registry.** It is to reconcile the already durable supervisor/attempt identity with the Foundation authentication envelope and its append/read-back lifecycle, after the required D02/D04/D05 and Architecture/Security decisions. Do not implement a new attempt-link field, replay binding, retention policy or event-ID derivation from this documentation correction alone.

This addendum is source reconciliation only; it changes no runtime contract, schema, API, permission, credential, audit behavior or production activation.
