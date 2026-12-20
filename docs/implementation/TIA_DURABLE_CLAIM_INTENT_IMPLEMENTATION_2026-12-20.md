# TIA Durable Caller-Correlated Claim Intent — Implementation Contract

**Date:** 20 December 2026  
**Decision:** Owner-approved option A (durable caller-correlated Claim Intent)  
**Implementation status:** Bounded PostgreSQL task-store implementation candidate; not production activated  
**Authority:** Owner approval in this conversation; TIA-DEC-2026-12-20-02; W1 #521 / DB2-L #1358 constraints

## 1. Problem

The PostgreSQL task store can commit a task lease and `claimed` attempt event while the caller loses the COMMIT acknowledgement. The caller then knows only the task ID and cannot safely determine whether it owns a lease. The existing expiry path conservatively moves the task to `NEEDS_REVIEW` with `LEASE_EXPIRED_OUTCOME_UNKNOWN`; it does not reissue the lease.

Task enqueue idempotency is not claim idempotency. The claim token and attempt ID are currently generated inside the claim transaction.

## 2. Selected model

The caller creates and durably retains a high-entropy opaque `claim_intent_id` for one claim operation. It must persist this ID before calling the task store and reuse the same ID after any ambiguous response. It must never recycle an ID for another claim.

### Sequence

1. Caller invokes `prepare_claim_intent(id, worker_id)`. PostgreSQL commits a PENDING intent in its own transaction. Repeating the same ID with the same worker binding is idempotent; rebinding it to another worker is rejected.
2. Caller invokes `claim(limit=1, worker_id, claim_intent_id=id)`.
3. In one PostgreSQL transaction, the store locks the intent, claims one eligible task, writes its lease/fencing/attempt event, and stores the exact lease receipt (task, claim token, attempt ID, generation and expiry) against the intent.
4. If the claim COMMIT acknowledgement is lost, the caller retries with the same ID. A CLAIMED intent returns the exact still-current lease; it does not create a new attempt.
5. Before execution, the worker must commit `acknowledge_claim_intent(id, worker_id)`. Only the first acknowledgement succeeds. If its acknowledgement is ambiguous, the worker does not execute; the durable ACKNOWLEDGED state prevents redelivery.
6. A repeated use of an ACKNOWLEDGED intent fails closed as UNKNOWN. It never replays execution. Lease expiry continues through the existing `NEEDS_REVIEW` path.

One intent supports exactly one lease. Batch claims require one stable intent per task and are not implemented in this slice.

## 3. Implemented bounded surface

- New additive migration: `db/migrations/tia/0017_create_tia_agent_claim_intents.sql`.
- PostgreSQL task-store methods:
  - `prepare_claim_intent(...)`
  - `claim(..., claim_intent_id=...)`
  - `acknowledge_claim_intent(...)`
- `TIAAgentTaskWorker.run_once(..., claim_intent_id=...)` can opt into the protocol and acknowledges the receipt before execution.
- A PostgreSQL conformance test simulates a lost claim COMMIT acknowledgement, verifies exact receipt recovery with one `claimed` event, verifies one-time acknowledgement, then verifies expiry quarantines rather than reissues.

## 4. Important limits

- The PostgreSQL implementation requires migration 0017 to be applied before use.
- The SQLite reference task store has not implemented the durable-intent methods. Existing calls without `claim_intent_id` preserve their legacy behavior. Passing an intent to a store without this capability fails closed.
- The portable worker runner does not generate or persist caller intent IDs. The external caller/supervisor must supply a stable ID; no in-repository durable supervisor source or production worker factory was established in the prior source review.
- The API is opt-in. No production worker is wired to it, no production migration is deployed, and no runtime cutover is authorized.
- The claim receipt contains the lease token and is stored in the same database as the task store. Database access remains governed by the existing deployment boundary; this change does not define new database roles or grants.
- Intent retention/cleanup is intentionally unspecified. Do not delete pending or claimed intents until a separately approved retention and recovery policy exists.
- This does not solve Foundation workload-auth D02 attempt/event/replay/session recovery, D01 UNKNOWN operations, GAP-07 complete-history proof, W1 closure or DB2-L closure.

## 5. Safety properties and failure behavior

- Stable intent ID is distinct from task ID, attempt ID, fencing generation and claim token.
- Exact worker binding is immutable.
- Claim receipt and task lease are committed atomically.
- Recovery is exact-identity only; worker-ID-only search is not used.
- ACKNOWLEDGED means delivery was durably accepted by the worker; a second delivery is prohibited, and the stored claim token is cleared from the intent receipt.
- If claim or acknowledgement outcome cannot be established, caller does not execute and task is left for conservative expiry/review.
- No automatic task replay, lease reissue, credential/provider call or external side effect is introduced.

## 6. Required next integration work

1. Add a durable intent-ID source to the actual worker supervisor/deployment caller; this must be designed against the real process lifecycle, not generated afresh per poll.
2. Extend the SQLite reference adapter if it remains a supported execution target for this protocol.
3. Run PostgreSQL exact-head conformance and the full required CI suite with migration 0017 included in the test harness.
4. Review database access to claim receipts and define retention only through the owning Architecture/Security and DB2-L controls.
5. Keep W1 #521, DB2-L #1358 and production #455 open until their independent acceptance criteria are met.

**Disposition:** Owner-selected option A is implemented as a bounded PostgreSQL store capability candidate with fault-injection coverage. It is not yet operationally integrated or production-ready.


## Addendum — restart-stable supervisor cursor

PR #1774 extends the original caller-supplied intent API with a durable per-supervisor cursor:
- Migration `0018_create_tia_agent_claim_supervisors.sql` binds a restart-stable supervisor ID and exact worker ID to one active claim intent.
- `get_or_create_supervisor_claim_intent` serializes cursor creation/rotation. PENDING and active CLAIMED IDs are reused after restart; ACKNOWLEDGED, expired and stale intents rotate without replay.
- `TIAAgentTaskWorker.run_once(supervisor_id=...)` and `AI_GROUP_TIA_WORKER_SUPERVISOR_ID` in the portable runner supply the stable caller identity across polls/restarts.
- One lease per supervisor run is enforced; durable supervisor mode requires batch size 1.
- This still does not create a production worker factory, apply migrations to a deployed database, or implement SQLite support.
