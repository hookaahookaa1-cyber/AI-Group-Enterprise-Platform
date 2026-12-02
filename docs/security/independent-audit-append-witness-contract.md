# Independent Audit Append-Witness Contract

**Status:** Proposed engineering contract; not a production implementation or provider selection.  
**Scope:** Detect loss of the local audit-chain tail even when the lost events had not yet reached the periodic audit-chain checkpoint.

## 1. Problem statement

The existing independent chain anchor proves that the local chain has not diverged from the last checkpoint successfully written to the independent store. It cannot prove that later local events ever existed if those events disappear before the next checkpoint.

Example: the independent checkpoint is at sequence 12; local events 13–15 are committed; the local database is restored from a backup ending at 12. Comparing the local head with the periodic checkpoint alone cannot distinguish this restore from a legitimate state in which events 13–15 were never appended.

A relay cursor stored only in the same local database does not solve this problem: it is rolled back with the database.

## 2. Required independent evidence

Introduce an **append-witness stream** in the independently controlled audit-anchor trust domain. It is distinct from the periodic chain checkpoint and must survive loss or rollback of the local audit database.

For each accepted audit append, the witness stream records a minimal, immutable envelope:

- Group / tenant scope identifier.
- Monotonic per-stream sequence.
- Stable event identifier and an irreversible digest of the idempotency key (never the raw key).
- Event hash and previous-event hash.
- Append-intent identifier and state (PREPARED, COMMITTED, or an explicitly governed terminal exception).
- Witness creation time and authenticated receipt / version.
- Schema and hash-algorithm versions.

It must not store raw audit payloads, secrets, credentials, personal data, or business documents. The witness is evidence of existence and ordering, not a replacement copy of the audit record.

The witness service must provide atomic compare-and-set or equivalent serialization per stream, durable read-after-write, idempotent retry by stable intent ID, authenticated receipts, anti-rollback history, and independently retained recovery evidence. A local SQLite table or a second table in the same database is not independent evidence.

## 3. Append protocol

All audit appends covered by this control must pass through one serialized, fail-closed protocol:

1. **Authorize and prepare:** revalidate the Foundation-issued session and explicit scoped audit permission before persisting even a local outbox row. Determine the next sequence, stable event ID, previous hash, and event hash. Pass only the privacy-minimized canonical envelope to the independent witness adapter; never pass the full local audit event. Persist a PREPARED witness using an atomic expected-head check. Do not stage or append locally if Foundation authorization fails, and do not append locally if the witness cannot confirm the prepare.
2. **Resolve uncertain prepare:** if the write response is lost, read by the same intent ID and verify the exact envelope. Never allocate a new sequence or intent merely because the response is unknown.
3. **Commit locally:** append the exact witnessed event to the local audit chain in a durable transaction. Enforce uniqueness for group + sequence + event ID + intent ID. The event must match the witness envelope byte-for-byte at the canonical-envelope level.
4. **Finalize witness:** mark the intent COMMITTED with a durable receipt after the local transaction commits. If this response is lost, reread the same intent and reconcile; do not create another witness.
5. **Acknowledge caller:** acknowledge the audit append only after the protocol reaches a state whose durability is proven by the configured contract. An implementation must state explicitly whether the local commit plus PREPARED witness is sufficient for acknowledgment or whether COMMITTED finalization is required. The safe default is to require finalization and fail closed.

The protocol must serialize sequence allocation and witness advancement. Parallel writers must not reserve the same next sequence or produce competing previous-hash values. The current reference implementation uses one global stream; it does not yet provide independently sequenced per-group streams. The stream identity and its relationship to Group / tenant scope must be explicit: the current SQLite reference sink computes one global row-order hash chain, so an implementation must not assume independent per-group sequence numbers without first changing and migrating the chain model. Every witness envelope must bind the stream identity and Group / tenant scope.

## 4. Recovery and reconciliation

On startup, before accepting new audit appends or declaring the audit subsystem healthy:

- Read and authenticate the independent witness high-water mark and relevant intent history.
- Verify the local chain continuously from its trusted checkpoint.
- Compare every local event in the witnessed range against its witness envelope.
- Detect a local head below the witnessed high-water mark as AUDIT_WITNESS_AHEAD_OF_LOCAL.
- Detect a local event missing from the witness stream, a mismatched hash / event ID / previous hash, duplicate sequence, or non-contiguous witness history as a hard integrity failure.
- Resolve PREPARED intents by checking whether the exact local event committed. If it did, finalize the witness idempotently. If it did not, replay only from an independently durable, integrity-checked local outbox containing the exact canonical event; otherwise stop and require controlled recovery. Never silently skip, renumber, or reuse the witnessed sequence.
- Keep the append path disabled while any unresolved intent, sequence gap, anchor mismatch, witness mismatch, or unknown external write outcome remains.

A restore that ends below the independent witness high-water mark must be detected even if it ends exactly at the last periodic chain checkpoint. The witness stream proves that later appends were accepted.

## 5. Failure semantics

| Failure point | Required behavior |
|---|---|
| Witness unavailable before prepare | Do not append locally; fail closed |
| Prepare committed but response lost | Read same intent; do not allocate another |
| Prepare committed, process crashes before local commit | Recover exact intent; replay only from durable outbox, otherwise quarantine |
| Local commit succeeds, finalize response lost | Read same intent and verify local event; finalize idempotently |
| Local backup restored behind witness high-water | Raise AUDIT_WITNESS_AHEAD_OF_LOCAL; block writes |
| Local event differs from witness envelope | Integrity incident; block writes |
| Witness history truncated, rolled back, or unverifiable | Treat independent evidence as unavailable/compromised; block writes |
| Concurrent append attempts | Per-stream serialization/CAS; one winner, loser rereads and retries with a newly validated envelope |
| Provider timeout with unknown write outcome | Preserve intent identity and resolve by read-after-write; never blind-retry with a new identity |

## 6. Relationship to periodic chain anchors

Append witnesses and periodic chain anchors solve different problems:

- **Append witness:** records the existence and order of every accepted event, closing the unanchored-tail detection gap.
- **Periodic chain anchor:** commits a compact checkpoint of the local hash chain and supports efficient verification / recovery.

The periodic anchor must never advance beyond a fully verified, contiguous local chain whose corresponding append witnesses are reconciled. The witness high-water mark must never be inferred from the periodic anchor or stored solely in the local audit database.

## 7. Security, operations, and privacy controls

- Foundation authorization must bind group, workload principal, capability, environment, and expiry for prepare, finalize, read, and recovery operations.
- Use short-lived workload credentials; no caller-supplied approval booleans or ambient credentials.
- Witness receipts must authenticate the exact scope, sequence, intent, event hash, previous hash, state transition, and witness version.
- Independent history must support monotonic sequence verification, key rotation with controlled overlap/revocation, anti-rollback checks, retention, export, and restore drills.
- Emit payload-free operational signals for witness lag, unresolved intents, unknown outcomes, sequence gaps, and append-path blocks.
- Recovery requires separation between the executor, independent reviewer, and any Owner approval required by policy. No automated bypass or silent data repair.
- Define retention and data minimization before selecting a provider. Never send raw audit payloads to an external witness.

## 8. Acceptance tests required before implementation acceptance

1. Lose the local database after several events were witnessed but before periodic anchoring; restore an older backup and detect the witness-ahead condition.
2. Crash after witness prepare but before local commit; recover the same intent without sequence reuse or duplicate witness.
3. Crash after local commit but before witness finalization; reconcile and finalize exactly once.
4. Simulate unknown outcomes after prepare and finalize; resolve by read-after-write using the same intent ID.
5. Race concurrent appenders; prove unique contiguous per-stream sequence and correct previous-hash linkage, including isolation across distinct stream scopes.
6. Remove or reorder a witness entry; detect truncation, gaps, rollback, and hash-link mismatch.
7. Restore a matching local backup and prove verification succeeds without creating duplicate witness entries.
8. Make the witness unavailable; prove the append path fails closed and no un-witnessed local event is acknowledged.
9. Verify cross-group isolation and reject replay of an intent under another group, principal, environment, or event digest.
10. Verify privacy: witness records contain only the approved minimal envelope and no raw payload or credentials.

Tests must include process restart, crash boundaries, concurrency, unknown network outcomes, backup/restore, and a production-grade independent-store conformance environment. In-memory fakes are useful for deterministic unit tests but cannot establish independent durability or production readiness.

## 9. Migration note for the current reference sink\n\nThe current SQLite reference sink creates its event ID and timestamp inside record_attempt, calculates the hash inside the local transaction, and exposes a global row-order chain head. It does not accept a precomputed immutable event envelope, does not reserve a sequence in an independent service, and has no append-witness adapter. Implementing this contract therefore requires an explicit canonical event-preparation API, a durable stable intent/outbox identity, a local append API that accepts and verifies the prepared envelope, and a deliberate decision about global versus scoped chain streams. Do not bolt a witness call around the current method after its local commit: that ordering would leave the exact un-witnessed-tail gap this contract is intended to close.\n\n## 10. Explicit non-goals and current status

This contract does not select a provider, database, KMS/HSM, hosting platform, or paid service. It does not authorize credentials, subscriptions, live external calls, permission widening, confidential-data transfer, production cutover, or activation.

A provider-neutral append-witness protocol, a local SQLite recovery outbox, and deterministic in-memory conformance tests are implemented in the current reference branch. The independent witness store is still an in-memory test double, the local outbox is in the same SQLite database as the audit chain, and the runtime integration is not production-deployed. These components therefore do **not** establish independent durability or production readiness. Tail loss following rollback of the local database remains detectable only when a separately durable independent witness implementation is deployed and verified.


## 11. Adversarial reference-test increment (2026-12-02)

The adversarial test module `tests/test_group_tool_audit_witness_adversarial.py` adds deterministic checks for:

- Restoring a local SQLite backup older than the in-memory witness high-water mark and proving the next append is rejected rather than silently reusing the old sequence.
- Rebinding an existing stable intent to a different Group scope and rejecting the replay.
- Truncating the in-memory witness head and rejecting a subsequent append against the stale head.
- Mutating the stored prepared-envelope bytes and failing closed before local append.
- Preserving the current reference model's single global row-order stream: events from different Groups do not receive independent per-Group sequence heads.
- Witness unavailability during outbox recovery, leaving the local event pending and the local chain unchanged.

These are protocol/reference tests, not proof of an independently durable witness. In particular:

- The backup-rollback scenario retains an in-memory witness object across local database restoration; it does not prove persistence, authenticated read-after-write, or anti-rollback behavior across witness-service restart or backup restoration.
- The test double's private state is deliberately mutated to simulate truncation/tampering. A real adapter needs independently verifiable authenticated history and must detect those conditions without trusting local mutable state.
- The current receipt type is a plain data record. The protocol surface does not yet expose cryptographic receipt verification or a trust-root/key-rotation contract; authenticated receipt acceptance therefore remains unproven.
- The current reference sink uses a global chain. Cross-Group scope binding is tested, but independent per-Group stream concurrency and isolation are not claimed.
- The SQLite durable witness adapter remains test-only and shares local SQLite semantics; it is not an independent trust domain.

Accordingly, this increment improves deterministic adversarial coverage but does not close the production acceptance criteria in sections 7–10. A future independent adapter conformance environment must supply durable monotonic history, authenticated receipts, restart/restore tests, multi-process CAS, and independently retained evidence before any production-readiness claim.
