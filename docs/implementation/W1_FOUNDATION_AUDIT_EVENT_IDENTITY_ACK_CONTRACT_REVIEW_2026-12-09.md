# W1 Foundation Audit — event identity, append acknowledgement and exact confirmation review

**Date:** 2026-12-09  
**Baseline:** `main` at `3f5ca6ebdd72515e500e477e2d232c07e5ef6587` (PR #1219 merged)  
**Scope:** Documentation/source review and proposed acceptance contract only.

## 1. Purpose and boundary

This review examines the generic Foundation audit append/read boundary used by TIA ToolBroker and other producers. It distinguishes:
- stable event identity from event content equality;
- append method return from durable commit acknowledgement;
- a failed call from proof that no commit occurred;
- exact-event lookup from complete-history enumeration;
- repository transaction ownership from producer assumptions.

This is not an approval to change the Foundation protocol, schema, transaction model, runtime, production database or audit retention.

## 2. Current-main source observations

### 2.1 Foundation contract

`src/group_foundation/repository.py` defines `AuditEvent` with caller-supplied `event_id`, actor/action/resource/scope/outcome/reason/time/correlation fields. `RegistryRepository.append_audit(event) -> None` has no typed acknowledgement. `list_audit_events` accepts only `correlation_id`, `resource_type` and `resource_id`; it has no exact `event_id` filter, cursor, snapshot token, high-water mark, count or completeness assertion.

The Protocol does not specify:
- whether a normal return means committed, transactionally staged, or joined to a caller-owned transaction;
- whether an exception means rejected before commit or commit outcome unknown;
- event-ID reuse and immutable-content conflict semantics;
- exact-event read consistency and the meaning of an empty result;
- transaction ownership or commit acknowledgement.

### 2.2 SQLite reference adapter

`src/group_foundation/sqlite_repository.py` inserts the supplied event ID into `audit_events`, then updates the in-memory read model by calling `super().append_audit(event)`. SQLite enforces the event ID as the primary key and maps integrity errors through the repository's integrity-error handler.

The append method returns `None`; it does not return a commit receipt or typed outcome. The adapter supports a shared connection and explicit repository transaction/savepoint behavior elsewhere in the class, so the append's commit boundary depends on connection/transaction context. This is a reference/development adapter, not evidence of the production audit anchor.

Its `list_audit_events` filters by correlation/resource fields and orders by `occurred_at, rowid`. That query is not exact-event lookup and does not provide a pinned snapshot or complete-history proof. SQLite `rowid` is a local implementation detail, not a cross-store stream sequence.

### 2.3 TIA ToolBroker audit sink

`src/tia/agents/audit_sink.py` validates actor, task, correlation, scope, tool, idempotency key, payload digest, outcome and optional approval/attempt metadata. It deliberately excludes raw payloads and secret material from the reason field.

However, `FoundationRegistryToolAuditSink.record_attempt` constructs `event_id=f"tia-audit:{uuid4()}"` on every call. The supplied `attempt_id` is appended to reason when present; it is not used as event identity. The sink invokes `repository.append_audit(...)` once and receives no typed acknowledgement. It does not perform same-event confirmation after an exception.

Therefore, retrying the same logical invocation through this sink creates a different event ID; the sink itself does not establish idempotent append-or-confirm. A call that raises after commit cannot be classified as committed or rejected from the current interface.

### 2.4 Do not overgeneralize from source-specific relays

Other TIA source outbox relays have source-specific deterministic event derivation and append/confirm logic. Their behavior is not generic Foundation Protocol conformance and does not prove that ToolBroker's `FoundationRegistryToolAuditSink` has the same semantics. Keep producer-specific delivery contracts distinct unless the Foundation interface is deliberately and explicitly changed.

## 3. Proposed minimum generic append contract — review only

A future Foundation decision should define a typed append result with three semantically distinct outcomes:

- `COMMITTED`: the repository confirms the event is committed at the declared durability boundary.
- `REJECTED`: the repository can prove the event was not committed and will not later appear from that append attempt.
- `UNKNOWN`: the repository cannot prove either of the above, including lost acknowledgement, process interruption, or uncertain transaction ownership.

The contract must also state:
1. whether the call owns and commits a transaction or joins a caller-owned transaction;
2. what `COMMITTED` means when nested in a larger transaction;
3. how a caller can learn the final result when an outer transaction later rolls back or commit acknowledgement is lost;
4. whether the same event ID with byte-/field-identical immutable content is idempotently confirmed;
5. whether the same event ID with different content is a conflict, never an overwrite;
6. how event identity is generated once by the producer and preserved across retries;
7. whether the repository can perform exact-event lookup by ID and return the full immutable event;
8. consistency semantics for exact-event lookup, including whether an empty result is authoritative or merely inconclusive;
9. how duplicate concurrent appends of the same identity are serialized and classified.

This review does not select a generic interface shape or claim that all adapters can meet it.

## 4. Producer-specific implication for TIA ToolBroker

Before ToolBroker can safely retry or confirm a logical attempt, the producer must create or receive one stable event identity before the first append attempt and reuse it for every confirmation/retry of that same logical event.

Candidate identity inputs may include the stable invocation identity and attempt identity, but a derivation rule must be collision-safe, bounded, privacy-reviewed and stable across process restart. Do not simply use a random UUID generated inside each sink call.

If stable identity cannot be supplied at the current producer boundary, the safe classification after an ambiguous append remains `UNKNOWN`; do not issue a second append with a new event ID and call it confirmation. This review does not prescribe a runtime change.

## 5. Exact confirmation and history completeness are separate contracts

An exact event lookup can establish whether one known event ID exists with exactly matching immutable content, provided the repository offers an authoritative consistency guarantee. It does not prove that an entire stream, time range, correlation chain, or historical record set is complete.

Conversely, a broad filtered list without stable pagination/snapshot semantics cannot safely prove absence of one event after a lost acknowledgement.

Do not conflate:
- exact event identity and content confirmation;
- append commit acknowledgement;
- transaction completion;
- complete audit history enumeration;
- witnessed/cryptographically chained history.

GAP-07 history completeness and EC-10 witness evidence remain separate gates.

## 6. Minimum fault-injection acceptance matrix

| Case | Fault | Required classification / invariant |
|---|---|---|
| A | Append returns after commit | COMMITTED only if the declared commit boundary is satisfied |
| B | Reject before insert | REJECTED only with proof no event can later appear |
| C | Insert commits then response is lost | UNKNOWN until exact same-ID/full-content confirmation |
| D | Same ID, same immutable content appended again | Idempotent confirmation only if explicitly supported |
| E | Same ID, different content | Conflict; never overwrite or treat as success |
| F | Outer transaction later rolls back | Earlier nested append return must not be misrepresented as durable COMMITTED |
| G | Outer transaction commit acknowledgement is lost | UNKNOWN until transaction/event confirmation contract resolves it |
| H | Exact-ID lookup returns matching event | Confirm only exact full immutable content under authoritative consistency |
| I | Exact-ID lookup returns different content | Conflict/security signal; not success |
| J | Exact-ID lookup returns empty without authoritative read semantics | UNKNOWN, not proof of absence |
| K | Concurrent duplicate same-ID appends | One immutable event; deterministic duplicate/confirmation result |
| L | Process restart after append attempt | Stable identity survives restart; no new-ID blind duplicate |

The matrix is an acceptance proposal; no application tests were run by this increment.

## 7. Required decision and evidence gates

- **Foundation Architecture:** decide whether to standardize a typed append result, transaction ownership contract and exact-event lookup, or keep these guarantees source-specific.
- **D02:** define ToolBroker's stable event identity lifecycle, retry/confirmation behavior, and caller-visible handling of COMMITTED/REJECTED/UNKNOWN.
- **D01:** define operator ownership and safe resolution for UNKNOWN audit delivery; an append exception is not a durable alert or incident record.
- **D04:** classify and minimize event identity, correlation, actor/scope, reason and retention/export data.
- **Architecture/Security:** establish the actual repository composition and durability/failure domain; assess collision, replay, tampering and cross-scope access.
- **GAP-07 / EC-10:** separately establish complete-history enumeration and witness semantics. This append contract alone cannot close either.

## 8. Status and exclusions

This is documentation/source review only. No runtime, tests, schema, API, permissions, provider, credentials, keys, telemetry, retention, export, replay, restore, deployment, production settings or database decisions were changed.

Foundation generic append acknowledgement and exact-event read contract remain **OPEN / NOT ACCEPTED**. TIA ToolBroker's random-per-call event identity remains a producer-specific limitation. W1 / Issue #521 remains **OPEN / BLOCKING W2**; W0 remains active and not closed; W2–W7 remain not accepted; production readiness is not established.

## 9. Source references

- `src/group_foundation/repository.py` — `AuditEvent`, `RegistryRepository.append_audit`, and filtered `list_audit_events`.
- `src/group_foundation/sqlite_repository.py` — SQLite append, primary-key handling, transaction-capable shared connection, and filtered read ordering.
- `src/tia/agents/audit_sink.py` — TIA ToolBroker sink and random-per-call event ID.
- `docs/implementation/W1_A10_FOUNDATION_APPEND_CURRENT_MAIN_REVALIDATION_2026-12-09.md` — generic append boundary and denial-path revalidation.
- `docs/implementation/W1_D01_D02_INDEPENDENT_HOOK_AUDIT_FAILURE_REVIEW_2026-12-09.md` — independent business/reconciliation/audit outcomes.
- `docs/implementation/W1_A7_FOUNDATION_AUDIT_HISTORY_COMPLETENESS_CURRENT_MAIN_RECONCILIATION_2026-12-08.md` — history completeness boundary.
