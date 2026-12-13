# ARCHSEC-W1-EC09-004 — Internal challenge of FND-079 D02 and D01 hold design

**Date:** 2026-12-13  
**Status:** REVIEWED-WITH-CONDITIONS — design boundary only  
**Authority:** Internal Architecture/Security decision-surrogate under DEC-AUTH-001/002, DEC-W1-001 and DEC-GROUP-003. This is not third-party certification or independent assurance.  
**Related:** PR #1421; D01-W1-EC09-003; D02 FND-079 source review; ARCHSEC-W1-EC09-003.

## 1. Review scope and determination

This review challenges the FND-079 D02 append/read-back contract and the D01 source-scoped hold/quarantine disposition. It approves a bounded design direction for implementation planning only, subject to the conditions below. It does not accept D02 globally, certify production durability, or authorize a migration before the D02 contract is recorded.

**Design direction:** the PostgreSQL Foundation adapter must expose a transaction-owner append-once operation and exact unique-index event-ID lookup. The model-usage relay must consume a typed result and must not infer absence from the current resource-filtered list API. D01's source-outbox hold is an operational stop flag, not an incident system or an independent evidence store.

## 2. D02 R1 — transaction ownership

The current `PostgreSQLFoundationAuditStore.transaction()` delegates to psycopg's connection transaction context. When the connection is idle, the context owns the transaction. When a transaction is already active, psycopg creates a savepoint; successful return from that nested context does not prove the caller's outer transaction committed.

**Condition:** an append-once operation may return COMMITTED only if it owns the outermost transaction and the transaction context exits successfully. If the connection is already inside a caller-owned transaction, it must fail closed as UNKNOWN/NOT_OWNED (or reject before mutation under an explicitly typed non-commit result); it must not report COMMITTED. The adapter must never commit or roll back a caller-owned transaction.

A commit/transport exception after mutation is UNKNOWN unless a subsequent authoritative exact-ID lookup positively confirms the exact event. An empty lookup after ambiguous commit is not sufficient to prove REJECTED.

## 3. D02 R2 — typed append acknowledgement

A versioned closed receipt is required. Minimum fields:
- status from a finite vocabulary: COMMITTED, REJECTED, UNKNOWN, CONFLICT;
- exact Foundation event ID;
- canonical immutable-content fingerprint/version;
- bounded result code;
- transaction/receipt reference only where its semantics are documented.

COMMITTED is emitted only after outer transaction commit is confirmed or exact immutable event read-back positively confirms the event. REJECTED requires pre-mutation validation failure or authoritative rollback proof. Generic exceptions, connection loss, cancellation, or ambiguous commit remain UNKNOWN. CONFLICT is a distinct integrity result, never a retry instruction.

The receipt is an application-level acknowledgement; it does not prove independent witness, replication, backup, restore or separate-administration durability.

## 4. D02 R3 — exact-event read-back

The PostgreSQL audit table preserves nullable event_id semantics and enforces uniqueness for non-null event IDs with a unique index. The adapter should provide a dedicated exact `event_id` lookup returning a typed result:
- FOUND_EXACT;
- FOUND_CONFLICT;
- NOT_FOUND_COMPLETE only where the query is against the authoritative primary and its transaction/consistency point is defined;
- UNKNOWN_INCOMPLETE for unavailable, failed, stale/replica or otherwise untrusted lookup.

The generic `list_audit_events(resource_type, resource_id)` remains unsuitable as absence proof because it has no exact-ID or completeness contract. A positive exact match must compare every immutable field, including actor, action, resource, exact scope, outcome, reason, occurrence time and correlation ID.

## 5. D02 R5 — restart/recovery

The source outbox ID remains the Foundation event ID. The frozen actor and source event/outbox linkage must be reloaded from committed source records after restart; identity must not be regenerated. Source ACK remains a separate transaction after COMMITTED. If the Foundation append committed but source ACK did not, the next process performs exact-ID read-only confirmation and then retries only the source ACK. If destination status remains UNKNOWN, the record remains held and no append or model invocation is replayed.

## 6. D01-W1-EC09-003 challenge

The D01 decision is appropriately bounded to one FND-079 outbox identity and distinguishes UNKNOWN hold from integrity conflict quarantine. The proposed durable source-outbox state is a practical stop flag, subject to:
- a closed hold-code allowlist and no raw exception/free text;
- preservation of original source event/outbox ID, reservation and Business scope;
- held rows excluded from ordinary scheduler selection;
- relay attempts against held IDs fail closed;
- read-only listing and counts only; no release/replay/repair endpoint in this increment;
- no incident or external notification claim;
- restart tests proving the hold survives process restart;
- no widening to unrelated Business/reservation streams.

A held row is not an independent witness or immutable external evidence store. The source PostgreSQL database and Foundation PostgreSQL database remain separate logical stores but may share infrastructure/common-mode failure domains; no independent durability claim follows.

## 7. Implementation acceptance conditions

Before merge of runtime changes:
1. Record a source-specific D02 decision that incorporates Sections 2–5 and identifies the exact implementation contract.
2. Add exact-ID read-back and typed append receipt tests for exact duplicate, conflicting duplicate, pre-write rejection, append-then-error, commit-ack loss, active outer transaction, source ACK failure and process restart.
3. Add source hold tests for UNKNOWN/conflict, scheduler exclusion, relay fail-closed, bounded codes, restart persistence and no automatic release.
4. Preserve the current D04 reason allowlist and D05 four action/outcome pairs unchanged.
5. Run PostgreSQL persistence conformance and Final Enterprise Batch at the exact final code head.
6. Keep the implementation non-production/reference until separately accepted; no provider activation, external outreach, paid usage or deployment.

## 8. Non-claims

This internal review is not independent certification. No independent witness, backup/restore, replication, retention, RTO/RPO, production topology, operator staffing, incident API, notification delivery or production cutover is established. External AD-040 appointment/report is not an internal delivery prerequisite under DEC-GROUP-003; Owner-led verification and formal W1 acceptance remain required.

W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.
