# D02-W1-EC02-001 — Enforce D04 permission-ID bounds before authorization audit construction

**Date:** 2026-12-13  
**Status:** ACCEPT-WITH-BOUNDS — input validation and identifier minimization only  
**Authority:** Temporary D02 technical decision-surrogate under DEC-AUTH-001/002, DEC-W1-001 and TIA-DEC-2026-12-10-01.  
**Related:** D04-W1-EC02-002; ARCHSEC-W1-EC02-001; FND-003–011; FND-028–029.

## 1. Decision

Adopt D04-W1-EC02-002 as the single permission-ID validation contract at Foundation authorization and permission-governance boundaries.

Before any authorization AuditEvent is constructed:
1. Validate the supplied permission against the exact D04 grammar and 128 UTF-8-byte maximum.
2. If invalid, raise `InvalidRecordError` with a fixed message; do not call the permission catalogue, do not append an authorization event, and do not include the rejected input in logs, reason, resource or event ID.
3. If valid, preserve the exact permission string unchanged as `AuditEvent.action`.

Apply the same validator to permission-catalogue create/transition, role-permission mapping and individual-grant boundaries so the catalogue and grants cannot introduce identifiers outside the accepted grammar.

## 2. Opaque authorization event IDs

For FND-005–011, replace event ID expressions that interpolate actor ID, permission ID, Business ID or audit-list count with opaque generated references using the existing UUID source. FND-003/004 and FND-028/029 already use opaque UUID-based IDs and remain unchanged.

This is privacy/minimization hardening only. The generated ID is stable for the constructed event object, not a durable idempotency key across separate authorization calls or process restarts. No same-event retry or append acknowledgement guarantee is accepted by this decision.

## 3. Compatibility and failure semantics

- Known existing identifiers that match the grammar remain byte-for-byte unchanged.
- No normalization, aliasing, case folding, truncation or silent repair.
- Malformed caller input is a validation failure, not an authorization denial. No authorization AuditEvent is appended for it.
- Existing permission catalogue state, Owner-reserved classification, grant semantics and role/scope logic remain unchanged.
- The application-level boundary is authoritative for this increment; no permission catalogue SQL migration/DDL change is included.

## 4. Non-claims

This decision does not close FND-003–011 or FND-028–029 D05 UNKNOWN dispositions; prove external caller completeness, concrete injected Foundation composition, active production catalogue membership, or exact source-to-sink reachability; resolve D02 append/commit/read-back/restart semantics; or establish independent witness/production durability.

W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.
