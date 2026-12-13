# D02-W1-EC02-006 — denial-gap identity, idempotency and typed durability receipt

**Date:** 2026-12-13  
**Status:** ACCEPT-WITH-BOUNDS — provider-neutral logical contract; no storage topology selected  
**Authority:** Temporary D02 technical decision-surrogate under DEC-AUTH-001/002 and DEC-W1-001  
**Related:** D01-W1-EC02-004; D05-W1-EC02-002; D04-W1-EC02-004; ARCHSEC-W1-EC02-006

## 1. Source identity

The gap record is keyed by the exact original `source_event_id`. Its immutable conflict tuple is:

`(source_event_id, source_fingerprint, source_family, scope_kind, exact scope tuple, failure_code)`

- The source ID is copied unchanged from the original EC-02 event.
- The source fingerprint is the exact D02 canonical immutable AuditEvent SHA-256.
- No replacement AuditEvent ID is generated.
- Same source ID + same fingerprint + same scope returns the existing gap record.
- Same source ID + different fingerprint or scope returns CONFLICT; never overwrite.
- A later authorization evaluation is a new evaluation under the existing D02 identity rule. It is not a retry of the original evaluation.

## 2. Typed gap append receipt

A future Operations adapter must return a typed receipt containing:
- status: `DURABLE_COMMITTED`, `ALREADY_COMMITTED_SAME`, `CONFLICT`, `REJECTED`, `UNKNOWN`, or `UNVERIFIED_FAILURE_DOMAIN`;
- exact `source_event_id` and `source_fingerprint`;
- exact `incident_id` and scope tuple;
- opaque `failure_domain_id`;
- durability attestation tied to the Owner-approved topology/version.

Only `DURABLE_COMMITTED` or `ALREADY_COMMITTED_SAME` with exact identity/fingerprint/scope and a separately verified, Owner-approved failure domain can establish durable gap visibility. A same-connection write, second connection to the same file, in-memory result, SQLite-only reference receipt or unverified adapter must return UNVERIFIED_FAILURE_DOMAIN/UNKNOWN, never DURABLE_COMMITTED.

## 3. Transaction and retry rules

- The gap record is written only after the original Foundation append is unconfirmed; it is a separate Operations record, not a second AuditEvent.
- The Operations adapter must own its transaction and provide a typed receipt. No generic caller-owned transaction or STAGED receipt is accepted.
- No automatic retry/replay of the authorization evaluation, no new source event ID and no protected-operation retry.
- The source preserves the original DENIED/NOT_FOUND result regardless of gap append outcome.
- Read-only reconciliation queries the exact source ID and compares the exact fingerprint/scope. It cannot authorize, repair, retry or create another event.
- No blind write retry is approved. A later explicitly invoked idempotent create call must reuse the exact original source ID and immutable tuple.

## 4. Topology boundary

D02 defines the receipt contract, not the physical failure domain. The Owner must approve the production topology and the independent administration/backup/restore boundary. The current shared Foundation/Operations SQLite connection and a second connection to the same file do not satisfy the contract. No provider, database, KMS, notification service or production store is selected here.
