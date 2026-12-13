# W1 FND-079 D02/D01 runtime implementation reconciliation

**Date:** 2026-12-13  
**PR:** #1424 — merged to main as `a9996be7dc1efc215774ee992ee12eb854081961`  
**Exact tested head:** `dd864affe2d4d603a9b58baffcf5682d8fd406bf`  
**Decisions:** D01-W1-EC09-003; D02-W1-EC09-004; ARCHSEC-W1-EC09-004  
**Scope:** FND-079 PostgreSQL model-usage audit relay only.

## 1. Delivered runtime contract

### Foundation adapter
- Added `AuditAppendReceipt` / `AuditAppendStatus` with schema `tia.foundation.audit-append.v1`, exact event ID, SHA-256 of canonical immutable event fields, finite result code and optional transaction reference.
- Added typed exact-event lookup results: FOUND_EXACT, FOUND_CONFLICT, NOT_FOUND_COMPLETE and UNKNOWN_INCOMPLETE.
- PostgreSQL `append_audit_once` owns the outermost transaction. It returns UNKNOWN / CALLER_TRANSACTION_ACTIVE without mutation when the connection is already in a caller-owned transaction.
- PostgreSQL exact lookup uses the unique event-ID index, requires an idle connection, runs against the authoritative primary (checks `pg_is_in_recovery()`), and closes its read transaction before returning.
- Duplicate same-ID/same-content resolves COMMITTED; same-ID/different-content resolves CONFLICT. Ambiguous commit/transport results remain UNKNOWN unless exact lookup positively confirms the event.
- InMemory and SQLite implement the same typed shape as reference adapters only. Their tests do not establish production durability.

### FND-079 source outbox
Migration `db/migrations/tia/0016_fnd079_audit_outbox_quarantine_and_immutability.sql`:
- Adds QUARANTINED, bounded `hold_code` and `held_at`.
- Enforces PENDING -> DELIVERED or PENDING -> QUARANTINED only; terminal states cannot transition.
- Requires a frozen Foundation actor and exact `foundation_event_id=outbox_id` before DELIVERED.
- Makes the source outbox preimage immutable, allows the Foundation actor to be frozen only once, and prohibits outbox deletion.
- Uses a closed hold-code set: FOUNDATION_OUTCOME_UNKNOWN, FOUNDATION_EVENT_CONFLICT, FOUNDATION_READBACK_INCOMPLETE and FOUNDATION_APPEND_REJECTED.

### Relay behavior
- Uses exact event-ID lookup and typed append receipt; it no longer uses resource-filtered list emptiness as proof of absence.
- Source ACK occurs only after exact FOUND_EXACT or COMMITTED receipt bound to the expected event ID and immutable-content fingerprint.
- UNKNOWN, incomplete lookup, conflict and deterministic pre-write rejection are durably quarantined.
- Ordinary pending selection excludes quarantined rows; direct relay of a quarantined row fails closed.
- Added read-only quarantine listing and snapshot count.
- No automatic release, retry, replay, repair, incident creation or external notification path is added.

## 2. Exact-head validation

At exact tested head `dd864affe2d4d603a9b58baffcf5682d8fd406bf` all reported checks completed successfully:
- Foundation Audit Contract — run `49044353791`.
- TIA Agent Runtime — run `49044353703`.
- PostgreSQL Persistence Conformance — run `49044353832`.
- Final Enterprise Batch — run `49044353805`.
- D05 AST Census — run `49044353792`.
- Append Event — run `49044353815` and companion run `49044348541`.

The PostgreSQL conformance job exercised the new Foundation append-once/lookup tests and FND-079 migration, source-preimage immutability, frozen actor, append-only outbox, durable quarantine, scheduler exclusion, and lost source-ACK recovery cases.

## 3. Operational limitations still open

- Quarantined rows have no release or reconciliation endpoint. They remain held until a separately approved read-only same-identity reconciliation and resolution capability is designed and tested.
- The SQL migration is committed but has not been applied to a production database. No production database, provider or runtime has been activated.
- The Foundation append receipt proves the configured PostgreSQL transaction committed; it is not an independent witness, separate administration, backup/restore proof or recovery anchor.
- A lost acknowledgement with an unavailable exact lookup safely quarantines the source row; this increment does not automatically reconcile it after restart.
- Actor-resolution failures and unreviewed source event mappings remain fail-closed; no automatic invocation replay is introduced.

## 4. Phase and authorization status

- FND-079 D01 operational disposition: ACCEPT-WITH-BOUNDS.
- FND-079 D02 append/read-back/recovery contract: ACCEPT-WITH-BOUNDS, runtime slice implemented and exact-head checks passed.
- Global D02 R1/R2/R3/R5: OPEN for remaining producer classes/ports.
- Remaining D05 UNKNOWN/non-Foundation rows and cross-producer runtime/source-to-sink conformance: OPEN.
- W0: ACTIVE / NOT CLOSED.
- W1/#521: OPEN / BLOCKING W2.
- W2–W7: NOT ACCEPTED.

No W1 phase acceptance, W2 entry, production cutover, provider activation, paid use, external outreach, Telegram dispatch, restore authority or deployment is granted or implied.
