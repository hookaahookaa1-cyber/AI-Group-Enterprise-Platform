# W1 EC-02 — Scoped Permission Grant / Revoke Audit Failure Reconciliation

**Evidence baseline:** `main` at `6eb9c0f13af7ed9f2b7c0105d73bb3245aa78939`  
**Status:** BOUNDED CURRENT-MAIN SOURCE RECONCILIATION — D02 CONTRACT OPEN  
**Scope:** `AccessController.grant_scoped_permission`, `AccessController.revoke_scoped_permission`, their FoundationApplication Owner wrappers, and the SQLite repository transaction behavior.  
**Change class:** Documentation/evidence only. No runtime, test, schema, permission, migration, or production change.

## 1. Executive finding

The scoped-grant producer rows already exist in the W1 D05 Foundation producer/action schedule:

- `scoped-grant-created:{uuid4().hex}` / `permission.grant`
- `scoped-grant-revoked:{uuid4().hex}` / `permission.revoke`

This note does not add or reclassify an event. It records a specific transaction/append-failure gap not resolved by the existing candidate rows.

In `src/group_foundation/scoped_access.py`, both operations mutate the scoped-grant repository first and append the corresponding Foundation audit event afterward. Neither method opens a repository transaction or catches/translates the audit append exception. The FoundationApplication Owner wrappers validate the Owner context and delegate directly; they do not add a transaction around the pair.

For the repository-owned SQLite connection, `SQLiteRegistryRepository.__init__` calls `sqlite3.connect(..., isolation_level=None, ...)`. In this mode, statements outside an explicit transaction are committed individually. Therefore, if the grant INSERT or revoke UPDATE succeeds and the later audit append fails, the grant-state mutation can already be durable while the method raises to its caller.

## 2. Exact source behavior

### 2.1 Grant

Source: `src/group_foundation/scoped_access.py::AccessController.grant_scoped_permission`.

Preconditions checked before mutation:
- `approved_by` must equal the enrolled `owner_id`.
- The requested Group/Company/Business scope must exist and be consistent.
- The subject employee must exist.
- The permission must exist and be ACTIVE.

Then the method:
1. Constructs an active `ScopedPermissionGrant`.
2. Calls `repository.add_scoped_grant(grant)`.
3. Constructs and appends an `AuditEvent` with:
   - event ID: `scoped-grant-created:{uuid4().hex}`
   - actor: `approved_by`
   - action: `permission.grant`
   - resource: exact Business, else Company, else Group from the supplied Scope
   - scope key: `scope_key_for(scope)`
   - outcome: `allowed`
   - reason includes the grant ID.
4. Returns the grant only after append returns.

No stable source event identity, typed append receipt, exact-event readback, or reconciliation result is present in this method.

### 2.2 Revoke

Source: `src/group_foundation/scoped_access.py::AccessController.revoke_scoped_permission`.

Preconditions checked before mutation:
- `revoked_by` must equal the enrolled `owner_id`.
- The scoped grant must exist.

Then the method:
1. Calls `repository.revoke_scoped_grant(grant_id)`.
2. Constructs and appends an `AuditEvent` with:
   - event ID: `scoped-grant-revoked:{uuid4().hex}`
   - actor: `revoked_by`
   - action: `permission.revoke`
   - resource and scope: taken from the previously loaded grant's Scope
   - outcome: `allowed`
   - reason includes the grant ID.

The append is not wrapped in a transaction with the revoke. The method has no typed outcome for an uncertain append result.

### 2.3 FoundationApplication wrapper

`FoundationApplication.grant_scoped_permission_as_owner` and `revoke_scoped_permission_as_owner` call `_require_owner_context(context)`, then delegate to the corresponding AccessController methods. The wrapper source does not open a repository transaction around the mutation and audit append.

## 3. SQLite transaction boundary

The repository-owned connection is opened with `isolation_level=None`. The repository provides an explicit `transaction()` context manager that starts `BEGIN IMMEDIATE` when it owns the transaction, or uses a SAVEPOINT when nested.

Neither scoped-grant method nor either Owner wrapper enters that context manager. The SQLite adapter methods execute the scoped-grant INSERT / UPDATE directly and then update the in-memory mirror. The subsequent `append_audit` executes a separate INSERT.

Consequently, on the repository-owned autocommit connection:
- a successful scoped-grant INSERT is committed before the later audit INSERT is attempted;
- a successful revoke UPDATE is committed before the later audit INSERT is attempted;
- an audit append exception can surface after the permission state has already changed.

Connection-injected deployments can have a caller-owned transaction or different transaction setup. This source review does not establish their runtime connection configuration or whether an outer caller wraps these operations. The bounded conclusion is exact for the repository-owned connection and for call paths that do not provide an external transaction.

## 4. Test coverage observed

`tests/test_scoped_access_control.py` includes:
- Owner requirement and successful grant creation, asserting the final in-memory audit action is `permission.grant`.
- SQLite grant persistence across reopen and successful revoke.
- Denial audit append failure preserving the primary scoped authorization denial, including logger failure.

The inspected focused test file does not contain dedicated fault tests for:
- grant persistence when the following audit append rejects;
- revoke persistence when the following audit append rejects;
- append-then-error / lost acknowledgement after the audit INSERT;
- reopen/readback proving the resulting durable grant state and corresponding audit state separately.

Positive-path persistence and denial-audit failure tests do not prove atomicity of the grant/revoke plus audit pair.

## 5. Failure semantics and risk statement

For the repository-owned SQLite connection, an append failure after a successful state mutation can produce a caller-visible exception with a changed, durable permission state. This creates an ambiguous operational outcome for the caller and leaves the corresponding audit event absent when the append rejected before insertion.

The converse ambiguity also needs separate treatment: an append may have committed but the caller may lose the acknowledgement. The current random event ID is generated inside the operation and is not returned as a typed receipt on failure, and the method does not perform exact-event readback. Blindly retrying the operation can therefore create a second audit event or encounter an already-existing grant/revoked state.

This is an evidence gap, not a proposal to choose new event classes, witness policy, retry behavior, or production semantics.

## 6. D02 / D05 disposition

- Existing D05 rows remain the same two scoped-grant lifecycle producers; no new row or event class is introduced.
- D05 row disposition remains candidate / UNKNOWN pending the accepted D02 producer contract and exact transaction/acknowledgement evidence.
- D02 remains OPEN. This note does not authorize runtime implementation.
- No claim is made about deployed production construction, connection injection, external transaction ownership, or live database state.
- No permission IDs, Owner-reserved policy, witness eligibility, alerting, retry, or notification behavior is changed.

## 7. Required evidence before implementation or closure

1. Establish every non-test composition path for the Owner grant/revoke wrappers and whether it supplies a caller-owned transaction.
2. Agree the D02 unit-of-work and typed append acknowledgement contract before changing runtime behavior.
3. Add focused tests for append rejection after grant and revoke, including durable reopen/readback on the repository-owned SQLite connection.
4. Add append-then-error / lost-ack tests that distinguish durable mutation, durable event, and caller knowledge of each.
5. Demonstrate rollback/commit behavior for owned and caller-owned transaction cases, including nested SAVEPOINT cleanup semantics.
6. Preserve deterministic caller-visible outcomes and avoid automatic replay until exact event identity/readback semantics are accepted.

## 8. Source identity at evidence baseline

| Source | Relevant implementation |
|---|---|
| `src/group_foundation/scoped_access.py` | grant and revoke mutation-before-audit order |
| `src/group_foundation/application.py` | Owner wrappers delegate without opening a transaction |
| `src/group_foundation/sqlite_repository.py` | repository-owned autocommit connection; explicit transaction context; scoped-grant INSERT/UPDATE; audit INSERT |
| `tests/test_scoped_access_control.py` | positive grant/revoke and denial-audit failure tests; no focused grant/revoke append-failure case identified |



## 6. Implementation follow-up — PR #1386

PR #1386 merged to `main` as `d2bcf026793a284dd9d7dd795edb2169a90d8dd3`.

The previously characterized scoped-grant/revoke mutation-plus-audit split is now enclosed by `repository.transaction()` in `ScopedAccessMixin.grant_scoped_permission` and `revoke_scoped_permission`. The same repository transaction boundary is used for scoped authorization success/denial audit appends and legacy business authorization success events.

For SQLite, regression tests now inject both (a) audit rejection before insertion and (b) append-then-error after insertion. In both cases, a failed scoped grant leaves neither grant nor audit row; a failed scoped revoke preserves the active grant and leaves no audit row. This replaces the earlier characterization tests that recorded the split outcome. PostgreSQL adapter tests additionally prove the Foundation audit participant joins a same-connection Unit-of-Work and follows outer commit/rollback.

**Current conclusion:** the local grant/revoke + Foundation audit atomicity gap is closed for transactional repository adapters. The implementation does not resolve the separate D02 proposal: `append_audit` still has no typed COMMITTED/REJECTED/UNKNOWN receipt, stable event identity across retries, exact-event read-back, restart reconciliation or complete-history proof. PostgreSQLFoundationAuditStore is not yet composed into a PostgreSQL FoundationApplication/RegistryRepository runtime. No production binding or W1 gate acceptance is claimed.

Evidence: PostgreSQL conformance run [48888337696](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48888337696), **397 passed**; Final Enterprise Batch Acceptance [48888337648](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48888337648), **SUCCESS**; Project Activity Ledger [48888337672](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48888337672), **SUCCESS**.
