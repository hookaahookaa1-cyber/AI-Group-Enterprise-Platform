# D05-W1-EC11-001 — Recovery, Reconciliation & Evidence-Completeness Proof

**Decision date:** 2026-12-04  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** APPROVE-WITH-CONDITIONS — bounded recovery-proof evidence boundary only

## 1. Decision

Revise the proposed W1-EC-11 class label from **Recovery, Reconciliation & Evidence-Completeness Operations** to **Recovery, Reconciliation & Evidence-Completeness Proof**. Approve the revised class boundary as a distinct proof/evidence family, not as a Foundation AuditEvent action family.

The bounded evidence types are:
- Group Tool `RecoveryRecord` containing the complete permitted payload-free `PreparedGroupToolAuditEvent` envelope and its source/witness provenance.
- Signed `RecoveryManifest` and manifest-pinned `RecoveryRecordPage` enumeration.
- Signed `RecoveryWriteReceipt` and exact write-outcome resolution.
- Signed monotonic `RecoveryCheckpoint` and verified epoch-transition lineage.
- `VerifiedRecovery` and recovery-versus-witness reconciliation result.
- Read-only `RecoveryRestoreAssessment` classifications and their append-blocked status.

The approved reference state values are:

**Recovery write resolution**
- `DURABLE_ACKNOWLEDGED`
- `RECEIPT_REQUIRED`
- `RETRY_SAME_IDENTITY`
- `OUTCOME_UNKNOWN`
- `QUARANTINED`

**Restore assessment**
- `VERIFIED_MATCH`
- `WITNESS_RECOVERY_MISMATCH`
- `RECOVERY_WITNESS_CONFLICT`
- `LOCAL_DUPLICATE`
- `LOCAL_SCOPE_MISMATCH`
- `LOCAL_HISTORY_GAP`
- `LOCAL_BEHIND_TRUSTED_HIGH_WATER`
- `LOCAL_AHEAD_OF_TRUSTED_HIGH_WATER`
- `LOCAL_RECOVERY_CONFLICT`

These values classify proof and recovery state. They do not constitute authorization to restore, replay, lower a checkpoint or resume appends.

## 2. Source and evidence boundaries

1. **Group Tool only:** the inspected `create_recovery_record` reference factory accepts `PreparedGroupToolAuditEvent` and binds its complete canonical event envelope. The current bounded recovery mapping therefore covers the Group Tool event shape only.
2. **Foundation AuditEvent:** no Foundation-to-RecoveryRecord adapter or complete Foundation audit enumeration is established by this recovery path. Foundation recovery coverage remains UNKNOWN / NOT_PROVABLE.
3. **SecretAccessAuditEvent:** no SecretAccessAuditEvent-to-RecoveryRecord adapter or complete secret-audit enumeration is established. Secret recovery coverage remains UNKNOWN / NOT_PROVABLE. Do not infer source loss or completeness from absence in Group Tool recovery packages.
4. **Witness remains separate:** recovery records and receipts are distinct from Group Tool witness intents/receipts and witness-history manifests. `reconcile_recovery_with_witness` compares independently verified recovery and witness evidence; it does not merge the two stores or make either one independently durable.
5. **Recovery source vs witness/anchor:** the recovery source retains complete permitted event metadata; witness/anchor evidence establishes ordering, monotonicity and divergence/rollback detection. A digest, hash, witness receipt or checkpoint is not a substitute for the full recovery event metadata.
6. **No operational restore:** `assess_restore_state` is diagnostic only. Every result has `append_blocked=true` and `requires_authorized_restore_decision=true`, including `VERIFIED_MATCH`. A separate governed recovery decision and evidence record are required before any restored service may append.
7. **No source adapter:** `AuditRecoverySource` is a provider-neutral Protocol. The bounded source review found no concrete durable independent recovery-source implementation. Tests use `DeterministicRecoverySourceFake`, explicitly test-only.
8. **No automatic retry:** write resolution preserves one stable immutable recovery identity. Only authoritative NOT_FOUND evidence can permit retry with the same identity; unavailable lookup remains OUTCOME_UNKNOWN; conflicting content or invalid receipt is QUARANTINED. Even a signed DURABLE receipt does not unblock append until local/witness reconciliation and separate governed restore decision.
9. **Epoch changes:** a new epoch requires a separately verified transition checkpoint bound to the exact prior checkpoint lineage. No rollback, skipped epoch or automatic stream reinitialization is allowed.
10. **No cross-stream bridge:** this decision does not authorize Foundation-to-Group-Tool, Secret-to-Group-Tool or any common audit envelope bridge. Each requires a separately reviewed source mapping and completeness contract.

## 3. Control objective

Preserve complete, immutable and scope-bound payload-free Group Tool event metadata outside the local audit database; prove exact record identity, ordered range, continuity, terminal hash, witness provenance, signed manifest, signed durable-write assertion and monotonic checkpoint lineage; compare local, recovery and witness high-water evidence; and keep all uncertain, incomplete, conflicting or unauthorized restore states fail-closed.

The recovery package must never include raw tool payloads, provider response bodies, credentials, secrets, secret aliases or confidential source documents.

## 4. Source-grounded conditions and blockers

1. **Concrete independent recovery source:** implement and independently administer an adapter conforming to `AuditRecoverySource`. Prove storage, backup, rollback and administrator failure domains are independent of the local Group Tool SQLite sink/outbox. A signed receipt is the source's assertion; it does not by itself prove physical durability or administrative independence.
2. **Authenticated write/read and enumeration:** prove immutable put/read/read-by-event, manifest-pinned ordered enumeration, stable cursor, complete terminal page, exact idempotency, duplicate-conflict rejection and independently verified read-back. The reference Protocol and test fake do not satisfy production acceptance.
3. **Trusted keys and checkpoints:** establish a separately governed trusted public-key resolution and key lifecycle for recovery-source manifest, write-receipt and checkpoint signatures. Do not reuse witness signing keys implicitly. Verify exact trusted starting checkpoint and monotonic epoch lineage.
4. **Witness-history completeness:** require separately verified witness history, complete committed entries and receipt provenance before recovery/witness reconciliation. The current witness port's missing full-history enumeration/authenticated receipt gaps remain EC-10 blockers; EC-11 cannot bypass them.
5. **Cross-source coverage:** D02 must produce a separate source-coverage map for Foundation AuditEvent, Group Tool PreparedGroupToolAuditEvent and SecretAccessAuditEvent. Until each has an approved complete mapping and tests, Foundation and Secret coverage remain UNKNOWN / NOT_PROVABLE.
6. **Write ambiguity:** fault-inject durable write followed by lost response, unavailable lookup, FOUND without receipt, conflicting record, invalid signature/key, changed idempotency key, NOT_FOUND conflicting with receipt and source acknowledgement failure. Preserve same identity; no blind retry or new identity.
7. **Restore comparison:** test local backup behind/ahead of trusted high-water, duplicate IDs/sequences, gaps, wrong scope, hash conflicts, witness/recovery skew, mismatched receipt provenance and VERIFIED_MATCH. Verify every result leaves append blocked until an authorized restore decision.
8. **Operational separation:** define incident/quarantine ownership, evidence custodian, independent reviewer, recovery executor and Owner decision-maker. No role or restore permission is granted by this disposition.
9. **Records lifecycle:** D04 and D05/Owner must resolve retention, legal hold, deletion protection, export and recovery-source administration. No duration or deletion rule is inferred.
10. **Cross-department review:** D02 technical adapter/source-coverage/fault tests; D01 runbooks, quarantine, backup/restore drills and UNKNOWN handling; D04 records/export/retention advice; Architecture/Security failure-domain/key/admin review; AD-040 independent assurance by independently appointed reviewer.

## 5. Evidence inspected and limitations

Bounded current-main review on 2026-12-04:
- `src/group_operating_systems/tools/audit_recovery_source.py`: provider-neutral `AuditRecoverySource` Protocol; RecoveryRecord/Manifest/Checkpoint/WriteReceipt/Package models; signed verification; recovery/witness reconciliation; restore-state assessment; write-outcome resolution and stable idempotency; monotonic checkpoint lineage.
- `src/group_operating_systems/tools/audit_recovery_reader.py`: read-only manifest-pinned package loader, cursor/page/terminal validation and caller-supplied trusted checkpoint/key verification.
- `src/group_operating_systems/tools/audit_witness_history.py`: separate signed witness history manifest/page/entry/receipt verification.
- `src/group_operating_systems/tools/audit_witness_proof.py`: canonicalization, domain-separated hashes and Ed25519 signature helpers.
- `docs/architecture/INDEPENDENT_AUDIT_RECOVERY_SOURCE_CONTRACT.md`: explicitly states the reference verifier/port is not a durable adapter and does not establish independent administration, retention, anti-rollback storage, backup/restore or production readiness.
- `docs/implementation/W1_1A_RECOVERY_SOURCE_COVERAGE_MATRIX.md`: explicitly limits current recovery mapping to Group Tool and marks Foundation and Secret recovery coverage UNKNOWN / NOT_PROVABLE.
- `tests/test_group_tool_audit_recovery_source.py`: signed record/manifest/receipt/checkpoint verification, lost response, stable idempotency, manifest-pinned pagination, recovery/witness reconciliation and restore classifications using a deterministic test fake.

This is a bounded source and test review, not a complete repository census, concrete source-provider assessment, technical acceptance, restore authorization or independent assurance. The test fake and cryptographic reference models do not establish production storage durability, key custody, administrative independence, retention or restore execution.

## 6. Not approved

No recovery-source provider, storage/backup/archive selection, credentials, signing keys/trust roots, retention period, legal hold/deletion rule, Foundation or Secret recovery bridge, restore permission, restore execution, append unblocking, replay authorization, stream epoch reset, schema/API activation, deployment, production activation or phase acceptance is approved. D01/D02/D04/Architecture-Security reviews and AD-040 independent assurance remain required. W1/#521 and Phase 6 remain open.
