# D01-W1-EC02-003 — Denial preservation and atomic UoW staged authorization audit

**Date:** 2026-12-13  
**Status:** ACCEPT-WITH-BOUNDS — interim synchronous authorization posture  
**Related:** D02-W1-EC02-004; D01-W1-EC02-002; FND-003–011; FND-028–029.

For authorization evaluations inside the explicitly composed PostgreSQL Foundation Workforce or Scoped Authorization UoW:
- An allowed result may accept a STAGED receipt only when the repository explicitly attests that the audit event and protected write share the same transaction, the receipt binds exact event ID/content fingerprint, and the transaction reference is present. The protected operation must remain in that UoW.
- If the UoW commits, the protected operation and audit event commit together. If it rolls back, neither becomes durable.
- A denial/not-found result does not accept STAGED. The primary denial/not-found is preserved; a fixed payload-free diagnostic is attempted. If the UoW rolls back, the denial audit may be absent; durable visibility remains OPEN.
- Generic caller-owned transactions and non-atomic adapters return UNKNOWN and fail closed for allowed results.
- No automatic retry, new-ID replay, durable quarantine or incident ticket is added.

This is not full D01 acceptance. Durable denied-event gap detection and reconciliation remain OPEN.
