# W1 D02 delegated disposition — SQLite begin ambiguity

**Date:** 2026-12-12  
**Authority:** Owner's explicit instruction in this project conversation authorizing temporary decision-surrogate operation for unstaffed department-agent functions, within TIA-DEC-2026-12-10-01.  
**Capacity:** temporary D02 and Architecture/Security functional surrogate for this bounded reference-adapter decision; implementation executed in the TIA technical/programming role. This is not independent institutional assurance.  
**Scope:** SQLite local/reference Foundation audit adapter only. No production adapter, producer migration, D02 group-wide acceptance, PostgreSQL conformance, production wiring, provider activation or phase transition.

## Dispositions

| D02 item | Disposition | Decision |
|---|---|---|
| R1 — source-specific identity/preimage | DEFER | No generic identity derivation is approved. Each producer family must prove stable source transition identity, namespace ownership, persistence before append, and retry/restart reuse. |
| R2 — immutable fields/classification/bounds | DEFER beyond bounded EC-08 | V1 canonical equality remains technical only. No new group-wide allowlist, classification, length/byte/timestamp bounds or free-form data policy is inferred. |
| R3 — transaction-owner binding | DEFER | A caller-supplied string is not ownership proof. Do not claim cross-process or arbitrary-caller transaction ownership. Requires authenticated owner/connection lifecycle contract. |
| R4 — begin/commit ambiguity | ACCEPT-WITH-BOUNDS | For SQLite reference adapter, failure to begin a standalone append transaction returns UNKNOWN, never REJECTED. A failed BEGIN only proves this attempt did not start; it does not prove an earlier same-identity append did not commit. Resolution requires later exact read-back. |
| R5 — staged receipt restart recovery | DEFER | Depends on R3 owner binding and a durable/authenticated transaction outcome. Process-local staged map remains a limitation; no restart-safe claim. |
| R6 — conflict preservation | DEFER | FOUND_CONFLICT remains distinguishable through read_exact, but staged resolution currently maps it to REJECTED. Do not treat this as ordinary rollback or claim conflict-preserving receipt semantics until the result contract is changed and callers must handle quarantine. |
| R7 — exact absence proof | ACCEPT-WITH-BOUNDS | SQLite read_exact may report NOT_FOUND_COMPLETE only through its local BEGIN IMMEDIATE serialization and exact primary-key lookup. Any SQLite begin/read failure remains UNKNOWN. This decision does not authorize remote/replicated adapters to inherit the guarantee. |
| R8 — producer/source-to-sink census | DEFER | Requires exact D05 action/actor/scope/source mapping for each producer. No producer is promoted to CONFORMANT by adapter changes. |

## Runtime increment

The SQLite adapter now isolates transaction begin behind `_begin()` for deterministic fault injection. A `sqlite3.Error` from BEGIN IMMEDIATE returns an UNKNOWN receipt instead of REJECTED. Two tests cover (a) a durable exact event already present when a later BEGIN fails, and (b) no exact event present but no proof available at the failed begin boundary. In both cases the append receipt is UNKNOWN; a subsequent authoritative read_exact may separately resolve FOUND_MATCH or NOT_FOUND_COMPLETE.

This change does not auto-retry append, does not claim the event is absent, does not change caller-owned transaction handling, and does not change the envelope, schema, API or producer identity.

## Validation and gates

Exact-head CI must pass before merge. No test pass is claimed here.

- Foundation SQLite adapter remains LOCAL / REFERENCE ONLY.
- In-memory adapter remains a conformance double only.
- D02 R1–R8 are not globally closed; only bounded R4/R7 SQLite semantics are accepted here.
- W0 ACTIVE / NOT CLOSED; W1 / Issue #521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.
- No production readiness, independent Architecture/Security assurance, producer conformance or W1 acceptance is claimed.