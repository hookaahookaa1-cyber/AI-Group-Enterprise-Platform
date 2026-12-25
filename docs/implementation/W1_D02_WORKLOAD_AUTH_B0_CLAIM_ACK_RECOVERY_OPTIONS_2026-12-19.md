# W1 D02 — B0 Claim Acknowledgement Recovery Options

**Date:** 2026-12-19  
**Status:** Source-grounded option comparison; no implementation option selected.  
**Related:** PR #1756 decision matrix §22; B0 existing TIA attempt ID reconciliation; R2 atomicity/UNKNOWN companion.

## 1. Executive finding

Current TIA Agent Task enqueue idempotency is not claim idempotency. The task's `(business_id, idempotency_key)` plus canonical task digest identifies one task-creation request. A task can have multiple distinct lease attempts, each with a new attempt ID and fencing generation. The existing claim API has no caller-supplied claim-request identity.

**No existing caller-correlated claim receipt or durable pre-claim intent source was found in the reviewed worker/task-store path.** A successful claim COMMIT whose response is lost can therefore leave the caller without the generated attempt ID and claim token.

## 2. Source-grounded current behavior

- SQLite `SQLiteAgentTaskStore.claim(limit, worker_id)` starts `BEGIN IMMEDIATE`, selects eligible PENDING tasks, generates a random claim token and attempt ID inside the transaction, increments attempt count and fencing generation, writes the active token/lease/worker/attempt fields, appends a `claimed` attempt event, commits and then returns `AgentTaskLease`. Source: `src/tia/agents/task_store.py:537-720`.
- PostgreSQL `PostgreSQLAgentTaskStore.claim()` generates the token/attempt pair inside its claim transaction, writes the task row and attempt event, and returns the lease after transaction completion. Source: `src/tia/agents/postgres_task_store.py:191-355`.
- The task row has one mutable `last_attempt_id` and the current `claim_token`; attempt history is append-only and keyed by task/attempt but does not record a claim-request ID. The bounded history API is not an exact caller-intent receipt. Source: `src/tia/agents/task_store.py:445-505, 880-945`; PostgreSQL equivalents: `src/tia/agents/postgres_task_store.py:450-535`.
- `TIAAgentWorker` calls the task store claim path and uses the returned lease; it passes attempt/fence into execution only after receiving the lease. Source: `src/tia/agents/worker.py:120-215`.
- The shared repository concurrency contract explicitly states idempotency is operation-specific; stable domain record identity is not automatically a replayable command receipt. Source: `docs/architecture/REPOSITORY_CONCURRENCY_IDEMPOTENCY_CONTRACT.md:1-80`.

## 3. Options

### A. Caller-correlated durable claim intent

A governed caller creates a stable claim intent before calling the task store, retains it durably across process restart, and the task store atomically binds it to each claimed task/attempt/worker/fencing tuple. Repeating the same intent returns the same logical lease result; changed parameters conflict.

This is the strongest semantic shape, but no such durable intent source or claim API parameter exists in the reviewed path. Batch claim semantics and claim-token recovery remain to be designed. If no existing supervisor can own the durable intent, do not introduce a second receipt registry merely to simulate it.

### B. Recover active leases by worker ID

Rejected as a general exact recovery method. Worker ID identifies a principal, not one claim invocation or process. Concurrent polls or multiple processes using the same worker ID can make the result ambiguous and can disclose a lease to the wrong invocation.

### C. Reuse task ID or task idempotency key

Rejected. Those identify task creation, not one lease generation. A task may be claimed multiple times. Reusing task identity would conflate distinct attempts and violate operation-specific idempotency.

### D. Deterministic attempt/token derivation

Not currently supported. Requires stable pre-claim inputs and a secure key-custody, rotation and compromise contract for any lease capability token. Public task/worker/generation inputs alone must not produce a guessable capability.

### E. Separate claim-receipt registry

Not preferred. It duplicates task/attempt state and adds another lifecycle, retention and reconciliation surface. No authorization exists to add it.

## 4. Review direction

Carry A forward only if an existing governed worker-supervisor boundary can durably create and retain a stable claim intent before the task-store call. Bind that intent atomically to each resulting task/attempt/fence; provide exact same-intent reconciliation with authoritative completeness and strict non-disclosure. Define capability-token recovery separately; never return a stored claim token solely because a caller knows task ID or worker ID.

If no durable caller exists, the honest state after lost claim response remains UNKNOWN until authoritative reconciliation. Existing `NEEDS_REVIEW` and `LEASE_EXPIRED_OUTCOME_UNKNOWN` behavior is a safety precedent, not proof of D01 operational ownership, queue, alert, escalation or release authority.

## 5. Required conformance

1. Lost successful COMMIT response; same intent returns the exact same task set, attempt IDs, generation and capability.
2. Rolled-back claim; authoritative complete read resolves it without unsafe retry.
3. Concurrent same-intent calls produce one logical result; changed request parameters conflict.
4. Different intents from the same worker never receive each other's leases.
5. Process restart retains durable intent and authority without logging/exposing capability material.
6. Expiry/reclaim never rebinds an old intent to a new attempt/fence.
7. SQLite/PostgreSQL parity, caller transaction semantics, rollback/idle assertions and authoritative-primary exact read-back.
8. Retention/deletion/restore and cross-scope enumeration controls; bounded history is not authoritative absence.

## 6. Disposition

**No existing caller-correlated claim receipt was found. Option A is the only candidate carried forward, conditional on identifying an already-governed durable caller; no such source is established by this review.** B is unsafe under concurrent worker processes; C is semantically wrong; D needs key/generation decisions; E duplicates state. No implementation option is selected or authorized.

Documentation-only. No source, tests, schema, migration, API, worker, credential, runtime, retention, incident/hold or production behavior changed. No tests were run. W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED.

## 7. PostgreSQL lost-claim-COMMIT-ack characterization evidence

PR #1757 adds the test-only case `test_claim_commit_ack_loss_preserves_unknown_lease_without_replay` in `tests/test_tia_postgres_agent_task_store.py`. On exact head `c0db641c3b42ea44f75fb398899fa7c6a78ca60e`, the TIA PostgreSQL Persistence Conformance workflow `50521733401` completed SUCCESS with **554 passed** (17.63 seconds). The DB2-L AST Census `50521733405` and Project Activity Ledger `50521733428` also completed SUCCESS. Final Enterprise Batch Acceptance Tests `50521733418` was SKIPPED and is not a passing result.

The new test injects a lost acknowledgement after the underlying PostgreSQL claim transaction commits. It verifies that the caller receives no lease, while the durable task row remains IN_PROGRESS with one attempt, claim token, expiry and `last_attempt_id`; exactly one matching `claimed` event exists. After expiry, the next claim does not reissue the lease and instead moves the task to `NEEDS_REVIEW` with `LEASE_EXPIRED_OUTCOME_UNKNOWN`, preserving the event sequence `claimed` then `lease_expired_outcome_unknown`.

**What this evidence establishes:** the existing PostgreSQL task-store behavior under this injected post-COMMIT acknowledgement loss and its conservative expiry classification, for this tested path.

**What it does not establish:** caller-correlated pre-claim intent, exact same-intent lease/token recovery, process-restart recovery, authoritative absence after rollback, SQLite/PostgreSQL parity for this new fault case, a durable supervisor, operator reconciliation/incident ownership, or D01 acceptance. The test does not change the option comparison in §3–§6: no option is selected or authorized.

Evidence is test-only and exact-head scoped. PR #1757 remains open/draft at the time of this note; PR #1756 remains an unmerged design worksheet. W1/#521 and DB2-L/#1358 remain OPEN; production/#455 remains GATED.
