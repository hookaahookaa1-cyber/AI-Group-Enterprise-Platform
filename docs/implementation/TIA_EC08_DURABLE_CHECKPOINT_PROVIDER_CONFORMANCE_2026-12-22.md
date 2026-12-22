# TIA EC-08 Durable Checkpoint Provider Conformance and Independence Contract

**Date:** 22 December 2026  
**Status:** Technical acceptance contract — provider-neutral; no production provider selected  
**Applies to:** TIA-owned EC-08 witness history, trusted checkpoint CAS, root-authorized epoch transition  
**Authority:** Approved under TIA technical/programming delegation; does not authorize provider spend, credentials, production key custody, deployment or release.

## 1. Purpose

The reference implementation now verifies signed history, root-signed key delegations/revocations, signed checkpoint candidates, monotonic same-epoch CAS, and root-authorized epoch transitions. Its in-memory stores establish protocol semantics only.

This contract defines the minimum evidence a future durable checkpoint provider must satisfy before it can be composed into TIA. It deliberately does not select a database, cloud service, KMS/HSM, operator, account, region, or paid capability.

A durable store is not an independent anti-rollback authority merely because it is persistent or uses PostgreSQL. Independence must be demonstrated across the relevant administrative, credential, storage, backup/restore and failure domains.

## 2. Trust and failure-domain separation

A conforming production topology must identify and evidence, separately:

1. **Witness history domain** — durable TIA witness intents, receipts, stream head and authenticated enumeration/snapshot.
2. **Checkpoint authority domain** — durable monotonic trusted checkpoint and epoch-transition CAS.
3. **Signing trust domain** — root bootstrap/custody, delegated key custody, revocation authority and recovery procedures.
4. **Backup/restore domain** — backup operators, immutable retention controls, restore credentials and the source of truth used to authorize a restored state.

The checkpoint authority must not be rollbackable by the same ordinary credential, administrator action, database restore or storage snapshot that can roll back the witness history. If any domains share infrastructure, the design must document the shared failure modes and supply a separately controlled monotonic anchor that survives them.

A second table, schema, database, branch, region or project under the same effective administrator and credentials is not, by itself, proof of independence.

## 3. Required provider contract

A durable implementation of `TIAWitnessCheckpointStore` must provide:

- Linearizable exact `read_checkpoint(scope_ref, stream_id)`.
- Atomic compare-and-set for `advance_checkpoint`, binding the complete immutable signed attestation and exact expected prior checkpoint.
- Atomic compare-and-set for `advance_epoch`, binding the complete root-signed transition, exact prior checkpoint and exact target head.
- Stable identity idempotency: same identity plus byte-for-byte/equivalent canonical content returns the original committed result; same identity with different content is CONFLICT.
- No sequence regression, epoch regression, same-sequence fork, skipped epoch, or transition that does not begin at sequence zero and carry the prior terminal hash.
- Exact primary read-back after a write; a secondary/read replica or eventually consistent cache cannot prove COMMITTED.
- Typed outcomes distinguishing COMMITTED, CONFLICT and UNKNOWN. A timeout, lost acknowledgement, failover or unavailable primary is UNKNOWN until the exact identity is authoritatively reconciled.
- Caller-owned transaction semantics where supported, with explicit ownership and no implicit commit/rollback of caller transactions.
- Complete, authenticated checkpoint/transition history sufficient to verify the current trusted head and detect missing suffixes, not only a mutable latest-row read.
- Durable uniqueness and concurrency control across independent processes and failover nodes.

The adapter must preserve exact canonical attestation/transition bytes or a lossless representation sufficient to reconstruct and compare the complete immutable record. Hash-only equality is insufficient.

## 4. Independent monotonic anchor

The current provider-neutral CAS contract cannot itself establish independent anti-rollback. A conforming deployment must additionally supply a separately trusted monotonic anchor with:

- A trust identity and administrative/credential boundary distinct from the witness history store.
- A monotonic version or generation that cannot be decreased by restoring the history store.
- Exact binding to scope, stream, epoch, checkpoint ID, sequence, terminal hash and attestation/transition digest.
- Authenticated read-back and compare-and-set semantics.
- A documented recovery procedure for lost acknowledgements and anchor unavailability.
- A way to detect a restored provider that presents an older but internally self-consistent checkpoint.

The anchor's own backup, restore, key rotation, compromise and recovery model must be documented. A local database sequence, timestamp, WAL position, object version or self-reported head is not an independent anchor unless its trust and failure-domain properties are separately established.

## 5. Restore and failover rules

Restore is not automatically successful because the database starts and its local integrity checks pass.

- **Witness restored behind anchor:** refuse normal writes and history acceptance; quarantine the stream as rollback/restore discrepancy until an authoritative recovery proves the exact missing suffix or restores a state at least as new as the anchor.
- **Checkpoint store restored behind independent anchor:** fail closed; never lower the anchor to match the restored store.
- **Witness and checkpoint restored together:** detect the stale generation through the independent anchor; if the anchor is unavailable, state remains UNKNOWN and writes remain blocked.
- **Primary failover during CAS:** reconcile the exact stable checkpoint/transition ID against the new authoritative primary and anchor. Do not mint a replacement ID.
- **Split brain / dual primary:** reject conflicting successors; only a single linearizable CAS winner may be accepted. If uniqueness cannot be proved, quarantine.
- **Anchor unavailable:** no checkpoint advancement, no anti-rollback-protected claim, and no production witness acceptance.
- **Key compromise or revocation state unavailable:** apply the existing fail-closed TIA trust policy; do not infer that a key remains trusted.

No recovery path may silently rewrite prior attestations, truncate history, lower a checkpoint, recreate a lost identity, or mark an UNKNOWN transition committed without exact same-identity evidence.

## 6. Provider conformance test matrix

Every concrete adapter must run these tests against the real provider service and its supported failover/restore mechanisms, not only mocks:

| ID | Scenario | Required result |
|---|---|---|
| CP-01 | Two concurrent advances from the same prior head | Exactly one CAS winner; other is typed CONFLICT |
| CP-02 | Same checkpoint ID and exact signed content replay | Original attestation returned; no second transition |
| CP-03 | Same checkpoint ID with altered content | CONFLICT and no mutation |
| CP-04 | Lost COMMIT acknowledgement | UNKNOWN, then exact read-back resolves same ID |
| CP-05 | Primary read-back unavailable after write | UNKNOWN; no success claim |
| CP-06 | Stale expected checkpoint | CONFLICT |
| CP-07 | Lower sequence or lower epoch | CONFLICT |
| CP-08 | Same-sequence different hash | CONFLICT |
| CP-09 | Skipped epoch or nonzero target sequence | CONFLICT |
| CP-10 | Lost epoch-transition acknowledgement | Same transition ID resolves exact target |
| CP-11 | Concurrent epoch transitions from one prior head | Exactly one winner |
| CP-12 | Process restart after durable write, before acknowledgement | Exact identity read-back recovers result |
| CP-13 | Primary failover during CAS | No duplicate/fork; exact identity resolution |
| CP-14 | Restore witness history to an older snapshot | Independent anchor detects rollback; stream blocked |
| CP-15 | Restore checkpoint store to an older snapshot | Anchor mismatch; no anchor rollback |
| CP-16 | Restore both stores to the same old snapshot | Independent anchor still detects stale generation |
| CP-17 | Anchor unavailable during restore/recovery | UNKNOWN and fail-closed |
| CP-18 | Simulated split brain / two writable primaries | No accepted divergent heads; otherwise quarantine |
| CP-19 | History suffix omitted while local head is self-consistent | Authenticated completeness/anchor check rejects |
| CP-20 | Revocation/key-state source unavailable or stale | No new checkpoint accepted under unproven trust state |
| CP-21 | Caller-owned transaction abort | No false COMMITTED receipt; caller retains transaction ownership |
| CP-22 | Provider returns stale replica data after successful write | Stale read cannot be treated as exact primary read-back |
| CP-23 | Backup/restore operator credential can rewrite anchor | Independence test fails; provider not accepted |
| CP-24 | Backup, restore and failover drill with evidence capture | RPO/RTO and generation continuity demonstrated against explicit approved targets |

The test report must identify provider/version, topology, credentials/roles (without exposing secrets), failure injection, exact commit/version IDs, observed outcomes, and evidence-retention location. Synthetic adapter tests do not substitute for provider-level drills.

## 7. Acceptance evidence package

Before a provider can be marked conformant, the package must contain:

- Architecture and data-flow diagram showing all four domains and shared failure modes.
- IAM/administrative-role matrix and evidence of separation.
- CAS/transaction/read-after-write semantics from authoritative provider documentation plus executable tests.
- Backup, restore, failover and disaster-recovery runbooks and observed drill results.
- Independent anchor protocol, key trust/custody and revocation/recovery evidence.
- Exact provider conformance results for CP-01 through CP-24.
- Retention, deletion, legal hold and audit export decisions under the applicable Owner-reserved governance.
- Explicit residual-risk statement and operational ownership.

Until the package is complete, provider status is NOT ACCEPTED and production activation remains blocked.

## 8. Current implementation boundary and next safe work

Current code supplies the provider-neutral checkpoint protocol and test-only in-memory CAS reference, including same-identity recovery and root-authorized epoch transition. It does not provide durable independent storage, an independent monotonic anchor, production root custody, restore/failover evidence or provider-level conformance.

The next safe engineering work is to turn CP-01–CP-24 into a reusable adapter conformance suite and deterministic fault harness, then run it against a future approved provider. Do not add a same-database PostgreSQL adapter and label it independent. Do not provision a provider, create credentials, spend funds, deploy, or activate runtime without the reserved authorization.

**Current status remains:** Full PostgreSQL Agent Runtime `NON_ACTIVATABLE`; EC-08 cross-domain acceptance open; no production witness or checkpoint provider configured.


## 9. Synthetic coverage disposition and CP-24 provider drill record

### CP-19–CP-22 reference-model disposition

- **CP-19:** Synthetic authenticated-range model rejects an omitted sequence suffix even when the returned local head claims to be current. A real provider must additionally prove that the signed manifest and completeness authority cannot be truncated or replaced by the same compromised history domain.
- **CP-20:** Synthetic trust-state model blocks checkpoint authorization when revocation state is unavailable, stale relative to the required trust version, or explicitly revokes the signing key. A production implementation must obtain the minimum trust version from an independently trusted policy/anchor and verify signed revocation evidence under the pinned root.
- **CP-21:** **Not modeled against the current checkpoint port.** `TIAWitnessCheckpointStore` exposes read/CAS methods and has no transaction parameter or connection/transaction ownership contract. No transaction API is invented for the in-memory reference. A concrete provider adapter must declare whether caller-owned transactions are supported; if supported, it must prove abort leaves no committed checkpoint/receipt and does not commit or roll back the caller's transaction. If unsupported, the adapter must explicitly declare that limitation and the provider acceptance package must assess it.
- **CP-22:** Synthetic read-back model rejects replica reads as proof of COMMITTED and keeps mismatching primary read-back UNKNOWN. A provider test must identify the actual authoritative primary endpoint and demonstrate read-after-write behavior across failover.

These models are deterministic contract exercises only. They do not authenticate a real history service, revocation source, database primary, or provider.

### CP-24 — mandatory real-provider drill record (template)

No CP-24 drill has been run. Complete one record per approved environment and retain evidence in an Owner-authorized location.

| Field | Required evidence |
|---|---|
| Authorization | Owner decision reference, approved scope, date and permitted test window |
| Provider topology | Provider/service/version, region, primary/replica layout, witness/checkpoint/anchor/signing/backup domains |
| Identity separation | Role matrix, effective administrators, credential boundaries and proof of independent anchor administration (no secret values) |
| Baseline | Trusted scope/stream/epoch/checkpoint/sequence/hash/generation and provider version/commit identifiers |
| Backup | Backup mechanism, consistency point, immutable retention controls and backup operator identity |
| Failure injection | Exact restore/failover/split-brain scenario, actor, procedure and observed timestamps |
| Recovery | Restored primary and replica identities, authoritative read-back, anchor comparison, same-identity UNKNOWN resolution |
| Measurements | Observed RPO and RTO, units, measurement start/end definitions, data-loss window and service-unavailable interval |
| Continuity | Proof that generation never regressed, omitted suffix was detected, no fork was accepted and no replacement identity was minted |
| Result | PASS / FAIL / UNKNOWN per CP-14–CP-24, deviations and unresolved evidence |
| Retained evidence | Immutable evidence location, access policy, retention period and integrity digest |
| Operational ownership | Named accountable Owner/operator and escalation/recovery authority |

**Acceptance rule:** RPO/RTO targets must be explicitly approved before the drill; do not infer targets or call an unmeasured drill successful. Any unavailable anchor, ambiguous primary, unproven credential separation, missing suffix, or unresolved identity remains UNKNOWN/FAIL-CLOSED. CP-24 is not accepted until evidence covers restore, failover, generation continuity, anchor independence and the approved RPO/RTO targets.
