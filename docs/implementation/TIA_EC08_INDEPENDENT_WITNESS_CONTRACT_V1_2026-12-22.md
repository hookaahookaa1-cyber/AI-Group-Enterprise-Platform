# TIA EC-08 Independent Witness Contract v1

**Date:** 22 December 2026  
**Status:** TIA-owned typed contract and reference coordinator implemented; production witness adapter NOT SELECTED / NOT ACTIVATABLE  
**Decision:** Owner accepted Option B — dedicated TIA port, records, envelope binding and coordinator.  
**Source event:** `tia.tool.invoke`  
**Policy:** D05-W1-FND061-001

## 1. Ownership and separation

This contract is owned by TIA EC-08. It does not import, instantiate, or reuse Group Tool EC-10's `PreparedGroupToolAuditEvent`, `AuditAppendWitnessIntent`, `AuditAppendWitnessReceipt`, `AuditAppendWitnessStore`, local SQLite chain, stream identity or coordinator.

The implementation is in `src/tia/agents/audit_witness.py`:

- `TIAAuditWitnessIntent` and `TIAAuditWitnessReceipt` are TIA-specific immutable records.
- `TIAAuditWitnessStore` is the provider-neutral five-operation adapter contract: `read_intent`, `read_head`, `prepare_intent`, `finalize_intent`, `list_prepared`.
- `TIAAuditWitnessCoordinator` owns the lifecycle and verifies exact event/receipt binding.
- `InMemoryTIAAuditWitnessStore` is a test-only reference implementation; it is not a production adapter.

Only lifecycle concepts are shared: stable intent, compare-and-set stream head, PREPARED, exact primary read-back, COMMITTED receipt and same-identity recovery.

## 2. Immutable binding

The witness intent binds:

- Stable intent ID: `tia.ec08.witness:v1:<source_event_id>`.
- Exact stream ID: `tia.ec08.tool-invoke.v1`.
- Exact source event ID and complete `FoundationAuditEnvelopeV1.canonical_immutable_content()`.
- Sequence, previous hash and event hash.
- Monotonic witness-record revision and state (PREPARED v1, COMMITTED v2). The protocol/schema version is fixed separately by `TIA_AUDIT_WITNESS_VERSION = 1`.

The source event identity remains the TIA outbox identity. The witness layer never mints a replacement Foundation event ID or rewrites the source envelope. The store adapter contract requires linearizable exact intent/head reads, durable compare-and-set PREPARE, durable COMMITTED finalization with atomic head advancement, and complete enumeration of unresolved PREPARED intents for the requested stream. The current reference store demonstrates semantics only.

## 3. Canonical event hash

The v1 event hash is SHA-256 over this domain-separated, length-framed byte sequence:

1. UTF-8 domain string `tia-ec08-independent-witness:v1`, followed by NUL.
2. Stream ID as UTF-8, preceded by its 4-byte unsigned big-endian byte length.
3. Sequence as an 8-byte unsigned big-endian integer.
4. Previous hash as ASCII, preceded by its 2-byte unsigned big-endian byte length.
5. Complete canonical Foundation envelope as UTF-8, preceded by its 8-byte unsigned big-endian byte length.

Genesis is sequence 0 and previous hash `00` repeated 32 bytes (64 hexadecimal zero characters). Sequence starts at 1. The stream head advances only when the same PREPARED intent is finalized COMMITTED. A stream permits at most one unresolved PREPARED intent; this deliberately serializes v1 until a later version defines safe partitioning.

The event hash is an integrity-link value, not a digital signature or proof of independent custody.

## 4. Required lifecycle

For a D05 `WITNESS_REQUIRED` event:

1. Read the same stable witness intent. If absent, read the TIA stream head and prepare an intent with expected-sequence/hash compare-and-set.
2. Verify the returned intent against exact source identity, stream, sequence, previous hash, canonical envelope and recomputed event hash.
3. Read the exact Foundation event. A matching immutable event is accepted. A conflicting event blocks and quarantines. Only authoritative `NOT_FOUND_COMPLETE` permits append.
4. Append the exact same Foundation envelope. Verify receipt identity and complete immutable content. For COMMITTED, perform exact primary read-back and require FOUND_MATCH.
5. Finalize the same witness intent and verify an exact COMMITTED receipt bound to intent, stream, sequence, source event, event hash and envelope digest.
6. Only after that receipt is verified may the TIA source outbox become DELIVERED and ToolBroker proceed to adapter entry.

READ_ONLY remains Foundation-only. Role-only / UNKNOWN_NOT_PROVABLE is not converted into an attributable actor by the witness.

## 5. Unknown outcomes and conflict handling

- Lost PREPARE acknowledgement: read the same intent ID and compare all immutable fields. Never create a replacement.
- Lost Foundation append acknowledgement: read the same exact Foundation identity. MATCH resolves; UNKNOWN remains blocked; only complete absence permits same-identity append.
- Lost FINALIZE acknowledgement: read the same intent ID and require COMMITTED with the exact event hash.
- Conflicting intent/event/receipt: fail closed; source outbox is quarantined on typed witness conflict.
- Any incomplete/unknown lookup or unavailable witness: source outbox remains PENDING; ToolBroker adapter entry remains blocked.
- A COMMITTED witness whose exact Foundation event is absent is treated as a restore/loss discrepancy and remains blocked. The coordinator does not silently append or recreate identities.

## 6. Composition and activation boundary

The PostgreSQL ToolBroker builder accepts an optional caller-supplied `witness_store` and composes the TIA coordinator into the typed relay. No provider is supplied by default. With no witness store, WITNESS_REQUIRED stays PENDING and the adapter does not run.

The current reference implementation and tests establish contract ordering and same-identity recovery semantics only. They do not establish:

- Durable witness persistence or independent physical/administrative/credential failure domain.
- Cryptographic receipt authenticity, authenticated committed-history enumeration or complete-history proof.
- Independently trusted monotonic checkpoint, anti-rollback, backup/restore/failover or disaster recovery.
- A concrete production adapter, production provider, keys, trust root, retention, operational coverage or live Foundation service.

Those remain separate architecture/security/Owner production decisions. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`. No deployment, external service or production release is authorized by Option B acceptance.


## 7. Exact D05 coordinator allowlist — PR #1964

PR #1964 merged as `86a7caf35c3b8643d1a62bc41b730da8ee6a90ac`.

The coordinator itself now enforces the exact finite WITNESS_REQUIRED policy references (INTERNAL_WRITE and EXTERNAL_SIDE_EFFECT), fixed source system `tia.tool_broker`, fixed producer action `tia.tool.invoke`, the eight D02-selected outcomes and `actor_kind=worker`. It does not accept a role actor or a lookalike/malformed policy reference, even when called outside the PostgreSQL outbox relay.

The TIA Agent Runtime suite now includes the witness coordinator and PostgreSQL ToolBroker composition tests. Exact-head validation passed 305 unit tests plus Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.


## 8. Full-history integrity verifier — merged in PR #1966, 22 December 2026

The TIA witness store contract adds `list_intents(stream_id)` so a verifier can inspect the complete history exposed by the adapter, not only unresolved PREPARED rows.

`TIAAuditWitnessHistoryVerifier` checks:
- Fixed TIA stream and exact source namespace/action/policy/outcome/worker actor for every record.
- Canonical immutable envelope JSON and stable source-event/intent identity.
- Contiguous committed sequence from genesis, previous-hash linkage and domain-separated event hash.
- Exactly one optional PREPARED tail at the next sequence; it is not counted as committed and does not advance the head.
- Exact agreement between the enumerated committed chain and adapter-reported stream head.
- Duplicate source-event IDs, unclassified lifecycle rows, missing records, malformed head, altered envelope/hash and rollback-shaped head discrepancies fail closed.

Its result is explicitly a **local integrity report only**. `authenticated=false`, `completeness_attested=false`, and `anti_rollback_protected=false`. Because the adapter supplies both enumeration and head, a malicious or restored adapter could omit a suffix and return a self-consistent older head. The verifier does not solve that trust problem.

The next contract layer must introduce an authenticated checkpoint/attestation and an independently retained monotonic anchor, with key custody and failure-domain ownership still unselected. Do not label this local verifier an authenticated history proof.


PR #1966 merged as `6a6e8bd4e3c32ee6859327a38fc7d9068a86ea27`. Exact-head validation passed 310 TIA Agent Runtime tests, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger. The PREPARED-tail test verifies that an unresolved intent is reported without counting it as committed.


## 9. TIA authenticated-proof reference profile — selected for conformance

**Technical disposition:** select RFC 8785 JCS + SHA-256 domain-separated digests + Ed25519 signatures as the TIA EC-08 reference-conformance profile. This reuses the established standards/profile already used elsewhere in the repository, but not Group Tool event models, identities, streams, stores, receipts or trust records. TIA proof domains are separately namespaced:

- `TIA-EC08/AUDIT-WITNESS/MANIFEST/v1`
- `TIA-EC08/AUDIT-WITNESS/PAGE/v1`
- `TIA-EC08/AUDIT-WITNESS/RECEIPT/v1`
- `TIA-EC08/AUDIT-WITNESS/CHECKPOINT/v1`
- `TIA-EC08/AUDIT-WITNESS/EPOCH-TRANSITION/v1`
- `TIA-EC08/AUDIT-WITNESS/KEY-DELEGATION/v1`
- `TIA-EC08/AUDIT-WITNESS/KEY-REVOCATION/v1`
- `TIA-EC08/AUDIT-WITNESS/KEY-ID/v1`

The signature/hash preimage is the ASCII domain label, one zero byte, then exact RFC 8785 canonical UTF-8 bytes. The canonicalizer rejects duplicate JSON members, non-finite values, unsafe integers, invalid surrogate content and Python-only values. Algorithms are fixed by the v1 domain enum; untrusted records cannot negotiate another algorithm.

Implementation: `src/tia/agents/audit_witness_proof.py`. It accepts injected Ed25519 keys only and never provisions or stores private key material. The optional `audit-proof` dependency extra supplies `cryptography` and `rfc8785`; the focused TIA workflow installs this extra and runs independent TIA proof vectors, including RFC 8785 serialization and RFC 8032 Ed25519 vectors.

This is a delegated technical choice for reference conformance, not a production trust-root or signing-key custody decision. No root key, delegated signing key, KMS/HSM, provider, external service, key rotation authority, deployment or production witness is selected. Authenticated manifests/receipts, independently trusted checkpoint custody and anti-rollback remain to be implemented and tested.


## 10. Signed history manifest/page/final-receipt reference verifier — merged in PR #1969

`src/tia/agents/audit_witness_history.py` introduces TIA-owned manifest, page, committed-entry, trusted-start-checkpoint, final-receipt and verified-history records.

The verifier requires the caller to supply:
- the exact expected `scope_ref`, stream and epoch through a `TIAWitnessTrustedCheckpoint`;
- the public key resolved through an independently trusted channel, plus its expected TIA key ID;
- the complete page tuple pinned to the signed manifest.

It verifies the Ed25519 manifest signature; exact starting-checkpoint binding; fixed JCS/SHA-256/Ed25519 profile; page count/order/unique IDs/cursor continuity; page digest chain and signed terminal root; exact scope/epoch/manifest binding; contiguous event sequence and previous-hash linkage; unique event and intent IDs; and final head/count agreement. Final receipts are separately verified for signature and exact intent/event/scope/stream/epoch/sequence/hash/manifest/checkpoint binding.

The verifier's `authenticated` and `completeness_attested` flags mean the supplied signed manifest and all its declared pages verify relative to the caller-supplied trusted starting checkpoint. They do **not** establish that the signing key is independently trustworthy, that the provider's signed manifest is truthful about retained storage, or that the checkpoint itself is anti-rollback protected. The result keeps `anti_rollback_protected=false`. Root delegation/revocation, monotonic checkpoint CAS, provider snapshot/durability, independent storage/admin custody and restore/failover remain separate gates.


PR #1969 merged as `fc493b6265569b2bb635374658360a9085dceb4e`. Exact-head validation passed 329 TIA Agent Runtime tests, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger. The verifier accepts only caller-resolved public keys and exact caller-supplied trusted starting checkpoints; it does not implement root delegation or checkpoint persistence.


## 11. TIA root-signed key trust and epoch policy — merged in PR #1971

`src/tia/agents/audit_witness_trust.py` adds TIA-specific root-signed key delegation, key revocation and epoch-transition reference records.

- A caller-pinned root public key verifies each delegation/revocation/epoch-transition signature.
- Delegations bind the exact TIA scope, stream, epoch, one of the finite purposes (`tia-ec08-history-signing`, `tia-ec08-checkpoint-signing`) and inclusive sequence range.
- The delegated public key bytes must derive the declared TIA key ID.
- Resolution requires exactly one matching delegation; overlap/ambiguity fails closed.
- Revocation with a known boundary blocks at and after the effective sequence; an unknown compromise boundary revokes the key for all sequences.
- Epoch transition must be root-signed, bind the exact prior trusted checkpoint and advance exactly one epoch; the new epoch begins at sequence zero and carries the prior terminal hash.

This is trust-policy verification, not trust bootstrap or custody. The root public key is supplied by the caller; no root private key, production key service, root pin distribution, durable revocation registry or checkpoint store is created. Epoch transition does not itself persist or advance a trusted checkpoint.


## 12. Monotonic trusted-checkpoint CAS reference — merged in PR #1972; proof-boundary correction in PR #1974

`src/tia/agents/audit_witness_checkpoint.py` defines a TIA-owned checkpoint attestation, provider-neutral `TIAWitnessCheckpointStore` CAS port, coordinator and in-memory test adapter.

The coordinator accepts the signed manifest and page tuple, resolves the exact history-signing key from the root-signed TIA delegation set, and verifies the manifest/pages itself against the caller's exact expected current checkpoint. It does not trust a caller-constructible `VerifiedTIAWitnessHistory` data object. The candidate attestation binds scope, stream, epoch, terminal sequence/hash, verified manifest digest, prior checkpoint ID/sequence/hash, issue time and signing key ID. It resolves exactly one root-delegated key for `tia-ec08-checkpoint-signing`, verifies the Ed25519 checkpoint signature, and then requires an atomic store compare-and-set. Same-candidate retries are idempotent; unknown CAS responses are resolved by reading the same candidate head and exact stored attestation. Stale expected heads, same-sequence forks, rollback, gaps in the verified history binding, and conflicting checkpoint identities fail closed.

The reference store is in-memory and test-only. The port contract requires a production adapter to provide durable atomic CAS, exact read-after-write, idempotency and an independent administrative/rollback domain. This PR does not create that adapter. The current reference only advances within the same epoch; root-signed epoch transition verification is implemented separately but not yet composed with checkpoint-store epoch advancement.


PR #1971 merged as `8f7e86a9dbea6fc68a8dc888400b4e3d4d5336d0`; exact-head CI passed 338 TIA Agent Runtime tests, Final Enterprise Batch Acceptance and Project Activity Ledger. PR #1972 merged as `f69d40490944c913019e3a2da130166803bb04fc`; exact-head CI passed 347 TIA Agent Runtime tests, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.


PR #1974 merged as `9f9eb1c6fdd6953edec60306a4baaab3cd030236`. The checkpoint coordinator now verifies the signed history manifest/pages itself using a separately delegated `tia-ec08-history-signing` key, then verifies the checkpoint candidate with a distinct `tia-ec08-checkpoint-signing` key. It no longer accepts a caller-constructed verified-history result as evidence. Exact-head validation passed 347 TIA Agent Runtime tests, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.


## 13. Checkpoint key identity and read-back UNKNOWN hardening — PR #1976

PR #1976 merged as `447ac590e96dcc29b3790ba987c50c430b0b0904`.

- The checkpoint attestation's `signing_key_id` must equal the key ID derived from the exact root-delegated public key used to verify its Ed25519 signature. A correctly signed body carrying a mismatched key identifier is rejected.
- If the store accepts/possibly accepts CAS but the subsequent exact trusted-head read-back is unavailable, the coordinator raises typed `TIAWitnessCheckpointUnavailable`. The outcome is not downgraded to a generic exception or success.
- Added regression tests for delegated key-ID mismatch and post-CAS read-back failure.

Exact-head CI passed 349 TIA Agent Runtime tests, TIA DB2-L AST Census, W1 D05 AST Census, Final Enterprise Batch Acceptance and Project Activity Ledger.

These remain reference-contract tests. A durable independent checkpoint provider, production root custody and anti-rollback failure-domain proof remain absent.


## 14. Root-authorized epoch transition composed with checkpoint CAS — PR #1978

PR #1978 merged as `a0dd9e1f7ea60171067032b465f53c44eb4b3384`.

- The checkpoint coordinator now invokes the TIA root-signature epoch-transition verifier against the exact currently trusted prior checkpoint.
- The checkpoint store contract includes atomic `advance_epoch`; the reference store retains the immutable transition under its stable transition ID and advances to the exact new epoch checkpoint.
- Enforced one-step epoch increment, sequence-zero new epoch, inherited prior terminal hash and exact prior checkpoint identity.
- Exact same-transition retry is idempotent. Lost CAS response is resolved against the same transition ID and target checkpoint; unknown outcomes remain unavailable/blocked.
- Tests cover valid transition, wrong prior checkpoint, epoch skip, altered start, invalid root signature, exact replay and lost response.

Exact-head CI passed 354 TIA Agent Runtime tests, TIA DB2-L AST Census, W1 D05 AST Census, Final Enterprise Batch Acceptance and Project Activity Ledger.

The in-memory implementation remains test-only. No durable production epoch/checkpoint store or independent anti-rollback authority is present.
