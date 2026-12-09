# W1 D02 EC-11 — Recovery Proof Current-Main Revalidation

**Date:** 2026-12-09  
**Baseline:** `main` at `58de4a914ad00350592b5c152507fb92192e34d7`  
**Status:** Source revalidation only — D02 technical acceptance NOT GRANTED  
**Policy authority:** D05-W1-EC11-001, APPROVE-WITH-CONDITIONS for the bounded Group Tool recovery-proof family only.

## 1. Executive determination

The stale PR #1067 EC-11 source mapping is broadly aligned with the current implementation, but it must be refreshed against current source and must not be interpreted as a production recovery capability.

Current main contains provider-neutral recovery record/manifest/receipt/checkpoint models, cryptographic verification, a manifest-pinned read-only package loader, and append-blocked write/restore assessments. The accepted source is strictly `PreparedGroupToolAuditEvent`. Current source search identifies the `AuditRecoverySource` Protocol and deterministic test fake, but no concrete independently administered production implementation.

The separate witness-history proof module is now present on main and supplies signed manifest/page/checkpoint verification and a read-only loader. That does **not** close EC-10's runtime witness-store gap: the current `AuditAppendWitnessStore` surface still exposes point reads and unresolved-intent listing rather than authenticated complete committed-history enumeration, and no production witness/anchor adapter is established. Recovery/witness reconciliation must therefore remain blocked unless both verified evidence sources are independently supplied.

Foundation `AuditEvent` and `SecretAccessAuditEvent` recovery coverage remain UNKNOWN / NOT_PROVABLE. No cross-stream bridge, restore, replay, append unblocking, provider, key, trust root or production activation is authorized.

## 2. D05 boundary and source coverage

D05-W1-EC11-001 approves EC-11 as **Recovery, Reconciliation & Evidence-Completeness Proof**, a distinct proof/evidence family rather than a Foundation AuditEvent action family.

Bounded proof family:
- `RecoveryRecord` containing the complete permitted payload-free `PreparedGroupToolAuditEvent` envelope and source/witness provenance.
- Signed `RecoveryManifest` and manifest-pinned recovery pages.
- Signed `RecoveryWriteReceipt` and stable-identity write-outcome resolution.
- Signed monotonic `RecoveryCheckpoint` and separately verified epoch-transition lineage.
- `VerifiedRecovery`, recovery-versus-witness reconciliation, and append-blocked restore assessments/write resolutions.

| Source stream | Current mapping | Disposition |
|---|---|---|
| Group Tool `PreparedGroupToolAuditEvent` | Recovery record, signed manifest/package, write receipt, checkpoint, verifier and reader reference models | Bounded reference proof only; no production recovery source established |
| Foundation `AuditEvent` | No Foundation recovery adapter or complete enumeration mapping established | UNKNOWN / NOT_PROVABLE |
| Secret `SecretAccessAuditEvent` | No Secret recovery adapter or complete enumeration mapping established | UNKNOWN / NOT_PROVABLE |

Do not interpret absence from a Group Tool recovery package as evidence that Foundation or Secret events are missing. These are separate source families and no bridge is approved.

## 3. Current-main source inventory

| Source | Current-main blob SHA | Revalidated fact |
|---|---|---|
| `src/group_operating_systems/tools/audit_recovery_source.py` | `9c01daa5e992e851e6f5f12772bfc099f4840016` | Recovery record, manifest, receipt, checkpoint, trusted checkpoint, package verification, write-outcome resolution and restore assessment reference models; `AuditRecoverySource` remains a Protocol. |
| `src/group_operating_systems/tools/audit_recovery_reader.py` | `98b6960f1c9dec870b89dda2235227cd6a5e7f55` | Read-only manifest-pinned page loader with page/page-count bounds and cryptographic package verification. |
| `src/group_operating_systems/tools/audit_witness_history.py` | `343a11794b87f92730f6dc4cef4581a22dac8c11` | Separate signed witness-history manifest/page/checkpoint verification and read-only history loader. |
| `src/group_operating_systems/tools/audit_witness_proof.py` | `3c8e067be81c9d69d6606555a4cea75e0b8efe2f` | Domain-separated Ed25519 proof helpers for witness and recovery artifacts. |
| `src/group_operating_systems/tools/audit_witness.py` | `7a753cd0be1c9bff63be9b239bf675058e76fde9` | `AuditAppendWitnessStore` Protocol and in-memory test implementation; current port has point reads/head and `list_prepared`, not complete committed-history enumeration. |
| `src/group_operating_systems/tools/audit.py` | `f1c4979277624d51b3f486b5ff0914009285616a` | Immutable payload-free Group Tool event envelope and SQLite reference append/hash-chain behavior. |
| `src/group_operating_systems/tools/audit_anchor.py` | `45b1bb938e08f8e0c5807040e40a8e6f217630ef` | `AuditAnchorStore` remains a Protocol for independently controlled anchor persistence. |
| `tests/test_group_tool_audit_recovery_source.py` | `2298e2429a22ce57f74b916bdba8c9c193e2f9f8` | Recovery tests use deterministic test fake and supplied keys/checkpoints. |
| `docs/implementation/W1_D05_EC11_RECOVERY_RECONCILIATION_COMPLETENESS_DECISION.md` | `33b01badce25cb03d16566a25add779b1e9db441` | D05 bounded policy boundary and explicit conditions. |
| `docs/architecture/ARCHSEC_W1_EC05_EC11_TECHNICAL_REVIEW.md` | `3f0af3747d9ac19c77fd74f72e39793d5f02559c` | Architecture/Security blockers remain: absent production witness/anchor/recovery adapters and complete authenticated history. |

## 4. Recovery source and cryptographic controls

### 4.1 Source record

- `create_recovery_record` accepts only an exact `PreparedGroupToolAuditEvent` envelope.
- It preserves permitted event identity, Group/Company/Business scope, stream, epoch, sequence, event hash chain and source provenance.
- Witness provenance fields (intent ID, receipt digest, protocol version and signing key ID) must be supplied together or omitted together.
- Raw tool payloads, provider bodies, credentials, secrets and confidential source documents are outside the permitted recovery envelope.

### 4.2 Manifest and verification

- Manifest creation requires a non-empty ordered record set extending the exact trusted starting checkpoint.
- It validates a single Group/stream/epoch/source, contiguous sequence, previous-hash continuity and unique event IDs, then computes the ordered root and signs the manifest.
- Package verification checks schema/profile, expected signing key ID, signature, trusted checkpoint, record count/range, canonical records, scope, identity uniqueness, sequence/hash continuity, terminal hash and ordered root.
- Signature verification proves the supplied key signed the proof object. It does not establish that the key is trusted, independently administered, uncompromised or retained for historical verification.

### 4.3 Read-only package loader

- `load_and_verify_recovery_package` reads the exact requested manifest, validates stream/epoch/manifest binding and pages tied to that immutable manifest.
- It enforces page-size/page-count bounds, cursor progression, contiguous ordered records and terminal-page/head checks before cryptographic package verification.
- This is verifier/reader logic. A malicious, incomplete, mutable or unavailable provider cannot be made complete or durable by the loader itself.

### 4.4 Write receipt and unknown write resolution

- A signed `RecoveryWriteReceipt` binds the exact immutable record digest, source, scope, stream, epoch, sequence and event ID.
- A valid `DURABLE` receipt is a signed source assertion, not independent proof of physical persistence or separate administration.
- `resolve_recovery_write_outcome` keeps the original deterministic idempotency key and immutable record identity. Exact FOUND without a valid receipt is not durable acknowledgement; unavailable lookup remains UNKNOWN; contradictory identity/content/receipt evidence is quarantined; authoritative NOT_FOUND may permit retry only with the same identity.
- Every resolution retains `append_blocked=True`; no new identity or blind retry is authorized.

### 4.5 Checkpoint and restore

- Signed checkpoints bind manifest/root, sequence/hash and prior checkpoint lineage; epoch transitions require separate verification against the exact prior checkpoint.
- `assess_restore_state` requires independently verified recovery and witness-history objects and classifies local/recovery/witness agreement or mismatch.
- Even `VERIFIED_MATCH` remains append-blocked and requires a separate authorized restore decision. Assessment is diagnostic only; it is not restore, replay, append-unblock or epoch-reset authority.

## 5. Witness-history boundary and corrected status

Current main contains `audit_witness_history.py` with a read-only manifest-pinned history reader and signed history verification. This improves the reference proof model beyond a mere point-read witness interface.

However, the Group Tool `AuditAppendWitnessStore` Protocol in `audit_witness.py` still provides `read_intent`, `read_head`, `prepare_intent`, `finalize_intent` and `list_prepared`. It does not expose authenticated enumeration of the full committed witness history or cryptographic receipt verification through the append-witness runtime port. The history reader is not shown integrated with the coordinator or a production witness provider.

Therefore:
- Do not claim EC-10 complete-history proof from the existence of the EC-11 reader module.
- Do not reconcile recovery and witness histories unless both are separately cryptographically verified, scope-bound and complete.
- Do not treat a typed receipt object or matching fields as proof of receipt authenticity without signature/key verification and provenance.
- Preserve the existing append-blocked behavior on all mismatches and unknown states.

## 6. Production and failure-domain blockers

1. **No concrete recovery source:** `AuditRecoverySource` is a Protocol; current bounded source search found no production implementation. The deterministic fake is explicitly test-only.
2. **No independent storage proof:** no production evidence establishes separate administration, durable write/read, independent backup/restore or a failure domain independent of the Group Tool audit database.
3. **Provider read completeness:** manifest-pinned pagination logic exists, but immutable snapshot enforcement, authenticated terminal completeness, availability and anti-tamper behavior remain provider obligations.
4. **Key trust lifecycle:** trusted key resolution, custody, rotation, revocation, historical verification and separation between witness/recovery signing keys remain external decisions.
5. **Checkpoint anti-rollback:** trusted starting checkpoint, monotonic administration and epoch-transition lineage require an independently controlled anti-rollback source.
6. **Witness integration:** EC-10's production witness adapter, complete committed-history enumeration and authenticated receipt proof remain open; EC-11 cannot bypass them.
7. **Source coverage:** Foundation and Secret remain UNKNOWN / NOT_PROVABLE.
8. **Records and operations:** retention, legal hold, deletion protection, export, quarantine ownership, incident response, backup/restore runbooks and authorized restore procedure remain unresolved.

## 7. Tests and evidence limitations

The current test file `tests/test_group_tool_audit_recovery_source.py` contains reference cases for signed receipt binding/tampering/replay, lost write response and same-identity resolution, conflicting content, manifest-pinned pagination, checkpoint/epoch rollback and signature failures, manifest gaps/reordering/duplicates, scope substitution, loader cursor/terminal-page failures, recovery/witness mismatch and append-blocked restore classifications.

These tests use deterministic fake storage, supplied test signing keys and checkpoints. They do not establish a production source, independent custody, trust bootstrap, actual backup/restore, authenticated provider completeness or production failure-domain independence.

This documentation increment did not execute application tests and claims no application test pass.

## 8. Required D01 / D02 / D04 / Architecture-Security evidence

- **D02:** concrete independent `AuditRecoverySource` implementation; exact write/read/read-by-event/manifest enumeration semantics; durable receipt and same-identity lost-ack conformance; trusted key/checkpoint resolution; integrated witness-history provider and cryptographic receipt verification; explicit Foundation/Secret coverage decision.
- **D01:** quarantine, UNKNOWN, unavailable-source, contradictory-read, incident escalation and no-blind-retry runbooks; restore decision ownership and separation from technical verification.
- **D04:** record provenance, minimization, retention, legal hold, deletion protection, export and historical access treatment for recovery records, manifests, receipts, checkpoints and source event envelopes.
- **Architecture/Security:** independent admin/storage failure domain, backup/restore, anti-rollback, signing-key custody, authenticated complete history, exact-scope authorization and runtime/provider composition.
- **AD-040:** independent assurance remains a separate gate; this packet is not certification.

## 9. Status and non-authorization

EC-11 remains **BOUNDED POLICY APPROVAL / SOURCE REFERENCE MODELS ONLY — PRODUCTION RECOVERY NOT PROVEN**. D05-W1-EC11-001 does not accept D02 or Architecture/Security technical contracts.

No recovery provider, storage/backup/archive selection, credentials, signing key/trust root, retention/legal hold/deletion rule, Foundation/Secret bridge, restore permission/execution, append unblocking, replay authorization, epoch reset, schema/API activation, deployment or production activation is approved.

No runtime, test, schema, API, permission, provider, credential, key, telemetry, retention, export, replay, restore, deployment or production behavior changed. W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 NOT ACCEPTED; production gates NOT PROVEN; TIA production integration remains after accepted W7.
