# TIA Restart-Stable Supervisor Claim Intent Source

**Date:** 20 December 2026  
**Status:** Bounded PostgreSQL coordinator implementation candidate; not production activated  
**Decision lineage:** Owner-approved Claim Intent option A; PR #1770  
**Scope:** Stable caller/supervisor identity and one active claim-intent cursor per supervisor.

## 1. Why a second durable record is required

PR #1770 introduced durable claim intents, but the caller still had to retain and re-present a high-entropy `claim_intent_id`. The portable worker launcher did not have a durable source for that ID. Generating a new random ID per poll or process restart would defeat recovery.

## 2. Supervisor cursor model

Migration `0018_create_tia_agent_claim_supervisors.sql` adds `tia_agent_claim_supervisors`:

- `supervisor_id`: stable logical caller identity supplied by deployment configuration; unique per logical worker supervisor and stable across restarts.
- `worker_id`: immutable binding to the Foundation worker identity.
- `current_claim_intent_id`: the single active intent for that supervisor.

`PostgreSQLAgentTaskStore.get_or_create_supervisor_claim_intent(supervisor_id, worker_id)` serializes cursor creation/rotation with a transaction-scoped advisory lock and a row lock.

- PENDING intent: return the same ID (including after lost creation acknowledgement).
- CLAIMED with exact current unexpired lease: return the same ID (including after lost claim COMMIT acknowledgement).
- ACKNOWLEDGED, expired, completed or stale intent: create a new PENDING ID. The old task is never reissued; the next normal claim expiry sweep preserves `NEEDS_REVIEW`.

Supervisor identity is separate from worker ID, task ID, attempt ID, fencing generation and claim token. Concurrent processes sharing one supervisor ID serialize and share one active claim; separate supervisors may claim independently.

## 3. Worker integration

- `TIAAgentTaskWorker.run_once(..., supervisor_id=...)` resolves the stable intent from the PostgreSQL store, claims one task, then durably acknowledges the receipt before execution.
- `worker_runner.py` accepts optional `AI_GROUP_TIA_WORKER_SUPERVISOR_ID` and forwards it to the worker on every polling cycle.
- The value must be stable across restarts and unique per logical supervisor. Reusing a value for a different worker is rejected.
- If the environment variable is absent, the launcher preserves legacy behavior. A PostgreSQL production deployment must explicitly configure the supervisor ID to use this protocol.
- The factory must still compose the PostgreSQL store, migrations, Foundation identity and all other runtime participants. No such production factory is added here.

## 4. Failure and recovery properties

1. Process dies after supervisor cursor commit but before claim: restart reads same PENDING intent.
2. Process loses claim COMMIT acknowledgement: restart reads same active CLAIMED intent and recovers exact lease receipt.
3. Process loses acknowledgement COMMIT response: restart observes ACKNOWLEDGED, rotates to a new intent and does not execute the previous lease. The old task remains subject to expiry/review.
4. Process dies after acknowledged delivery while executing: the old task is not redelivered; existing lease expiry moves it to review.
5. A stale/expired intent is never converted into a fresh claim for the same task.

## 5. Limits

- PostgreSQL-only; SQLite reference store does not implement supervisor cursors or durable claim intents.
- No supervisor ID is generated randomly at each process start. Deployment must supply a restart-stable ID.
- The worker launcher does not select or create a production factory, database, identity issuer/verifier, credentials, model provider, audit sink or adapter.
- No production migration deployment, worker launch, provider activation, paid spend or external side effect.
- W1 #521, DB2-L #1358 and production #455 remain open. D02 Foundation workload-auth recovery and D01/Group audit semantics remain separate gates.

**Disposition:** the restart-stable ID source and launcher handoff are implemented as a bounded PostgreSQL capability. Operational use still requires a correctly configured external deployment factory and supervisor identity.
