# Independent Audit Anchor Adapter Contract

**Status:** Proposed production contract — not an infrastructure/provider decision  
**Owner gate:** Issue #455  
**Applies to:** Group Tool audit chain and future TIA/Foundation audit streams  
**Current implementation:** `SQLiteGroupToolAuditSink` plus `AuditChainAnchorCoordinator` and the `AuditAnchorStore` port  
**Non-goals:** Selecting a cloud, database, ledger, KMS/HSM, vendor, retention product, or production deployment

## 1. Current-state boundary

The local Group Tool audit sink stores metadata-only events in SQLite and links them with a SHA-256 hash chain. The coordinator verifies that local chain and compares a selected sequence/hash with an independently supplied `AuditAnchorStore`.

The current `AuditAnchorStore` is a Protocol, not a production implementation. Its current surface is limited to reading the latest `AuditChainAnchor` and compare-and-setting a replacement anchor. The repository's anchor tests use an in-memory store. Therefore the existing tests demonstrate coordinator behavior, local-chain tamper detection against a previously observed checkpoint, permission checks, and compare-and-set conflict handling; they do not establish independent durability, immutable retention, signed receipt authenticity, disaster recovery, or resistance to an administrator who can rewrite both the local audit database and the anchor backend.

A second SQLite file or a second table under the same administrative/database boundary is not an independent anchor.

## 2. Security objectives

A production adapter conforming to this contract must provide all of the following:

1. **Independent control boundary:** anchor records are stored and administered separately from the local audit database, with separate credentials and least-privilege access.
2. **Append-only history:** each accepted checkpoint is retained as a durable record. Updating a latest-pointer projection must not erase or rewrite prior checkpoints.
3. **Monotonicity:** for a given audit stream and epoch, accepted sequence numbers strictly increase. A lower sequence is rejected. The same sequence with a different event hash is a conflict.
4. **Exact checkpoint binding:** a checkpoint binds the Group/Company/Business scope where applicable, stream identifier, stream epoch, sequence, event hash, previous anchor reference/hash, and UTC anchoring time.
5. **Authenticated receipt:** the backend returns a verifiable receipt binding the exact checkpoint fields to an independently controlled signing/attestation identity. The receipt identifies its verification key/version. A caller-supplied `anchor_ref` string alone is not proof of authenticity.
6. **Atomic idempotency:** append requests have a stable idempotency key. Repeating the exact request returns the original receipt; reusing the key with different checkpoint fields is rejected.
7. **Read-after-write verification:** after append, the coordinator or relay reads the record back and verifies the exact fields and receipt before marking the checkpoint anchored.
8. **Anti-rollback:** readers can detect missing, reordered, replaced, or truncated checkpoint history, including restoration of an older local database snapshot.
9. **Retention and recovery:** retention, legal hold, export, backup, restore, deletion protection, and disaster-recovery procedures are explicit, testable, and independently monitored.
10. **Payload minimization:** checkpoint and receipt records contain hashes and bounded metadata only. They never contain credentials, secrets, raw tool/provider payloads, or personal data not required for accountability.

## 3. Canonical checkpoint envelope

The logical checkpoint must bind at least:

- `schema_version`
- `group_id` and optional `company_id` / `business_id`
- `stream_id` — stable identifier for the audit stream
- `stream_epoch` — changes only through an explicitly governed reinitialization/recovery procedure
- `sequence` — positive, strictly increasing sequence within the stream epoch
- `event_hash` — lowercase SHA-256 digest of the local event at that sequence
- `previous_anchor_ref` and/or `previous_anchor_hash`
- `anchored_at` — backend-controlled UTC timestamp
- `idempotency_key`

The authenticated receipt must bind the canonical envelope digest, anchor record identifier, key identifier/version, backend timestamp, and authenticity proof. Verification keys and trust roots must be provisioned through a separate governed process; the application must not trust a key identifier or public key supplied only by the untrusted receipt itself.

## 4. Required adapter semantics

The future adapter may use any approved technology, but it must expose behavior equivalent to:

- `append_checkpoint(checkpoint, idempotency_key) -> receipt`
- `read_checkpoint(stream_id, stream_epoch, sequence) -> receipt | none`
- `read_latest_checkpoint(stream_id, stream_epoch) -> receipt | none`
- `verify_receipt(receipt, trusted_verification_material) -> verified checkpoint | failure`
- `list_checkpoint_history(stream_id, stream_epoch, after_sequence, limit) -> ordered receipts`

If the existing `AuditAnchorStore` port remains as a compatibility facade, its compare-and-set operation must be backed by immutable append-only records and must not replace or delete history. Any new port/version must be introduced compatibly and tested before the coordinator is migrated.

## 5. Concurrency, retry, and failure behavior

- Two concurrent writers attempting the same next sequence must produce one accepted checkpoint; the loser must reread and reconcile.
- Same idempotency key + same canonical envelope is an idempotent replay.
- Same idempotency key + different envelope is rejected and audited.
- Same stream/epoch/sequence + different event hash is a hard integrity conflict.
- Backend timeout after a possible append is an unknown outcome, not proof of failure. The client must query by idempotency key/checkpoint identity before retrying.
- Backend outage must never cause the system to report a new checkpoint as anchored.
- The system must expose checkpoint age and unanchored event count. A separately approved policy must define maximum tolerated age/count and which high-risk operations are blocked when the anchor is stale.
- Do not silently create a new stream epoch after restore, database replacement, or sequence rollback.

## 6. Conformance and acceptance tests

A production adapter is not accepted until its own conformance suite proves:

1. append then read-back returns the exact checkpoint and a valid receipt;
2. prior checkpoints remain readable and unchanged after later appends;
3. lower sequence, duplicate sequence with changed hash, changed idempotency payload, and wrong stream/epoch are rejected;
4. concurrent append produces exactly one accepted next checkpoint;
5. append timeout followed by retry/query resolves without duplicate history or false success;
6. receipt tampering, wrong key ID, revoked/expired verification key, invalid signature/attestation, and wrong checkpoint digest fail closed;
7. loss of local audit tail, local database rollback, anchor-history truncation, and restore from backup are detected;
8. backend outage, credential revocation, authorization failure, and retention/backup failures are observable and do not report false anchoring;
9. credentials cannot read, rewrite, or delete prior checkpoints outside the exact permitted append/read scope;
10. retention, export, restore, and integrity verification are exercised in a recovery test.

The existing in-memory anchor tests remain useful coordinator unit tests, but they do not satisfy these adapter conformance or production acceptance requirements.

## 7. Governance and deployment guardrails

This contract does not authorize:
- choosing or purchasing an anchor provider, database, ledger, KMS, or HSM;
- creating or using production credentials or keys;
- transferring confidential data to an external service;
- changing Foundation permissions or widening access;
- enabling production anchoring, production audit retention, or production cutover.

Any provider, trust-root, retention, and deployment decision remains subject to the existing architecture/governance process and required Owner approval. Production identity and audit credentials must be separate from normal Agent workload credentials, narrowly scoped, short-lived where supported, revocable, and fully audited.

## 8. Relationship to Issue #455

This document makes the audit-anchor portion of Issue #455 testable without selecting a provider. It does not close the issue. Production readiness still requires a concrete independent adapter, trusted receipt verification, durable relay operations, retention/recovery evidence, and operational monitoring.
