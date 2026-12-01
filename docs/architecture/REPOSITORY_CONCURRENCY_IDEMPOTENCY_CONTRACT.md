# Repository Concurrency and Idempotency Contract

Status: shared semantic contract and current implementation inventory. This document does not impose one global idempotency-key scope or silently rewrite existing repository identities.

## 1. Optimistic concurrency

For every mutable versioned record:

1. A write supplies an explicit, positive `expected_version`.
2. The write succeeds only if the stored version still equals that expected version.
3. A successful write advances the version exactly once (`expected_version + 1`).
4. A stale write returns a domain conflict and leaves the record, audit history and related state unchanged.
5. The database update itself must include the expected version in its write predicate. A read-only precheck is not sufficient.
6. Immutable identity and scope dimensions (Group, Company, Business, owner/creator and domain identity) cannot be changed through an ordinary versioned update.
7. Two concurrent writers using the same expected version must produce exactly one winner. The loser receives a conflict; no last-write-wins overwrite is allowed.

## 2. Idempotency

Idempotency is operation-specific. The exact scope dimensions are declared by the command/repository contract; there is no universal assumption that every key is global or every key is Business-scoped.

For an operation with declared scope `S`, operation name `O`, key `K` and canonical request digest `D`:

- The first accepted request binds `(S, O, K)` to `D` and its logical result/effect.
- Repeating the same scope, operation, key and digest is a safe replay/no-op or returns the original logical result, as documented by that operation.
- Reusing the same scope, operation and key with a different digest is a hard conflict. It must never silently return success or suppress a changed request.
- Reusing a key across different scopes is independent only when those scope dimensions are explicitly part of the uniqueness contract. Otherwise it conflicts.
- A stable domain record ID may protect create uniqueness, but a duplicate-ID error is not automatically equivalent to a replayable command receipt.
- Idempotency state, domain writes and required audit/outbox records must share the declared unit-of-work boundary.
- Unknown external outcomes remain reconciliation work; idempotency is not permission to blindly replay an external effect.

## 3. Current implementation inventory (2026-12-01)

| Repository / service | Versioned write behavior | Current create/idempotency behavior |
|---|---|---|
| Group Task `SQLiteTaskRepository` | Exact `expected_version` predicate; scope and creator are immutable | `task_id` is the record key; duplicate create raises `TaskAlreadyExists`; no separate command key |
| Group Budget `SQLiteBudgetRepository` | Exact version compare-and-set; scope, creator and idempotency key are immutable | `idempotency_key` is globally unique in this table; exact same plan returns the prior plan; changed content conflicts. Scope of this key is intentionally not changed here |
| TIA Trade Request `SQLiteTradeRequestRepository` | Exact expected-version update; scope and creator are immutable | `request_id` is the record key; duplicate create raises a domain error; no separate command key |
| TIA Agent Task `SQLiteAgentTaskStore` | Versioned task state, lease generation and exact attempt fencing | `(business_id, idempotency_key)` uniqueness plus canonical task digest; same request is a no-op, changed digest conflicts |
| Platform Event Outbox `SQLiteEventOutbox` | Event state transitions use claim-token/lease predicates | `(business_id, idempotency_key)` uniqueness plus exact envelope comparison; same envelope is a no-op, changed envelope or event-ID rebinding conflicts |
| Platform Schedule Store `SQLiteScheduleStore` | Schedule state is changed through a conditional update | `(schedule_id, idempotency_key)` plus request digest; exact replay is a no-op, changed request conflicts |
| Venture Intake `SQLiteVentureIntakeRepository` | Expected-version update and immutable identity/scope checks | `brief_id` is the record key; no separate command receipt in the current model |

The inventory is descriptive, not a mandate to change every key to one global scope. In particular, Group Budget's global key and the different Business/Schedule scoping used by other services must be reconciled against their owning command contracts before any schema change.

## 4. Event Outbox correction

The outbox previously used `INSERT OR IGNORE` and returned `False` for every uniqueness collision. That treated an exact replay and a changed payload under the same Business/key as indistinguishable. The corrected behavior is:

- `commit=True` starts a runner-owned `BEGIN IMMEDIATE` transaction.
- An exact same Business/key/logical-envelope replay returns `False` without inserting another row; the generated `event_id` is excluded from the logical fingerprint so a retried producer can regenerate it while the original stored event ID remains authoritative.
- A changed envelope under the same Business/key raises `EventOutboxIdempotencyConflict`.
- Rebinding an existing event ID to a different key or envelope also raises the conflict.
- `commit=False` requires an active caller-owned transaction; a conflict does not commit or roll back that transaction.
- The first accepted delivery scheduling metadata remains authoritative on exact replay.

## 5. Adoption and conformance plan

Adopt this contract repository-by-repository using adapter-specific conformance tests:

1. Inventory identity, scope, version and idempotency dimensions before changing schemas.
2. Prove stale-write rejection and exactly-one-winner concurrent compare-and-set.
3. Prove immutable scope/owner fields.
4. Prove exact replay, changed-payload conflict and cross-scope behavior for the declared key scope.
5. Prove domain write + idempotency receipt + audit/outbox atomicity.
6. Add the repository's complete historical schema plan to `SchemaMigrationRunnerPort` and prove fresh install, upgrade, interruption and restart.
7. Do not standardize or alter Group/Company/Business idempotency scope without the owning domain decision.

The Event Outbox correction is an initial conformance increment, not completion of repository-wide adoption. Production persistence, external audit anchoring, key custody, retention and operational recovery remain governed by #510/#521/#455.
