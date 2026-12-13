# TIA DB2-L — governed PostgreSQL Discovery write-path gate (14 December 2026)

**Parent:** Issue #1358 (TIA DB2-L), persistence rollout #1329  
**Baseline:** current `main` at branch creation  
**Purpose:** Identify the actual prerequisite for a PostgreSQL implementation of the governed Discovery Candidate internal-write adapter.  
**Disposition:** Source-to-contract reconciliation only. No runtime code, schema, migration, credentials, Supabase changes, worker activation, production cutover or W1 waiver.

## 1. Executive result

A PostgreSQL Discovery Candidate destination adapter is not yet a safe standalone implementation slice. Current source already contains PostgreSQL adapters for the four relevant persistence domains at varying levels, but the PostgreSQL task store explicitly supports ungoverned task envelopes only and rejects tasks carrying an execution policy. Its claim path also rejects worker-directed claims pending governed PostgreSQL workforce resolution.

The existing SQLite Discovery Candidate adapter requires a policy-bound task, an authenticated worker/attempt/fencing tuple, and one exact shared connection across task store, invocation ledger, TradeRequest repository and Discovery repository. Therefore the current PostgreSQL task-store limitation prevents the governed destination path from being reached end-to-end. Implementing only a PostgreSQL destination adapter now would either be unreachable or tempt an unsafe weakening of the policy/fencing contract.

## 2. Current source facts

- `src/tia/discovery/tool_adapter.py` contains `SQLiteDiscoveryCandidateToolAdapter`. It requires exact SQLite connection identity across `SQLiteAgentTaskStore`, `SQLiteTIAToolInvocationLedger`, `SQLiteTradeRequestRepository` and `SQLiteDiscoveryRepository`.
- The adapter rejects its plain `invoke` path. Its fenced path requires exact Business scope, correlation/idempotency identity, worker, attempt and positive fencing generation. It checks task policy, task/worker/attempt/fence, invocation digest/status and TradeRequest lifecycle before inserting the candidate.
- `src/tia/agents/postgres_task_store.py` contains `PostgreSQLAgentTaskStore`, but its module contract states that the first provider slice supports ungoverned task envelopes only. `enqueue` rejects a non-null `execution_policy`; `claim` rejects worker-directed claims and rejects governed tasks without the PostgreSQL Foundation workforce/capability transaction participant.
- `src/tia/agents/postgres_invocation_ledger.py` contains `PostgreSQLTIAToolInvocationLedger`. Its fenced claim requires the task validator and invocation ledger to share the exact psycopg connection and validates the live attempt before claiming the invocation.
- `src/tia/discovery/postgres_repository.py` contains `PostgreSQLDiscoveryRepository`; it is caller-transaction-owned and provides natural-key duplicate suppression.
- `src/tia/requests/postgres_repository.py` contains `PostgreSQLTradeRequestRepository`; it is caller-transaction-owned.
- The PostgreSQL task, invocation, request and Discovery repositories existing individually does not prove a usable governed PostgreSQL write path.

## 3. Correct implementation order

1. Complete the PostgreSQL Foundation workforce/capability transaction participant required by the task store. It must preserve exact Group/Company/Business scope, authenticated employee identity, assignment eligibility, capability eligibility, capacity reservation, and task claim/fencing in the accepted transaction boundary.
2. Extend `PostgreSQLAgentTaskStore` only after that participant is concrete and its same-connection enlistment contract is testable. Governed enqueue/claim must fail closed until then.
3. Prove the task store and `PostgreSQLTIAToolInvocationLedger` fenced claim share the exact connection and that stale attempt/fence checks cannot race a destination write.
4. Implement a PostgreSQL Discovery Candidate adapter against the existing task, invocation, TradeRequest and Discovery contracts. Do not add a second effect journal or duplicate candidate master.
5. In one caller-owned PostgreSQL transaction, revalidate the locked task row and immutable execution policy, current worker/attempt/fencing generation, exact scope, started invocation claim and canonical payload digest, TradeRequest scope/status, then insert the candidate using the existing natural-key uniqueness constraint.
6. Define ambiguous-commit recovery by exact immutable invocation and candidate identity. Never blindly replay an ambiguous write.
7. Add PostgreSQL 17 tests for stale worker/attempt/fence, wrong scope, policy mismatch, missing/conflicting invocation claim, payload digest mismatch, invalid request lifecycle, duplicate candidate, rollback after candidate insert, lost commit acknowledgement and exact read-back reconciliation.
8. Keep SQLite as the reference adapter and run exact-head PostgreSQL conformance, TIA Agent Runtime, Final Enterprise Batch and Project Activity Ledger checks.

## 4. Explicit non-goals and gates

- Do not weaken the policy-bound requirement or make a role-only task eligible for an internal write.
- Do not claim the existing PostgreSQL task store supports governed task creation/claim.
- Do not create a parallel invocation/effect journal.
- Do not wire a production Agent runtime as part of this slice.
- W1 / Issue #521 remains OPEN and blocking. TIA production integration / Issue #455 remains gated.
- No Supabase schema application, production database cutover, live provider, paid usage, external transfer, supplier outreach or production deployment is authorized.
- This document does not close Issue #1358.

## 5. Decision

**Next technical prerequisite:** PostgreSQL governed workforce/capability task-claim participation, not the Discovery Candidate adapter itself. Revisit the adapter only after the prerequisite is implemented and its transaction/fencing contract is proven on the exact PostgreSQL connection.
