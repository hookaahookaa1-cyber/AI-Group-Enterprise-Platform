# W1 D02 — Owner-Led Current-Main Architecture/Security Challenge

**Date:** 2026-12-10  
**Review baseline:** `main` at `80b263698b65fcad6a8b5b772f72cc8673dc65eb`  
**Inputs:** consolidated D02 proposal (PR #1286); SQLite reference-adapter review (PR #1288); current `audit_contract.py`, `audit_adapters.py`, and legacy `repository.py`  
**Review type:** Owner-led internal technical challenge; not independent Architecture/Security assurance  
**Disposition:** D02 remains NOT CROSS-DOMAIN ACCEPTED. No runtime correction, producer migration, schema/API change, provider selection or production use is authorized.

## 1. Executive disposition

The additive V1 contract core is a useful typed boundary, and the reference adapters implement meaningful identity, equality, transaction and exact-read behavior. However, the current-main implementation and the merged adapter review do not establish the complete Group-wide D02 semantics proposed in PR #1286.

This review records **no cross-domain acceptance**. The open items below are contract-level blockers or explicit proof obligations. They must be resolved through the applicable D02/D04/D05/D01 and Architecture/Security decision process before a bounded adapter correction is treated as authorized implementation work.

## 2. Review of the eight required semantic areas

| Semantic | Current evidence | Review disposition | Required closure evidence |
|---|---|---|---|
| Identity source and preimage boundary | V1 identity is the pair `(source_system, source_event_id)`; the envelope does not define how a producer obtains a durable source transition ID. PR #1286 prefers a deterministic source-namespaced transition identity or a durably persisted opaque ID. | **OPEN — source-specific proof required.** The tuple is a namespace boundary, not proof that the ID is stable across retry/restart or that its preimage is appropriate. | For every accepted source family, document the authoritative transition ID, namespace ownership, persistence point before first append, retry/restart reuse, and versioned derivation/preimage where derivation is used. No universal hash or derivation is inferred. |
| Immutable field set and versioning | V1 canonical serialization includes schema version, source identity, producer event, policy reference, actor, scope, resource, outcome, occurrence time, correlation and ordered provenance references. Required strings are checked for non-empty values; schema version is fixed at 1. | **PARTIAL — technical equality only.** Full canonical equality exists, but the Group-wide D04 field allowlist, classification, identifier grammar/length/byte bounds, timestamp grammar and records policy are not established. | D04 approval of field purpose/classification and event-class allowlists; explicit canonicalization and bounds; versioning/compatibility rules; tests proving prohibited payloads and free-form data are excluded. |
| Transaction ownership | Port documentation distinguishes standalone adapter-owned transactions from caller-owned transactions. SQLite requires a non-empty caller-supplied string when joining an active transaction and exposes its connection for composition checks. | **OPEN — composition convention is not ownership proof.** A string is not intrinsically bound to a UoW owner or transaction ID. | Define an authenticated owner/connection binding and lifecycle; prove the caller and adapter participate in the same transaction; prevent unrelated callers from reusing or asserting a transaction reference. |
| Begin/commit ambiguity | SQLite standalone `append` returns REJECTED when `BEGIN IMMEDIATE` fails. The code does not first establish exact absence. PR #1288 identifies the mismatch with the proposed meaning of REJECTED. | **BLOCKER — current classification is too strong.** Failure to begin this attempt does not prove an earlier attempt did not commit the same identity. | Return UNKNOWN when begin/availability failure lacks authoritative exact-absence proof; add a fault test where the exact identity already exists durably and a later begin fails. Preserve UNKNOWN until same-identity read-back resolves it. |
| Staged receipt restart recovery | SQLite staged receipt registration lives in process-local `_staged_by_transaction`; `resolve_staged` returns UNKNOWN if that entry is absent. | **BLOCKER / CONTRACT CHOICE REQUIRED.** The current adapter cannot recover a valid staged receipt after adapter/process restart, even if the outer owner has the receipt and the row is durable. | Decide whether the outer owner durably persists an authenticated transaction outcome and receipt, and whether exact identity/content read-back can safely reconcile after restart; otherwise explicitly constrain the contract and do not claim restart-safe staged resolution. |
| Conflict preservation | Exact lookup distinguishes FOUND_CONFLICT. During staged resolution, SQLite converts FOUND_CONFLICT to AppendDisposition.REJECTED. | **BLOCKER — integrity signal is lost.** A generic rejection does not carry the conflict/quarantine distinction required by PR #1286. | Preserve conflict through the resolution API (or require a typed conflict result that cannot be ignored); define quarantine/escalation behavior; test staged and standalone same-identity/different-content cases. |
| Exact absence proof | SQLite read_exact uses BEGIN IMMEDIATE and exact primary-key lookup; active caller transaction and SQLite errors return UNKNOWN. The result type itself carries no snapshot/completeness token or adapter proof. | **PARTIAL — bounded SQLite semantics only.** The enum alone cannot establish complete absence for remote, replicated or partitioned stores. | Specify adapter-specific NOT_FOUND_COMPLETE evidence. Remote adapters must prove authoritative source/partition coverage, snapshot/consistency semantics and behavior under replica lag/unavailability; never inherit SQLite's lock guarantee. |
| Source/stream isolation | PR #1286 keeps Foundation events distinct from Group Tool witness, SecretAccessAuditEvent, TIA source outboxes and other records. V1 source namespace is present. | **PARTIAL — conceptual boundary, not full producer conformance.** No evidence here establishes exhaustive source/action/actor/scope mapping or a production witness bridge. | Complete D05 exact producer/call-site census and source-to-sink mapping. Preserve distinct systems of record and correlation-only relationships unless a separately accepted bridge contract exists. |

## 3. Additional code-level observations

1. **Caller-owned append error path:** when `_insert_or_compare` raises `sqlite3.Error` inside an active caller transaction, SQLite returns an UNKNOWN receipt without `transaction_ref` and without adding the identity to `_staged_by_transaction`. The outer owner therefore cannot resolve that receipt through the normal staged path.
2. **Conflict is not equivalent to absence/rollback:** the current staged resolution maps FOUND_CONFLICT to REJECTED. The separate exact lookup can expose the conflict, but the receipt-resolution result alone cannot.
3. **Reference adapters have intentionally limited authority:** the in-memory adapter is process-local; SQLite is explicitly local/reference-only. Neither is production durability, an independent witness, or hosted database acceptance.
4. **Legacy repository remains a separate interface:** `RegistryRepository.append_audit(AuditEvent) -> None` and filtered `list_audit_events` remain present. The typed V1 port does not itself migrate legacy callers or add bounded cursor/snapshot/high-water completeness to the legacy read path.
5. **No producer conformance follows from type construction:** an envelope can be structurally valid while its actor, scope, policy class, event identity, transaction owner or source provenance remains unproven. Those are source-specific D05/D04 acceptance facts.

## 4. Dependency and decision register

| ID | Required decision/evidence | Owner gate | Current status |
|---|---|---|---|
| R1 | Source-specific stable identity and preimage/persistence proof | D05 + D02 | OPEN |
| R2 | Immutable field allowlist, classification, bounds and canonicalization | D04 + D02 | OPEN beyond the bounded EC-08 decision |
| R3 | Transaction-owner binding and caller-UoW composition proof | D02 + Architecture/Security | OPEN |
| R4 | UNKNOWN semantics for begin/commit ambiguity | D02 + Architecture/Security | OPEN |
| R5 | Restart-safe staged receipt recovery or an explicit narrower contract | D02 + Architecture/Security | OPEN |
| R6 | Conflict-preserving receipt/result and quarantine behavior | D02 + Architecture/Security | OPEN |
| R7 | Adapter-specific authoritative exact-absence proof | D02 + Architecture/Security | OPEN |
| R8 | Exhaustive source/stream and producer-to-sink map | D05 | OPEN |

## 5. Required next sequence

1. Record cross-domain decisions for R1–R8; do not treat this Owner-led challenge as an independent institutional review.
2. Complete D05 producer/call-site coverage and D04 field/records decisions without widening the conditional EC-08 scope.
3. Synchronize D01 UNKNOWN/reconciliation ownership with the actual source-specific transaction and audit acknowledgement contract.
4. Only after the above decisions, prepare a bounded SQLite reference-adapter correction plan and focused conformance tests for R3–R7.
5. Consider producer migration only source family by source family after exact identity, actor, scope, policy, transaction and sink mappings are accepted.

## 6. Non-authorization and phase status

This review is documentation-only. It does not authorize code/test changes, producer migration, runtime wiring, schema/API/permission changes, provider selection, credentials, keys/KMS/HSM, retention/export, external communication, deployment, production activation, spending or phase transition.

**W0 remains ACTIVE / NOT CLOSED. W1 / Issue #521 remains OPEN / BLOCKING W2. W2–W7 remain NOT ACCEPTED.**
