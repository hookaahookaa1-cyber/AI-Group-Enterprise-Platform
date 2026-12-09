# D05 Proposal — TIA ToolBroker role-only actor disposition

**Document type:** D05 decision proposal — SUPERSEDED BY D05-W1-FND061-001 (2026-12-09)  
**Date:** 2026-12-08  
**Policy class:** W1-EC-08 — TIA Commercial Process & Tool Activity  
**Exact Foundation action:** `tia.tool.invoke`  
**Technical custodian:** D02 Technology & AI Systems  
**Policy decision owner:** D05 Legal & Governance under applicable delegated authority  
**Related decisions:** D05-W1-EC08-001; DEC-AUTH-002; D02 cross-class audit reconciliation; FND-061  
**Status:** SUPERSEDED — D05-W1-FND061-001 records the accepted bounded actor/effect disposition. No runtime authorization.

## 1. Decision requested

D05 is asked to decide whether the existing role-only TIA ToolBroker execution path is an acceptable actor representation for the already-approved EC-08 action `tia.tool.invoke`. This proposal does not reopen or expand the EC-08 action list. It adds no action, event class, permission, actor schema or production authorization.

## 2. Current-main source facts (not policy conclusions)

1. `AgentExecutionService.execute` selects `authorizer.authorize(task, role)` when `task.execution_policy is None`. That branch rejects supplied `worker_id` or `attempt_id` and creates an `AgentExecutionContext` with both unset and `worker_identity_verified=False`.
2. `FoundationAgentCapabilityAuthorizer.authorize` rejects policy-bound tasks, obtains a role credential through `get_credential(role_id)`, authenticates a virtual agent with Foundation for the task role and exact Scope, and checks requested capabilities through Foundation.
3. The role-only branch does not compare `context.principal.employee_id` with a claimed worker because no worker is claimed. The temporary Foundation session is revoked after authorization.
4. `ToolBroker.invoke` sets the Foundation audit actor to `context.worker_id or context.role.role_id`. Thus role-only calls record `role_id`; policy-bound calls record `worker_id` after worker-specific authorization.
5. ToolBroker passes `context.role.role_id` as adapter `actor_id` in both modes. The Foundation audit actor and adapter actor therefore differ semantically on policy-bound calls.
6. `FoundationRegistryToolAuditSink` validates non-empty `actor_id`, exact typed Foundation Scope and invocation metadata; it does not authenticate/resolve the actor. The source event has generic `actor_id` and fixed action `tia.tool.invoke`; this sink has no typed actor-kind field.
7. Existing tests separately cover role-only authorization, ToolBroker actor selection, policy-bound worker actor selection, runtime wiring and normal sink persistence. They do not prove one integrated execution through to the persisted Foundation event.

### Identity terms that must remain distinct

| Term | Source meaning | Must not be inferred as |
|---|---|---|
| `principal_id` | Foundation authenticated principal identifier | employee, worker or role |
| `employee_id` | Employee identity on authenticated Foundation principal | role or task lease |
| `worker_id` | Claimed task worker, matched to authenticated employee in policy-bound authorization | principal ID without proof |
| `role_id` | TIA/virtual-agent role label and role credential lookup key | human employee or principal |
| `attempt_id` | One policy-bound task attempt | logical tool invocation or actor |
| `task_id` / `correlation_id` | Work/trace references | authenticated actor identity |

## 3. Existing D05 boundary

D05-W1-EC08-001 already includes exact action `tia.tool.invoke` in EC-08 and says D02 must prove trusted binding between role, principal and employee identities while preserving the original actor representation. It distinguishes ToolBroker audit from the Group Tool witnessed stream and excludes unsupported external dispatch/outreach. The actor-binding condition remains open.

## 4. Options for D05

### Option A — Defer role-only actor acceptance pending typed workload-actor semantics (recommended)

- Retain `tia.tool.invoke` in the EC-08 policy-class boundary.
- Record that role-only `role_id` is a workload-role label, not a human actor identity or substitute for `principal_id`/`employee_id`.
- Do not count role-only events as satisfying EC-08 attributable-actor closure until D05 approves an explicit workload-actor representation and D02 proves its provenance end-to-end.
- Keep policy-bound `worker_id` attribution separately eligible for technical validation, subject to integrated proof that authenticated employee, claimed worker, role, exact Scope and persisted event bind in the same invocation.
- No runtime block or behavior change is implied. Enforcement requires separate review and authorization.

**Benefit:** avoids claiming human attribution from a role label or silently conflating identity namespaces.  
**Cost:** role-only attribution remains an explicit EC-08 closure gap.

### Option B — Approve role-only actor as a distinct non-human workload actor, subject to typed source representation

- D05 could accept role identity as a non-human workload actor for bounded tool operations.
- D02 must first propose a versioned actor-kind representation that distinguishes workload-role identity from employee/worker identity without silently changing generic `actor_id` semantics.
- D05 must define whether the rule applies to all tools or a bounded effect class, including READ_ONLY, INTERNAL_WRITE and EXTERNAL_SIDE_EFFECT.
- Authenticated Foundation principal and exact Scope still require independent proof; caller-supplied role text is insufficient.
- D04 must decide source-record retention/access for additional identity metadata; Architecture/Security must review spoofing, namespace collision and trust boundaries.

**Benefit:** preserves a legitimate workload actor model without pretending it is human.  
**Cost:** requires a separate actor-envelope/source-record decision; current sink has no such typed field.

### Option C — Treat `role_id` as sufficient actor identity without additional typing (not recommended)

This leaves generic `actor_id` carrying values from two namespaces: policy-bound `worker_id` and role-only `role_id`. It risks ambiguity, collision and false human attribution. Current source/tests do not establish safety or semantic acceptability.

## 5. Recommended bounded D05 disposition

Recommend **Option A** for the current W1 gate:

1. Keep exact EC-08 action `tia.tool.invoke` in the already-approved policy-class list.
2. Mark role-only actor attribution **DEFERRED / NOT ACCEPTED for EC-08 attributable-actor closure**, pending a distinct D05 decision.
3. State explicitly that `role_id` is a workload-role label and must not be reported as `employee_id` or `principal_id`.
4. Keep policy-bound `worker_id` attribution as a separate candidate path, not accepted until the same-invocation persisted-event test passes.
5. Do not infer that D05 deferral disables current runtime execution. Runtime enforcement, API/schema changes and production activation require separate D02, Architecture/Security and Owner gates.

## 6. Evidence required before either path can close

### Role-only path
- Integrated test using an in-memory Foundation identity fixture, role-only task, concrete `FoundationAgentCapabilityAuthorizer`, `ToolBroker` and `FoundationRegistryToolAuditSink`.
- Assert authenticated Foundation principal/employee references used for the workload session, exact role, exact Group/Company/Business Scope, capability, task/correlation, tool and persisted actor representation.
- Prove mismatched role, revoked assignment, wrong Scope and unauthorized capability fail before adapter entry and do not create a misleading completed event.
- D05 explicitly accepts actor as non-human workload identity, or role-only remains unaccepted for attributable EC-08 history.

### Policy-bound path
- Integrated task claim and attempt lease through `authorize_for_worker`, ToolBroker and concrete Foundation sink.
- Assert `principal.employee_id == worker_id`, exact role assignment, exact Scope, attempt ID and persisted event identity in one invocation.
- Negative cases: wrong worker, alternate outside allowlist, wrong role/Scope, revoked grant, stale attempt and audit append failure/ambiguous result.

### Common D02/D04/Architecture-Security requirements
- Stable source-event identity; typed `COMMITTED / REJECTED / UNKNOWN` append result; exact-event read-back and retry semantics.
- Closed/versioned metadata allowlist and bounded identifier syntax/length; no raw payload, secret or arbitrary free text.
- Exact configured repository/runtime composition graph.
- Failure-domain, alert-delivery and operator-acknowledgement proof; independent AD-040 assurance.

## 7. Explicit non-decisions

This proposal does not amend D05-W1-EC08-001; approve a new actor field/enum/schema; approve permissions, effect classes, providers, credentials, keys or roles; authorize runtime denial, role-only disablement or production rollout; approve source-reason expansion, witness mapping, retention, export, deletion or legal hold; or close FND-061, A9, D02, D04, Architecture/Security or AD-040.

## 8. Status

**PROPOSAL FOR D05 REVIEW — NOT ACCEPTED.**

FND-061 remains PARTIAL / OPEN. EC-08 actor-binding condition remains OPEN. W1/#521 remains OPEN / BLOCKING W2. W0 remains ACTIVE / NOT CLOSED; W2–W7 remain NOT ACCEPTED.

Documentation proposal only. No application source, tests, schema, API, permissions, credentials, providers, keys, runtime composition, deployment or production settings changed.


## 9. Supersession

This proposal's recommended Option A is adopted in bounded form by **D05-W1-FND061-001 (2026-12-09)**. The accepted disposition classifies policy-bound READ_ONLY as FOUNDATION_ONLY, policy-bound INTERNAL_WRITE / EXTERNAL_SIDE_EFFECT as WITNESS_REQUIRED, and role-only role_id attribution as UNKNOWN / NOT_PROVABLE and not accepted for EC-08 attributable-actor closure pending typed workload-actor provenance. The decision does not disable role-only runtime execution or authorize a live witness mapping. See `W1_D05_FND061_TOOLBROKER_ACTOR_EFFECT_DISPOSITION_2026-12-09.md`.
