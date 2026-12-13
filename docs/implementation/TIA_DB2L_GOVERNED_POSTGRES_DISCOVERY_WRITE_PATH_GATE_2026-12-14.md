# TIA DB2-L — governed PostgreSQL Discovery write-path gate (14 December 2026)

**Parent:** Issue #1358 (TIA DB2-L), persistence rollout #1329  
**Baseline:** current `main` source reviewed 14 December 2026  
**Purpose:** Identify the actual remaining integration prerequisite for the governed PostgreSQL Discovery Candidate internal-write path.  
**Disposition:** Source-to-contract reconciliation only. No runtime code, schema, migration, credentials, Supabase changes, worker activation, production cutover or W1 waiver.

## 1. Executive result

The PostgreSQL Foundation workforce and Group capability persistence components already exist. The missing slice is their integration into `PostgreSQLAgentTaskStore` using the provider-neutral `TIAWorkforceCandidateResolver` and an exact-connection claim transaction.

Current components include:
- `PostgreSQLFoundationWorkforcePort`: PostgreSQL read port for worker directory, principal identity and exact-scope assignment facts.
- `PostgreSQLFoundationWorkforceRepository`: canonical Foundation workforce/identity/authorization write participant.
- `PostgreSQLAgentCapabilityRepository`: Group-owned versioned capability profiles and task-slot reservations, including row-lock serialization and caller-owned transaction semantics.
- `TIAWorkforceCandidateResolver`: provider-neutral, read-only candidate eligibility snapshot over Foundation and capability ports.
- `PostgreSQLAgentTaskStore`: task lifecycle store, but its workforce configuration method currently raises and its governed enqueue/claim path is deliberately rejected.
- `PostgreSQLTIAToolInvocationLedger`: fenced invocation claim requiring exact task-store connection identity and live worker/attempt/fence validation.

Therefore, it is inaccurate to describe the Foundation workforce/capability repositories as absent. The remaining work is the PostgreSQL task-store adapter's transactional orchestration of these existing ports, with no weakening of the SQLite reference semantics.

The existing SQLite Discovery Candidate adapter requires a policy-bound task, an authenticated worker/attempt/fencing tuple, and one exact shared connection across task store, invocation ledger, TradeRequest repository and Discovery repository. A PostgreSQL destination adapter remains premature until governed PostgreSQL task claims and the live-attempt validator are complete.

## 2. Current source facts

- `src/tia/agents/workforce_candidates.py` defines `TIAWorkforceCandidateResolver`. It validates the immutable policy, virtual workforce identity, unique active principal identity, exact Business assignment/role, principal reference, Group-scoped active capability profile, current capability evidence and concurrency eligibility. Its output is explicitly a read-only snapshot; it does not reserve capacity or claim a task.
- `src/tia/agents/postgres_foundation_workforce_port.py` implements the Foundation workforce read port over PostgreSQL. It exposes the exact connection and joins an existing caller transaction without committing it.
- `src/group_foundation/postgres_workforce_repository.py` implements the canonical Foundation workforce/identity/authorization write participant. The Foundation cross-store persistence register records same-connection UoW coverage with identity binding/session, authorization read store, audit, workforce read/write and Group capability store.
- `src/group_operating_systems/workforce/postgres_agent_repository.py` implements `PostgreSQLAgentCapabilityRepository`. Its `reserve_task_slot` locks the employee profile row; concurrent reservations serialize per employee, and task-ID uniqueness prevents silent reassignment of an active reservation. Operations are caller-transaction-owned.
- `src/tia/agents/postgres_task_store.py` currently rejects governed tasks in `enqueue`, raises from `configure_workforce_candidate_resolution`, rejects worker-directed `claim`, and returns false from `is_attempt_current`. This is the direct integration gap.
- `src/tia/agents/task_store.py` and `src/tia/agents/runtime.py` contain the SQLite reference configuration and claim-time orchestration. The PostgreSQL implementation must preserve policy, assignment, capability, reservation, task lease, attempt history and fencing semantics without importing SQLite-specific transaction behavior.
- `src/tia/agents/postgres_invocation_ledger.py` requires exact connection identity between the task lease validator and invocation ledger for fenced invocation claims.
- `src/tia/discovery/tool_adapter.py` contains the SQLite-only governed candidate destination adapter. It validates task policy, task/worker/attempt/fence, invocation digest/status and TradeRequest lifecycle before candidate insertion.
- `src/tia/discovery/postgres_repository.py` contains the caller-transaction-owned PostgreSQL Discovery repository with natural-key duplicate suppression.
- `src/tia/requests/postgres_repository.py` contains the caller-transaction-owned PostgreSQL TradeRequest repository.
- Existing individual PostgreSQL repositories do not by themselves prove that governed task claim, capacity reservation, invocation fencing and destination write are composed atomically.

## 3. Correct implementation order

1. Port the SQLite task-store workforce configuration contract to `PostgreSQLAgentTaskStore`. Accept only a resolver whose Foundation workforce port and capability profile repository expose the exact same psycopg connection as the task store. Reject mixed connections before any transaction starts.
2. Port the SQLite claim-time candidate revalidation into PostgreSQL. Re-read the locked task row and immutable policy; resolve the primary worker against live Foundation identity and exact assignment plus Group capability evidence; do not trust a previously returned eligibility snapshot.
3. In the same caller-owned PostgreSQL transaction, reserve the primary worker's capability slot through `PostgreSQLAgentCapabilityRepository.reserve_task_slot`, advance the task attempt/lease/fencing generation, persist selected worker and attempt IDs, and append attempt history. Any failure must roll back both reservation and task claim.
4. Preserve current policy bounds and alternate-worker behavior. Do not enable alternate claims merely because the resolver can enumerate approved alternates; keep them disabled unless the existing explicit flag and reference semantics are implemented and tested.
5. Implement `is_attempt_current` as a read against the live task row, checking exact worker, attempt ID, fencing generation, IN_PROGRESS state and unexpired lease. It must be safe when called inside the fenced invocation transaction and must not own/commit that transaction.
6. Verify retry, completion, permanent failure, lease expiry and task recovery release the exact capability reservation under the same required transaction semantics. Do not leave capacity stranded or release a reservation belonging to a newer attempt.
7. Prove `PostgreSQLAgentTaskStore` and `PostgreSQLTIAToolInvocationLedger` use the exact same connection for fenced claims and stale-attempt rejection.
8. Only then implement a PostgreSQL Discovery Candidate adapter. In one caller-owned transaction, revalidate locked task/policy, current worker/attempt/fence, exact scope, started invocation claim and canonical payload digest, TradeRequest scope/status, then insert using the existing natural-key uniqueness constraint.
9. Define ambiguous-commit recovery by exact immutable invocation and candidate identity. Never blindly replay an ambiguous write.
10. Add PostgreSQL 17 tests for mixed-connection rejection, ineligible/stale worker, duplicate identity, wrong scope/role, missing/stale capability evidence, capacity contention, reservation rollback, stale attempt/fence, wrong scope, policy mismatch, missing/conflicting invocation claim, payload digest mismatch, invalid request lifecycle, duplicate candidate, lost commit acknowledgement and exact read-back reconciliation.
11. Keep SQLite as the reference adapter and run exact-head PostgreSQL conformance, TIA Agent Runtime, Final Enterprise Batch and Project Activity Ledger checks.

## 4. Explicit non-goals and gates

- Do not weaken the policy-bound requirement or make a role-only task eligible for an internal write.
- Do not represent the read-only candidate resolver as a task claim or capacity reservation.
- Do not add a second capability master, workforce identity source or invocation/effect journal.
- Do not wire a production Agent runtime as part of this slice.
- W1 / Issue #521 remains OPEN and blocking. TIA production integration / Issue #455 remains gated.
- No Supabase schema application, production database cutover, live provider, paid usage, external transfer, supplier outreach or production deployment is authorized.
- This document does not close Issue #1358.

## 5. Decision

**Next technical increment:** integrate the existing PostgreSQL Foundation workforce port and Group capability repository into `PostgreSQLAgentTaskStore` with exact-connection validation, atomic capacity reservation + task claim + fencing, and a live `is_attempt_current` implementation. Revisit the PostgreSQL Discovery Candidate adapter only after that vertical slice passes PostgreSQL 17 and existing TIA acceptance tests.
