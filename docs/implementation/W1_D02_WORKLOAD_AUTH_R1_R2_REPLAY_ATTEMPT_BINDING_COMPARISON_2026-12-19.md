# W1 D02 Workload Authentication — R1/R2 Replay-to-Attempt Binding Comparison

**Date:** 2026-12-19  
**Status:** Source-grounded design comparison for D02/D04 review only. No option selected; no implementation or schema change authorized.

## 1. Decision question

The existing workload replay guard atomically consumes a credential replay key, but it has no caller-known attempt handle and no durable relation from the consumed replay key to a recoverable authentication attempt. The question is how a future approved T2 design could bind an opaque, caller-known attempt reference to the replay consume operation without merging replay consumption into the later Foundation authentication Unit-of-Work.

This comparison is limited to the two viable shapes carried forward in PR #1756 §16:

- **R1 — inline replay-row reference:** add an opaque attempt reference to each replay row and write it in the same adapter-owned transaction as replay consumption.
- **R2 — companion binding relation:** write a replay-key-to-attempt-reference row in a companion table, in the same adapter-owned transaction as replay consumption.

Neither shape is approved. This document does not choose the reference format, retention, lookup API, foreign-key policy, migration, or operational recovery contract.

## 2. Current source facts

### 2.1 SQLite reference adapter

SQLiteWorkloadCredentialReplayStore currently creates workload_credential_replays inline with four non-null columns: issuer TEXT, subject TEXT, credential_id TEXT, and expires_at INTEGER. The primary key is (issuer, subject, credential_id). There are no secondary indexes, foreign keys, or triggers. Constructor schema setup participates in a caller-owned transaction and does not commit or roll it back. consume() requires an idle connection, deletes rows with expires_at <= now, inserts the replay key, commits on success, rolls back uniqueness conflicts and rolls back/re-raises cleanup or other failures.

The cross-store persistence register explicitly says this adapter intentionally remains an inline initializer, not a Foundation migration-runner component, and that its independent consume boundary must be preserved. It also records that forcing first-time initialization through the migration runner would conflict with the tested constructor transaction contract.

### 2.2 PostgreSQL adapter

PostgreSQLWorkloadCredentialReplayStore has the same four-column logical schema and composite primary key. Its schema is initialized through the shared checksummed PostgreSQL migration runner under component group_foundation.workload_credential_replays. The current v1 migration verifies the exact four-column table shape and primary-key definition. If constructed on an idle connection, migration apply owns its transaction; inside a caller-owned transaction, the adapter performs read-only verification only.

consume() requires an idle connection and owns a separate transaction containing expired-row deletion and replay-key insertion. A unique-constraint violation (23505) returns False; other failures propagate after transaction rollback. The SQLite and PostgreSQL adapters therefore share the independent replay-consume boundary but do not share identical schema-initialization machinery.

### 2.3 Existing conformance evidence

The SQLite tests cover expiry cleanup, cleanup failure rollback, commit failure rollback/retry, and the idle-connection boundary. PostgreSQL tests cover equivalent transaction ownership and cleanup failure, as well as concurrent same-credential consumption exactly once. These tests establish the current replay adapter behavior only; they do not prove attempt registration, replay-to-attempt recovery, or workload-auth outcome recovery.

## 3. R1 — inline attempt reference

### Shape

Conceptually, the replay row would carry an additional opaque attempt_ref, inserted with the replay key in the same adapter-owned consume transaction. A uniqueness constraint or equivalent invariant would have to ensure one accepted replay key maps to one attempt and one attempt cannot be silently rebound to a different replay key. Exact nullability and uniqueness rules remain D02 decisions.

### Advantages

- One row is the immediate source for replay acceptance and its attempt association.
- No join is needed to read the reference while the replay row exists.
- Replay-key uniqueness and the reference are committed or rolled back together.
- No orphan companion-row cleanup problem is introduced.

### Costs and blockers

- **SQLite initialization:** the existing inline CREATE TABLE IF NOT EXISTS does not evolve an already-created table. A compatible additive alteration would need an explicit, carefully owned initialization strategy while preserving constructor participation in caller transactions and not committing caller work.
- **PostgreSQL migration history:** the applied v1 migration is checksummed and immutable. Its verification query currently asserts exactly four columns. A v2 migration that adds a fifth column would still encounter v1 verification on subsequent construction; the existing migration runner verifies each migration's schema assertions. Editing v1 in place would cause a checksum mismatch for databases that already applied it. R1 therefore needs a migration-runner-compatible evolution plan, not merely an ALTER TABLE statement.
- **Expiry coupling:** the current cleanup deletes expired replay rows. An inline attempt reference disappears with that row. It cannot serve as an independent recovery witness after replay TTL unless cleanup is changed or the reference is copied into a separately retained attempt record before deletion.
- **Privacy and access:** embedding the link in the replay table may make attempt correlation available to every component/operator with replay-table access. D04 must decide whether that access and retention are acceptable.
- **Compatibility:** direct SQL readers, exact schema verification, test fixtures, and any external deployment assumptions must be inventoried before adding a column.

### Interim assessment

R1 is locally simple at runtime, but it couples recovery linkage to the replay row's lifecycle and has a non-trivial PostgreSQL migration-verification obstacle. It is not sufficient by itself to meet recovery requirements that outlive replay-marker expiry.

## 4. R2 — companion binding relation

### Shape

Conceptually, a companion relation would map the accepted replay identity (issuer, subject, credential_id) to an opaque attempt_ref. The replay row and binding row must be inserted within the same adapter-owned transaction. The exact key, constraints, reference format, and whether the relation is an attempt registry or a narrow binding table remain unselected.

### Advantages

- The existing four-column replay table and its primary key can remain unchanged.
- PostgreSQL v1's exact-four-column verification can remain valid if the companion relation is introduced as a new migration version without modifying v1.
- The SQLite replay table's existing inline initializer and tested schema-init contract can remain intact; companion-table initialization would still have to join the constructor's existing transaction behavior.
- The relation can be designed with an independent lifecycle from replay anti-reuse markers, potentially retaining the attempt link after replay-row expiry.
- A future read path can distinguish replay anti-reuse state from attempt recovery state rather than treating one table as both.

### Costs and blockers

- **Atomicity:** both inserts must be in the same adapter-owned consume transaction. A second transaction or later binding write recreates the lost-ack gap: replay may be consumed while no attempt link exists.
- **Expiry semantics:** if the companion relation has a cascading foreign key to the replay row, expiry cleanup also deletes the recovery link. If it has no cascading FK, the design must define orphan retention, lookup completeness, cleanup, and privacy deletion. A restrictive FK can prevent existing expiry cleanup until the link is resolved, which changes current replay cleanup behavior.
- **Uniqueness and concurrency:** constraints must prevent one replay key mapping to multiple attempts and prevent one attempt being associated with conflicting replay identities. Concurrent consume attempts must return typed, unambiguous outcomes rather than infer ownership from a boolean alone.
- **SQLite/PostgreSQL parity:** SQLite inline DDL and PostgreSQL checksummed migration v2 require equivalent logical constraints and conformance tests despite different schema lifecycle mechanisms.
- **Restore and retention:** the companion relation becomes a recovery source. D04 must define retention, deletion, legal hold, backup/restore and access authority. A stale or incomplete lookup must yield UNKNOWN, not NOT_FOUND_COMPLETE.
- **Security:** issuer/subject/credential ID are currently stored as replay keys. Adding an association may expand correlation capability. No raw JTI copy, digest, HMAC, deterministic derivation, or new credential-linkage field is approved by this proposal.

### Interim assessment

R2 is more compatible with the current PostgreSQL migration history and preserves the existing replay-table shape. It is the stronger candidate if D04 requires attempt linkage to outlive replay TTL, but only if the companion relation is deliberately retained as recovery evidence and inserted atomically with replay consumption. It introduces a separate lifecycle and completeness contract that must be accepted explicitly.

## 5. Cross-adapter comparison

| Concern | R1: inline column | R2: companion relation |
|---|---|---|
| Preserve existing replay table shape | No | Yes |
| Preserve PostgreSQL v1 exact-four-column verification | No, unless a broader migration-runner evolution is designed | Yes, by adding a new migration version without changing v1 |
| Preserve SQLite inline initializer | Requires additive table evolution | Can preserve replay table; companion DDL joins existing initializer behavior |
| Atomic replay-to-attempt association | Same-row insert | Two inserts in one adapter-owned transaction |
| Lookup while replay row exists | Direct row read | Join/companion lookup |
| Survive replay TTL cleanup | No, not without another retained record or changed cleanup | Potentially, if relation lifecycle is independent and retention is approved |
| Orphan/lifecycle complexity | Lower | Higher |
| Privacy/correlation surface | Link in replay table | Separate relation and access boundary |
| Current implementation status | Not implemented | Not implemented |

## 6. Shared requirements whichever shape is reviewed

1. The opaque attempt handle must be known to the caller before the first side effect and remain stable across retries/restarts. No credential-derived identity or raw credential/JTI linkage is selected here.
2. Replay consumption remains an independent adapter-owned commit. Do not merge it into the later session/audit Unit-of-Work.
3. Replay acceptance and the attempt association must commit atomically. A lost commit acknowledgement must be resolvable by the same attempt identity, not by blind replay.
4. The adapter needs typed results distinguishing at least consumption by this attempt, already consumed by another attempt, complete non-consumption, and unknown/incomplete outcome. Existing bool is insufficient to express recovery ownership.
5. Replay anti-reuse expiry and attempt/recovery evidence retention are distinct policies. Expired-row absence cannot prove that an attempt never existed.
6. Exact attempt lookup must distinguish FOUND_MATCH, FOUND_CONFLICT, NOT_FOUND_COMPLETE, and UNKNOWN. NOT_FOUND_COMPLETE requires an authoritative completeness basis; it cannot be inferred from a filtered query or a replay row that TTL cleanup removed.
7. SQLite reference and PostgreSQL adapters require parity tests for uniqueness races, commit-ack loss, cleanup, process restart, stale/partial lookup, restore, cross-tenant isolation, and transaction ownership.
8. D04 must define data minimization, sensitivity, retention, deletion, legal hold, backup/restore, and who may read the linkage. D05 must define action/actor/resource/scope mapping. D01 must define UNKNOWN hold, incident ownership, release authority, and operational handling.
9. Architecture/Security must review tenant isolation, opaque-reference entropy, enumeration resistance, collision behavior, disclosure, access controls, and threat model.
10. Owner approval is required before schema, retention, permission, operational or production changes.

## 7. Recommendation for review — not a selection

Carry **R2 forward as the preferred review candidate**, because it preserves the existing replay-table shape and avoids changing PostgreSQL's immutable v1 exact-four-column contract. This preference is conditional: R2 is viable only if D04 approves an independently retained recovery relation, D02 approves its uniqueness and atomic transaction semantics, and the expiry/cleanup contract is explicitly reconciled. If the required privacy/retention model does not permit such a relation, neither R1 nor R2 is presently acceptable without a different approved recovery architecture.

This is a technical recommendation for departmental review only. It is not a selected design, accepted D02/D04/D05/D01 decision, implementation authorization, or Owner gate approval.

## 8. Non-authorization and next decision points

No source, tests, schema, migration, API, credential handling, replay behavior, retention, permissions, runtime, incident/quarantine workflow, provider, deployment, or production behavior changed. No tests were run for this documentation-only comparison.

Required decisions before implementation:

- **D02:** select the relation shape, attempt/replay uniqueness, transaction owner, typed consume outcomes, exact lookup completeness and restore semantics.
- **D04:** approve the data classification, linkage representation, access, retention, deletion, legal hold and backup lifecycle.
- **D05:** approve semantic action, actor, resource and exact scope mapping.
- **D01:** approve UNKNOWN hold/incident owner, queue/transport, severity/SLA and release authority.
- **Architecture/Security:** challenge the selected design and threat model.
- **Owner:** authorize schema and implementation scope after dependencies are resolved.

Until then, R1 and R2 remain design alternatives only; W1/#521 and DB2-L/#1358 remain open, and production/#455 remains gated.


**Superseding decision:** Owner selected R2 on 20 December 2026. The recommendation in §7 is now the selected relation shape, not merely a review candidate. The R1 alternative is closed. See `docs/governance/TIA-DEC-2026-12-20-03_R2_REPLAY_ATTEMPT_BINDING.md` for the decision and remaining dependency boundary.



## Owner decision — R2 selected (20 December 2026)

**Owner decision: APPROVED.** Select R2, a separate companion replay-to-attempt binding relation, rather than adding an attempt reference to the existing replay row (R1). The companion relation and replay-consumption marker must be committed atomically in the same replay-consumption transaction. This preserves the existing replay-table contract and avoids expanding its immutable v1 column shape.

This selection closes the R1-versus-R2 design choice only. It does not approve concrete column names/types, indexes, retention periods, deletion/legal-hold rules, backup/restore policy, reader permissions, export, production migration or deployment. D04 must approve minimum fields, classification and lifecycle; D02 must complete typed consume/read-back/completeness semantics; D05 must finalize actor/resource/scope mapping; D01 must define UNKNOWN hold and release operations; Architecture/Security must review isolation, enumeration, transaction ownership and recovery threats.

Replay anti-reuse expiry and attempt/recovery evidence retention remain separate clocks. Expiry or cleanup of the replay marker must not erase the only evidence needed to reconcile an unresolved attempt. Missing or incomplete evidence is UNKNOWN, never proof of non-consumption. No blind credential replay is allowed after UNKNOWN.

Implementation is not authorized by this decision record alone. Prepare the bounded schema/adapter/test proposal only after the named dependencies are resolved and reviewed. No production activation is implied.
