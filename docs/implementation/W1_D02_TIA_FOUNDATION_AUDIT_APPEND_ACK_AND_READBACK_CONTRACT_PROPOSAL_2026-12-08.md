# D02 Proposal — TIA Foundation Audit Append Acknowledgement and Exact-Event Read-Back

**Document type:** D02 technical contract proposal; NOT ACCEPTED  
**Date:** 2026-12-08  
**Source action:** `tia.tool.invoke`  
**Source adapter:** `FoundationRegistryToolAuditSink`  
**Related:** FND-061; A9; D02 cross-class audit reconciliation; D05-W1-EC08-001; D05 role-only actor disposition proposal  
**Status:** PROPOSAL FOR D02 / ARCHITECTURE-SECURITY REVIEW — NO RUNTIME AUTHORIZATION

## 1. Decision requested

D02 is asked to select a source append contract that can distinguish:

- `COMMITTED`: the exact immutable event is durably committed by the configured source transaction owner and its identity/content can be verified;
- `REJECTED`: the source can establish that this exact event was not committed;
- `UNKNOWN`: the source cannot establish either outcome, including commit/acknowledgement ambiguity.

This proposal also requests an exact-event identity/read-back rule and retry semantics. It does not approve an API, schema, repository, database, source topology, production sink, or implementation.

## 2. Current-main source facts

The following are source observations, not claims about production composition or durability:

1. `FoundationRegistryToolAuditSink.record_attempt` currently creates `event_id=f"tia-audit:{uuid4()}"` on each call, constructs a Foundation `AuditEvent`, calls `RegistryRepository.append_audit(event)`, and returns `None`.
2. `RegistryRepository.append_audit` is typed to return `None`. The protocol exposes no typed acknowledgement, exact event-ID lookup, commit token, durable receipt or append idempotency key.
3. `RegistryRepository.list_audit_events` has optional correlation/resource-type/resource-ID filters only. It has no dedicated exact-event read, bounded cursor, pinned snapshot, high-water mark or completeness assertion.
4. `SQLiteRegistryRepository.append_audit` issues an INSERT, maps integrity errors to `DuplicateRecordError`, then updates its in-memory read model. It does not itself open/commit a transaction or return a typed acknowledgement.
5. Path-created SQLite repositories use autocommit for a standalone INSERT. When an explicit repository transaction is active, the INSERT joins that transaction and the outer transaction owner commits or rolls it back. A caller-supplied connection retains its configured transaction behavior.
6. The existing sink test suite covers event mapping, optional attempt metadata, normal SQLite close/reopen persistence and rejection of a non-Foundation Scope. It does not inject append rejection, duplicate same-ID/same-content, same-ID/different-content, append-then-error, COMMIT ambiguity, lost acknowledgement, process restart after ambiguity, or exact-event read-back.
7. The current invocation ledger identity is `(task_id, tool_ref, idempotency_key)`, with scope and payload digest bindings. That tuple identifies a logical tool invocation; it does not by itself distinguish multiple audit transitions for that invocation. The Foundation sink currently creates a fresh random event ID per call.
8. The existing D05 witness decision excludes raw Foundation `reason` and its digest from witness mapping by default. That is not approval of the source reason fields, format, length, retention or read/export purpose. The source-reason D04 decision remains open.

## 3. Identity model — do not conflate keys

The contract must distinguish these identities:

| Identity | Meaning | Uniqueness purpose |
|---|---|---|
| Logical invocation key | Existing `(task_id, tool_ref, idempotency_key)`, bound to exact scope and payload digest | Prevents a second adapter execution for the same logical invocation |
| Attempt identity | Existing optional/policy-bound `attempt_id` | Identifies a task execution attempt |
| Audit transition identity | A stable identifier for one semantic audit transition (for example, invocation-start or terminal-outcome) | Distinguishes multiple audit records belonging to one invocation |
| Foundation event identity | The exact `AuditEvent.event_id` stored in Foundation | Exact append deduplication and exact-event read-back |
| Correlation identity | Existing `correlation_id` | Cross-component tracing only; not uniqueness or proof of commit |

A task ID, correlation ID, attempt ID or invocation idempotency key must not be used alone as the Foundation event ID where one invocation can legitimately emit more than one transition.

## 4. Required event identity properties

A future accepted design should require:

1. Event identity is computed or allocated **before** the append attempt and retained across retries, process restart and lost-ack reconciliation.
2. The same semantic transition always reuses the same event ID.
3. Different transitions for the same invocation have different event IDs.
4. The immutable event content is bound to the event ID. The comparison covers every persisted field, including actor, action, resource type/ID, exact scope key, outcome, reason, occurrence timestamp and correlation ID, or an explicitly versioned canonical representation of those fields.
5. Same event ID + same immutable content is an idempotent duplicate of the same event, not a second append.
6. Same event ID + different immutable content is a hard conflict: return/raise a conflict disposition, quarantine the mismatch for investigation and never overwrite the original event.
7. Event identity must not be recomputed from mutable runtime values during retry.
8. Identity generation must not include raw tool payload, secret material or unrestricted free text.

**Candidate identity inputs for D02 review (not approved):** source namespace/version, logical invocation key, attempt identity where relevant, and a bounded transition code. D02 must choose whether the stable ID is deterministic or durably allocated and persisted before append. A deterministic ID needs an approved canonical encoding and collision analysis; a random ID needs a durable pre-append intent/identity record. Neither is implemented by this proposal.

## 5. Acknowledgement contract

### 5.1 Semantic outcomes

| Result | Minimum meaning | Caller/recovery behavior |
|---|---|---|
| `COMMITTED` | The transaction owner confirms commit of this exact event ID and immutable content; a durable commit receipt or equivalent source evidence binds to it | Continue only according to the transition's accepted state machine |
| `REJECTED` | The source definitively establishes that this exact event was not committed (for example, schema/validation rejection before write or transaction rollback conclusively completed) | Preserve the original denial/failure semantics; do not mislabel as committed |
| `UNKNOWN` | The write may or may not have committed, or the source cannot provide complete authoritative evidence | Retain reconciliation-required state; no new event ID, no blind retry and no downstream effect that depends on confirmed audit commit |

A transport timeout, connection loss during COMMIT, process death after INSERT but before caller acknowledgement, append-then-error, or inability to verify the exact event must not be translated to `REJECTED` merely because the caller saw an exception.

### 5.2 Result envelope — candidate only

D02 may consider a versioned result carrying:
- status: `COMMITTED | REJECTED | UNKNOWN`;
- exact `event_id`;
- immutable event-content fingerprint/version;
- source/stream identifier;
- source transaction/commit receipt reference when available;
- bounded machine-readable reason code (not raw exception text);
- whether exact-event read-back was performed and its disposition.

The result must not claim independent durability, remote replication, witness acceptance or full-history completeness unless the configured source contract separately proves those properties.

### 5.3 Transaction ownership is part of the acknowledgement

The current repository API allows `append_audit` to participate in an outer transaction. Therefore an inner INSERT cannot truthfully return `COMMITTED` while its outer transaction is still uncommitted.

D02 must choose one of these transaction ownership patterns:

- **Pattern 1 — repository-owned append operation:** a dedicated append-once operation owns the complete transaction boundary and returns its status only after commit/rollback resolution. It must not silently nest into a caller-owned transaction.
- **Pattern 2 — unit-of-work receipt:** the append returns a staged receipt only inside the unit of work; the outer transaction owner returns the final COMMITTED/REJECTED/UNKNOWN result after its commit outcome. The public three-state result is not emitted as COMMITTED before outer commit.
- **Pattern 3 — source-specific adapter contract:** the repository adapter declares whether it owns commit or joins a transaction, and the composition layer enforces the corresponding acknowledgement protocol.

No pattern is selected here. A generic `append_audit()->None` call followed by an optimistic COMMITTED label is unacceptable.

## 6. Exact-event read-back

The accepted source contract must provide a read operation keyed by exact `event_id`, not merely a broad task/correlation filter. It must return either:
- the exact persisted event and enough immutable fields to compare it with the append request;
- a definitive conflict/mismatch;
- a typed not-found result whose completeness/consistency scope is explicit; or
- UNKNOWN when the source cannot make a complete authoritative determination.

Read-back acceptance rules:

1. Exact ID and exact immutable content match: resolve as the same committed event.
2. Exact ID exists but any immutable field differs: conflict/quarantine; never overwrite or accept as a duplicate.
3. Exact ID absent from a complete, authoritative, sufficiently consistent lookup: absence may support a retry decision only if the source contract proves the lookup's completeness and consistency relative to the relevant commit.
4. Exact ID absent from a replica, stale cache, eventually consistent read, filtered partial query or unbounded history result: UNKNOWN, not proof of non-commit.
5. Read-back must be against the same logical source/stream and correct tenant/scope boundary as the append.
6. A read-back receipt must bind the exact event ID and immutable content fingerprint/version.
7. Correlation/resource filters remain useful for investigations but are not substitutes for exact identity lookup.

## 7. Retry and recovery state machine

| Observation | Required disposition | Retry rule |
|---|---|---|
| Definitive validation rejection before write | REJECTED | Correct input only as a new authorized semantic transition; do not mutate the old event ID's content |
| Transaction rollback conclusively completed | REJECTED | Same stable event ID may be retried with identical immutable content if the source proves rollback and idempotency rules allow |
| Commit acknowledged with exact receipt | COMMITTED | Do not append again; duplicate request resolves to same event |
| Append returned/raised after possible commit | UNKNOWN | Read back exact same event ID; do not generate a new ID |
| COMMIT acknowledgement lost | UNKNOWN | Reconcile exact same ID against authoritative source |
| Exact same ID/content found | COMMITTED / already committed | Do not create another row |
| Same ID/different content found | CONFLICT / QUARANTINE | Stop; no overwrite or automatic retry |
| Exact ID absent but source lookup incomplete/stale | UNKNOWN | Retain claim; retry read-back later under bounded recovery policy |
| Exact ID absent with authoritative completeness proof and source confirms no commit | REJECTED / not committed | Retry same ID and exact content only under accepted transaction rules |
| Repository unavailable | UNKNOWN | Preserve reconciliation-required state; no downstream effect dependent on confirmed append |

No generic retry loop is authorized. No blind retry with a replacement event ID is allowed after an ambiguous result.

## 8. Required fault-injection and integration tests

### Append semantics
- Reject before INSERT: returns definitive REJECTED; no event visible after authoritative read.
- Duplicate same event ID and same immutable content: resolves to the original event without creating a second row.
- Duplicate same event ID with changed actor/action/resource/scope/outcome/reason/timestamp/correlation: conflict/quarantine.
- Append-then-error after INSERT but before acknowledgement: caller sees UNKNOWN; exact-event read-back resolves the original event.
- COMMIT failure before commit with confirmed rollback: REJECTED.
- Lost COMMIT acknowledgement after commit: UNKNOWN at caller boundary; exact-event read-back resolves COMMITTED.
- Process restart between append and acknowledgement: stable event ID survives and exact read-back resolves outcome.
- Read-back unavailable, stale or incomplete: UNKNOWN; no replacement event ID.
- Event found only in stale/in-memory cache but absent in authoritative durable source: must not be accepted as COMMITTED.
- Event ID collision across different logical invocation/transition inputs: conflict and security review.

### Transaction ownership
- Path-created SQLite autocommit behavior.
- Existing-connection behavior with explicit outer transaction.
- Nested repository transaction: ensure inner append cannot claim COMMITTED before outer commit.
- Outer rollback after staged append: final status REJECTED only after rollback is confirmed.
- Outer COMMIT raises/connection drops: UNKNOWN until exact-event resolution.
- Refresh/reopen proves the read model agrees with durable source after every injected failure.

### ToolBroker same-invocation integration
- Concrete Foundation authorizer, concrete ToolBroker, concrete Foundation sink and the selected repository adapter.
- Assert the same stable event ID is reused through retry/restart for the same semantic transition.
- Assert distinct start and terminal transitions have distinct event IDs.
- Assert the persisted event's actor, action, exact scope, task/resource, correlation, attempt, outcome and immutable fingerprint match the approved source mapping.
- Start-event UNKNOWN: retain non-replayable/reconciliation-required invocation state; adapter is not entered.
- Terminal-event UNKNOWN after adapter entry: retain UNKNOWN and do not replay the adapter.
- Exact event absent under incomplete lookup: remain UNKNOWN.
- Inject event-ID/content mismatch and ensure no overwrite.
- Preserve the D05 role-only versus policy-bound actor distinction; do not infer human identity from role ID.

### Non-goals of these tests
Passing local SQLite/in-memory tests does not prove production repository selection, independent failure domain, remote durability, backup/restore, retention, witness, complete history, operator alert delivery or AD-040 independent assurance.

## 9. D04 source-record minimization dependency

This proposal does not approve the current `reason` string. Before implementation, D04 must decide whether each current field is necessary in the Foundation source record:
- task ID;
- tool ID;
- invocation idempotency key;
- payload digest;
- optional approval reference;
- optional attempt ID.

D04/D02 must define a closed, versioned allowlist, bounded syntax and per-field/aggregate lengths, provenance, retention and exact-scope read/export purpose. Adversarial tests must cover overlong values, control characters, malformed digests, unexpected references and secret/payload sentinel injection. Raw `reason` and its digest remain excluded from witness mapping by the existing bounded decision; no new witness mapping is implied.

## 10. Cross-stream and governance boundaries

- Foundation AuditEvent, Group Tool witnessed events, SecretAccessAuditEvent and provider/model source outboxes remain separate evidence streams.
- A Foundation COMMITTED result does not imply Group Tool witness, independent recovery, remote provider status or complete historical enumeration.
- A local SQLite receipt is not a production anchor or independent durability proof.
- This proposal does not close A9, FND-061, D02-X-06, D04, Architecture/Security or AD-040.
- D01 must define caller-visible UNKNOWN/incident handling and operator escalation; D04 owns source-record minimization/retention/read access; D05 owns policy actor/effect disposition; Architecture/Security reviews transaction, idempotency, collision, consistency and common-mode risks; Owner retains reserved approvals.

## 11. Explicit non-authorization

This proposal authorizes no runtime code, interface/API/schema/migration, database/provider/storage/source selection, production repository binding, credentials, keys, permissions, retention/export, witness/anchor/recovery integration, deployment, cutover, replay, external tool/provider call or production operation.

## 12. Status

**PROPOSAL FOR D02 / ARCHITECTURE-SECURITY REVIEW — NOT ACCEPTED.**

FND-061 remains PARTIAL / OPEN. A9 remains OPEN / NOT PROVEN. D02 remains DRAFT / NOT ACCEPTED. D05 EC-08 actor-binding condition remains OPEN. AD-040 is NOT ASSIGNED / NOT STARTED. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.

Documentation proposal only. No application source, tests, API, schema, permissions, credentials, providers, keys, telemetry, retention/export, deployment or production settings changed.
