# W1 D02 EC-11 Recovery, Reconciliation & Evidence-Completeness Exact Source Mapping — 2026-12-07

**Authority boundary:** D05-W1-EC11-001, APPROVE-WITH-CONDITIONS for the bounded Group Tool recovery-proof evidence family only.  
**Disposition:** Source mapping recorded; production recovery coverage remains NOT PROVEN.

## 1. Exact class and source boundary

EC-11 is **Recovery, Reconciliation & Evidence-Completeness Proof**, not a generic recovery-operation or Foundation AuditEvent class. Its bounded proof objects are:
- Group Tool `RecoveryRecord` containing the complete permitted payload-free `PreparedGroupToolAuditEvent` envelope and provenance.
- Signed `RecoveryManifest` and manifest-pinned `RecoveryRecordPage` enumeration.
- Signed `RecoveryWriteReceipt` and stable-identity write-outcome resolution.
- Signed monotonic `RecoveryCheckpoint` and separately verified epoch-transition lineage.
- `VerifiedRecovery`, recovery-vs-witness reconciliation and read-only `RecoveryRestoreAssessment`.

The accepted source shape is Group Tool `PreparedGroupToolAuditEvent` only. Foundation `AuditEvent` and `SecretAccessAuditEvent` coverage remain **UNKNOWN / NOT_PROVABLE**. No cross-stream bridge is authorized.

## 2. Exact source mapping

| Source / function | Exact behavior and evidence | Identity, scope and persistence boundary |
|---|---|---|
| `create_recovery_record` in `audit_recovery_source.py` | Accepts Group Tool `PreparedGroupToolAuditEvent`; preserves its canonical serialized event envelope and binds source ID, Group/Company/Business scope, stream, epoch, sequence, event ID, previous/event hash and creation time. Optional witness provenance fields must be supplied all together. | Does not accept Foundation or Secret events. Raw tool payloads, provider bodies, credentials, secrets and confidential source documents are excluded by decision. |
| `validate_recovery_record` | Validates schema/profile, text/hash/time/sequence fields, canonical event JSON, and equality between recovery metadata and the deserialized source event. | Prevents scope/identity/hash substitution within one Group Tool record; not an independent store or provider guarantee. |
| `AuditRecoverySource` Protocol | Defines `put_recovery_record`, `read_recovery_record`, `read_by_event_id`, manifest-pinned `list_recovery_records`, `read_manifest` and package export. | Provider-neutral contract only. No concrete durable, independently administered production adapter identified. |
| `create_recovery_manifest` | Requires a non-empty ordered sequence extending the exact trusted starting checkpoint; validates one Group/stream/epoch/source, contiguous sequence, previous-hash chain and unique event IDs; computes ordered record root and signs manifest. | Signature proves the manifest under the supplied key; key trust/bootstrap and provider independence are external unresolved controls. |
| `verify_recovery_package` | Verifies schema, key ID/public-key match, Ed25519 signature, exact trusted checkpoint, count/range, record canonicality, scope, identity uniqueness, sequence/hash continuity, terminal hash and ordered root; returns `VerifiedRecovery`. | Cryptographic/reference verifier. Caller must supply externally trusted checkpoint and key; no trust-root lifecycle is implemented here. |
| `create_recovery_write_receipt` / `verify_recovery_write_receipt` | Creates/verifies source-signed `DURABLE` receipt bound to exact immutable record digest, source, scope, stream, epoch, sequence and event ID. | Signed source assertion is not independent proof of physical durability or separate administration. Receipt identity remains distinct from source event and witness receipt. |
| `load_and_verify_recovery_package` in `audit_recovery_reader.py` | Read-only loader fetches exact manifest, checks requested stream/epoch/manifest, pages bound to immutable manifest and cursor, ordered contiguous records, advancing cursors, terminal page/head, then cryptographically verifies package. Has page-size/page-count bounds. | Requires caller-supplied trusted checkpoint and public key. The loader cannot make an incomplete or untrustworthy provider complete/reliable by itself. |
| `reconcile_recovery_with_witness` | Requires independently verified recovery and witness history; compares Group/stream/epoch/range/count/terminal head and per-entry event ID, scope, sequence, previous/event hash, intent identity and COMMITTED state; requires recovery witness provenance and one witness manifest. | Read-only comparison of distinct sources. Does not merge stores, prove either store durable, or substitute one receipt for another. |
| `assess_restore_state` | Classifies verified recovery/witness and local history: VERIFIED_MATCH, WITNESS_RECOVERY_MISMATCH, RECOVERY_WITNESS_CONFLICT, LOCAL_DUPLICATE, LOCAL_SCOPE_MISMATCH, LOCAL_HISTORY_GAP, LOCAL_BEHIND_TRUSTED_HIGH_WATER, LOCAL_AHEAD_OF_TRUSTED_HIGH_WATER, LOCAL_RECOVERY_CONFLICT. | Every returned result sets `append_blocked=true` and `requires_authorized_restore_decision=true`, including VERIFIED_MATCH. It is diagnostic, not restore or append authorization. |
| `resolve_recovery_write_outcome` | Resolves FOUND / NOT_FOUND / UNAVAILABLE using exact immutable record and deterministic `recovery-write-v1` idempotency key. Exact FOUND without receipt => RECEIPT_REQUIRED; exact signed receipt => DURABLE_ACKNOWLEDGED; authoritative NOT_FOUND without contradictory evidence => RETRY_SAME_IDENTITY; unavailable => OUTCOME_UNKNOWN; identity/content/receipt contradiction => QUARANTINED. | All results retain `append_blocked=true`. No new identity or blind retry. A durable receipt still requires local/witness reconciliation and separate governed restore decision. |
| Checkpoint and epoch-transition functions | Signed checkpoint binds manifest/root, sequence/hash and prior checkpoint lineage. New epoch requires separately verified transition bound to exact prior checkpoint; rollback/skipped epoch/automatic reset rejected. | Trusted key and prior checkpoint resolution are supplied externally; production custody and anti-rollback store remain unproven. |
| `DeterministicRecoverySourceFake` in focused tests | Implements the Protocol in deterministic test memory, including simulated lost response after durable write, stable idempotency, immutable manifests and pagination. | Explicit test fake only; not a production adapter or independent failure domain. |

## 3. Source-coverage matrix

| Audit source | Current recovery mapping | Disposition |
|---|---|---|
| Group Tool `PreparedGroupToolAuditEvent` | Factory, signed package, receipt, checkpoint and verifier reference models | Bounded reference coverage only; production recovery source NOT PROVEN |
| Foundation `AuditEvent` | No Foundation-to-RecoveryRecord adapter or complete Foundation enumeration | UNKNOWN / NOT_PROVABLE |
| Secret `SecretAccessAuditEvent` | No Secret-to-RecoveryRecord adapter or complete secret audit enumeration | UNKNOWN / NOT_PROVABLE |

Do not interpret absence from a Group Tool recovery package as proof that Foundation or Secret records were lost. Do not silently coerce their event models into Group Tool.

## 4. Material technical gaps

1. **No independent production recovery adapter.** The Protocol and deterministic test fake do not demonstrate durable write/read, independent administration, independent backup/restore or separate storage/admin failure domains.
2. **Read-back and enumeration remain provider obligations.** Manifest-pinned pagination logic is present in a read-only loader, but source integrity, immutability, complete terminal enumeration and independently authenticated read-back require a concrete provider.
3. **Receipt is an assertion under a key.** A valid Ed25519 signature verifies the source's assertion, not physical persistence or independence. Trusted key resolution, custody, revocation and historical verification remain open.
4. **Witness history is a separate prerequisite.** EC-10's authenticated complete-history and receipt-provenance blockers are inherited. EC-11 cannot manufacture or bypass witness-history proof.
5. **Checkpoint/epoch trust is externally supplied.** Root trust, monotonic checkpoint administration, anti-rollback storage and key lifecycle are not implemented by these reference models.
6. **Foundation and Secret are not covered.** No adapter, versioned source mapping or complete enumeration; maintain UNKNOWN / NOT_PROVABLE.
7. **Restore remains blocked.** Even VERIFIED_MATCH is not permission to restore, replay, lower a checkpoint, reset an epoch or resume appends.
8. **Records lifecycle and operations unresolved.** Retention, legal hold, deletion protection, export, recovery administration, quarantine ownership, incident handling and backup/restore runbooks require D04/D05/Owner and D01 decisions.

## 5. Focused tests inspected (not executed)

Inspected `tests/test_group_tool_audit_recovery_source.py`. It includes reference tests for:
- signed receipt binds exact record; receipt signature tampering and cross-record replay rejected;
- durable write followed by lost response, lookup by event ID and same-identity retry resolving the original receipt;
- conflicting immutable content and repeated identical write behavior;
- manifest-pinned pagination remaining stable after later append;
- monotonic checkpoint, rollback, signature tampering, wrong trusted key, epoch transition, skipped epoch and missing transition rejection;
- manifest gap, missing/reordered/duplicate records, envelope tampering, scope substitution, manifest signature tampering and wrong trusted checkpoint rejection;
- read-only loader manifest substitution, non-advancing cursor and incomplete terminal page rejection;
- recovery/witness mismatch and restore classifications with append remaining blocked.

These are deterministic reference tests using supplied keys/checkpoints and a test fake. They do not prove production provider durability, independent administration, trust bootstrap, operational restore or production fault-domain behavior. Tests were inspected, not run.

## 6. Required closure evidence

- Concrete independently administered `AuditRecoverySource` adapter with durable write/read/read-by-event/manifest-pinned enumeration/export.
- Independently authenticated read-back and full-history enumeration; exact immutable manifest snapshot and terminal completeness proof.
- Separately governed recovery signing-key trust, rotation/revocation and historical verification; independent monotonic checkpoint/epoch administration and anti-rollback evidence.
- EC-10 authenticated complete witness history and receipt provenance before any recovery/witness reconciliation claim.
- Explicit source-coverage decision and producer mapping for Foundation and Secret if either is to be included; otherwise maintain their separate coverage disposition.
- Fault tests for commit-then-lost-response, unavailable lookup, FOUND without receipt, conflicting content, invalid signature/key, contradictory NOT_FOUND, concurrent writers, provider outage, partial/truncated enumeration, rollback, corrupted backup and process crash/restart.
- D01 quarantine, incident, monitoring and backup/restore runbooks; D04/D05/Owner records lifecycle, export, retention/legal-hold/deletion rules; Architecture/Security review of key custody, admin separation and common-mode failure.
- Separate governed restore decision and evidence before any append is unblocked; no automated promotion from VERIFIED_MATCH.

## 7. Collaboration and non-authorization guardrails

Recovery proof is not an access-control layer. This work must not create per-record approvals or impede authorized Group-wide commercial knowledge sharing, ordinary internal reads, research, comparison, verification, analysis or coordination. Apply controls to recovery-source administration, protected evidence, trust roots and actual restore/replay decisions—not routine internal collaboration.

No recovery provider, storage/backup/archive selection, credential, signing key/trust root, retention period, legal hold/deletion rule, Foundation/Secret bridge, restore permission/execution, append unblocking, replay authorization, epoch reset, schema/API activation, deployment, production activation or phase acceptance is approved by this mapping. D05 approval is bounded proof-family policy approval only; this is not D02 technical acceptance or independent assurance.

**Disposition:** EC-11 exact Group Tool recovery-source mapping documented. Production recovery proof remains NOT PROVEN. W1/#521 OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 unaccepted; three mandatory production gates NOT PROVEN; TIA production integration remains after accepted W7.
