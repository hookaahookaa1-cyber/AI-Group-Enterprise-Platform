# W1 FND-061 — FoundationRegistryToolAuditSink Source and Composition Characterization

**Status:** BOUNDED SOURCE/TEST CHARACTERIZATION — PRODUCTION SINK BINDING NOT ESTABLISHED  
**Review date:** 2026-12-08  
**Main baseline:** `975f0235bf0b87497bfe837ab03fabf4eeb0b959` (after PR #1121)

## 1. Scope

This note characterizes the TIA ToolBroker-to-Foundation audit sink row only. It does not approve runtime composition, change the audit contract, or establish production deployment wiring.

## 2. Sink implementation

Source: `src/tia/agents/audit_sink.py::FoundationRegistryToolAuditSink`.

- Constructor accepts an injected `RegistryRepository` and checks only that it is non-null and exposes callable `append_audit`.
- `record_attempt` requires non-empty actor, task, correlation, tool, idempotency, payload digest and outcome strings; accepts optional approval reference and attempt ID; requires an actual Foundation `Scope`.
- Scope key is derived from the typed scope, preferring Business, then Company, then Group.
- Event fields are: random `tia-audit:{uuid4()}` event ID; supplied actor ID; fixed action `tia.tool.invoke`; resource type `tia_tool_invocation`; resource ID task ID; derived scope key; supplied outcome; correlation ID.
- The reason field concatenates task ID, tool ID, idempotency key, payload digest, approval reference and optional attempt ID. These are metadata/digest references, not raw payload bytes; however D04 must still decide whether each field is allowlisted and whether the reason representation/length is acceptable.
- The method awaits no durable acknowledgement because it is synchronous internally and returns `None` after calling `append_audit`. It does not open a transaction or commit.

The module explicitly states that durability and retention depend on the injected repository implementation and that included in-memory/SQLite repositories are reference adapters, not production audit anchors.

## 3. ToolBroker actor and scope provenance

Source: `src/tia/agents/tool_broker.py::ToolBroker.invoke`.

- The audit payload uses `actor_id=context.worker_id or context.role.role_id`. Thus a policy-bound execution may record a worker ID; otherwise the recorded actor is the role ID.
- The adapter invocation receives `actor_id=context.role.role_id` in both ordinary and secret-aware paths. The audit actor and adapter actor are therefore not necessarily identical.
- Task ID, correlation ID and exact typed task Scope are passed from `AgentExecutionContext.task`; the sink derives the organizational scope key.
- The broker separately calls `capability_authorizer.authorize_tool(context, spec.capability)` before acquiring the invocation claim and before recording the start event. This authorizer call is not itself the FND-061 sink event.
- The broker's task worker/role provenance must be joined to the Foundation workload identity and assignment evidence; a role ID or worker ID string alone is not a trusted-principal proof.

## 4. Ordering and ambiguous outcomes

The bounded source ordering is:

1. Validate lease, task capability, tool effect, idempotency key and payload; verify required Owner approval and adapter presence.
2. Re-check Foundation capability.
3. Claim the tool invocation in the TIA invocation ledger (including fenced claim where applicable).
4. Append `started` to the injected audit sink. If this call raises, the broker retains the invocation claim and does not enter the adapter because the sink contract has no typed REJECTED-vs-UNKNOWN acknowledgement.
5. Invoke the adapter.
6. On successful adapter result, complete the invocation ledger, then append `completed`.
7. If adapter execution raises after entry, mark the ledger `outcome_unknown`, optionally call the adapter's reconciliation hook, then append `outcome_unknown`.

Consequences:
- The start audit attempt is before adapter entry, but after the ledger claim.
- A lost/ambiguous start acknowledgement is deliberately non-replayable; the broker cannot distinguish committed append from rejected append.
- A completed or outcome-unknown event is written after the adapter may have performed an effect. If terminal audit fails, the broker raises an error and requires reconciliation; the sink contract still does not classify commit ambiguity.
- Ledger transition, destination side effect and Foundation audit append are not shown as one shared transaction in this source path.

## 5. Composition evidence

- `src/tia/agents/runtime.py::build_tia_agent_runtime` constructs the TIA worker and ToolBroker and injects the supplied `audit_sink` argument. It does **not** instantiate `FoundationRegistryToolAuditSink` or bind its repository.
- The builder requires a non-null audit sink but does not prove it is a FoundationRegistryToolAuditSink or that its repository is the same Foundation repository.
- Targeted source search found the concrete `FoundationRegistryToolAuditSink(foundation.repository)` construction in `tests/test_tia_runtime_composition.py` and sink-focused tests. No non-test source construction was found in the bounded search.
- The runtime builder itself had only test invocations in the bounded source search. This is an explicit reference composition helper, not proof of a running production worker lifecycle.
- Test composition proves the selected test graph only. It does not establish external runtime wiring.

## 6. Open closure evidence

1. Prove the trusted mapping from worker ID / role ID to the active Foundation employee/principal and preserve the distinction between broker actor and application-helper employee actor.
2. Identify the authoritative runtime owner and exact production composition graph, including the concrete sink instance and repository adapter. Do not infer it from test composition.
3. Establish repository transaction, commit and read-back behavior for append success, rejection, append-then-error and lost acknowledgement.
4. Establish a stable event identity or bounded retry/reconciliation rule. The sink currently generates a fresh random event ID on each call; idempotency key is only embedded in reason metadata and is not used as event ID or uniqueness key here.
5. Decide D04 minimization for reason fields (task/tool/idempotency/digest/approval/attempt references), length bounds, retention and export exposure.
6. Test start and terminal append failures before/after adapter entry, ensuring no blind replay and preserving an independent operational exception/alert channel.
7. Verify exact Scope ancestry and its trusted provenance at the task-creation/worker boundary; sink type validation alone is not proof of who selected the scope.

**Disposition:** PARTIAL SOURCE SEMANTICS; ACTOR TRUST, PRODUCTION COMPOSITION, DURABLE APPEND ACKNOWLEDGEMENT, EVENT IDENTITY, D04 MINIMIZATION AND OPERATIONAL ALERT GATES OPEN.

**Non-authorization:** no runtime API, sink implementation, schema, migration, permission, provider, credential, key, retention/export, worker lifecycle, deployment or production activation is authorized. W1/#521 remains OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED.


## 7. Worker/role-to-Foundation actor provenance refinement — 2026-12-08

**Main baseline:** `d3f10ebd18d3570ffc849b27ccbeac49d8cbbd49` (after PR #1123).

A further source pass through `FoundationAgentCapabilityAuthorizer`, `AgentExecutionService`, `TIAAgentTaskWorker` and `ToolBroker` separates two materially different execution modes.

### 7.1 Policy-bound worker execution

For a task with an immutable `execution_policy`:

1. Task-store claim supplies `lease.worker_id` and `lease.attempt_id` to `AgentExecutionService.execute`.
2. The service calls `authorize_for_worker(task, role, worker_id)` before constructing the execution context.
3. `FoundationAgentCapabilityAuthorizer.authorize_for_worker` checks the worker against the policy's primary/alternate worker allowlist and the role against the policy role allowlist.
4. It obtains a worker-specific credential through `get_credential_for_worker(worker_id, role_id)`, authenticates it with `FoundationApplication.authenticate_virtual_agent(..., role_id, scope)`, and requires `context.principal.employee_id == worker_id`.
5. `authenticate_virtual_agent` independently checks an Active virtual-agent identity and an active assignment matching the exact role and Group/Company/Business scope.
6. The authorizer checks each capability against Foundation via `check_scope_access_as`, then revokes the temporary session.
7. The execution context carries the claimed worker ID and attempt ID; the broker rechecks the current Foundation capability immediately before invocation.

For this policy-bound path, `ToolBroker` records `context.worker_id` as the sink actor. Source therefore establishes an explicit worker-ID-to-Foundation-authenticated-employee equality check at authorization time, with task policy and exact-scope assignment checks. It does not, by itself, prove a production credential issuer/provider, external worker process, or durable sink composition.

### 7.2 Role-only / ungoverned execution

For a task without an immutable execution policy:

- `authorize` obtains a role-scoped workload credential and authenticates a virtual agent for the task's role and scope, but it does not pin the authenticated employee to a separately claimed worker ID.
- The execution context has no worker-bound identity; `ToolBroker` therefore records `context.role.role_id` as its audit actor.
- The adapter also receives `context.role.role_id` as its actor.
- This is a role-level actor label, not an employee/principal ID. The Foundation authorizer still performs workload authentication and scoped capability authorization, but the sink event does not preserve the authenticated employee ID as actor in this mode.

The source contract rejects a worker ID on an ungoverned task and rejects a policy-bound task without worker-specific identity/fencing. Thus the two modes are deliberately distinguished; do not describe every ToolBroker event as worker-ID attributed.

### 7.3 Remaining actor and scope gates

- Prove the configured credential provider's worker-specific binding and issuer/audience/replay controls in the intended runtime; source Protocol alone does not establish the provider implementation or production secrets.
- Decide whether role-only execution is permitted for audit-relevant operations, and if permitted whether role ID is an acceptable actor field or must be supplemented by the authenticated employee/principal identity.
- Preserve both worker ID and role ID as distinct fields in the approved minimized audit contract rather than silently substituting one for the other.
- Verify task scope provenance at task creation and the immutable execution-policy approval boundary. Foundation's assignment check verifies the requested scope against an active assignment, but this note does not establish who authorized the task's scope selection.
- Keep the runtime composition limitation in §5: the supported builder composes the Foundation authorizer, but no live production worker lifecycle or concrete Foundation sink binding has been proven.

**Updated disposition:** policy-bound source path provides worker-to-employee equality and exact assignment authorization; role-only path records a role label rather than employee actor. Production credential provider, task-scope approval provenance, role-only policy acceptability, sink durability and production composition remain OPEN.
