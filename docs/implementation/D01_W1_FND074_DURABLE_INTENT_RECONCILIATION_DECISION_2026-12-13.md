# D01-W1-FND074-002 — Durable intent and all-record reconciliation

**Date:** 2026-12-13  
**Authority:** D01 delegated operational-risk/recovery decision-surrogate  
**Status:** ACCEPT-WITH-BOUNDS — source intent and reconciliation posture; no recovery runtime

## 1. Decision

Adopt a durable CompanyProvisioningIntent keyed by `(blueprint_id, blueprint_version)` as the source-owned identity anchor before the main provisioning transaction. The intent record is not evidence that provisioning succeeded. It preserves the same actor, approval request, exact scope, correlation reference, provisioning ID, event ID and intent timestamp across a definite rollback, process restart or lost acknowledgement.

A retry must reuse the exact intent record. It may not mint a new ID, change actor/scope/correlation, replace approval request or reinterpret a previous UNKNOWN as rollback.

## 2. Reconciliation truth table

| Intent state | Provisioning / registry rows | Foundation event | D01 result |
|---|---|---|---|
| PENDING | all expected result rows completely absent | exact event completely absent | same-intent retry may proceed only after definite rollback and revalidation of exact approval |
| COMMITTED | all referenced Company/Business and provisioning rows match | exact event matches all immutable fields | return original committed result |
| PENDING | any result row present | event absent or present | CONFLICT/HOLD |
| COMMITTED | any result row absent or mismatched | event absent or mismatched | CONFLICT/HOLD |
| any | lookup unavailable, incomplete or transaction ownership uncertain | any | UNKNOWN/NEEDS_RECONCILIATION; no retry |
| any | same event ID with different immutable content | conflict | CONFLICT/HOLD |

A pre-existing Company row is not expected to be newly created; the reconciliation must use the intent/provisioning record's exact created-versus-reused flags and the authoritative Company/Business record identity. Do not treat absence of a pre-existing Company as failure if the record says it was reused; do not treat a newly-created Business absence as acceptable.

## 3. Operational rules

- The public synchronous provisioning call must own the outermost transaction. Invocation inside a caller-owned transaction fails closed before side effects because the API cannot return a staged result safely.
- A successful return requires the outer transaction to commit and the exact Foundation event to be confirmed.
- A commit exception is UNKNOWN until all-record exact read-back proves committed or complete absence.
- PENDING + complete absence after definite rollback permits same-intent retry only; PENDING with partial rows is a hold.
- COMMITTED intent with missing or mismatched result rows is an integrity conflict.
- No automatic compensation, deletion, replay, new identity, approval takeover, incident alert delivery or operator release is introduced.

## 4. WITNESS_REQUIRED remains separate

The Foundation event receipt is not a witness receipt. The event remains WITNESS_REQUIRED under D05-W1-FND074-001. No operation may be represented as witness-complete without a separately governed witness bridge and independent failure-domain evidence.
