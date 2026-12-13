# ARCHSEC-W1-EC02-006 — internal challenge of the denial-gap logical contract

**Date:** 2026-12-13  
**Status:** REVIEWED-WITH-CONDITIONS — logical contract only; not independent assurance  
**Related:** D01-W1-EC02-004; D05-W1-EC02-002; D04-W1-EC02-004; D02-W1-EC02-006

## Challenge findings

1. The gap record is a pointer to an original EC-02 event, not a replacement AuditEvent or second authoritative history.
2. System actor identity must be independently authenticated and separate from the denied employee/raw actor. No credential issuance or production binding is established by this review.
3. The original source event ID and exact immutable fingerprint are the only accepted idempotency/reconciliation identity. Same ID/different fingerprint or scope is CONFLICT.
4. FND-003 uses SYSTEM_UNRESOLVED_TARGET with no Business ID. Group/Company references may be retained only when directly proven; no placeholder or inferred parent scope.
5. FND-028/029 retain exact typed Scope. No opaque scope parsing or broadening.
6. The record is minimized to D04's fixed field allowlist. No raw actor, permission, request, exception, traceback, credential, provider response or commercial payload.
7. Durable success requires a typed receipt and an independently verified failure domain approved by the Owner. Same SQLite file/connection or a second connection to the same file is insufficient.
8. Reconciliation is read-only and compares exact source ID/fingerprint/scope. No authorization replay, blind retry, replacement ID, permission grant or protected-operation retry.
9. The original DENIED/NOT_FOUND result remains the caller-visible result if either Foundation append or gap recording fails.
10. Production activation, external notification, provider, database, key custody and backup/restore topology remain Owner-reserved.

## Disposition

The logical record and receipt contract is REVIEWED-WITH-CONDITIONS. No runtime implementation, production topology or W1 closure is accepted.
