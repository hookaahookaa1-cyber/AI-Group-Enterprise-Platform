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


## Amendment — staged allowed-path audit within atomic Workforce UoW (13 December 2026)

D01-W1-EC02-003 permits an allowed authorization evaluation to use the bounded STAGED receipt only when audit and protected write share the exact PostgreSQL Foundation Workforce UoW. Commit/rollback applies to both. Denied/not-found branches do not accept STAGED; the primary denial is preserved and the denial-event durable visibility gap remains OPEN.
