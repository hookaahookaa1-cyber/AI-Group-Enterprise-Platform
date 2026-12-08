# FND-055 — Nested Transaction Failure-Propagation Policy Options (D02 Proposal)

**Date:** 2026-12-08  
**Baseline:** current `main` after PR #1142  
**Status:** PROPOSAL FOR D02 / ARCHITECTURE-SECURITY REVIEW — NOT ACCEPTED; NO RUNTIME AUTHORIZATION  
**Related:** FND-055 in `W1_D02_UNRESOLVED_FOUNDATION_PRODUCER_ROW_CLOSURE_QUEUE_2026-12-08.md`; `src/group_foundation/governance.py`; `src/group_foundation/sqlite_repository.py`; FND-074 Company Factory transaction characterization.

## 1. Problem statement

The four GovernanceService mutation paths (`decision.create`, `decision.transition`, `policy.create`, `policy.transition`) wrap the record mutation and `_audit` append in `repository.transaction()`. The Foundation SQLite repository currently behaves as follows:

- If the connection is not already in a transaction, `transaction()` owns `BEGIN IMMEDIATE/COMMIT`; an escaping exception triggers ROLLBACK and in-memory read-model reload.
- If the connection is already in a transaction, the nested call simply joins the outer transaction. No SAVEPOINT is created and no rollback-only marker is recorded.
- Therefore, when a nested service operation raises after its mutation statements and the outer caller catches the exception inside its transaction block, the outer owner can exit normally and commit the mutation statements even though the audit append failed.

The exact catch-and-commit sequence is a source-derived hazard; no inspected FND-055 test or reachable production caller demonstrates that it currently occurs. This proposal defines choices for D02. It does not authorize a runtime change.

## 2. Required invariants

Any accepted policy must preserve all of the following:

1. **Mutation + required audit append are one atomic local unit.** A failed required append must not leave the corresponding decision/policy mutation committed.
2. **Caller ownership is explicit.** The service must know whether it owns the outer transaction or is operating inside a caller-owned transaction.
3. **In-memory read model matches SQLite state.** Rollback of SQL statements must also restore/refresh repository caches.
4. **Known failure and ambiguous commit are distinct.** A pre-commit rejection with confirmed rollback is not the same as append-then-error after commit or a lost COMMIT response.
5. **No blind retry.** A new random audit event ID per attempt is not proof of same-event idempotency.
6. **No false completeness.** Successful local transaction tests do not prove external durability, production repository selection, independent witness custody or full audit-history completeness.
7. **Existing callers are not silently reclassified.** A change to the repository-wide nested transaction contract must be reviewed against all transaction consumers, not just FND-055.

## 3. Policy options for D02

### Option A — Forbid nested use for the four GovernanceService methods

Require the repository connection to be outside a transaction before entering the service mutation path. If a caller-owned transaction is already active, fail before any mutation or audit append.

**Advantages**
- Smallest conceptual contract.
- The service always owns BEGIN/COMMIT/ROLLBACK.
- A pre-commit append exception escaping the service rolls back the mutation and event together.

**Costs / risks**
- Removes composability for callers that intentionally group governance changes with other writes.
- The check must occur before the service makes any state change and must not be confused with an internally opened transaction.
- It does not resolve append-then-error after a committed write or lost COMMIT acknowledgement.
- Requires a repository API or service precondition that can reliably detect ownership at the boundary.

### Option B — Use a SAVEPOINT for nested transaction scopes

When a repository transaction is already active, a nested service transaction creates a unique SAVEPOINT. Success releases it; failure rolls back to and releases it. The repository refreshes its in-memory read model after rollback to the savepoint.

**Advantages**
- A nested governance mutation+append can roll back as one unit even if the outer caller catches the exception.
- Unrelated writes already made by the outer owner can remain in the outer transaction.
- Matches the intuitive local atomicity of a service method that advertises its own transaction boundary.

**Costs / risks**
- Changes the repository-wide nested transaction contract and must be reviewed against every nested caller.
- Savepoint rollback must restore in-memory caches, not only SQL rows.
- Savepoint release is not the outer COMMIT; outer commit ambiguity remains.
- Savepoints do not by themselves provide stable event identity, typed append acknowledgement or read-back.

### Option C — Mark the outer transaction rollback-only after any nested failure

A nested transaction that exits exceptionally marks the owning outer transaction rollback-only. Even if the caller catches the nested exception, the outer context must roll back and raise a clear rollback-only exception at exit.

**Advantages**
- Prevents the outer caller from committing partial work after a nested failure.
- Does not require savepoint rollback of the nested SQL subset.
- Makes failure propagation explicit.

**Costs / risks**
- A caught nested exception can invalidate unrelated work in the outer transaction.
- The outer context must retain reliable rollback-only state across nested contexts and exception paths.
- The outer exit behavior changes and can surprise callers that currently expect catch-and-continue semantics.
- In-memory cache reload and rollback failure handling still need explicit design.

### Option D — Keep current join semantics and require exception propagation

Document that a caller must never catch a nested service exception and then commit the outer transaction.

**Advantages**
- No repository implementation change.
- Lowest immediate migration cost.

**Costs / risks**
- The invariant is not enforced by the repository or service.
- A future caller can accidentally violate mutation+audit atomicity.
- Difficult to prove through tests alone that every caller propagates every relevant exception.
- Not recommended for a security/governance audit boundary.

## 4. Recommended proposal for review

**Preferred direction for D02 consideration: Option B (nested SAVEPOINT) for repository transaction scopes**, subject to a full caller impact review and in-memory read-model refresh proof.

Reason: the local service boundary should be atomic even when embedded in a caller-owned transaction, while unrelated outer work should not be rolled back merely because one nested service operation failed. A savepoint expresses that boundary directly.

This is a proposal, not an accepted decision. If repository-wide review finds that SAVEPOINT semantics cannot be safely introduced for all nested consumers, D02 should consider an explicit service-level nested-transaction API or Option A. Option D should not be treated as sufficient for an audit-critical mutation boundary without a separately accepted compensating control.

## 5. Fault-injection acceptance matrix

D02 should require tests against a real temporary SQLite connection and the actual Foundation repository, not only mocks.

| Case | Injected condition | Expected result under Option B |
|---|---|---|
| Service-owned append rejection | `append_audit` rejects before INSERT/commit | Decision/policy mutation absent; event absent; caches match DB; original append error preserved or translated under accepted caller contract |
| Service-owned append-then-error | INSERT occurs then adapter raises before transaction release | Savepoint/owned transaction rollback removes both mutation and event; caches refreshed |
| Caller-owned nested append rejection, exception propagates | Outer transaction calls service and propagates error | Nested savepoint rolled back; outer transaction remains valid and caller decides its own rollback |
| Caller-owned nested append rejection, exception caught | Outer transaction catches service error then commits unrelated work | Nested mutation/event absent; unrelated outer writes may commit; cache matches final DB |
| Nested savepoint rollback fails | ROLLBACK TO / RELEASE fails | Outer transaction must not be reported as cleanly usable; mark/quarantine connection state and surface explicit failure |
| Outer COMMIT succeeds but response is lost | Commit outcome cannot be trusted | Result remains UNKNOWN until exact same-event and record read-back resolves it; no blind new mutation |
| Restart after committed result | Close/reopen repository and retry same logical operation | Exact record and event identities are read back; no duplicate transition/event |
| Duplicate event identity | Existing event ID with same or different content | Same-event exact match may be confirmed only under explicit D02 rule; conflicting content fails closed |

For Option A, the nested-caller tests should instead prove the service rejects before the first mutation. For Option C, they should prove the outer transaction is forced to roll back after a caught nested failure.

## 6. Separate event identity and acknowledgement decision

Transaction propagation does not solve the current event identity/acknowledgement gap:

- `DecisionPolicyService._audit` currently generates `audit:{uuid4().hex}` for every append.
- `RegistryRepository.append_audit` returns `None`; it does not return COMMITTED / REJECTED / UNKNOWN.
- No same-event read-back is performed after append or on retry.
- Decision/policy record IDs are caller supplied, but the source does not currently derive a stable per-transition audit-event ID from a versioned transition identity.

D02 must decide separately whether the operation identity is the decision/policy ID plus expected/new version and action, or a caller-supplied idempotency/correlation token. It must define same-event exact-match behavior and different-content conflict behavior. Do not use correlation ID alone as a uniqueness key without a policy decision.

## 7. Required review and no-authorization

Before implementation:
1. D02 accepts one nested transaction policy and specifies ownership/error semantics.
2. Architecture/Security reviews the effect on every repository transaction consumer, not only GovernanceService.
3. D04 decides whether free-text transition rationale may remain in `AuditEvent.reason`, with bounded fields/length/retention and authorized read/export.
4. D05 confirms the four exact EC-03/EC-04 actions remain distinct and their actor provenance is preserved.
5. Fault tests cover service-owned and caller-owned cases, append rejection, append-then-error, commit ambiguity, read-model refresh and restart.
6. AD-040 independently reviews the accepted contract and evidence.

**Status:** D02 PROPOSAL / NOT ACCEPTED. No runtime implementation, test changes, schema/API changes, event identity change, permission change, provider/credential/key/retention/export/deployment/production change is authorized by this note. FND-055 remains PARTIAL / OPEN; W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.
