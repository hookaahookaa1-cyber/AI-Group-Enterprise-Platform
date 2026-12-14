# TIA DB2-L — governed PostgreSQL Discovery write-path gate (14 December 2026)

**Parent:** Issue #1358 (TIA DB2-L), persistence rollout #1329  
**Baseline:** current `main` source reviewed 14 December 2026  
**Purpose:** Identify the actual remaining integration prerequisite for the governed PostgreSQL Discovery Candidate internal-write path.  
**Disposition:** Baseline source-to-contract decision. Implementation results merged after this baseline are recorded in §6. No production cutover or W1 waiver.

## 1. Executive result

The baseline gap was integration of the existing PostgreSQL Foundation workforce and Group capability components into `PostgreSQLAgentTaskStore`. That gap was implemented in PR #1487; the governed PostgreSQL Discovery destination adapter was then implemented in PR #1488.

Current components include:
- `PostgreSQLFoundationWorkforcePort`: PostgreSQL read port for worker directory, principal identity and exact-scope assignment facts.
- `PostgreSQLFoundationWorkforceRepository`: canonical Foundation workforce/identity/authorization write participant.
- `PostgreSQLAgentCapabilityRepository`: Group-owned versioned capability profiles and task-slot reservations, including row-lock serialization and caller-owned transaction semantics.
- `TIAWorkforceCandidateResolver`: provider-neutral, read-only candidate eligibility snapshot over Foundation and capability ports.
- `PostgreSQLAgentTaskStore`: now configures the provider-neutral workforce resolver with exact-connection checks and supports governed enqueue/claim, capacity reservation, task lease/fencing, attempt history and live attempt validation (PR #1487).
- `PostgreSQLTIAToolInvocationLedger`: fenced invocation claim requiring exact task-store connection identity and live worker/attempt/fence validation.

Foundation workforce/capability repositories were not absent; PR #1487 connected them to the PostgreSQL task store while preserving the SQLite reference semantics and fail-closed behavior.

The SQLite destination contract remains the reference. PR #1488 now provides its PostgreSQL counterpart, requiring one exact connection across task store, invocation ledger, TradeRequest repository and Discovery repository, and locking/revalidating the task, invocation and request before candidate insertion.

## 2. Current source facts

- `src/tia/agents/workforce_candidates.py` defines `TIAWorkforceCandidateResolver`. It validates the immutable policy, virtual workforce identity, unique active principal identity, exact Business assignment/role, principal reference, Group-scoped active capability profile, current capability evidence and concurrency eligibility. Its output is explicitly a read-only snapshot; it does not reserve capacity or claim a task.
- `src/tia/agents/postgres_foundation_workforce_port.py` implements the Foundation workforce read port over PostgreSQL. It exposes the exact connection and joins an existing caller transaction without committing it.
- `src/group_foundation/postgres_workforce_repository.py` implements the canonical Foundation workforce/identity/authorization write participant. The Foundation cross-store persistence register records same-connection UoW coverage with identity binding/session, authorization read store, audit, workforce read/write and Group capability store.
- `src/group_operating_systems/workforce/postgres_agent_repository.py` implements `PostgreSQLAgentCapabilityRepository`. Its `reserve_task_slot` locks the employee profile row; concurrent reservations serialize per employee, and task-ID uniqueness prevents silent reassignment of an active reservation. Operations are caller-transaction-owned.
- `src/tia/agents/postgres_task_store.py` now implements exact-connection resolver configuration, governed claim orchestration, capacity reservation/release, fencing and live attempt validation (PR #1487).
- `src/tia/agents/task_store.py` and `src/tia/agents/runtime.py` contain the SQLite reference configuration and claim-time orchestration. The PostgreSQL implementation must preserve policy, assignment, capability, reservation, task lease, attempt history and fencing semantics without importing SQLite-specific transaction behavior.
- `src/tia/agents/postgres_invocation_ledger.py` requires exact connection identity between the task lease validator and invocation ledger for fenced invocation claims.
- `src/tia/discovery/tool_adapter.py` remains the SQLite reference; `src/tia/discovery/postgres_tool_adapter.py` provides the PostgreSQL implementation with the same policy/task/worker/attempt/fence, invocation digest/status and TradeRequest lifecycle checks (PR #1488).
- `src/tia/discovery/postgres_repository.py` contains the caller-transaction-owned PostgreSQL Discovery repository with natural-key duplicate suppression.
- `src/tia/requests/postgres_repository.py` contains the caller-transaction-owned PostgreSQL TradeRequest repository.
- PRs #1487 and #1488 now provide tested bounded PostgreSQL task-claim and destination-write vertical slices. They remain explicit-injection components, not production runtime composition.

## 3. Baseline implementation order (completed through PR #1488)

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

**Next remaining increment:** close the separately governed Foundation audit/UoW and production composition evidence before any production wiring. A reference composition may be tested with explicit test credentials and sinks, but it must not imply W1 acceptance. Production runtime wiring remains blocked by W1 / #521 and TIA production gate #455.


## 6. Subsequent implementation results — 14 December 2026

### PR #1487 — governed PostgreSQL task claims

Merged to `main` as `d03facf6685c5075023aae81d6e1c477e0c697f7`.

- Exact-connection configuration now requires the same psycopg connection for the Foundation workforce port, Group capability repository and task store.
- Candidate eligibility is re-evaluated at claim time. Capability slot reservation, task claim, selected worker, attempt identity, fencing generation and append-only attempt history are written in one caller-owned transaction.
- Orphan/mismatched capacity reservations are reconciled. Capacity is released on retry, completion, terminal outcomes and lease expiry.
- `is_attempt_current` checks the live worker/attempt/fencing tuple and lease expiry.
- Initial alternate claims remain opt-in and disabled by default.
- Exact-head CI: PostgreSQL 17 conformance, TIA Agent Runtime, Final Enterprise Batch, Census and Project Activity Ledger all succeeded.

### PR #1488 — PostgreSQL Discovery Candidate destination

Merged to `main` as `351ee45297701fa3f629031b25e0eb7e4db9c180`.

- Added `PostgreSQLDiscoveryCandidateToolAdapter`, explicitly injected and parallel to the SQLite reference.
- Requires exact connection identity across task store, invocation ledger, TradeRequest repository and Discovery repository.
- Locks and validates the task row, worker/attempt/fencing tuple, immutable policy, started invocation claim and payload digest, and Business-scoped TradeRequest in `IN_DISCOVERY`.
- Added `get_for_business_for_update` so request lifecycle changes cannot race candidate insertion.
- Reuses the existing Discovery natural-key constraint; no second effect journal or schema migration was added.
- Lost commit acknowledgement tests prove the candidate can remain committed while the invocation remains non-replayable/reconciliation-required.
- Exact-head PostgreSQL 17 conformance: **488 passed**. Discovery Provider Tests, TIA Operational Acceptance, Final Enterprise Batch, Census and Project Activity Ledger all succeeded.

### Remaining boundaries

- These adapters are not composed into a production ToolRegistry or production TIA runtime.
- Foundation audit/UoW participation, complete production identity/authorization composition, recovery and operational acceptance remain separately gated.
- No live research provider, external transfer, paid usage, supplier outreach, Supabase production schema change or deployment was activated.
- W1 / Issue #521 remains OPEN and blocking; TIA production gate / Issue #455 remains OPEN. Issue #1358 remains OPEN until its complete inventory and cross-store acceptance criteria are satisfied.


### PR #1490 — PostgreSQL ToolBroker transaction lifecycle

Merged to `main` as `41e5620fe51081f3ae11f501735332ee5d18cf2f`.

- Standalone PostgreSQL task lease/attempt validators own a short read transaction only when the connection is idle.
- Calls made inside the fenced invocation claim or destination transaction join the caller transaction without committing it.
- ToolBroker integration tests prove successful candidate invocation completion and the lost-destination-commit path: destination candidate persists, invocation becomes `outcome_unknown`, and same-key replay is blocked.
- Exact-head PostgreSQL 17 conformance: **490 passed**; TIA Agent Runtime, Final Enterprise Batch, Census and Project Activity Ledger checks succeeded.

### PR #1491 — real Foundation/Group workforce integration

Merged to `main` as `55680c7870c045abe3a3fc0d714d7231e3b25f73`.

- Integration tests use the actual `PostgreSQLFoundationWorkforceRepository`, `PostgreSQLFoundationWorkforcePort`, `PostgreSQLAgentCapabilityRepository` and `TIAWorkforceCandidateResolver`.
- Proves exact Business assignment, active virtual identity, principal binding, capability evidence, capacity reservation, task lease/fencing and the same-connection fenced invocation claim.
- Proves retry releases capacity and a wrong Business assignment fails closed without reservation.
- Exact-head PostgreSQL 17 conformance: **492 passed**; Final Enterprise Batch and Project Activity Ledger checks succeeded.

### Updated bounded result

The tested PostgreSQL reference path now covers real Foundation/Group workforce resolution → PostgreSQL task claim and capacity reservation → fenced invocation ledger → ToolBroker → PostgreSQL Discovery Candidate destination, including commit-acknowledgement loss and no-blind-replay behavior.

This is still not production runtime composition. Foundation ToolAuditSink actor identity/typed append acknowledgement, complete witnessed audit history, recovery and independent failure-domain requirements remain governed W1 work. No production activation, provider call, external transfer, paid usage, outreach, Supabase production schema change or deployment was performed. Issue #1358 remains open until its full cross-store audit/UoW and runtime-composition acceptance criteria are met.
