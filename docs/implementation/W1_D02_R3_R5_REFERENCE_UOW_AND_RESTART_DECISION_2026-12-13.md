# W1 D02 — R3 transaction-owner composition and R5 staged-receipt recovery

**Date:** 2026-12-13  
**Authority:** Owner-delegated D02 / Architecture-Security internal decision-surrogate under DEC-AUTH-001/002 and TIA-DEC-2026-12-10-01  
**Status:** ACCEPT-WITH-BOUNDS for the SQLite reference adapter; global D02 remains NOT CROSS-DOMAIN ACCEPTED  
**Baseline:** `main` at `0ff0856c16bd79d6d093c031b2e135db14d82090`  
**Related:** Issue #521; PR #1411, #1412, #1436, #1440; `W1_D02_OWNER_LED_CURRENT_MAIN_REVIEW_2026-12-10.md`

## 1. Decision scope

This decision reclassifies two previously open semantic questions against current-main code and named tests. It is limited to the in-memory conformance double and the local SQLite reference adapter composed through `SQLiteRepositoryUnitOfWorkFactory`.

It is not an independent Architecture/Security assurance review, a production-adapter acceptance, a Group-wide D02 acceptance, or an Owner phase-gate acceptance.

## 2. R3 — transaction-owner binding and caller-UoW composition

**Disposition: ACCEPT-WITH-BOUNDS for the SQLite reference composition.**

Current evidence:
- `SQLiteRepositoryUnitOfWorkFactory` rejects an already-active caller transaction before opening a new outer unit.
- The factory validates that every registered repository exposes the exact same `sqlite3.Connection` object.
- The yielded repository-only UoW exposes a unique opaque `transaction_ref`, an ACTIVE/final outcome, and named registered repositories; it does not expose the raw connection through the UoW view.
- `SQLiteFoundationAuditAppendAdapter` exposes its exact connection for the factory composition check.
- `FoundationAuditUnitOfWorkIntegrationTests` registers the audit adapter (and, in the registry integration class, the registry repository) in the same UoW. The tests obtain the adapter through `uow.repository("foundation_audit")`, append with `uow.transaction_ref`, and resolve only after the outer owner reports its final outcome.
- Named tests cover successful outer commit, definite outer rollback, lost outer commit acknowledgement followed by exact read-back, and rejection of a staged receipt resolved against a different locally observed transaction reference.

**Bounded rule:** for this SQLite reference adapter, a caller-owned staged append is within the accepted composition only when the adapter is registered in the same `SQLiteRepositoryUnitOfWorkFactory`, the factory verifies exact connection identity, the caller uses the registered adapter obtained from that UoW, and the supplied reference is the `transaction_ref` issued by that exact active UoW.

The reference is an opaque correlation token, not a cryptographic ownership credential. This acceptance relies on trusted in-process composition and does not make an arbitrary caller-supplied string an authorization proof. It does not transfer to another adapter or database topology.

## 3. R5 — staged receipt recovery after adapter recreation

**Disposition: ACCEPT-WITH-BOUNDS for adapter/connection recreation with an externally retained receipt and owner outcome.**

PR #1436's exact-head tests establish:
- a transaction-bound UNKNOWN receipt retains its transaction reference and immutable event identity after an append error inside the caller-owned transaction;
- a serialized unresolved receipt can be reconstructed after the original adapter/connection is closed;
- a new adapter instance can use the reconstructed immutable envelope and authoritative exact-event lookup to resolve a receipt when the outer owner supplies the transaction outcome;
- an unresolved lookup remains UNKNOWN and keeps the transaction reference; no COMMITTED result is inferred from a digest, cache or unresolved transaction.

The test `test_staged_receipt_resolves_after_adapter_restart` proves adapter/connection recreation in the same test process. It does **not** prove operating-system process death, durable persistence of the outer owner's receipt/outcome, or independent recovery-store durability.

**Bounded rule:** the reference adapter may reconcile after adapter recreation only when the outer transaction owner supplies the original serialized receipt and a trustworthy final outcome from its own lifecycle. The adapter must still perform exact immutable-content read-back. If the owner outcome or authoritative read is uncertain, the result remains UNKNOWN.

## 4. Crosswalk with the other D02 dispositions

| Semantic | Current disposition | Limit |
|---|---|---|
| R1 — stable source identity/preimage | OPEN | Must be proved per producer/source family; no universal ID derivation is inferred. |
| R2 — immutable fields, classification, bounds and canonicalization | OPEN beyond bounded EC-08 / source-specific decisions | No Group-wide D04 field allowlist or producer migration is accepted. |
| R3 — transaction owner | ACCEPT-WITH-BOUNDS | Same-process SQLite UoW composition only; not cryptographic proof or production adapter acceptance. |
| R4 — begin/commit ambiguity | ACCEPT-WITH-BOUNDS | Local SQLite semantics only; begin failure without absence proof remains UNKNOWN. |
| R5 — staged receipt recovery | ACCEPT-WITH-BOUNDS | Adapter/connection recreation with externally retained receipt/outcome; no OS process-kill or independent durability claim. |
| R6 — conflict preservation | ACCEPT-WITH-BOUNDS | In-memory/SQLite reference adapters only; CONFLICT remains distinct and is not retry permission. |
| R7 — exact absence | ACCEPT-WITH-BOUNDS | SQLite local serialized exact-key lookup only; remote/replicated adapters need their own completeness proof. |
| R8 — producer/source-to-sink population | OPEN | D05 census and exact caller, actor, scope, policy, sink and lifecycle evidence remain incomplete. |

## 5. Consequences and remaining blockers

1. The old Owner-led review's generic R3/R5 blocker statements are superseded only within the bounded SQLite composition and adapter-recreation scope above.
2. The `FoundationAuditAppendPort` SQLite adapter still uses its own `foundation_audit_contract_events` table. It is not a drop-in adapter for FND-074's authoritative `audit_events` table.
3. FND-074 still requires durable source-owned intent, one timestamp and stable IDs, outermost provisioning transaction ownership, same-table append and all-record exact reconciliation. Its design decisions authorize no schema/runtime change.
4. D02 R1/R2/R8 remain open. The latest D05 reconciliation still has 11 UNKNOWN/NOT_PROVABLE rows and unproven external/public callers and exact source-to-sink composition.
5. D01 denied-event visibility/quarantine/recovery, D04 general records policy, D05 producer dispositions and AD-040 assurance evidence remain separate requirements.
6. W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.

## 6. Non-authorization

No producer migration, legacy audit replacement, source-owned intent schema, FND-074 runtime integration, witness bridge, production database/provider, credential/key activation, permission expansion, paid usage, external communication, deployment, TIA production integration, or phase transition is authorized by this bounded decision.

**Decision state:** ACCEPT-WITH-BOUNDS for R3/R5 only within the stated SQLite reference behaviors. Global D02 and W1 remain open.
