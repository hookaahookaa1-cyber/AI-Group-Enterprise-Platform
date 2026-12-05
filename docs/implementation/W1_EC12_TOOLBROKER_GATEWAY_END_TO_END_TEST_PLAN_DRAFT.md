# W1 EC-12 ToolBroker → Secret Gateway End-to-End Test Plan (Draft)

**Status:** Working test-design draft only. Not an accepted D02 contract, implementation authorization, AD-040 assurance, or production evidence.

**Source baseline:** `main` at `deb4e0acd69019bcaf88a49f89acf4b19d998f90` (2026-12-05).

## 1. Purpose and boundary

Specify integration-level tests for the actual TIA path:

`ToolBroker.invoke → ToolCapabilityAuthorizer → invocation ledger → TIA started audit → TIAFoundationSecretGateway.retrieve_for_adapter → SecretAccessService.retrieve_jit → trusted secret-aware adapter → terminal TIA audit`.

The current direct gateway tests exercise gateway behavior, while ToolBroker tests use a fake gateway. Those suites do not jointly prove the end-to-end source correlation or terminal classification for denials occurring after the TIA `started` event.

This plan is test-only. It does not authorize runtime changes, new event schemas, permission grants, provider changes, or changes to the audit contract.

## 2. Source-grounded execution ordering

From `src/tia/agents/tool_broker.py`:

1. Lease validation and local checks run first: registered tool, task capability, effect policy, idempotency key, JSON payload, approval, and adapter presence.
2. Foundation capability authorization runs before the invocation-ledger claim and before TIA `started`.
3. The invocation ledger claims the operation.
4. TIA writes `started`.
5. For a secret-aware tool, the broker calls the configured gateway using the alias fixed in the trusted `ToolSpec`.
6. The broker invokes the trusted secret-aware adapter only after gateway retrieval succeeds.
7. The broker writes `completed` on success. Exceptions after adapter/gateway entry currently lead to `mark_unknown` and generic `outcome_unknown`, except explicit known-not-executed cases such as stale lease or `ProviderInvocationNotStarted`.

From `src/tia/agents/secret_gateway.py`:

- The gateway validates execution context and alias.
- It checks task and role capability, requires exact Business scope, and resolves the alias only for that Business.
- It calls Foundation authorization again.
- It then calls `SecretAccessService.retrieve_jit` using the validated role ID and exact Business scope.
- Gateway denials are wrapped as `TIASecretAccessDenied`; the gateway has no dedicated TIA audit sink.

From `src/group_foundation/secrets.py`:

- `SecretAccessService` owns the SecretAccess audit event for operations reaching that service.
- A denial before `retrieve_jit` is not a SecretAccess attempt and must not be fabricated as `SecretAccessAuditEvent`.

## 3. Required end-to-end test harness

Use real `ToolBroker`, `TIAFoundationSecretGateway`, and `SecretAccessService` instances. Use:
- A deterministic fake Foundation authorizer that records each call and can deny on call 1 or call 2.
- A real test invocation ledger with inspectable state.
- A payload-free TIA audit sink that records ordered events and can inject append failures.
- A real in-memory secret store and explicit test policy grant, with a sentinel secret value.
- A trusted secret-aware adapter that counts entry and can return a safe result or raise a controlled exception.
- Exact Business-scoped `AgentExecutionContext`, registered `ToolSpec.secret_alias`, and matching `TIASecretGrant`.

Do not use production credentials or provider integrations. Assert that secret bytes never appear in TIA audit events, SecretAccess audit events, exceptions exposed to the agent, or returned `ToolCallResult`.

## 4. Test matrix

| ID | Scenario | Expected observable result |
|---|---|---|
| EC12-E2E-01 | First Foundation authorization denies | Adapter not entered; no TIA `started`; no SecretAccess event; preserve denial provenance as pre-start Foundation denial |
| EC12-E2E-02 | Local ToolBroker validation rejects (unknown tool, missing capability, invalid payload, missing approval, missing adapter) | Adapter not entered; no SecretAccess event; classify as pre-start local rejection, not as a SecretAccess event |
| EC12-E2E-03 | Invocation ledger claim rejects or is unavailable | Adapter not entered; no SecretAccess event; preserve ledger rejection/unavailability separately from authorization denial |
| EC12-E2E-04 | TIA `started` audit append fails | Gateway and adapter not entered; claim is released only under the existing unstarted path; no SecretAccess event |
| EC12-E2E-05 | Gateway rejects missing task capability, role capability, exact Business scope, or unregistered alias | TIA `started` exists; adapter not entered; no SecretAccess event; current generic broker terminal path must be observed and recorded as a classification gap |
| EC12-E2E-06 | Second Foundation authorization denies inside gateway | TIA `started` exists; adapter not entered; no SecretAccess event; Foundation denial source must be correlated without fabricating SecretAccess event |
| EC12-E2E-07 | SecretAccess policy denies after gateway Foundation authorization | TIA `started` exists; SecretAccess service records its own denied event; adapter not entered; preserve both streams and correlation |
| EC12-E2E-08 | Secret store has no active version / provider read fails after SecretAccess entry | SecretAccess service outcome and TIA terminal classification must be captured separately; do not infer successful retrieval |
| EC12-E2E-09 | Gateway retrieval succeeds and adapter completes | One allowed SecretAccess event; adapter entered once; TIA `started` then `completed`; result contains no secret bytes |
| EC12-E2E-10 | Adapter throws after entry | SecretAccess allowed event may already exist; adapter entered once; ledger becomes non-replayable unknown; TIA terminal event is `outcome_unknown` under current behavior |
| EC12-E2E-11 | TIA terminal audit append fails after successful adapter result | Result/ledger completion and missing final audit acknowledgement are distinguished; no blind re-invocation |
| EC12-E2E-12 | Retry same idempotency key after unknown result | No automatic adapter re-entry; reconciliation required; source and terminal records remain linked by stable operation/correlation identity |

## 5. Cross-stream assertions

For every case, capture and assert:
- `task_id`, `correlation_id`, exact Business scope, tool ID, idempotency key, and payload digest are consistent where those fields are available.
- Foundation authorization calls are counted and ordered; distinguish first pre-start authorization from second gateway authorization.
- TIA audit sequence is ordered and does not invent a SecretAccess event.
- SecretAccess audit contains only events emitted by `SecretAccessService` itself.
- Adapter entry count and invocation-ledger state agree with the expected execution boundary.
- No secret bytes, raw provider exception payloads, or credentials enter audit metadata or returned output.

A missing event is not proof that no attempt occurred. If source correlation, enumeration completeness, append acknowledgement, or terminal proof is incomplete, the result must remain **UNKNOWN / NOT PROVABLE** rather than being inferred from absence.

## 6. Current implementation gap to preserve

The present broker catches exceptions after `started`, marks the invocation unknown, and appends generic `outcome_unknown`. Therefore gateway-local denials and the second Foundation denial are not currently distinguished from ambiguous adapter/provider outcomes by a dedicated terminal classification. These tests should expose that gap; they must not be rewritten to pass by weakening assertions or by fabricating SecretAccess events.

The first Foundation denial occurs before ledger claim and TIA `started`. Existing code raises `ToolAccessDenied` directly from that path. A durable, correlated pre-start denial record is not proven by this source review.

## 7. Decisions blocked on D02 reconciliation

Do not encode a final contract for:
- Whether and how pre-start local/Foundation denials are durably recorded and correlated.
- Typed append acknowledgement and stable event/operation identity across Foundation, TIA Group Tool, and SecretAccess streams.
- Distinguishing known pre-service denial from provider/adapter ambiguity after TIA `started`.
- Failure behavior when denial or terminal audit append is unavailable.
- Historical enumeration completeness and proof required to conclude no SecretAccess attempt occurred.

These require cross-functional D02 A1–A10 reconciliation and the applicable independent review. This draft does not resolve them.

## 8. Acceptance criteria for this test plan

- Integration tests use the real broker, gateway, and SecretAccess service; no fake gateway for the end-to-end cases.
- Every row in Section 4 has a deterministic assertion for adapter entry, ledger state, TIA events, Foundation calls, and SecretAccess events.
- Failure injection covers first and second Foundation authorization, TIA start/terminal audit append, SecretAccess audit append, and adapter exception.
- Test output and audit records are secret-free.
- Any expected-red case is explicitly reported as a source-backed implementation gap; no red probe is described as passing acceptance evidence.

**Disposition:** Draft only. No runtime changes or production readiness claim.
