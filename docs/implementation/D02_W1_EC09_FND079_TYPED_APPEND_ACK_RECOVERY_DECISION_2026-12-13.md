# D02-W1-EC09-004 — FND-079 PostgreSQL model-usage append acknowledgement and recovery contract

**Date:** 2026-12-13  
**Status:** ACCEPT-WITH-BOUNDS — FND-079 source-specific reference/adapter contract  
**Authority:** Temporary D02 technical decision-surrogate under DEC-AUTH-001/002, DEC-W1-001 and TIA-DEC-2026-12-10-01.  
**Related:** PR #1420, #1421, #1422; D01-W1-EC09-003; D04-W1-EC09-003; D05-W1-ROW-002; ARCHSEC-W1-EC09-004.

## 1. Decision

Accept the following bounded D02 contract for the FND-079 PostgreSQL model-usage audit relay. It is a source-specific decision and does not close global D02 R1/R2/R3/R5 for other producer classes or ports.

1. Foundation append must be performed through a transaction-owner operation that returns a versioned typed result.
2. Exact Foundation event lookup must use the immutable `event_id` key and compare the complete immutable event.
3. A filtered list result, especially an empty result, is not evidence of absence.
4. The Foundation transaction owner may return COMMITTED only after its outermost transaction commits successfully, or after an authoritative exact-event lookup positively confirms the exact event.
5. If the Foundation connection is already inside a caller-owned transaction, the append-once operation must not mutate and must return UNKNOWN / NOT_OWNED. It must not commit, roll back or claim commit for the caller's transaction.
6. The source outbox ID remains the Foundation event ID. The frozen actor and immutable event inputs are retained in the source outbox across process restart.
7. Source ACK is a separate source transaction and may occur only after a COMMITTED Foundation receipt bound to the exact event ID and immutable-content fingerprint.
8. UNKNOWN, CONFLICT, or deterministic pre-write REJECTED results are held under D01-W1-EC09-003. They are not delivered and are not automatically retried.
9. Recovery after destination commit but before source ACK is read-only exact-ID confirmation followed by source ACK; it never replays the model/provider invocation and never allocates a new event ID.

## 2. R1 — transaction ownership

The PostgreSQL Foundation adapter's append-once operation owns the outermost transaction. It must inspect connection transaction status before mutation. If the connection is not idle, return UNKNOWN with bounded code `CALLER_TRANSACTION_ACTIVE` and perform no write.

After beginning an owned transaction:
- successful INSERT and successful outer transaction-context exit yields COMMITTED;
- a duplicate event ID triggers rollback of the attempted transaction followed by exact unique-index event-ID lookup;
- exact immutable match yields COMMITTED / `ALREADY_COMMITTED`;
- same event ID with any immutable mismatch yields CONFLICT / `EVENT_ID_CONTENT_CONFLICT`;
- any ambiguous commit/transport/cancellation/connection error yields UNKNOWN unless exact unique-index event-ID lookup positively confirms the exact event;
- empty lookup after ambiguous commit remains UNKNOWN unless rollback/absence is authoritatively proven under the adapter's documented transaction/consistency boundary.

The append-once operation must not use a nested savepoint as evidence of commit. It must not commit or roll back a caller-owned transaction.

## 3. R2 — versioned receipt

The closed receipt schema is `tia.foundation.audit-append.v1` with fields:
- `status`: COMMITTED | REJECTED | UNKNOWN | CONFLICT;
- `event_id`: exact Foundation event ID;
- `content_sha256`: SHA-256 of the canonical immutable event representation;
- `result_code`: finite machine-readable code;
- `transaction_ref`: optional opaque transaction reference, not an independent durability claim.

Canonical fingerprint fields, in fixed order, are:
`event_id, actor_id, action, resource_type, resource_id, scope_key, outcome, reason, occurred_at, correlation_id`.
Use deterministic UTF-8 JSON with sorted keys and compact separators, then SHA-256. No raw exception text or provider payload is included in the receipt.

Allowed append receipt result codes are finite:
`COMMITTED_INSERTED`, `ALREADY_COMMITTED`, `PREWRITE_VALIDATION_REJECTED`, `CALLER_TRANSACTION_ACTIVE`, `EVENT_ID_CONTENT_CONFLICT`, `COMMIT_OUTCOME_UNKNOWN`, `LOOKUP_UNAVAILABLE`, `NOT_AUTHORITATIVE_PRIMARY`, `ACK_LOSS_CONFIRMED`.
Reference InMemory/SQLite adapters use the same result-code vocabulary; their successful result is reference-only and is not production durability evidence.

Allowed lookup result codes are finite:
`EXACT_MATCH`, `PRIMARY_UNIQUE_INDEX_NOT_FOUND`, `UNIQUE_INDEX_NOT_FOUND`, `REFERENCE_NOT_FOUND_COMPLETE`, `CALLER_TRANSACTION_ACTIVE`, `READ_REPLICA_NOT_AUTHORITATIVE`, `LOOKUP_UNAVAILABLE`, `EVENT_ID_CONTENT_CONFLICT`, `INVALID_LOOKUP_REQUEST`.
Implementations may add a code only through a reviewed contract update.

REJECTED is reserved for deterministic validation before mutation or a rollback conclusively completed before commit. Generic exceptions and connection loss are never REJECTED.

## 4. R3 — exact-event lookup

The adapter exposes an exact event-ID lookup with a typed result:
- FOUND_EXACT — one event exists and all immutable fields match;
- FOUND_CONFLICT — the event ID exists but one or more immutable fields differ;
- NOT_FOUND_COMPLETE — authoritative unique-index query completed outside an ambiguous/caller-owned snapshot;
- UNKNOWN_INCOMPLETE — connection/query failure, untrusted replica/stale snapshot, active transaction with uncertain visibility, or other incomplete evidence.

The PostgreSQL implementation queries the authoritative primary Foundation audit table by the exact event-ID unique index. It must compare all ten immutable fields. The generic resource-filtered list API is not used by FND-079 for absence or duplicate proof.

## 5. R5 — source identity and restart recovery

The FND-079 source outbox already binds:
- `outbox_id` as primary key;
- `source_event_id` as a unique link to the append-only source lifecycle event;
- exact reservation, event type/time, Group/Company/Business scope, provider/model/task/correlation/idempotency/role/target/contract references, lifecycle status and optional failure code;
- `foundation_actor_id`, frozen in a separate committed source transaction before Foundation append.

The source outbox's event/preimage fields must become immutable after creation. The only allowed updates are:
- `foundation_actor_id`: NULL to one non-empty authenticated actor ID, once only;
- delivery metadata: PENDING to DELIVERED after exact COMMITTED receipt, or PENDING to QUARANTINED under D01; no transition out of terminal states.

A bounded migration may add the QUARANTINED state, closed hold code, first-held timestamp and a trigger enforcing these immutable-field/transition rules. It must not alter source event history or existing immutable values.

On restart:
- PENDING rows reuse the same outbox/event ID and frozen actor;
- DELIVERED rows are not relayed again;
- QUARANTINED rows are excluded from ordinary relay scheduling and are read-only until a separately approved reconciliation/release capability exists;
- after Foundation COMMITTED but source ACK loss, exact-ID lookup confirms the existing event and retries only source ACK;
- unresolved destination status remains UNKNOWN/QUARANTINED.

## 6. D01 hold integration

D01-W1-EC09-003 is accepted for FND-079. The durable source hold is limited to one outbox/event identity and its reservation/Business scope. Closed hold codes:
- `FOUNDATION_OUTCOME_UNKNOWN`;
- `FOUNDATION_EVENT_CONFLICT`;
- `FOUNDATION_READBACK_INCOMPLETE`;
- `FOUNDATION_APPEND_REJECTED`.

No free-text exception, prompt, provider payload, token/cost value or secret is stored. Ordinary scheduler selection includes only PENDING. A direct relay call for QUARANTINED fails closed. No automatic release, replay, incident creation, external notification, or cross-Business quarantine is included.

## 7. Required implementation tests

The integrated runtime batch must prove:
1. append-once on idle PostgreSQL connection commits and returns the exact event/fingerprint receipt;
2. active caller-owned transaction returns UNKNOWN/NOT_OWNED without mutation and remains owned by caller;
3. exact duplicate resolves COMMITTED without duplicate insert;
4. same ID/different immutable content resolves CONFLICT and is quarantined;
5. pre-write validation rejection is bounded and quarantined;
6. append-then-error/commit-ack loss resolves by exact ID where positively visible, otherwise remains UNKNOWN;
7. exact lookup distinguishes complete absence from UNKNOWN;
8. all ten immutable fields participate in equality and fingerprint;
9. source actor freeze and immutable preimage survive restart;
10. source ACK failure leaves PENDING, and next run confirms exact Foundation event before ACK;
11. UNKNOWN/conflict/rejected records become QUARANTINED, survive restart, are excluded from pending(), and cannot be relayed or automatically released;
12. unrelated PENDING records remain eligible;
13. no model/provider invocation is replayed;
14. PostgreSQL persistence conformance and Final Enterprise Batch pass at the exact final code head.

## 8. Non-claims

This decision does not accept global D02 R1/R2/R3/R5, all 79 D05 producer rows, independent witness custody, production topology, cross-system common-mode failure, backup/restore, retention, RTO/RPO, incident/notification integration, provider activation, paid usage, external outreach, deployment, W1 acceptance or phase transition.

The PostgreSQL adapter's COMMITTED receipt means the configured PostgreSQL transaction committed; it is not an independent witness or proof of backup/restore. Reference InMemory/SQLite adapter tests remain reference-only.

W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.
