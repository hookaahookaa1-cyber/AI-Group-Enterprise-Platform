# ARCHSEC-W1-EC02-003 — Internal challenge of atomic staged authorization audit receipts

**Date:** 2026-12-13  
**Status:** REVIEWED-WITH-CONDITIONS — internal challenge only  
**Related:** D02-W1-EC02-004; D01-W1-EC02-003; the bounded staged-receipt implementation.

Conditions:
1. STAGED may be accepted only from `PostgreSQLFoundationWorkforceRepository and PostgreSQLFoundationScopedAuthorizationStore` with an explicit `audit_append_staged_is_atomic` contract and a non-empty transaction reference.
2. The event and protected operation must share the exact same PostgreSQL connection and outer UoW.
3. The receipt must bind the exact event ID, canonical immutable-content SHA-256, schema and closed result code.
4. Only allowed paths may accept STAGED. Denial/not-found paths must preserve the primary denial and must not claim the staged event is durable.
5. A caller-owned transaction on any other repository remains UNKNOWN; InMemory/SQLite/standalone audit-store adapters may not claim STAGED.
6. Outer rollback must roll back both the protected operation and staged event. Commit must commit both.
7. No nested helper commit/rollback and no automatic retry/new-ID replay.
8. Add tests for UoW commit, UoW rollback, exact event confirmation, conflict, malformed receipt and denial preservation.

This is not independent certification. It does not close denied-event durable visibility, restart recovery, D05 UNKNOWN rows or global D02.


## Additional implementation challenge — caller opt-in is mandatory

The merged implementation initially accepted STAGED on every allowed authorization call using either marked PostgreSQL wrapper. The follow-up correction makes this an explicit call-site capability: `allow_staged=False` by default; only a caller that passes `allow_staged=True` and receives the dedicated `append_audit_once_staged` method from an approved wrapper can accept STAGED. Ordinary calls continue to use `append_audit_once` and remain UNKNOWN inside caller-owned transactions. TIAApplication and injected Protocol callers do not opt in. The code therefore does not infer that a TIA database operation is atomic with a Foundation transaction merely because the Foundation repository happens to share a process.
