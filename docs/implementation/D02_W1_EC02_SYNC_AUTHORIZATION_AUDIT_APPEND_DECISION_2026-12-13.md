# D02-W1-EC02-003 — Synchronous authorization-evaluation audit append contract

**Date:** 2026-12-13  
**Status:** ACCEPT-WITH-BOUNDS — FND-003–011 and FND-028–029 synchronous evaluation only  
**Related:** D04-W1-EC02-002; D02-W1-EC02-001; FND-003–011; FND-028–029; ARCHSEC-W1-EC02-002.

## 1. Decision

For synchronous, read-only authorization evaluations, use the Foundation typed `append_audit_once` contract and require a matching COMMITTED receipt before any authorization result is allowed to proceed.

The receipt must be the current `tia.foundation.audit-append.v1` schema and bind:
- exact opaque event ID;
- SHA-256 of canonical immutable AuditEvent content;
- one of the finite accepted append result codes;
- status COMMITTED.

The adapter owns the append transaction. It must not commit or roll back a caller-owned transaction. It performs exact unique-index event lookup and only reports COMMITTED for a new durable append or an exact existing immutable event.

## 2. Source-specific behavior

### FND-003–011 — AccessController
- Validate permission input under D04 before any authorization event.
- Preserve exact validated permission as action and exact actor/resource/scope fields.
- Authorization event IDs are opaque UUID references; no actor, permission or Business identifier is interpolated.
- Denial/not-found branches preserve their original AccessDeniedError or RecordNotFoundError even if the audit append is not confirmed. The fixed payload-free diagnostic remains best-effort and does not claim durable incident delivery.
- The allowed FND-011 branch requires a matching COMMITTED receipt. Any REJECTED, UNKNOWN, CONFLICT, malformed receipt or active caller-owned transaction raises `AuditAppendNotConfirmedError`; no protected operation is authorized.

### FND-028–029 — ScopedAccessMixin
- Validate permission input under D04 before snapshot evaluation or audit construction.
- Preserve typed Scope and exact actor/resource/scope tuple.
- Denial/not-found branches preserve the original denial/not-found result if audit append is not confirmed; only a fixed payload-free diagnostic is attempted.
- The allowed FND-029 branch requires a matching COMMITTED receipt; otherwise it raises `AuditAppendNotConfirmedError` and does not authorize the protected operation.

## 3. Retry and restart semantics

Each AuditEvent represents one authorization evaluation and receives one opaque event ID before append. The same event object and ID are passed to `append_audit_once`; the adapter may perform exact same-ID confirmation after append/commit uncertainty.

The application layer does not retry with a new event ID, does not automatically retry the evaluation, and does not replay an authorization decision after restart. A later caller invocation is a new evaluation with a new event ID, not a retry of the earlier event.

This is not a durable source outbox. It does not prove delivery if the process dies before append, preserve a retry identity across caller retries/restarts, or provide a durable quarantine row for denied-event append failures.

## 4. D01 operational boundary

- For an allowed authorization result, any unconfirmed audit append fails closed: no protected operation may proceed.
- For a denied/not-found result, the original denial/not-found is preserved; an unconfirmed audit append does not reverse or soften the denial.
- No automatic retry, new-ID replay, durable quarantine, incident ticket, or external notification is added for these synchronous evaluation events.
- Durable visibility and remediation of denied-event audit gaps remain an open D01 operational requirement. The fixed log diagnostic is not a substitute for durable incident evidence.

## 5. Non-claims

This decision does not accept FND-030/031 scoped grant/revoke append semantics; does not close global D02 R1/R2/R3/R5; does not establish cross-producer conformance, independent witness durability, restart recovery, production composition, active permission catalogue membership, or D05 row eligibility.

FND-003–011 and FND-028–029 remain D05 UNKNOWN / NOT_PROVABLE until exact caller, catalogue, actor/scope and composition evidence is complete. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.



## Amendment — atomic PostgreSQL Workforce UoW staged receipt (13 December 2026)

D02-W1-EC02-004 amends the allowed-path receipt rule: `STAGED` may be accepted only from the explicitly marked `PostgreSQLFoundationWorkforceRepository` or `PostgreSQLFoundationScopedAuthorizationStore` when the audit event and protected operation share the exact PostgreSQL connection and outer transaction. The receipt must bind the exact event ID, canonical immutable-content SHA-256, schema, result code `STAGED_IN_CALLER_UNIT_OF_WORK` and non-empty current transaction reference. The outer UoW alone owns commit/rollback. Direct `PostgreSQLFoundationAuditStore`, InMemory, SQLite and generic caller-owned transactions remain UNKNOWN for staged append. Only allowed evaluation paths accept STAGED; denial/not-found paths preserve the primary outcome and do not claim staged durability. This is a source-specific bounded amendment, not global D02 acceptance.


## Follow-up amendment — explicit caller opt-in required

The bounded STAGED disposition is not enabled by repository type alone. `AccessController.require` and `ScopedAccessMixin.require_scope` default `allow_staged=False`; the verifier calls `append_audit_once_staged` only for a call site that explicitly opts in and whose repository is one of the two approved same-connection PostgreSQL wrappers. The normal append port remains UNKNOWN in a caller-owned transaction. TIA and other injected Protocol call sites do not opt in until their protected operation is proven to share the same Foundation UoW. This is a fail-closed restriction on D02-W1-EC02-004, not a widening of it.
