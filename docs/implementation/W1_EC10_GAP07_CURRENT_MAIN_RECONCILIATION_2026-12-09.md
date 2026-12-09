# W1 EC-10 / GAP-07 — Group Tool Witness and Cross-Store Completeness Current-Main Reconciliation

**Date:** 2026-12-09  
**Status:** Bounded source revalidation only — EC-10 and GAP-07 remain OPEN / NOT ACCEPTED  
**Baseline:** `main` at `c61f4a33bf87d1da6dbd0d8a2e74c41400114484` (post-PR #1220)  
**Related:** Issue #521; DEC-W1-001; D05-W1-EC10-001; W1 D02; W1 A7; GAP-06 through GAP-10; EC-11 recovery; Architecture/Security

## 1. Determination

The current repository contains a meaningful Group Tool append-witness reference path, a separate signed witness-history proof reader, and a separate anchor protocol. These do not yet compose into an independently administered production witness/history service, nor do they establish a Foundation-to-witness bridge or cross-store completeness.

The current evidence supports only bounded reference conformance and source-contract observations. It does not support W1 acceptance, production durability, independent failure-domain claims, complete Foundation history, or operational reconciliation.

## 2. Current-main source observations

| Source | Blob SHA on inspected main | Verified contract/boundary |
|---|---|---|
| `src/group_operating_systems/tools/audit_witness.py` | `7a753cd0be1c9bff63be9b239bf675058e76fde9` | `AuditAppendWitnessStore` exposes `read_intent`, `read_head`, `prepare_intent`, `finalize_intent`, and `list_prepared`; no authenticated complete committed-history enumeration or cryptographic receipt-verification method appears in this append Protocol. |
| `src/group_operating_systems/tools/audit_witness_history.py` | `343a11794b87f92730f6dc4cef4581a22dac8c11` | Separate `AuditWitnessHistoryReader` reads a manifest, trusted checkpoint and manifest-pinned pages; `load_and_verify_history` applies bounded page loading and proof verification. This is a separate read-only port, not an integrated append-store capability. |
| `src/group_operating_systems/tools/audit_anchor.py` | `45b1bb938e08f8e0c5807040e40a8e6f217630ef` | `AuditAnchorStore` provides latest-anchor read and compare-and-set. The Protocol requires an independent store outside the audit DB, but no concrete production adapter or independent custody is established by the Protocol. |
| `src/group_operating_systems/tools/foundation_context.py` | `20578eee0258ccf710c76e9a2d5d8a89b7d786af` | Factory accepts caller-supplied `witness_store` and `audit_connection`; it composes the broker but does not select, provision or prove a production witness/anchor provider. |
| `src/group_foundation/repository.py` | `af4ec7413a4a4f634fe77f022322256adea49528` | Foundation `append_audit(event) -> None`; `list_audit_events` filters by correlation ID, resource type and resource ID only. |
| `src/group_foundation/sqlite_repository.py` | `2f162280d7d5aad8142144e84b4416258752330c` | SQLite append inserts the event then updates the in-memory read model; list query orders by `occurred_at, rowid`. No stable cross-page snapshot/completeness boundary is exposed. SQLite remains a reference adapter, not production durability evidence. |

## 3. Evidence layers that must remain separate

1. Source outbox event and its local pending/delivered acknowledgement.
2. Foundation `AuditEvent` append and any exact-event confirmation.
3. Group Tool `PreparedGroupToolAuditEvent` and local hash-chain/outbox.
4. Witness PREPARED/COMMITTED intent and receipt.
5. Signed witness-history manifest, pages, trusted checkpoint and final receipt.
6. Independent chain anchor and its monotonic compare-and-set state.
7. EC-11 recovery package/source and restore assessment.

A source relay that appends to Foundation and acknowledges after an exact read-back does not prove witness inclusion. A Group Tool witness receipt does not prove every Foundation event is represented. A chain anchor does not provide complete event-history enumeration. A valid signed history package proves only the claims covered by its verified manifest/pages/checkpoint and trusted source assumptions; it does not by itself prove independent physical durability, retention or administration.

No policy inference is made that every Foundation event must enter the Group Tool witness stream. D05 class boundaries and exact producer/action coverage remain controlling; the exact schedule is not made exhaustive by this review.

## 4. GAP-07 — read-only reconciliation and completeness boundary

The approved responsibility contract makes any first reconciliation capability observational only. It may compare source outbox, Foundation audit and witness evidence only within an approved scope and only where each source exposes an authenticated completeness boundary.

A future report must be scoped by named source, approved event class, exact Group/Company/Business scope and declared retained time/sequence range. It must use stable source identity, immutable content digest, deterministic ordering and a trusted source watermark/high-water boundary. It must not acknowledge, mutate, repair, synthesize, delete, advance checkpoints, replay or release append.

The state semantics remain:

- **CONFIRMED_GAP:** only when complete, snapshot-pinned enumeration and trusted high-water evidence prove absence.
- **UNKNOWN / NOT_PROVABLE:** incomplete pagination, missing snapshot/high-water, retention/query gap, unavailable source, stale/inconsistent watermark, permission denial, ambiguous identity or contradictory evidence.
- **CONFLICT / QUARANTINE:** immutable identity/content or scope conflict that cannot safely be reconciled automatically.
- **CONSISTENT:** only when the complete applicable evidence set has been verified.

Current Foundation listing cannot support these completeness claims. Its filters and deterministic row ordering do not establish a pinned snapshot, stable cursor, high-water mark, expected count or terminal-range proof. Therefore a missing row from a current filtered query cannot be labelled a confirmed gap.

## 5. Remaining decisions and gates

- D05: exact producer/action/control-objective schedule under EC-01–EC-12 boundaries; no inferred witness eligibility.
- D02: provider-neutral event identity, source-to-Foundation and Foundation-to-witness correlation, source-specific completeness and verifier integration contracts.
- D01: UNKNOWN, quarantine, incident and operator handoff lifecycle; no replay/restore permission implied.
- D04: records lifecycle advice; no retention period or deletion rule inferred.
- Architecture/Security: trust bootstrap, independent administration/failure domains, authenticated history source and reconciliation threat model.
- AD-040: independent assurance remains separate from authors, implementers and operators.
- EC-11: recovery-source proof remains distinct; no restore or append-unblock authorization.

## 6. Non-authorization

This review does not implement or authorize a Foundation bridge, reconciler, history API, cursor/pagination/schema, new permission, provider, KMS/HSM, signing key, key custody, retention policy, scheduler, alerting service, replay, restore, append release, deployment or production activation. It does not run application tests or claim local test execution.

W1/#521 remains OPEN / BLOCKING W2. GAP-06, GAP-07, EC-10, EC-11 and the D01/D02/D04/Architecture/Security gates remain separate and open. W0 remains ACTIVE / NOT CLOSED; W2–W7 remain NOT ACCEPTED; production readiness is NOT PROVEN.
