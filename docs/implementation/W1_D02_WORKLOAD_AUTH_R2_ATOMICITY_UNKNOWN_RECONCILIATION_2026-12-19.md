# W1 D02 — R2 Atomic Commit, UNKNOWN Reconciliation and Attempt Registration

**Date:** 2026-12-19  
**Status:** Technical design analysis for D02/D01/D04/Architecture-Security review only. No contract selected and no implementation authorized.

## 1. Purpose and governing boundary

This note deepens the R2 companion-relation candidate from PR #1756 §16 and the R1/R2 comparison in §19. It focuses on the hard failure window: PostgreSQL may commit replay consumption and its attempt association, but the client may lose the COMMIT acknowledgement. It also clarifies that a replay-to-attempt binding is not, by itself, a complete attempt-registration or authentication-recovery protocol.

The existing replay consume boundary remains independent. Do not merge it into the later identity/assignment/session/audit Unit-of-Work; the cross-store persistence register and SQLite/PostgreSQL adapter contracts require that independent boundary to remain.

## 2. Current source facts

### 2.1 Replay adapter result contract

The SQLite SQLiteWorkloadCredentialReplayStore and PostgreSQL PostgreSQLWorkloadCredentialReplayStore currently return bool:
- True: this call inserted and committed the replay key.
- False: a uniqueness conflict was observed and the adapter rolled back the consume transaction.
- Other failures propagate as exceptions.

PostgreSQL consume requires an idle connection and owns a transaction containing expired-row deletion and unique insert. SQLite has the equivalent idle-connection/adapter-owned commit boundary. Neither adapter returns a stable attempt identifier, typed ownership result, exact lookup result, or a typed UNKNOWN outcome.

A unique conflict does not tell the caller whether the existing marker belongs to the same logical attempt or another attempt. A generic exception does not prove rollback: a connection failure can occur after the server commits but before the caller observes the acknowledgement.

### 2.2 Existing PostgreSQL migration runner precedent

PostgresSchemaMigrationRunner.apply() already distinguishes SchemaMigrationOutcomeUnknown when its transaction body completed but the COMMIT acknowledgement is not reliably observed, the connection status is UNKNOWN, or the connection is closed. Its test test_lost_commit_acknowledgement_is_unknown_and_history_reconciles injects a lost acknowledgement after the underlying transaction context commits, then verifies the durable migration history on a fresh runner.

This is a useful precedent for classification and same-source reconciliation, not a drop-in replay solution:
- migration history is the exact durable record for a migration apply;
- workload replay needs an attempt-specific ownership relation;
- replay cleanup/TTL, credential replay identity, and D04 retention are different from migration history;
- a migration runner's UNKNOWN exception does not automatically make consume() recoverable.

### 2.3 Existing workload-auth UNKNOWN evidence

The merged PostgreSQL workload-auth tests characterize a later success-session/audit commit-ack-loss case: the session and success audit can be durable while the caller receives an exception before the trusted context/session ID is returned; the replay marker remains and blind retry is rejected. Other tests characterize denial append rejection and denial append commit-ack loss.

Those tests prove ambiguity exists in the producer path. They do not implement replay-attempt status lookup, same-identity session recovery, process-loss recovery, or an operational UNKNOWN record/hold.

## 3. R2 alone is not an attempt lifecycle

An opaque caller-known attempt handle must exist before the first replay-consumption side effect. A companion relation written only when the replay marker is consumed cannot solve the case where the caller loses the response to the earlier attempt-registration operation, unless the attempt handle was already known and stable independently.

The logical T2 flow therefore has at least two separate boundaries, subject to D02 selection:

- **B0 — register attempt:** caller supplies or already possesses an opaque stable attempt handle. If registration itself creates durable state, that registration needs idempotent same-handle semantics and its own lost-ack reconciliation.
- **B1 — consume replay + bind attempt:** one adapter-owned transaction atomically inserts the replay anti-reuse marker and the relation associating that marker with the exact pre-existing attempt handle.
- **B2+ — principal, assignment, denial or success:** subsequent Foundation decisions and their semantic events/session outcomes are linked to the same attempt. Their existing transaction ownership is not changed by R2.

A narrow R2 relation can implement B1, but it does not define B0, the durable attempt state machine, semantic event identities, denial receipts, success-session recovery, or D01 hold operations. Whether the companion table also serves as an attempt registry is an unresolved design choice, not an assumption.

## 4. B1 atomicity invariants

If R2 is selected after review, its minimum logical atomicity invariant is:

replay marker exists if and only if the exact replay identity is durably bound to exactly one attempt reference for that successful B1 transaction.

The invariant is scoped to the committed consume operation; it does not imply that later authentication succeeded.

Required properties:

1. Replay key and attempt binding are written inside the same adapter-owned transaction on the same database connection.
2. No helper may commit between the replay insert and binding insert.
3. No later asynchronous binding write, outbox relay, or second connection may be used to complete the association.
4. If either insert, constraint check, or verification fails before COMMIT, both writes roll back.
5. Concurrent attempts using the same replay key cannot both win; the losing caller must not infer ownership from a boolean conflict.
6. A retry using the same attempt handle must resolve to the same immutable association; a different attempt handle for the same replay key is a conflict, not an overwrite.
7. The same attempt handle cannot be rebound to a different replay identity unless D02 explicitly defines a multi-credential attempt model and its uniqueness rules.
8. The association must be protected by tenant/group boundary constraints and exact lookup authorization; opaque references are not authorization tokens.

The database constraints must enforce these properties under concurrency. Application-level read-then-insert checks alone are insufficient because two independent connections can race.

## 5. Commit-ack-loss decision table

| Observed outcome | What can be concluded immediately | Required same-identity action |
|---|---|---|
| COMMIT acknowledgement observed | B1 committed, subject to adapter contract | Return typed consumed-by-this-attempt result |
| Constraint conflict observed and transaction rollback confirmed | This insert did not win | Exact lookup to distinguish same-attempt replay from another-attempt conflict |
| Definite pre-commit rejection with rollback confirmed | B1 did not commit | Return REJECTED; preserve B0 attempt for safe policy-controlled retry |
| Connection lost / transaction status UNKNOWN during COMMIT | Neither commit nor rollback can be assumed | Reconnect to authoritative primary and exact-read the replay association by stable attempt/replay identity |
| Exact association found with full immutable equality | B1 committed for this attempt | Return FOUND_MATCH / consumed-by-this-attempt; do not reinsert |
| Exact association found for another attempt or conflicting content | Replay belongs to a different attempt or identity conflict exists | Return FOUND_CONFLICT; do not replay |
| No row found in a lookup whose completeness cannot be established | Absence is not proven | Return UNKNOWN; retain attempt and route to D01 handling |
| Authoritative complete lookup proves no association and no committed replay marker | B1 did not commit | Return NOT_FOUND_COMPLETE only under the approved completeness contract |

The exact lookup must use the authoritative primary or an equivalently proven read-after-write source. A lagging replica, stale cache, filtered query, expired replay marker, unavailable database, or post-restore incomplete dataset cannot prove absence.

## 6. Typed result contract — vocabulary proposal only

The current bool is insufficient for safe recovery. D02 should decide a typed result with semantic distinctions equivalent to:

- CONSUMED_BY_THIS_ATTEMPT — B1 commit confirmed or exact same-attempt association found.
- ALREADY_CONSUMED_OTHER_ATTEMPT — replay key is durably associated with a different attempt.
- NOT_CONSUMED_COMPLETE — authoritative complete evidence proves no B1 commit occurred.
- UNKNOWN_INCOMPLETE — outcome cannot be safely determined.
- CONFLICT — same attempt or replay identity exists with immutable content that does not match the requested association.

Names are placeholders for departmental review; they are not selected API enum members. Map these outcomes to the generic D02 receipt/read-back vocabulary only after D02 accepts the mapping. Do not create a second receipt system parallel to STAGED / COMMITTED / REJECTED / UNKNOWN and FOUND_MATCH / FOUND_CONFLICT / NOT_FOUND_COMPLETE / UNKNOWN.

## 7. Expiry, retention and restore

Replay anti-reuse TTL and attempt-recovery evidence retention must be separate.

- Expiry cleanup may remove the replay marker only after the anti-reuse policy says it is safe.
- It must not silently erase an unresolved attempt's only recovery link.
- If the binding relation survives replay-row deletion, its schema must not use cascading deletion that destroys the recovery witness.
- If the relation references the replay row with restrictive deletion, cleanup must have an explicit resolution/retention rule; it cannot simply block forever or silently weaken replay protection.
- If no foreign key is used, D02 must define orphan reconciliation and D04 must define retention/deletion.
- Restore must identify whether replay and attempt-binding data were restored to a mutually consistent point. A partial restore or mismatched recovery point must yield UNKNOWN, not NOT_FOUND_COMPLETE.
- Backup retention, legal hold, deletion, export, access and recovery-source authority belong to D04/Owner decisions. No retention period is proposed here.

A binding relation retained beyond replay TTL is not automatically a complete history. GAP-07 complete-history enumeration remains a separate contract involving authoritative coverage, pagination/snapshot/high-water semantics and failure-domain evidence.

## 8. SQLite and PostgreSQL adapter implications

### SQLite reference adapter

The current SQLite replay constructor uses individual CREATE TABLE IF NOT EXISTS DDL and deliberately participates in a caller-owned transaction without committing or rolling it back. Its consume method requires an idle connection and owns cleanup + insert commit/rollback.

A companion relation initializer must preserve that constructor behavior:
- use transaction-participating DDL consistent with the existing constructor;
- never call a migration helper that commits or rolls back the caller's active transaction;
- verify the companion schema shape without changing caller transaction ownership;
- keep replay marker + binding writes in one consume transaction;
- add tests for first-use initialization inside a caller transaction, rollback of both schema objects where applicable, existing-schema reopen, and incompatible schema fail-closed behavior.

This is a material compatibility requirement. The existing replay store intentionally does not use the Foundation migration runner.

### PostgreSQL adapter

The current replay schema uses checksummed migration v1 and verifies exactly four columns. R2 can preserve that v1 table contract by introducing a new migration version for the companion relation, leaving v1 statements, verification queries and checksum unchanged.

The migration runner applies new versions in its own transaction when the connection is idle and verifies only inside caller-owned transactions. The replay consume operation remains a separate idle-connection transaction. Companion migration application and B1 consume are distinct boundaries; do not run schema migration as part of authentication.

The PostgreSQL companion migration must have database-enforced uniqueness and verification queries that check the complete expected relation shape, constraints, indexes and foreign-key policy. Exact SQL and key choice remain unselected.

### Cross-adapter parity

SQLite and PostgreSQL need the same logical uniqueness, immutable equality, typed outcome and completeness behavior even though their schema lifecycle differs. Tests must cover:
- same attempt + same replay key concurrent race;
- different attempts + same replay key race;
- same attempt + conflicting replay key;
- commit succeeds but acknowledgement is lost;
- transaction definitely rolls back;
- process restart between B1 and reconciliation;
- expired replay marker with retained binding;
- cleanup racing with consume;
- stale/partial lookup and restore mismatch;
- cross-tenant read/write attempts;
- schema initialization inside/outside caller transaction;
- migration checksum drift and incompatible pre-existing schema.

No such conformance suite is claimed to exist today.

## 9. Operational hand-off to D01

An UNKNOWN B1 outcome must not be translated to authentication success, authentication denial, or permission to retry. D01 must define who owns the unresolved attempt, where it is recorded, how it is alerted/escalated, what evidence an operator may inspect, who may resolve it, and which terminal actions require Owner approval.

The repository's current D01 UNKNOWN closure matrix explicitly says there is no approved source-specific owner/queue/escalation/resolution procedure for workload auth. This document does not invent one. Until D01 accepts that operational contract, the safe state is unresolved UNKNOWN with no blind replay, no new credential-derived attempt, no session inference and no manual authorization.

## 10. Decisions required

- D02: confirm B0 registration semantics; select whether R2 is a narrow binding relation or part of an attempt registry; define unique constraints, transaction owner, typed consume outcomes, exact lookup and completeness.
- D04: classify the relation, approve minimal fields/access/retention/deletion/legal hold/backup/restore and the recovery witness lifecycle.
- D05: approve action/actor/resource/scope semantics and cross-tenant isolation expectations.
- D01: approve UNKNOWN owner, queue/alert/escalation, SLA, inspection, resolution and release authority.
- Architecture/Security: review attempt-reference entropy, replay-key exposure, enumeration resistance, atomicity, isolation, restore and threat model.
- Owner: authorize any schema, API, retention, operational, deployment or production implementation after dependencies are accepted.

## 11. Non-authorization

This note changes no source code, tests, schema, migration, API, credentials, replay behavior, retention, permission, incident/hold workflow, runtime, provider, deployment or production behavior. No tests were run for this documentation-only analysis. R2 remains a review candidate, not a selected design. W1/#521 and DB2-L/#1358 remain open; production/#455 remains gated.


**Superseding decision:** Owner selected R2 on 20 December 2026. R2 is the chosen relation shape, with atomic companion-binding plus replay-consumption commit. D04 lifecycle and access decisions, D02 typed outcomes/read-back, D05 attribution, D01 UNKNOWN handling and Architecture/Security review remain prerequisites to implementation. See `docs/governance/TIA-DEC-2026-12-20-03_R2_REPLAY_ATTEMPT_BINDING.md`.



## Owner decision — R2 selected (20 December 2026)

**Owner decision: APPROVED.** Select R2, a separate companion replay-to-attempt binding relation, rather than adding an attempt reference to the existing replay row (R1). The companion relation and replay-consumption marker must be committed atomically in the same replay-consumption transaction. This preserves the existing replay-table contract and avoids expanding its immutable v1 column shape.

This selection closes the R1-versus-R2 design choice only. It does not approve concrete column names/types, indexes, retention periods, deletion/legal-hold rules, backup/restore policy, reader permissions, export, production migration or deployment. D04 must approve minimum fields, classification and lifecycle; D02 must complete typed consume/read-back/completeness semantics; D05 must finalize actor/resource/scope mapping; D01 must define UNKNOWN hold and release operations; Architecture/Security must review isolation, enumeration, transaction ownership and recovery threats.

Replay anti-reuse expiry and attempt/recovery evidence retention remain separate clocks. Expiry or cleanup of the replay marker must not erase the only evidence needed to reconcile an unresolved attempt. Missing or incomplete evidence is UNKNOWN, never proof of non-consumption. No blind credential replay is allowed after UNKNOWN.

Implementation is not authorized by this decision record alone. Prepare the bounded schema/adapter/test proposal only after the named dependencies are resolved and reviewed. No production activation is implied.
