# W1 D02 delegated disposition — SQLite audit identity conflict preservation

**Date:** 2026-12-12  
**Authority:** Owner instruction in this project conversation authorizing temporary decision-surrogate operation for unstaffed department-agent functions, within TIA-DEC-2026-12-10-01 and DEC-AUTH-002.  
**Capacity:** temporary D02 and Architecture/Security functional surrogate for this bounded reference-adapter decision; implementation executed in the TIA Technical & Programming Lead role. This is an internal challenge, not independent assurance.  
**Scope:** additive result semantics for the Foundation audit append contract and the in-memory/SQLite reference adapters only. No production adapter, producer migration, D02 group-wide acceptance, PostgreSQL conformance, production wiring, provider activation or phase transition.

## Disposition

**R6 — ACCEPT-WITH-BOUNDS (reference adapters only).**

An exact identity collision with different immutable event content is an integrity conflict, not an ordinary rejected append.

- Add `AppendDisposition.CONFLICT` as a distinct receipt outcome.
- The in-memory conformance double and SQLite local/reference adapter return CONFLICT when an existing `(source_system, source_event_id)` identity has different canonical immutable content.
- SQLite staged receipt resolution maps `FOUND_CONFLICT` to CONFLICT and preserves the distinction through the receipt boundary.
- `REJECTED` remains reserved for a proven non-commit/rollback outcome, including authoritative exact absence after a transaction owner reports rollback.
- `CONFLICT` is terminal for the attempted identity: callers must stop automatic retry, must not overwrite or delete the existing event, and must surface the conflict for controlled investigation/quarantine. It is not permission to resolve or replace the stored event.
- `CONFLICT` is a receipt/result disposition, not a valid `transaction_outcome`; outer transaction outcomes remain COMMITTED, REJECTED or UNKNOWN.

## Operational and data boundaries

- This increment does not create a quarantine store, incident queue, notification channel or automatic remediation. Those remain separately governed D01/W1 work.
- No new event fields, producer identity derivation, action/resource/actor/scope tuple, classification, retention rule or source-to-sink mapping is introduced.
- No raw payload, secret or provider data is added to the receipt.
- SQLite remains local/reference-only. No production durability or remote/replicated exact-read guarantee is inferred.
- The in-memory adapter remains a deterministic conformance double, not durable storage.

## Implementation and validation

The implementation adds the CONFLICT enum member, returns it for same-identity/different-content appends in both reference adapters, and preserves it when staged exact read-back returns FOUND_CONFLICT. Tests cover direct conflicts in both adapters and a staged rollback followed by a conflicting durable event, proving the receipt reports CONFLICT while the existing record remains unchanged.

Exact-head focused and enterprise CI must pass before merge. No test pass is claimed by this decision record.

## Remaining gates

- R1/R2/R3/R5/R8 remain OPEN/DEFERRED.
- R4/R7 remain accepted only within the bounded SQLite semantics recorded in the separate begin-ambiguity decision.
- D02 is not cross-domain accepted; D01 operational quarantine workflow, D04 records policy, D05 producer/source mapping and independent Architecture/Security assurance remain separate gates.
- W0 ACTIVE / NOT CLOSED; W1 / Issue #521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.
- No producer migration, W2 start, production wiring, provider activation, paid use, external outreach, deployment or phase transition is authorized or claimed.
