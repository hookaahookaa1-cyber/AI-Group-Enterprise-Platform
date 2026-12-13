# ARCHSEC-W1-EC02-002 — Internal challenge of synchronous authorization audit append semantics

**Date:** 2026-12-13  
**Status:** REVIEWED-WITH-CONDITIONS — internal design challenge only  
**Related:** D02-W1-EC02-003; D01-W1-EC02-002; D04-W1-EC02-002.

Conditions:
1. The Foundation adapter owns the outermost append transaction and returns only the versioned typed receipt.
2. Verify schema, exact event ID, canonical immutable-content fingerprint, finite result code and COMMITTED status before allowing the protected operation.
3. Do not append within a caller-owned active transaction; UNKNOWN/NOT_OWNED blocks the allowed path.
4. Denial and not-found outcomes remain primary even if audit append fails; diagnostics contain only fixed failure codes/type and no raw permission/actor/Business values.
5. No automatic retry or new-ID replay after UNKNOWN. A new caller invocation is a new evaluation.
6. FND-003–011 and FND-028–029 event IDs must remain opaque; permission action must satisfy D04.
7. Keep mutating FND-030/031 out of this disposition.
8. Do not claim durable quarantine or incident delivery for denied-event audit gaps; that remains a D01 operational gap.
9. Add fault tests for append rejection, append-then-error, active caller transaction, exact duplicate, content conflict, malformed receipt, allowed-path fail-closed, and denial preservation under append/logger failure.

This is an internal challenge, not independent certification. It does not close D05 UNKNOWN rows or global D02 R1/R2/R3/R5.
