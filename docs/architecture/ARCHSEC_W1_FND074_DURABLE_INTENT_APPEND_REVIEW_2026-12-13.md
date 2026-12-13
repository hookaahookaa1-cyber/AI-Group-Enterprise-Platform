# ARCHSEC-W1-FND074-002 — Durable intent, outermost transaction and all-record recovery challenge

**Date:** 2026-12-13  
**Authority:** Owner-delegated internal Architecture/Security decision-surrogate  
**Status:** ACCEPT-WITH-CONDITIONS — reference design only; no runtime or production schema authorization  
**Related:** D02-W1-FND074-002; D04-W1-FND074-002; D01-W1-FND074-002; D05-W1-FND074-001.

## 1. Findings

The previous FND-074 design correctly required a stable identity, staged append and exact read-back, but deterministic IDs alone do not stabilize immutable content: a retry can otherwise change the random provisioning ID or `created_at`. A source-owned durable intent record is therefore required before the main provisioning transaction.

The current application service returns a bare `CompanyProvisioningRecord` and may be invoked while the Foundation connection already has a caller-owned transaction. It cannot communicate a staged result or know whether that outer transaction later commits. For this synchronous API, requiring the service to own the outermost transaction is the safest bounded contract. The service must reject an active caller transaction before side effects; repository-level nested SAVEPOINT support remains available to other callers.

The exact reconciliation tuple must include the durable intent, CompanyProvisioningRecord, all Company/Business rows according to created/reused flags, and the exact Foundation event. Checking only the provisioning record and event would miss partial registry state.

## 2. Design accepted with conditions

- Durable intent keyed by `(blueprint_id, blueprint_version)`, binding exact approval, actor, scope, bounded correlation, deterministic IDs and one timestamp.
- SHA-256 domain-separated canonical identity derivation as specified in D02-W1-FND074-002.
- One intent timestamp reused across the record and event; it represents intent initiation.
- Empty audit reason; correlation bound to 128 UTF-8 bytes and no control characters.
- Main transaction includes registry rows, provisioning record, exact Foundation audit event and intent status transition to COMMITTED.
- Foundation append returns STAGED inside the transaction; only the outermost repository owner can resolve after commit/rollback.
- The existing `audit_events` table remains the only audit system of record; no parallel contract table.
- The synchronous application service owns the outermost transaction and returns success only after COMMITTED exact-event read-back.
- UNKNOWN and CONFLICT hold; same-identity recovery requires all-record exact comparison.

## 3. Blocking implementation conditions

1. Add the source-owned intent record and exact unique-key read/insert with lost-ack handling.
2. Add a repository-issued transaction reference and outermost transaction outcome tracking; nested savepoint release must not resolve COMMITTED.
3. Add a same-table typed append adapter for `audit_events`, with full immutable event projection, exact unique-key read-back and distinct FOUND_CONFLICT.
4. Add deterministic identity and legacy read-only compatibility. Existing committed provisioning records/events must not be rewritten.
5. Verify all current callers; only the test suite presently shows direct service construction. Any future production caller must be mapped and cannot wrap the call in an outer transaction.
6. Add process-kill/restart, commit-ack-lost, definite rollback, partial-row conflict, exact match, exact absence, unavailable lookup, nested invocation rejection and same-intent retry tests.
7. Keep WITNESS_REQUIRED incomplete until a governed bridge and independent failure-domain evidence are separately approved.

## 4. Non-authorization

This review authorizes continued reference design only. It does not authorize a schema migration, runtime integration, production database/provider, witness bridge, deployment, legal formation, workforce assignment, permission grant, spending or TIA activation. Owner approval remains required for production schema/rollout.

This is internal adversarial review, not independent assurance or certification.
