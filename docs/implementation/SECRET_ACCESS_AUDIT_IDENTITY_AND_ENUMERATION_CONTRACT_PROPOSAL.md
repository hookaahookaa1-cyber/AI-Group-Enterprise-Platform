# Secret Access Audit Identity and Enumeration Contract — Design Proposal

**Status:** Engineering proposal; not approved policy or production design  
**Scope:** The distinct `SecretAccessAuditEvent` stream in `group_foundation.secrets`  
**Non-goals:** No bridge to Foundation `AuditEvent`, Group Tool witness events, or recovery records; no persistence adapter; no credential or key custody; no retention/legal-hold decision; no replay, repair, restore, deployment, or production-readiness claim.

## 1. Current implementation facts

The current `SecretAccessAuditEvent` is a frozen dataclass with `actor_id`, `secret_id`, `scope_key`, `action`, `outcome`, optional `version_id`, and `occurred_at`. It has no explicit event identifier or sequence.

`SecretAuditPort` exposes only `record(event)`. `InMemorySecretAuditStore` appends events to an in-memory list and is described as test-only. It has no read, snapshot, pagination, checkpoint, or completeness interface.

The service emits denied authorization attempts and successful/known outcomes for secret write, activation, read, version listing, and retirement. A Foundation authorization denial at the TIA gateway can occur before the secret service is invoked, so it does not necessarily produce a SecretAccessAuditEvent. This stream therefore must not be described as a complete record of all attempted secret access across the platform.

Audit records must remain metadata-only. Secret bytes, credential values, decrypted material, request bodies containing secrets, and unnecessary provider responses must never be copied into this stream.

## 2. Proposed event identity

A future event contract should include:

- `event_id`: globally unique immutable identifier generated once at the event creation boundary.
- `stream_id`: stable identifier for the logical secret-audit stream or its explicitly governed partition.
- `sequence`: monotonically increasing integer within the stream/partition, assigned atomically with durable append.
- Existing actor, secret reference, action, outcome, optional version reference, and occurrence time fields.
- Optional `correlation_id` and `causation_id` only where trusted values are available; do not synthesize provenance.
- `schema_version` for controlled evolution.

The event ID must remain stable across retries. A retry must not silently mint a second logical event. Sequence assignment and append must be atomic within the eventual durable provider; gaps, duplicate IDs, and sequence reuse must be detectable. Wall-clock timestamps are descriptive and must not be used as the ordering authority.

Adding fields to the current dataclass requires a compatibility review of constructors, serializers, tests, and any external consumers. Do not assume a default UUID field alone solves durable idempotency.

## 3. Proposed read-only enumeration contract

A future separate read port should expose a pinned snapshot rather than an unbounded list operation. Minimum conceptual operations:

1. Create or obtain a snapshot for a declared stream and filter scope.
2. Read pages using an opaque cursor bound to that snapshot, stream, and filter.
3. Return a terminal proof containing the pinned high-water sequence and expected record count (or an equivalently strong provider-defined completeness statement).

A snapshot descriptor should bind at least stream identity, filter/scope, snapshot token, high-water sequence, expected count, and schema/contract version. A page should bind the same snapshot and scope, include ordered records, and carry an opaque continuation cursor or explicit terminal marker.

The provider must define snapshot isolation and how concurrent appends are excluded above the pinned high-water mark. A cursor from another stream, scope, filter, or snapshot must be rejected. Repeated/non-advancing cursors, duplicate event IDs, duplicate or out-of-order sequences, gaps, count mismatch, missing terminal proof, and provider errors must fail closed.

A high-water sequence and count are operational completeness indicators, not cryptographic proof against a malicious or compromised provider. Stronger integrity requires separately governed authenticated manifests/checkpoints and independent trust anchors; that is a separate design and must not be inferred from this proposal.

## 4. Reconciliation semantics

When a future adapter exists, reconciliation may compare the secret-audit enumeration with a separately supplied witness observation set. It must not merge the underlying event types or silently convert one event schema into another.

- Exact, independently justified complete enumerations may support absence-based findings.
- Incomplete, unpinned, interrupted, or unverifiable enumeration yields `UNKNOWN / NOT_PROVABLE` for absence.
- Positive identity/digest disagreement is a conflict and must be preserved for review.
- Duplicate event IDs or sequence collisions must be surfaced, not deduplicated away.
- A missing witness must not be described as a missing source event, and vice versa.

The current Foundation reconciliation helper accepts Foundation `AuditEvent` values only. This proposal does not claim it supports `SecretAccessAuditEvent`.

## 5. Failure and security requirements

- Preserve append failures and unknown outcomes; do not report successful audited action if the audit append failed.
- Define the action-vs-audit atomicity boundary before selecting an adapter. A secret operation may succeed while its audit append fails; the system must not conceal that ambiguity.
- Do not perform compensating secret writes, retries, or access revocation automatically as an assumed repair.
- Restrict read access to authorized audit/assurance roles and record audit-history access under a separately governed mechanism.
- Keep event payloads minimized and redact secret material at source.
- Treat in-memory storage as test/development only.
- Do not infer retention, deletion, legal hold, encryption, independent custody, or disaster-recovery guarantees from the interface.

## 6. Decision and implementation sequence

1. D05 reviews event purpose, control objectives, completeness expectations, and proposed classification under the event-class disposition process.
2. D02 reviews identity, sequencing, snapshot, concurrency, idempotency, failure, and security design.
3. D01 reviews operational monitoring, failure handling, and runbook needs.
4. D04 advises on records lifecycle; AD-040 independently assures controls when commissioned.
5. Reserved Owner/CEO decisions remain reserved where authority, risk acceptance, provider/cost, production privileges, retention, or production cutover are implicated.
6. Only after those decisions should a narrowly scoped implementation add identity/read contracts and tests. A durable adapter, trust bootstrap, witness integration, and production deployment are separate changes.

## 7. Explicit non-decisions

This proposal approves no event taxonomy, severity/sensitivity label, mandatory witness rule, retention period, legal hold, deletion rule, storage provider, encryption/key management, privileged access model, production credential, cross-store bridge, automatic reconciliation, replay/restore procedure, or production readiness.

## 8. Acceptance questions for review

- What is the authoritative stream/partition boundary: one global sequence or per-scope/per-tenant sequences?
- Which action outcomes and pre-service denials are in scope, and which system is responsible for recording them?
- What is the required atomicity/behavior when the secret operation succeeds but audit append is unavailable?
- Which principal may create snapshots and read historical pages, and how is that access itself evidenced?
- What evidence is sufficient to assert snapshot completeness, and which independent trust boundary anchors it?
- How should schema migration preserve stable identity and historical ordering without inventing missing events?
