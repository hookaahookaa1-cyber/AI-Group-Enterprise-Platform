# D05-W1-FND055-001 — GovernanceService Shared Audit Helper Caller Disposition

**Decision date:** 2026-12-09  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 / DEC-AUTH-002 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** APPROVE-WITH-CONDITIONS — exact producer/action row-level policy disposition only  
**Related:** FND-055; D05-W1-EC03-001; D05-W1-EC04-001; D02-W1-FND055-001; Issue #521; `src/group_foundation/governance.py`.

## 1. Decision

Approve the following bounded D05 row-level classifications for the single shared `GovernanceService._audit` constructor at `src/group_foundation/governance.py`, based on its four exact current-main callers. This resolves the previously unknown action/resource/outcome family for this helper row. It preserves the approved EC-03 and EC-04 class boundaries and does not collapse DecisionRecord and PolicyRecord into one evidence family.

| Exact caller | D05 class | Resource type / ID | Scope source | Outcome set | D05 disposition |
|---|---|---|---|---|---|
| `decision.create` | EC-03 | `decision` / `decision_id` | Creation `scope_key`, validated against Group/Company/Business registries | `created` (record begins DRAFT) | FOUNDATION_ONLY |
| `decision.transition` | EC-03 | `decision` / `decision_id` | Persisted DecisionRecord `scope_key` | `submitted`, `under_review`, `approved`, `rejected`, `deferred`, `superseded`, `withdrawn` | MIXED — WITNESS_REQUIRED for all listed outcomes except `withdrawn`; FOUNDATION_ONLY for `withdrawn` |
| `policy.create` | EC-04 | `policy` / `policy_id` | Creation `scope_key`, validated against Group/Company/Business registries | `created` (record begins DRAFT) | FOUNDATION_ONLY |
| `policy.transition` | EC-04 | `policy` / `policy_id` | Persisted PolicyRecord `scope_key` | `active`, `inactive`, `retired` | WITNESS_REQUIRED for all listed outcomes |

## 2. Rationale and class boundaries

- D05-W1-EC03-001 includes the versioned DecisionRecord lifecycle in EC-03 and preserves it separately from ApprovalRequest / ApprovalRecord. The DRAFT create event is preparatory; lifecycle transitions capture submission, review, final decision, deferral, supersession and withdrawal.
- D05-W1-EC04-001 includes PolicyRecord create/transition in EC-04. Draft creation is preparatory; activation, deactivation and retirement change governed policy/control configuration.
- Withdrawal of a DecisionRecord is FOUNDATION_ONLY, consistent with the approved EC-03 treatment of approval-request withdrawal as native Foundation history without an additional witness gate.
- The classification is limited to the four exact callers and the source's finite enum/transition values. It does not infer any other governance, policy, approval or registry action.

## 3. Source facts and D02 dependencies

Current `governance.py` establishes:

- `decision.create` records `requester_id` as `actor_id`; `policy.create` records `owner_id`; transition callers record `actor_id`.
- Create methods validate the supplied scope string against existing Group/Company/Business registries. Transition methods use the persisted record scope.
- `decision.transition` has finite DecisionStatus values and a finite transition graph. `policy.transition` has finite PolicyStatus values and a finite transition graph.
- Failed preconditions, invalid transitions and failed Owner/SoD checks do not reach this audit helper; no separate denial event is emitted by these four paths.
- The helper creates a random `audit:{uuid4().hex}` event ID, does not explicitly pass a correlation ID, and forwards transition rationale into the free-text `reason` field.

These source facts do not prove that the actor strings are authenticated or authorized, that the selected scope was authorized at task/request creation, or that event identity/correlation/transaction outcome can be resolved after an ambiguous commit.

## 4. Conditions and remaining controls

1. D02 must prove actor/principal provenance, including the difference between requester, policy owner, Owner principal and workforce employee; caller-supplied strings are not a trusted identity boundary.
2. D02 must prove exact-scope authorization and immutable scope binding. Registry existence validation is not permission authorization.
3. D02 must define stable event identity, correlation propagation, append acknowledgement, append-then-error and successful-COMMIT/lost-ack recovery, exact-event read-back and conflict handling.
4. D04 must approve reason-field minimization and treatment of free-text rationale; no unnecessary commercial or personal details should be copied into audit metadata.
5. Normal nested SQLite SAVEPOINT isolation is implemented under D02-W1-FND055-001. PR #1236 now characterizes a ROLLBACK TO SAVEPOINT cleanup failure: it masks the original nested append error and can allow nested writes to persist if the outer caller catches the cleanup error and commits. This is a demonstrated hazard, not an accepted behavior. RELEASE failure, outer rollback-only/quarantine, read-model invalidation and caller-visible error precedence still require a separate D02 decision.
6. Architecture/Security review and AD-040 independent assurance remain mandatory before any implementation or phase acceptance.

## 5. Non-authorization

This decision does not authorize a live witness mapping, audit bridge, schema/API/event-envelope change, runtime behavior change, permission/grant, provider, credential/key custody, retention/export, deployment, production operation or phase acceptance. It does not close FND-055 technical D02 requirements, W1 or Issue #521. The exact D05 row-level classification is closed only for this helper's four inspected callers.
