# D01-W1-EC02-002 — Interim operational disposition for synchronous authorization audit uncertainty

**Date:** 2026-12-13  
**Status:** ACCEPT-WITH-BOUNDS — fail-closed interim posture; durable gap remains open  
**Related:** D02-W1-EC02-003; FND-003–011; FND-028–029.

For synchronous read-only authorization evaluations:
- An allowed result may proceed only after a typed COMMITTED Foundation append receipt bound to the exact event ID and immutable content.
- If allowed-event append is REJECTED, UNKNOWN, CONFLICT, malformed or blocked by a caller-owned transaction, the application raises a fixed `AuditAppendNotConfirmedError`; it does not authorize the protected operation.
- A denial or not-found result remains the primary public result if its audit append is not confirmed. A fixed payload-free diagnostic is attempted; logger failure must not replace the denial.
- No automatic retry, new-ID replay, or decision replay is permitted. A later request is a new authorization evaluation.
- No durable quarantine/outbox or incident record is added for these synchronous evaluation events.

This is an interim safety posture, not full D01 acceptance. Durable visibility, reconciliation and incident handling for denied-event audit gaps remain OPEN. It does not apply to mutating producers or outbox-backed audit relays, which require their own durable hold/quarantine semantics.



## Amendment — allowed-path staged receipt in the atomic PostgreSQL authorization UoW (13 December 2026)

D01-W1-EC02-003 permits an allowed synchronous authorization evaluation to accept a `STAGED` receipt only from the explicitly marked PostgreSQL Foundation Workforce or Scoped Authorization adapter when the protected operation uses the same connection and outer transaction. The protected operation and audit event commit or roll back together. Denial/not-found paths do not accept STAGED; the primary denial/not-found remains in force, and durable visibility of a denial event remains OPEN if the caller transaction rolls back. No automatic retry, new-ID replay, durable quarantine or incident delivery is added.


## Follow-up amendment — explicit opt-in and TIA fail-closed boundary

The public `require` / `require_scope` entry points now default to `allow_staged=False`. The dedicated staged append capability is invoked only by an explicitly opted-in call site with proven same-connection protected-write atomicity. Denial/not-found and TIAApplication injected Protocol calls do not opt in. TIA therefore continues to require a COMMITTED receipt; the mere presence of a PostgreSQL Foundation adapter does not establish atomicity with a separate TIA repository. Denial-event durable visibility remains OPEN.
