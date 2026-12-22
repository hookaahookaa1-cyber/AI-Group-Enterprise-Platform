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
