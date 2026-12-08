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
