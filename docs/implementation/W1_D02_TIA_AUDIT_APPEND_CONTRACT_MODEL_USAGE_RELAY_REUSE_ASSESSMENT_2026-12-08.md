# D02 Assessment — Existing Model-Usage Relay as a Bounded Append-or-Confirm Reference

**Document type:** D02 source/test reuse assessment  
**Date:** 2026-12-08  
**Evidence baseline:** current main after PR #1149  
**Related:** W1_D02_TIA_FOUNDATION_AUDIT_APPEND_ACK_AND_READBACK_CONTRACT_PROPOSAL_2026-12-08.md; FND-061; A9; EC-08; EC-09  
**Status:** SOURCE/TEST REUSE ASSESSMENT — NO CONTRACT ACCEPTANCE OR RUNTIME AUTHORIZATION

## 1. Purpose

Assess whether the existing `SQLiteModelUsageAuditOutboxRelay` provides a proven reference pattern for the proposed TIA Foundation append/read-back contract, and identify which parts can be reused conceptually versus which parts are still missing from the generic Foundation repository and `FoundationRegistryToolAuditSink` contracts.

This is not a proposal to route `tia.tool.invoke` through the model-usage relay, merge EC-08 and EC-09 event classes, or treat model-usage tests as proof of FND-061 closure.

## 2. Current-main evidence: model-usage relay

Inspected:
- `src/tia/agents/model_usage_audit.py`
- `tests/test_tia_model_usage_audit.py`
- `src/group_foundation/repository.py`
- `src/group_foundation/sqlite_repository.py`
- `docs/implementation/W1_TIA_AUDIT_DELIVERY_WITNESS_BOUNDARY_REVIEW.md`
- `docs/implementation/W1_A7_FOUNDATION_AUDIT_HISTORY_COMPLETENESS_CURRENT_MAIN_RECONCILIATION_2026-12-08.md`

### 2.1 Implemented reference behaviors

The model-usage relay already demonstrates several relevant local reference behaviors:

1. **Stable event identity:** the model-usage source outbox's `outbox_id` is reused as Foundation `AuditEvent.event_id`; retry does not generate a replacement event ID.
2. **Frozen actor mapping:** a resolved Foundation actor ID is persisted in the source outbox before first Foundation append. Worker-bound rows require worker-specific resolution and a task attempt ID. Later replay reuses the persisted actor instead of resolving a potentially rotated identity again.
3. **Immutable event reconstruction:** the relay reconstructs one expected Foundation event from the persisted outbox record, including event ID, actor, action, resource, exact Business scope, outcome, reason, occurrence time and correlation ID.
4. **Append-or-confirm:** before appending, it checks whether the expected event already exists. If append raises an ordinary exception, it rolls back an open Foundation SQLite transaction where applicable, refreshes the read model and checks for the exact expected event again. Exact match resolves delivery; unresolved failure leaves the source row pending.
5. **Conflict rejection:** an existing event with the same ID but different immutable content is rejected; the source outbox is not acknowledged.
6. **Separate source acknowledgement:** after append or exact-match confirmation, it changes the source outbox from PENDING to DELIVERED in its own transaction using a compare-and-set condition. Ack failure leaves the source row pending so the next relay can confirm the same Foundation event.
7. **Transaction-owner handling:** when the Foundation SQLite connection is idle and exposes the repository Unit-of-Work, the relay lets that repository own the transaction. It has separate handling for caller-managed/shared connection state and cancellation-like `BaseException` failures.
8. **Payload minimization:** it builds a bounded allowlisted reason from persisted outbox fields and explicitly excludes details JSON, prompts, tokens, costs and outputs.

### 2.2 Focused test evidence

`tests/test_tia_model_usage_audit.py` covers, among other cases:

- append then raise after Foundation append; retry confirms one event without duplicate;
- Foundation unavailable leaves source outbox pending;
- incomplete Foundation read does not acknowledge an existing event;
- ambiguous duplicate read is not acknowledged;
- same event ID with conflicting immutable content is not acknowledged;
- acknowledgement failure followed by replay confirms existing Foundation event without duplicate;
- Foundation SQLite append commits before source outbox acknowledgement;
- commit cancellation rolls back Foundation write and keeps source pending;
- outbox and Foundation delivery survive database restart;
- append commits but response is lost; exact event is confirmed before source acknowledgement;
- worker-bound actor resolution and stable actor mapping;
- bounded batch isolation and pending health state.

This is substantive fault-injection evidence for the model-usage outbox relay's local reference behavior. It is not evidence of production scheduling, production repository selection, independent durability, witness acceptance or full history completeness.

## 3. Exact limitations — do not overgeneralize

1. The model-usage relay returns a boolean delivery result and raises exceptions; it does **not** expose a generic typed `COMMITTED / REJECTED / UNKNOWN` append acknowledgement contract.
2. Its `_confirm_existing` uses `list_audit_events(resource_type, resource_id)` and filters the returned collection by event ID. This is a bounded point-event lookup for this relay, not a dedicated exact-event API and not a complete-history guarantee. The A7 reconciliation explicitly records this limit.
3. The generic `RegistryRepository.append_audit` still returns `None`, has no exact event-ID lookup method and no transaction receipt contract.
4. The relay's source outbox owns a stable pre-existing event identity and immutable event fields. `FoundationRegistryToolAuditSink.record_attempt` currently creates a fresh random event ID on each call and has no equivalent durable source outbox identity for the individual audit transition.
5. The model-usage actor resolver and frozen actor field are EC-09/model-usage semantics. They do not decide EC-08 role-only actor policy, nor do they resolve the worker/role provenance question for every ToolBroker invocation.
6. The model-usage relay is an injectable reference component. Runtime composition exposes it but does not schedule or run a background worker; the embedding host owns lifecycle and scheduling. This does not establish a production relay.
7. Its SQLite tests do not prove an independently administered audit failure domain, remote replication, backup/restore guarantees, retention, external witness or AD-040 assurance.

## 4. Reuse disposition for EC-08 / FND-061

**Reuse as a reference pattern:** yes, bounded to stable source-owned event identity, immutable event reconstruction, append-or-confirm, conflict rejection, source acknowledgement after confirmation, and fault-injection cases.

**Direct reuse of implementation/API:** not accepted. Do not call the model-usage relay for `tia.tool.invoke`; do not merge EC-08 and EC-09 event types; do not copy model-usage actor resolution or reason fields into EC-08 without D05/D04 approval.

**Generic Foundation contract still required:** D02 must define the transaction-owner acknowledgement boundary and exact event-ID lookup/consistency contract for the configured Foundation source. A future typed result must classify confirmed commit, definitive non-commit and unresolved ambiguity without mistaking a Python exception for a definitive rollback.

## 5. Additional EC-08 tests derived from the reference

After D02/D05/D04 and Architecture/Security acceptance, EC-08 tests should reproduce the useful failure cases with the actual ToolBroker transition model:

- stable event identity persisted before the corresponding append attempt;
- distinct IDs for start, completed and outcome-unknown transitions of one logical invocation;
- append-then-error after Foundation persistence; retry confirms exact event and does not duplicate;
- Foundation unavailable or incomplete read leaves invocation in reconciliation-required state;
- duplicate ID/same content confirms; duplicate ID/different content conflicts;
- source acknowledgement failure after Foundation commit does not cause a new event ID or adapter replay;
- Foundation commit cancellation/rollback leaves no false committed state;
- restart between Foundation commit and local acknowledgement resolves by exact immutable event identity;
- start-event unresolved outcome prevents adapter entry;
- terminal-event unresolved outcome after adapter entry prevents adapter replay;
- actor/scope/task/attempt/outcome fields are checked in the same invocation using the concrete Foundation sink.

The EC-08 tests must also retain the policy distinction: role-only `role_id` is not a human employee/principal identity; policy-bound `worker_id` must be tied to the authenticated employee in the same invocation. Neither path is accepted by this assessment.

## 6. D02 design implication

The already-merged D02 proposal's three-state model remains a **proposed generic contract**, not an implemented API. The model-usage relay is a useful precedent for what a producer with a durable source outbox can do while a generic Foundation append contract is unresolved.

Recommended sequencing:
1. preserve the existing model-usage relay unchanged;
2. D02/Architecture/Security decide the generic Foundation transaction and exact-event read-back contract;
3. D04 decides EC-08 source reason fields, syntax/length and retention;
4. D05 decides role-only workload actor disposition and EC-08 attributable actor requirements;
5. implement only after acceptance, with EC-08-specific stable transition identity and integrated fault tests;
6. AD-040 independently assesses the resulting evidence; no internal test substitutes for that assurance.

## 7. Explicit non-authorization and status

This assessment authorizes no code reuse, runtime/API/schema/migration change, source selection, database/provider, production scheduler, credentials, keys, permissions, retention/export, witness, deployment, replay or production operation.

FND-061 remains PARTIAL / OPEN. A9 remains OPEN / NOT PROVEN. D02 remains DRAFT / NOT ACCEPTED. D05 EC-08 actor-binding remains OPEN. D04 and Architecture/Security remain open. AD-040 remains NOT ASSIGNED / NOT STARTED. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.

Documentation assessment only. No application source or tests changed or ran.
