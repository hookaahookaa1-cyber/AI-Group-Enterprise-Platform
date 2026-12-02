# Audit Witness History-Proof and Receipt-Verification Contract

**Status:** Proposed provider-neutral W1 1B contract extension; not an approved runtime API or production design  
**Related:** Issue #521; `PRODUCTION_INDEPENDENT_AUDIT_WITNESS_CONTRACT.md`; `INDEPENDENT_AUDIT_RECOVERY_SOURCE_CONTRACT.md`; `INDEPENDENT_AUDIT_ANCHOR_ADAPTER_CONTRACT.md`  
**Scope:** Complete committed-history proof, authenticated witness receipts, and monotonic anti-rollback verification  
**Decision boundary:** No provider, cryptographic algorithm, trust-root, key custody model, or production service is selected or authorized.

## 1. Why this extension is proposed

The current `AuditAppendWitnessStore` reference port exposes five operations: `read_head`, `read_intent`, `prepare_intent`, `finalize_intent`, and `list_prepared`. They support the PREPARED → local commit → COMMITTED append protocol and recovery of unresolved prepared intents.

Those operations do not enumerate the complete committed history, prove that a returned history is complete, or cryptographically authenticate the current `AuditAppendWitnessReceipt` data record. Point reads and a typed receipt cannot prove that committed records were not deleted, reordered, replaced by a stale backup, or rolled back to an older head.

This proposed extension specifies the missing provider-neutral evidence boundary. It is intentionally separate from the current five-operation append port and does not change runtime behavior.

## 2. Security objectives

A conforming implementation must prove all of the following:

1. **Completeness:** every committed witness record in the requested stream epoch and declared sequence range is represented exactly once.
2. **Ordering:** sequence continuity and previous-hash linkage are verifiable from a trusted starting checkpoint to the declared high-water mark.
3. **Authenticity:** manifests, pages where independently signed, and final receipts are authenticated against an approved trust policy; field equality alone is insufficient.
4. **Monotonicity:** an older sequence, manifest, checkpoint, or stream epoch cannot silently replace a previously trusted newer state.
5. **Scope binding:** every proof binds the exact Group, stream, epoch, event/intent identity, and applicable Company/Business scope from the canonical envelope.
6. **Idempotency:** retries and unknown outcomes resolve the same stable identity; they do not create a second logical intent, receipt, or checkpoint.
7. **Data minimization:** history proofs contain only approved payload-free event metadata and digests; no raw task payload, provider response, confidential document, credential, secret alias, or private key.
8. **Independent authority:** proof and checkpoint state are not solely stored in the local audit database or a backup/rollback domain controlled by the same local database administrator.

## 3. Versioned proof records

The exact serialization and cryptographic profile must be selected through security review. The following logical fields are required; names are illustrative and do not commit the implementation to a language or provider.

### 3.1 Committed-history manifest

A manifest must bind:

- manifest schema version and witness protocol version;
- stable manifest ID;
- Group ID, stream ID and positive stream epoch;
- trusted starting checkpoint identity, sequence and hash;
- first and last included committed sequence;
- committed record count and page count;
- final head sequence and event hash;
- canonicalization/hash profile identifiers;
- ordered-history root/digest and its algorithm identifier;
- prior manifest/checkpoint digest or an explicit genesis/epoch-transition reference;
- issue time, signing-key identifier and signature-algorithm identifier;
- cryptographic authenticator/signature over the canonical manifest bytes.

A manifest for a retained partial range must identify its trusted starting checkpoint. It must never describe a truncated suffix as a complete stream. A full-history claim is valid only from the approved genesis point or a previously verified checkpoint whose continuity and retention policy are independently evidenced.

### 3.2 Committed-history entry

Each enumerated committed entry must bind, at minimum:

- intent ID and event ID;
- Group ID, stream ID and epoch;
- positive sequence;
- previous hash and event hash;
- immutable canonical-envelope digest;
- committed state and witness protocol version;
- the manifest ID and range to which the entry belongs.

The witness proof need not duplicate the full audit payload-free event envelope if the independently governed recovery source retains that complete metadata. The recovery-source contract remains authoritative for reconstructable event metadata. The witness history must still bind enough immutable identity and digest information to compare every recovered record.

### 3.3 Page and cursor

A paginated response must bind:

- manifest ID, stream ID and epoch;
- page number and stable page identity;
- first/last sequence and entry count;
- ordered page digest and prior-page digest or equivalent chaining proof;
- next cursor or explicit end-of-range marker;
- a proof/authenticator covered by the manifest root or an approved signature.

Cursors must be opaque, scope-bound, manifest-bound and stable for retries. Reusing a cursor with a different stream, epoch, manifest, or caller scope must fail closed.

### 3.4 Authenticated final receipt

A production receipt must be a verifiable cryptographic statement, not only a data class. It must bind:

- receipt schema version;
- intent ID, event ID, stream ID and epoch;
- sequence, previous hash and event hash;
- final state (`COMMITTED`) and witness version;
- associated manifest/checkpoint identity where applicable;
- issued-at time;
- signing-key ID and signature-algorithm ID;
- authenticator/signature over canonical receipt bytes.

The verifier must reject unsigned receipts, unknown algorithms, untrusted or revoked keys, invalid signatures, mismatched scope, expired/revoked trust material under policy, and any immutable-field mismatch. Algorithm agility must not mean accepting arbitrary algorithms supplied by the receipt.

## 4. Proposed provider-neutral port semantics

The following are conceptual operations for a separately versioned extension. They are not additions to the existing `AuditAppendWitnessStore` until the proposal is reviewed and approved.

| Operation | Required semantics |
|---|---|
| `read_committed_history_manifest(stream_id, epoch)` | Return an authenticated manifest for an exact stream epoch, or an explicit unavailable/unverifiable error. Never synthesize an empty genesis state. |
| `list_committed_history(stream_id, epoch, manifest_id, after_sequence, limit)` | Return ordered committed entries bound to the exact manifest and cursor. Pagination must expose continuity, count and completion; silent omission is prohibited. |
| `verify_history_manifest(manifest, trust_context)` | Verify canonical bytes, signature/authenticator, trust policy, key validity/revocation, scope and manifest structure. |
| `verify_history_page(page, manifest, trust_context)` | Verify page-to-manifest binding, page integrity, ordering, cursor and completeness metadata. |
| `verify_final_receipt(receipt, trust_context)` | Verify the cryptographic receipt and exact event/intent/stream/epoch/sequence/hash binding. |
| `read_trusted_checkpoint(stream_id)` | Read the previously accepted monotonic high-water mark and its authenticated evidence from an independent trust/rollback domain. |
| `advance_trusted_checkpoint(expected, candidate)` | Atomically compare-and-set a strictly newer verified checkpoint; stale, duplicate-conflicting or lower candidates fail closed. |

The platform should keep history retrieval, cryptographic verification, trust-policy resolution and monotonic checkpoint custody as distinct responsibilities. A concrete interface may compose them, but must not hide which component owns each trust boundary.

## 5. Completeness verification

Before accepting a history export as complete, an independent verifier must:

1. Authenticate the manifest using separately trusted verification material.
2. Verify exact Group, stream, epoch, trusted starting checkpoint and requested range.
3. Retrieve all pages using the same manifest ID and stable cursors.
4. Verify every page's authenticity/integrity and manifest binding.
5. Prove that page ranges are contiguous, non-overlapping and collectively equal the manifest's declared range.
6. Prove that entry count and page count equal the manifest declarations.
7. Reject duplicate intent IDs, duplicate event IDs, duplicate sequence values, gaps, reordering, missing pages, extra entries and scope changes.
8. Recompute or independently verify every previous-hash link and the ordered-history root/digest.
9. Verify the terminal sequence/hash equals the manifest high-water mark.
10. Cross-check every witness entry against the independent recovery-source record and local chain where available.
11. Persist the verified manifest identity as the new trusted checkpoint only after all checks succeed.

A page iterator reaching end-of-file is not proof of completeness. The manifest's authenticated counts/range/root and the verifier's continuity checks are required.

## 6. Anti-rollback and epoch transitions

A trusted checkpoint must be monotonic for each governed stream:

- sequence may advance only by a verified history extension;
- a lower sequence or older manifest is a rollback conflict;
- the same sequence with a different hash/root is a hard integrity conflict;
- an epoch may not decrease or reset implicitly;
- a new epoch requires an explicit, authenticated transition record binding the prior epoch's final checkpoint, the new epoch identity, reason, authorizing authority and effective time;
- restoring an older local database or witness backup must not lower the independently trusted checkpoint;
- checkpoint advancement uses atomic compare-and-set and stable candidate identity;
- unknown checkpoint-write outcomes are resolved by rereading the same candidate identity.

The trusted checkpoint must survive rollback of the local audit database and its ordinary backup set. Its trust/administrative boundary must be documented. A local cache or SQLite row in the same rollback domain is not an anti-rollback authority.

If the witness provider itself cannot prove monotonic history against its own administrative rollback, the architecture must identify a separate independent checkpoint/anchor authority. That is a risk and Owner decision, not an assumed property.

## 7. Cryptographic trust and key lifecycle boundary

This contract does not choose a signature scheme, hash algorithm, KMS/HSM, certificate format, or key hierarchy. A production proposal must separately specify:

- approved algorithms and canonicalization versions;
- trust-root bootstrap and independent verification-material distribution;
- key identifiers, activation windows, rotation, retirement and revocation;
- compromised-key handling and historical verification policy;
- signing and verification role separation;
- time-source assumptions and timestamp semantics;
- auditability of key administration;
- verifier behavior during trust-service outage;
- algorithm migration and long-term evidence re-verification.

The verifier must fail closed when trust material is unavailable or cannot establish authenticity. It must not accept a receipt merely because the event hash matches local data.

## 8. Required conformance tests

A reference conformance suite should use deterministic test signers/verifiers and synthetic streams to prove:

1. valid manifest, pages and receipt verify under the configured test trust policy;
2. missing, duplicate, reordered, overlapping and omitted history entries are rejected;
3. page-count, record-count, range, cursor and root mismatches are rejected;
4. previous-hash discontinuity and terminal-head mismatch are rejected;
5. stale manifest, lower sequence, stale backup and lower checkpoint are rejected;
6. same-sequence/different-hash and conflicting epoch transition are rejected;
7. invalid signature, altered canonical bytes, unknown algorithm, wrong key ID, revoked key and wrong scope are rejected;
8. concurrent checkpoint advances yield one valid winner and no rollback;
9. lost responses resolve the same manifest/receipt/checkpoint identity idempotently;
10. recovery-source records cross-check exactly with witness history and local audit chain;
11. verifier restart preserves the independently trusted high-water mark;
12. an unavailable witness, recovery source or trust verifier produces an explicit degraded/fail-closed result.

These tests prove protocol behavior in the reference conformance harness only. They do not prove independent durability, production cryptographic security, key custody, retention, provider failure domains or operational acceptance.

## 9. Acceptance sequence and non-authorization

Recommended sequence:

1. Architecture/security review this proposal and approve or reject the versioned extension semantics.
2. Define the exact immutable data types, canonicalization, versioning and verifier/checkpoint ports.
3. Implement deterministic reference test doubles and adversarial conformance tests.
4. Update the append-witness and recovery-source contracts with the approved extension.
5. Evaluate candidate production failure domains and trust/key custody separately; no provider is selected by this document.
6. Require production adapter conformance, independent restore/rollback exercises, operational runbooks and explicit Owner acceptance under #521/#455 before activation.

This proposal does not modify runtime APIs, grant permissions, create credentials, select a provider or algorithm, authorize paid usage, move confidential data, or permit production deployment. W1 1B remains open until complete-history proof, authenticated receipts, independent monotonicity, independent recovery evidence and operational acceptance are demonstrated.
