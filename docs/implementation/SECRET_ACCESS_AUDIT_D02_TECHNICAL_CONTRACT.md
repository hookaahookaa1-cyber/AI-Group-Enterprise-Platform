# Secret Access Audit — D02 Technical Contract

**Contract ID:** D02-W1-EC12-001  
**Status:** D02 technical baseline for bounded cross-department review; not runtime implementation authorization  
**Policy authority:** D05-W1-EC12-001 (approved W1-EC-12 disposition)  
**Technical evidence:** `SECRET_ACCESS_AUDIT_D02_TECHNICAL_ASSESSMENT.md`; current `src/group_foundation/secrets.py`, `src/tia/agents/secret_gateway.py`, and their focused tests  
**Scope:** Secret Access & Credential Material Lifecycle Audit (W1-EC-12) only

## 1. Purpose and authority boundary

This document converts the approved D05 EC-12 policy disposition into a versioned D02 technical contract for review. It defines event semantics, source boundaries, append/failure behavior, identity and enumeration requirements, and conformance cases F-01 through F-05.

It does **not** approve a runtime schema/API change, persistence provider, durable production adapter, cross-source bridge, retention period, legal hold/deletion, encryption/key custody, new permissions, replay/restore, deployment, or production activation. Current in-memory adapters remain test/development references only. Implementation follows bounded D01, D04, Architecture/Security and AD-040 review, plus any reserved Owner decision.

## 2. Governing invariants

1. **Separate evidence streams.** Foundation `AuditEvent`, Group Tool `PreparedGroupToolAuditEvent`, and Secret `SecretAccessAuditEvent` remain distinct event types and source streams. No automatic bridge, shared completeness claim, or substitution is implied.
2. **Source owns its decision.** The source that makes an authorization decision records it. TIA-local gateway denials belong to TIA gateway/application audit; Foundation authorization denials belong to Foundation authorization/audit; requests reaching `SecretAccessService` belong to the SecretAccessAuditEvent stream.
3. **No fabricated events.** A request rejected before `SecretAccessService` must not be represented as a SecretAccessAuditEvent. Preserve source identity and correlate cross-source evidence only when a trusted correlation/causation reference exists.
4. **Unknown is explicit.** Incomplete source mapping, enumeration, append acknowledgement, or terminal proof yields `UNKNOWN / NOT_PROVABLE` where completeness or absence is in question.
5. **Metadata only.** Never record secret bytes, plaintext credentials, tokens, private keys, retrieved material, secret-bearing request bodies, or unredacted provider exception text.
6. **No silent retry or false success.** An operation whose effect may have occurred but whose durable terminal audit acknowledgement is unknown must be reported as UNKNOWN and resolved by status/idempotency lookup, not blind replay.
7. **Fail closed for new sensitive operations.** A sensitive operation must not start unless the required durable audit-intent capability is available and its intent is acknowledged. This does not erase the post-operation failure window; that window is handled as UNKNOWN and reconciled without automatic repeated mutation.
8. **Denial remains denial.** If a denial-evidence append fails, preserve the authorization denial. Report the evidence-write failure through a separately governed operational exception/alert channel; do not replace the denial with an audit exception or convert it into an allow.

## 3. Event and operation contract

### 3.1 Logical event envelope

The future versioned event envelope must contain, at minimum:

| Field | Meaning | Constraint |
|---|---|---|
| `event_id` | Immutable identity of one logical audit event | Generated once at the trusted event boundary; stable across retries |
| `stream_id` | Logical Secret audit stream/partition identity | Opaque, stable, provider-neutral; partition topology remains undecided |
| `sequence` | Append order within the stream/partition | Positive monotonic integer assigned atomically with durable append |
| `schema_version` | Event contract version | Explicit and validated |
| `actor_id` | Trusted actor/principal reference | Minimized; never copied from untrusted task payload |
| `secret_id` | Minimized secret alias/reference | No secret value or provider path |
| `scope_key` | Exact business/resource scope | Preserve scope boundary |
| `action` | Lifecycle operation | Bounded action vocabulary |
| `operation_outcome` | Result of the secret operation | `succeeded`, `denied`, `not_found`, `provider_failure`, or `unknown` |
| `operation_result` | Optional safe result detail | e.g. staged/active/retired/allowed; normalized, non-secret |
| `version_id` | Version reference | Optional; include only when needed |
| `occurred_at` | Event occurrence time | UTC timestamp; descriptive, not ordering authority |
| `operation_id` | Idempotency/status-resolution identity | Stable across retries of the same logical operation |
| `correlation_id` / `causation_id` | Cross-source relationship | Optional; include only trusted supplied values |

The existing `outcome` field must not be silently reinterpreted. Any migration to `operation_outcome` / `operation_result` requires explicit compatibility mapping for current values (`staged`, `active`, `not_found`, `allowed`, `retired`, `denied`) and review of constructors, serializers and consumers.

### 3.2 Audit append result is not the operation result

The write contract must return a typed append acknowledgement with at least:

- `COMMITTED`: the exact event identity and stream sequence are durably acknowledged by the configured audit boundary.
- `REJECTED`: the append was definitively not committed.
- `UNKNOWN`: the append may have committed but acknowledgement was not established.

The append receipt binds `event_id`, `stream_id`, `sequence`, and contract version. A retry uses the same `event_id` and `operation_id`; it must return the prior result or a conflict, never create a second logical event. Provider-specific receipt signing, independent anchoring and trust bootstrap remain separate designs.

An audit append failure is not a secret-operation denial and is not proof that the secret operation failed. If the append itself cannot be recorded in the Secret stream, the operational exception channel must preserve the failure without copying secret material. Do not fabricate a successful SecretAccessAuditEvent to describe a failed append.

### 3.3 Mutation lifecycle and ambiguity

For secret write/stage, activation, and retirement:

1. Resolve and authorize the trusted actor, exact scope, resource and action.
2. Establish durable audit-intent readiness and append the intent under the stable `operation_id`; do not invoke the provider until the required intent acknowledgement is `COMMITTED`.
3. Invoke the provider with the same idempotency identity where the provider contract supports it.
4. Append the normalized terminal operation outcome using a stable event identity.
5. Return success only when the operation result and required audit acknowledgement are established.

If the provider may have completed but terminal audit append is `REJECTED` or `UNKNOWN`, return/record an explicit UNKNOWN outcome, preserve the operation identity, and expose a status-resolution path. Do not claim rollback, auto-repeat the mutation, or report ordinary success. Provider idempotency and operation-status capabilities must be validated before any future implementation is accepted.

For reads and version listing, apply the same source, outcome, metadata-minimization and append-acknowledgement rules. A read that returns secret material must never leak that material into the audit record or error channel.

## 4. Outcome and source mapping

| Situation | Authoritative source | Secret stream behavior |
|---|---|---|
| TIA local task/capability/alias/business-scope rejection | TIA gateway/application audit | No SecretAccessAuditEvent; retain source provenance |
| Foundation workload identity/assignment/permission denial | Foundation authorization/audit | No fabricated SecretAccessAuditEvent if service was not reached |
| SecretAccessService policy denial | SecretAccessAuditEvent | Record denied outcome at the service boundary |
| Secret/version not found after service entry | SecretAccessAuditEvent | Record not_found |
| Provider/storage failure after service entry | SecretAccessAuditEvent | Record normalized provider_failure; no raw exception text |
| Successful write/activation/read/list/retirement | SecretAccessAuditEvent | Record normalized successful outcome |
| Audit append failure or uncertain acknowledgement | Separate operational exception channel plus operation resolution state | Do not invent a committed event; classify operation UNKNOWN when its effect/terminal evidence is uncertain |

A cross-source logical attempt may have more than one source event. Correlate only when trusted identifiers exist; do not merge event objects or count each source event as a separate user attempt. Until source inventories, mapping and enumeration are proven complete, absence and overall attempt coverage remain UNKNOWN / NOT_PROVABLE.

## 5. Read-only enumeration contract

A separate least-privilege read port must provide pinned, bounded enumeration. It is not part of the mutation/write port.

### 5.1 Snapshot descriptor

A snapshot binds:
- `stream_id` and declared partition/scope;
- exact filter and authorization scope;
- opaque immutable `snapshot_id`;
- pinned high-water sequence;
- expected record count (or an equivalently strong provider-defined terminal completeness value);
- schema/contract version.

Concurrent appends after the pinned high-water mark are excluded from the snapshot.

### 5.2 Page contract

Each page binds the same snapshot, stream, filter and scope; returns records in strictly increasing sequence order; and supplies either a non-repeating opaque continuation cursor or an explicit terminal marker and terminal proof. Cursors must not be transferable across snapshots, streams, scopes or filters.

### 5.3 Fail-closed validation

Enumeration is incomplete and cannot support an absence claim if any of the following occurs:
- missing/changed snapshot binding or scope;
- cursor reuse, non-advancement, invalid cursor or page repetition;
- duplicate event ID, duplicate sequence, out-of-order sequence or sequence gap;
- count/high-water mismatch;
- missing terminal marker/proof;
- provider error, interruption or untrusted/incomplete source inventory.

A high-water sequence and count are completeness indicators, not cryptographic proof against a malicious provider. Authenticated manifests, independent trust anchors and anti-rollback custody require separate governance and are not selected here.

## 6. F-01–F-05 fault and conformance matrix

| ID | Injected condition | Required assertion |
|---|---|---|
| F-01 | Provider mutation succeeds; terminal audit append fails or acknowledgement is lost | Operation is UNKNOWN, intent and operation identity remain traceable, status/idempotency resolution is available, no blind repeated mutation or false rollback |
| F-02 | Authorization denies; denial-event append fails | Denial remains a denial; append failure is separately observable; no fail-open and no replacement of denial by sink exception |
| F-03 | Provider failure during read, write, activate, list or retire | Normalized provider_failure outcome; no raw exception/secret material; no unsupported assumption that the operation had no effect |
| F-04 | TIA local rejection or Foundation denial occurs before SecretAccessService | Correct upstream source records the denial; no fabricated SecretAccessAuditEvent; cross-source absence remains UNKNOWN without complete mapping |
| F-05 | Enumeration retries, concurrent append, duplicate/gap, bad cursor, count mismatch, missing terminal proof or interrupted read | Stable retry identity, atomic sequence, snapshot pinning, cursor binding, strict ordering, duplicate/gap detection and fail-closed UNKNOWN completeness result |

The conformance suite must separately test each mutating operation for F-01 and each provider operation for F-03. It must include concurrency tests for identity/sequence allocation and adversarial pagination tests for F-05. Exact test names and runtime interfaces are implementation-stage details and must be added only after review.

## 7. Review and implementation sequence

1. **D02:** maintain this technical contract and prepare provider-neutral conformance/fault-test specifications.
2. **D01:** review operational states, alert/exception handling, operator response, idempotent status resolution and runbook requirements.
3. **D04:** review records classification and lifecycle implications. No retention duration, legal hold or deletion rule is inferred here.
4. **Architecture/Security:** review source boundaries, least privilege, write/read port separation, data minimization, identity, integrity and failure semantics.
5. **AD-040:** independently assure control objectives and evidence sufficiency within its mandate.
6. Resolve review comments and publish a versioned accepted contract before runtime implementation is proposed.
7. Any durable provider, independent audit anchor, credentials/key custody, permission changes, retention values, cross-source bridge, restore/replay or production activation remains a separate approval.

## 8. Open technical questions — intentionally unresolved

- Whether the future stream is one global stream or partitioned by a governed scope; no topology is selected.
- Which provider operation-status/idempotency guarantees are available; current reference ports do not establish them.
- The concrete durable-intent and terminal-append atomicity mechanism; no provider or transaction topology is selected.
- The exact authorization model for snapshot creation and historical read access; no permission is granted here.
- The independent trust anchor and cryptographic terminal-proof model; no key custody or provider is selected.
- D04/qualified review requirements for records lifecycle, retention, legal hold and deletion.

## 9. Acceptance boundary

This document is a D02 technical baseline ready for bounded review. It is not evidence that the contract is accepted by D01/D04/Architecture/Security/AD-040, that runtime code implements it, that a durable audit store exists, that source coverage is complete, or that W1/#521 or Phase 6 has passed.
