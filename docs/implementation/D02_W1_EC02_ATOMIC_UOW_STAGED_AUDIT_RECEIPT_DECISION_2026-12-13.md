# D02-W1-EC02-004 — Atomic Unit-of-Work staged receipt for authorization allow paths

**Date:** 2026-12-13  
**Status:** ACCEPT-WITH-BOUNDS — PostgreSQL Foundation Workforce UoW only  
**Amends:** D02-W1-EC02-003  
**Related:** D01-W1-EC02-003; ARCHSEC-W1-EC02-003; the bounded staged-receipt implementation.

## 1. Decision

D02-W1-EC02-003 is amended to permit one additional receipt status for synchronous authorization allow paths: `STAGED`.

A STAGED receipt is accepted only when all conditions hold:
1. The repository explicitly declares `audit_append_staged_is_atomic is True`.
2. The repository is the `PostgreSQLFoundationWorkforceRepository and PostgreSQLFoundationScopedAuthorizationStore` sharing the same PostgreSQL connection/transaction as the protected write Unit of Work.
3. Receipt schema is `tia.foundation.audit-append.v1`.
4. Exact event ID and canonical immutable-content SHA-256 match.
5. Result code is exactly `STAGED_IN_CALLER_UNIT_OF_WORK`.
6. `transaction_ref` is a non-empty PostgreSQL transaction identifier for the current UoW.
7. The call is an allowed authorization evaluation, and the protected operation remains in the same UoW.

The Workforce and Scoped Authorization adapters check exact event identity within the current transaction and stage the audit event in that same transaction. The outer UoW owns commit/rollback. It does not commit or roll back the caller's transaction.

## 2. Status semantics

- `COMMITTED`: append transaction was independently owned and durably committed.
- `STAGED`: event is present/staged in the explicitly atomic caller-owned Foundation Workforce UoW; it is not durable until that UoW commits.
- `UNKNOWN`: caller transaction is active but the adapter cannot prove atomic UoW staging, lookup/append is unavailable, or the transaction is aborted.
- `CONFLICT`: same event ID with different immutable content.
- `REJECTED`: deterministic pre-write validation rejection.

Only the two explicitly marked PostgreSQL Foundation wrappers may issue STAGED: `PostgreSQLFoundationWorkforceRepository` and `PostgreSQLFoundationScopedAuthorizationStore`. The direct audit store, InMemory and SQLite adapters may not issue STAGED. InMemory, SQLite and standalone PostgreSQL audit-store adapters do not issue STAGED. A generic caller-owned transaction remains UNKNOWN.

## 3. Denial-path restriction

STAGED is **not** accepted for denial/not-found branches. Those branches preserve the original denial/not-found outcome and attempt only a fixed payload-free diagnostic. If the outer UoW rolls back because the denial propagates, the staged denial event rolls back too; this remains a durable D01 audit-visibility gap and is not represented as confirmed delivery.

## 4. Limits

This amendment does not add restart retry, durable source outbox, independent witness, backup/restore proof or cross-process recovery. It does not extend to FND-030/031 grant/revoke or other mutating producers. Global D02 R1/R2/R3/R5 remains open outside this bounded synchronous authorization/UoW slice.


## Implementation guard — explicit staged opt-in

The public authorization entry points expose `allow_staged=False` by default. The receipt verifier invokes the optional `append_audit_once_staged` capability only when the call site explicitly passes `allow_staged=True` and the repository advertises the approved atomic-UoW capability. The ordinary `append_audit_once` path remains UNKNOWN inside a caller-owned transaction. TIAApplication and other injected Protocol callers do not pass the opt-in and therefore remain COMMITTED-only / fail-closed. This prevents a shared PostgreSQL adapter from silently widening the decision to unrelated cross-store operations.
