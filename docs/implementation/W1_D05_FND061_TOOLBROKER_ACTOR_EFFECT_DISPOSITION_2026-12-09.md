# D05-W1-FND061-001 — TIA ToolBroker Actor and Effect-Class Disposition

**Decision date:** 2026-12-09  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 / DEC-AUTH-002 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** APPROVE-WITH-CONDITIONS — exact actor/effect row-level policy disposition only  
**Policy class:** W1-EC-08 — TIA Commercial Process & Tool Activity  
**Exact Foundation action:** `tia.tool.invoke`  
**Related:** FND-061; D05-W1-EC08-001; D05 role-only actor proposal; D02 EC-08 audit contract; Issue #521.

## 1. Decision

Approve the following bounded D05 disposition for the single Foundation audit sink event constructor used by TIA ToolBroker. The decision adopts the proposal's Option A for role-only actor attribution and resolves the effect-class boundary for the current finite ToolEffect model.

| Execution path | Tool effect | D05 disposition | Rationale / condition |
|---|---|---|---|
| Policy-bound worker | READ_ONLY | FOUNDATION_ONLY | Authenticated worker/employee actor and exact task scope are checked; no state-changing tool effect occurs. Provider usage/cost accounting remains separately classified under EC-09. |
| Policy-bound worker | INTERNAL_WRITE | WITNESS_REQUIRED | A governed internal state change; requires immutable task effect policy, worker/attempt identity, exact scope and destination-side atomic idempotency/fencing. |
| Policy-bound worker | EXTERNAL_SIDE_EFFECT | WITNESS_REQUIRED | External effect requires the same actor/effect controls plus exact human approval for task/action/scope/payload digest and destination idempotency/fencing. This does not approve any external send or adapter activation. |
| Role-only execution (role_id is Foundation event actor) | Any effect class | UNKNOWN / NOT_PROVABLE — NOT ACCEPTED for EC-08 attributable-actor closure | role_id is a workload-role label, not a Foundation principal or employee. No typed non-human workload actor representation or integrated role-only persisted-event provenance is approved. |

This is a MIXED row-level disposition. The role-only subpath remains UNKNOWN; the policy-bound subpaths receive the exact effect-class dispositions above.

## 2. Source evidence

Current-main source establishes:

1. `AgentExecutionService.execute` uses `authorize_for_worker` for policy-bound tasks and `authorize` for tasks without an execution policy. Role-only execution has no claimed worker or attempt.
2. `FoundationAgentCapabilityAuthorizer.authorize_for_worker` obtains a worker-specific credential, authenticates through Foundation for the exact role and Scope, and requires authenticated `principal.employee_id == worker_id`; Foundation checks active virtual-agent identity and exact role/scope assignment.
3. `ToolBroker.invoke` records `context.worker_id` as Foundation audit actor for policy-bound tasks and `context.role.role_id` for role-only tasks. It passes role ID separately to the adapter in both modes.
4. `ToolEffect` has the finite values READ_ONLY, INTERNAL_WRITE and EXTERNAL_SIDE_EFFECT. Policy-bound `AgentExecutionPolicy` constrains effects; effectful policy-bound calls require destination-side atomic idempotency and monotonic fencing. External side effects require exact human approval.
5. `tests/test_tia_foundation_authorizer.py::test_policy_bound_worker_claim_persists_authenticated_worker_as_foundation_tool_actor` proves the in-process reference path persists worker ID and attempt ID in the Foundation events while the adapter receives the distinct role ID.
6. The concrete `SQLiteDiscoveryCandidateToolAdapter` is a reference INTERNAL_WRITE adapter that rejects non-policy-bound calls and enforces task/worker/attempt/scope/effect/claim checks under a shared SQLite transaction. It is not automatically wired into production runtime composition.
7. The current TIA provider and website inspection adapters are READ_ONLY; no concrete TIA EXTERNAL_SIDE_EFFECT adapter or production ToolRegistry/runtime composition was found in the bounded source search.
8. Important D02/Architecture-Security boundary: `AgentExecutionService` permits role-only tasks without an execution_policy, and ToolBroker applies its effect-class ceiling and destination-fencing admission gate only when an execution_policy is present. The current Discovery Candidate INTERNAL_WRITE adapter independently rejects non-policy-bound calls. The generic broker alone does not prove that every future injected effectful adapter rejects ungoverned tasks; this must be enforced and tested before any production effectful adapter is composed.

## 3. Role-only disposition

The role-only path remains a supported source/runtime branch; this decision does not disable or reject it. For D05 evidence closure, however, `role_id` must not be treated as a human actor, `employee_id` or `principal_id`, and must not satisfy EC-08 attributable-actor closure. Any future acceptance requires a versioned, typed non-human workload-actor representation, authenticated principal binding, exact Scope, role identity, and an integrated persisted-event test. D02/Architecture-Security must review namespace collision, spoofing and trust boundaries; D04 must review retained identity metadata.

## 4. Conditions and remaining controls

1. D02 must persist a typed actor kind and effect class (or an equally authoritative immutable reference), and preserve worker ID, role ID, principal ID and employee ID as distinct identities. Do not infer actor kind from string shape.
2. D02 must bind the event to exact task, tool, scope, correlation, attempt and invocation identity; current event lacks a typed effect field and does not persist role ID when worker ID is the actor.
3. D02 must define stable event identity, typed COMMITTED / REJECTED / UNKNOWN append acknowledgement, append-then-error and lost-COMMIT-ack recovery, exact-event read-back and conflict handling.
4. D02 must prove task-scope provenance at task creation and the immutable execution-policy approval boundary.
5. D04 must approve a closed metadata allowlist and bounded identifier/reason representation. Do not retain raw payloads, secrets or arbitrary free text.
6. Provider/website adapters are READ_ONLY. The Discovery Candidate INTERNAL_WRITE adapter is a local SQLite reference implementation only. No concrete TIA external-side-effect adapter is present; any future adapter requires exact human approval, destination idempotency/fencing and independent conformance.
7. The generic ToolBroker does not enforce effect-class or destination-fencing gates for role-only tasks without an execution_policy; any future injected effectful adapter must independently fail closed or an approved broker-level guard must be added before production composition.
8. Production credential issuer/provider, audit repository durability, runtime composition, deployment, alerting/operations and AD-040 independent assurance remain open.

## 5. Non-authorization

This decision does not disable role-only runtime execution, approve a new actor schema, authorize a live witness mapping, external send, provider, credential/key custody, permission, retention/export, deployment or production operation. It does not close FND-061 D02 technical requirements, W1 or Issue #521.



## 6. TIA typed audit implementation evidence — 22 December 2026

- PR #1959 merged as `b17c94224add2ad1ebcb7b1edfaf4859ffaedae2`.
- The TIA typed envelope now stores a finite `policy_class_ref` derived from registered ToolSpec effect and exact authenticated worker provenance. Role-only remains explicitly UNKNOWN / NOT_PROVABLE.
- The typed relay now blocks adapter entry for policy-bound INTERNAL_WRITE and EXTERNAL_SIDE_EFFECT when no independent witness receipt path is configured; Foundation append/read-back alone is insufficient. READ_ONLY remains Foundation-only.
- This implements the D05 classification and a fail-closed boundary; it does not implement or authorize a live witness adapter, independent durability, witness history proof or production operation.
