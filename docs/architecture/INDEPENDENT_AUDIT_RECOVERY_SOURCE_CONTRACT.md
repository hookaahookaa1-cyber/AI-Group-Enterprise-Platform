# Independent Audit Recovery-Source Contract

**Status:** Provider-neutral engineering contract for Phase 6; not an implementation or provider decision  
**Owner gate:** Issue #455  
**Related:** `PRODUCTION_INDEPENDENT_AUDIT_WITNESS_CONTRACT.md`; `INDEPENDENT_AUDIT_ANCHOR_ADAPTER_CONTRACT.md`; `AUDIT_ANCHOR_OPERATIONS_MONITORING_RECOVERY_CONTRACT.md`  
**Scope:** Independent retention and recovery of complete, permitted payload-free audit-event metadata  
**Non-goals:** Selecting storage, backup, archive, database, object-storage, or hosting providers

## 1. Purpose and separation of responsibilities

The audit witness/anchor and the recovery source solve different problems:

- The **witness/anchor** provides independently controlled ordering, monotonicity, checkpoint/receipt evidence, and detection of divergence or rollback.
- The **recovery source** retains the complete permitted payload-free event metadata needed to reconstruct and verify an audit stream when the local audit database or its outbox is lost, corrupted, or restored from an older backup.

A digest, event hash, witness intent, or checkpoint receipt is not a substitute for the event metadata itself. The recovery source MUST NOT be assumed to exist merely because an independent witness is available. The witness-side complete-history and receipt-authentication gap is described in the proposed [Audit Witness History-Proof and Receipt-Verification Contract](AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md); that proposal is not an approved runtime API and does not replace this recovery-source contract.

The recovery source MUST have a failure, rollback, and administrative trust boundary independent of the local SQLite audit sink and its backup domain. Whether it shares infrastructure with the witness is a separate risk decision and MUST NOT be assumed safe; common-mode dependencies and administrators must be explicitly assessed and approved.

## 2. Security and data-minimization objectives

A conforming recovery source MUST provide:

1. Durable retention of every accepted recovery record before the local event can be considered recoverable under the production protocol.
2. Immutable record identity and content; corrections are represented by new, linked records, never silent replacement.
3. Independent administrative control, credentials, recovery authority, and backup/restore domain from the local audit database.
4. Exact binding to Group/Company/Business scope, stream, epoch, event identity, sequence, canonicalization version, and event hash.
5. Authenticated writes and reads, scoped least-privilege access, credential rotation/revocation, and audited privileged operations.
6. Integrity verification for each record and for complete ordered stream exports.
7. Explicit retention, legal-hold, export, restore, deletion-protection, and disaster-recovery semantics.
8. Bounded metadata only: no raw task payloads, provider response bodies, confidential source documents, credentials, secret aliases, signing keys, or unnecessary personal data.
9. Observable completeness: the service can prove which event sequences are retained and identify gaps, conflicts, or unverified records.
10. A documented response to unknown write outcomes that resolves the original stable record identity rather than creating a duplicate logical event.

A second file, table, bucket, or backup managed by the same local database administrator and rollback authority is not sufficient evidence of independence.

## 3. Recovery-record envelope

The versioned canonical recovery record MUST contain the complete permitted event metadata needed by the platform's audit verifier and reconstruction path, including at minimum:

- `recovery_schema_version`;
- Group ID and applicable Company/Business scope identifiers;
- stream ID and stream epoch;
- event ID and positive sequence;
- previous event hash and current event hash;
- hash algorithm and canonicalization/version identifier;
- the complete approved payload-free audit event envelope, including its permitted event type, actor/principal reference, capability/action reference, bounded outcome/status, and timestamps as defined by the platform event schema;
- stable witness intent ID and witness protocol version, when the event participates in witnessed append;
- witness final receipt reference/digest and verification-key/version reference when available;
- record creation time and source/export identity.

The platform event schema remains authoritative for the exact permitted event fields. This contract does not authorize adding fields that the event schema or data-classification policy prohibits.

The recovery record MUST preserve exact canonical bytes or an equivalently unambiguous canonical representation. Re-serialization that changes the event hash is not acceptable. Any envelope/schema migration must preserve the original version and provide a deterministic, independently tested migration/verification path.

## 4. Required platform-owned recovery-source port

A provider adapter MUST remain behind a platform-owned, versioned interface with behavior equivalent to:

| Operation | Required semantics |
|---|---|
| `put_recovery_record(record, idempotency_key)` | Durably store the exact immutable record; exact replay returns the original receipt; changed content under the same identity is a hard conflict. |
| `read_recovery_record(stream_id, epoch, sequence)` | Return the exact retained record and integrity evidence, or explicit not-found; never synthesize missing metadata. |
| `read_by_event_id(event_id)` | Resolve an event identity uniquely within its governed scope; ambiguity is a hard integrity error. |
| `list_recovery_records(stream_id, epoch, after_sequence, limit)` | Return ordered records with explicit pagination/completeness semantics; silent omission is prohibited. |
| `read_manifest(stream_id, epoch)` | Return a verifiable manifest describing retained sequence ranges, record count, schema versions, and integrity roots/checksums. |
| `export_recovery_package(stream_id, epoch, range)` | Produce a bounded, integrity-verifiable export with a manifest and stable export identity. |
| `verify_recovery_package(package, trusted_material)` | Verify authenticity/integrity, exact scope, ordering, completeness claims, and schema compatibility before restore. |

Names are illustrative contract operations, not a commitment to a specific implementation or code API. The concrete port and its version must be approved through the normal architecture process.

The source MUST enforce uniqueness for the stable logical identity (scope, stream, epoch, event ID, sequence). It MUST reject a duplicate identity with different canonical content, a sequence collision, a broken previous-hash link, and an unauthorized scope. Concurrent identical writes must converge on one durable record; conflicting writes must fail closed.

## 4A. Provider-neutral reference verification profile

The reference verifier is implemented in `src/group_operating_systems/tools/audit_recovery_source.py`. It is intentionally a pure verification/model layer and a provider-port declaration, not a recovery-source service or durable adapter.

The v1 reference record:

- Preserves the complete permitted `PreparedGroupToolAuditEvent` envelope using the existing `group-tool-audit-json-v1` serialization so the existing event hash remains verifiable; it does not silently migrate or rewrite the runtime audit hash format.
- Binds source ID, exact Group/Company/Business scope, stream, epoch, sequence, event ID, previous/current hash, creation time, and the exact canonical event-envelope digest.
- When a witnessed append is present, binds witness intent ID, receipt digest, witness protocol version and witness signing-key ID together; partial witness provenance is rejected.
- Excludes tool payloads, provider response bodies, credentials, secret aliases and source documents.

The signed recovery manifest binds source ID, scope, stream/epoch, the exact trusted starting checkpoint, contiguous sequence range/count, terminal event hash, ordered record-digest root, issue time and signing-key ID. A separately domain-separated Ed25519 write receipt binds the exact record digest and source/scope/sequence/event identity with an explicit `DURABLE` assertion; verification also checks that the supplied public key derives the resolved key ID. This authenticates the source's assertion, but does not independently prove its storage durability or administrative independence. Record digests and the ordered record chain use RFC 8785 JCS, SHA-256 and the dedicated `AI-GROUP/AUDIT-RECOVERY/RECORD/v1` domain; the manifest signature uses Ed25519 and `AI-GROUP/AUDIT-RECOVERY/MANIFEST/v1`. The verifier requires the caller to supply an independently resolved trusted public key and exact trusted starting checkpoint. Recovery-source signing keys must be delegated for the distinct `recovery-source-signing` purpose; witness signing keys are not implicitly interchangeable.

The verifier rejects missing, duplicated, reordered, out-of-scope, non-canonical, hash-disconnected or altered records, invalid signatures, untrusted signing-key IDs and checkpoint substitution. A separate reconciliation helper cross-checks a verified recovery export against a separately verified witness history, requiring exact scope, sequence, event, intent, previous-hash and event-hash agreement within one immutable witness manifest. A witness receipt digest is provenance binding only: this verifier does not authenticate the witness receipt or prove that the source is operationally independent.

The port declares write/read/event lookup/ordered enumeration/manifest/export operations. Enumeration and export are pinned to a specific manifest ID and use an explicit after-sequence cursor, preventing a later append from silently changing the logical export snapshot. There is deliberately no local SQLite or in-memory implementation presented as an independent recovery source. The module does not establish durable acknowledgement, independent administrators, retention, anti-rollback storage, backup/restore, restore authorization or production readiness. Those require a concrete separately governed adapter and the Phase 6/#455 acceptance evidence below.

## 4B. Fail-closed restore-state assessment reference

The reference module also classifies a local restore candidate against a verified recovery package and separately verified witness history. It distinguishes verified match, local backup behind the trusted high-water mark, local events ahead of that mark, local sequence gaps, local/recovery record conflicts, witness/recovery high-water skew, and recovery/witness record conflicts.

The assessment is diagnostic only. Its `append_blocked` result is always true, including for a `VERIFIED_MATCH`; it cannot authorize a restore, lower a checkpoint, or release the append gate. A separate governed recovery decision and its evidence record remain mandatory. These reference classifications do not replace the full isolated restore procedure in Section 6 or the production acceptance evidence in Section 9.

## 4C. Recovery write crash-window resolution reference

The reference implementation derives one stable idempotency key from the immutable recovery identity and record digest. After a timeout, lost response or process crash, the caller must resolve the original write using that same identity:

- `FOUND` with exact canonical content but no verified signed write receipt is `RECEIPT_REQUIRED`; it is not treated as a durable acknowledgement.
- `FOUND` with conflicting content, malformed data, or a receipt that fails signature/key/record binding is `QUARANTINED`.
- Authoritative `NOT_FOUND` with no contradictory evidence permits retry only with the exact same idempotency key and record.
- `UNAVAILABLE` without a verifiable signed receipt remains `OUTCOME_UNKNOWN`; blind retry and creation of a new identity are prohibited.
- A valid signed `DURABLE` receipt resolves the write acknowledgement for the exact record, but append remains blocked pending local/witness reconciliation and the separate governed recovery decision.

All resolution results keep `append_blocked=true`. This state machine is a pure reference policy; it does not implement retry scheduling, a durable adapter, outbox transactions, provider idempotency, or runtime append coordination.

## 4D. Monotonic recovery checkpoint and anti-rollback reference

A source-signed recovery checkpoint binds the exact source/scope/stream, epoch, terminal sequence/hash, manifest ID and ordered-record root to the prior recovery checkpoint ID/epoch/sequence/hash. Same-epoch advancement must extend the exact prior checkpoint and strictly increase the sequence. A new epoch must advance exactly one and must start from a separately verified root-authorized epoch-transition checkpoint carrying the prior terminal hash. Rollback, epoch skips, checkpoint substitution, manifest substitution and signing-key mismatch fail closed.

The checkpoint uses the dedicated `AI-GROUP/AUDIT-RECOVERY/CHECKPOINT/v1` signature domain. The caller must supply the exact resolved recovery-source public key and the verified recovery-package result for the bound manifest. This reference verifies signed lineage semantics; it does not establish independent checkpoint storage, anti-rollback hardware, separate administrators or production availability.

## 5. Write ordering and acknowledgement

The production append protocol MUST document and test the exact atomicity boundary across local outbox, recovery source, witness prepare/finalize, and local audit commit.

At minimum, it MUST guarantee that a successful production append cannot be reported as both committed and independently recoverable unless the exact recovery record has crossed the recovery source's documented durability boundary and the witness/local chain state has been reconciled.

If the implementation uses a staged multi-system protocol rather than one transaction, it MUST define durable states, stable idempotency identities, crash recovery at every boundary, and operator-visible unknown outcomes. It MUST NOT claim cross-system atomicity where none exists.

A lost response or timeout after a possible recovery-source write is an unknown outcome. The caller MUST query by the same stable event identity/idempotency key and compare the exact canonical record before retrying. It MUST NOT generate a new event identity to bypass ambiguity.

## 6. Restore and independent verification procedure

A restore MUST remain isolated from normal append traffic until the recovered history passes verification.

1. Acquire read-only recovery authorization scoped to the exact Group/Company/Business, stream, epoch, and requested range.
2. Retrieve the recovery manifest and all required records from the independent recovery source.
3. Verify record authenticity/integrity, manifest completeness, pagination continuity, uniqueness, schema versions, and scope.
4. Recompute each event hash from the preserved canonical event envelope; verify sequence continuity and every previous-hash link from the trusted starting point.
5. Read the independent witness/anchor history and receipts using separately authorized verification material.
6. Compare event IDs, sequence, hashes, witness intent identities, and receipt bindings across recovered records, local backup (if present), and witness history.
7. Classify missing records, extra records, reordered records, hash conflicts, witness gaps, stale receipts, or scope mismatches as explicit integrity incidents.
8. Rebuild a candidate local chain/outbox only from fully verified recovery records; preserve original identities and canonical bytes.
9. Run complete chain and witness reconciliation against the independently trusted high-water mark.
10. Require an authorized recovery decision and evidence record before restored services are permitted to append.

The process MUST NOT lower a trusted witness/anchor head, truncate independent history, reuse sequence numbers, silently skip a gap, manufacture an event from a digest, or create a new stream epoch automatically. If required metadata is unavailable or verification fails, quarantine the affected stream and fail closed.

## 7. Retention, export, and lifecycle controls

The concrete implementation MUST define and test:

- retention duration and scope, including legal hold and approved deletion workflow;
- immutable or tamper-evident retention controls and the identity allowed to administer them;
- encryption in transit and at rest, key ownership, rotation, revocation, and recovery;
- export format/version, integrity manifest, access logging, and secure handling;
- backup frequency, independent backup domain, restore-point objectives, and restore-time objectives as approved values;
- periodic restore drills and full-history verification;
- access reviews, credential revocation, incident preservation, and end-of-life migration;
- capacity, quota, pagination, rate limits, and behavior when retention/export is unavailable.

Numeric retention, recovery objectives, and service thresholds are intentionally unspecified here. They require risk-based policy and Owner approval; the runtime MUST NOT invent permissive defaults.

## 8. Monitoring and failure behavior

Operational signals MUST distinguish local persistence from independent recoverability. At minimum expose bounded metadata for:

- latest local committed sequence;
- latest recovery-source durable sequence;
- oldest local event not confirmed in the recovery source;
- recovery-source reachability and last verified read;
- pending/unknown recovery writes;
- manifest completeness and last full verification;
- oldest retained gap/conflict/quarantined record;
- last successful export and restore drill;
- retention/backup failure and alert-delivery state.

A recovery-source outage, unverifiable read, missing manifest, integrity conflict, or stale recovery state MUST NOT be reported as healthy. The system must preserve pending local records, resolve unknown writes using the same identity, alert operators, and apply the approved operation gate. It MUST NOT silently fall back to the local database, in-memory test doubles, or an unverified export.

## 9. Conformance and acceptance evidence

Production acceptance requires evidence from the concrete approved adapter and deployment, not only mocks:

1. Exact write/read round-trip preserving canonical bytes and all permitted metadata.
2. Duplicate identical write idempotency and conflicting-content rejection.
3. Concurrent write and sequence-collision tests.
4. Crash/restart tests before, during, and after durable acknowledgement.
5. Local database loss/rollback while recovery-source history remains independently readable.
6. Recovery-source backup/restore, stale-backup, truncation, deletion, and administrative-compromise exercises.
7. Complete export/import and full-chain recomputation with manifest verification.
8. Cross-check of recovered events against independent witness intents, receipts, and trusted high-water history.
9. Credential scope, revocation, unauthorized read/write, tenant isolation, and administrator-separation tests.
10. Retention, legal hold, key rotation/recovery, monitoring, alert delivery, and incident-runbook exercises.
11. Proof that production composition uses the approved adapter and cannot silently select an in-memory or local-only substitute.
12. Reviewed residual common-mode risks, operational owners, recovery objectives, and explicit Owner approval.

Passing unit tests against an in-memory conformance double does not prove durable retention, independent administration, backup independence, production security, or operational readiness.

## 10. Explicit non-authorization

This contract does not select or procure a provider; authorize credentials, paid services, financial commitments, confidential-data transfer, production deployment, cutover, or launch; grant or widen permissions; or close Issue #455.

The recovery-source implementation, trust/failure-domain design, retention policy, and production activation remain subject to architecture review, security/legal/operational review as applicable, and explicit Owner approval. Until those gates and acceptance evidence are complete, independent recovery-source capability remains an open Phase 6 production blocker.
