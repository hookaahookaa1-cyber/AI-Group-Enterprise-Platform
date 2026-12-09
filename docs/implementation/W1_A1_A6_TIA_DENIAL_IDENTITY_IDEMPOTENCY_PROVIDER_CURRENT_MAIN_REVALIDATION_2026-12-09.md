# W1 A1–A6 — TIA Denial, Identity, Idempotency and Provider Current-Main Revalidation

**Date:** 2026-12-09  
**Current-main baseline:** `850760610ddd2af77092b60c38bac11d0639ab22`  
**Status:** Bounded source/test revalidation — findings remain OPEN / NOT ACCEPTANCE  
**Authority:** Documentation/source inspection only. No runtime remediation, new API/schema/permission/provider/credential/key, external action, deployment or production wiring authorized.

## 1. Purpose and evidence discipline

This packet reopens the A1–A6 material recovered from stale PR #1067 and rechecks the relevant current-main source and tests. It does not merge the old branch, inherit its source baseline, or claim that inspected tests were executed by this increment.

Evidence terms:
- **Current-source fact:** directly observed in the named current-main source.
- **Existing test characterization:** the test and assertions exist in current main; this packet did not execute them.
- **Open proof:** not established by this bounded review; absence in the reviewed files is not proof of global absence.

## 2. Current-main source inventory

| Source | Current-main blob SHA | Revalidated boundary |
|---|---|---|
| `src/tia/agents/tool_broker.py` | `0d20a6b58cc9facc01e9a8be3e4fd8a1f602d6d9` | Pre-start checks, invocation claim, start-audit acknowledgement, known pre-provider denial, post-entry UNKNOWN, terminal audit. |
| `src/tia/agents/secret_gateway.py` | `68fd84b53cf0758541dffdbd0371d1630e971d13` | TIA-local alias/Business/capability checks, second Foundation check, SecretAccessService boundary and normalized pre-provider signal. |
| `src/tia/agents/foundation_authorizer.py` | `a114ab2012b583db7cd02110f2338b1d87607005` | Fresh role or worker credential, Foundation authentication, exact worker/employee equality and scoped capability checks. |
| `src/tia/agents/execution.py` | `66f1345a63d5abe6b2e2c9bccf821e2369ceb64e` | Execution context construction and worker/attempt/lease validation. |
| `src/tia/agents/invocation_ledger.py` | `9dd63b6fea4a7dfffc170d4d7e19f718b13c2654` | SQLite reference invocation ledger and replay state transitions. |
| `src/group_foundation/secrets.py` | `95530d21de77a9b40e9d72a4262631b78adc24a2` | Secret denial append failure preservation; allowed-operation audit semantics. |
| `src/ai_group_platform/provider_execution.py` | `8fdf787d4b07406448ece0bd792b013da543e80e` | Usage reservation, pre-entry release, provider operation UNKNOWN, receipt validation and settlement. |
| `src/tia/provider_tool_adapters.py` | `2752099c2197fa7e6ca4d38b734e6fc91baa8da2` | Discovery and Website Inspection adapter operation boundaries. |
| `src/ai_group_platform/usage.py` | `cdae7d2d0b7d8e94ef9e54f243c1cfaec475aaaf` | Business usage reservation, settlement and local usage outbox. |
| `tests/test_tia_ec12_broker_gateway_integration_probes.py` | `55dcb94cc8d0eaa9a18f03585ecd39d635061782` | Integrated broker/gateway/SecretAccess characterization with test doubles. |
| `tests/test_tia_tool_broker.py` | `c1dcc697b5d3541fa9916da5e087b4cd7ff45278` | Start-audit lost-ack claim-retention regression and broker tests. |
| `tests/test_secret_provider.py` | `824a426183d73807e202ba2c5f19f40fdd02d9f6` | Secret denial append failure, logger failure and post-mutation audit failure characterization. |
| `tests/test_tia_foundation_authorizer.py` | `4bed8c0f19095d7022c1ccce031361d540abb35e` | Worker-bound Foundation authorization tests. |

## 3. A1 — TIA pre-Service denial evidence

### Current source facts
- ToolBroker performs several local checks before the `started` audit append: current lease, registered ToolSpec, task capability/effect class, idempotency key and payload validity, approval requirements, adapter availability, and per-call Foundation authorization.
- The TIA Secret gateway then checks execution-context type, alias, task/role capability, exact Business ID and static alias-to-Business mapping before the second Foundation authorization and SecretAccessService call.
- Gateway/Foundation/Secret denial after the ToolBroker start boundary uses the trusted `ToolAdapterNotStarted` signal. ToolBroker attempts to mark the invocation `not_executed_before_provider`, appends a terminal TIA audit event, and preserves the original denial if bookkeeping fails; fixed diagnostic fields are best-effort only.
- The pre-start ToolBroker checks occur before the invocation claim/start audit in the inspected method. The local check branches do not themselves append a TIA ToolAuditSink event in that method.

### Existing test characterization
- Current integrated probes cover first Foundation denial before start, second Foundation denial after start, Secret policy denial, local alias denial, terminal TIA audit acknowledgement loss, Secret denial-audit failure, wrapper exception-context suppression, successful retrieval, adapter failure after entry and start-audit failure.
- The integrated suite uses test-only in-memory stores/sinks and a sequenced fake Foundation authorizer. It is not proof of full production Foundation → task worker → ToolBroker → gateway composition or durable evidence for every local rejection.

### Open
- Map each local pre-start rejection to its authoritative source and establish whether an event exists for it; do not fabricate SecretAccessAuditEvent for requests that did not reach SecretAccessService.
- Prove exact correlation and durable source enumeration for Foundation authorization denials.
- Add/accept exhaustive branch coverage and fault tests only after D02/D01 contract acceptance.

**Disposition:** known pre-provider denial handling is materially improved; complete TIA-local denial evidence and end-to-end durable coverage remain UNKNOWN / OPEN.

## 4. A2 — Trusted actor and exact scope

### Current source facts
- FoundationAgentCapabilityAuthorizer obtains a fresh role credential for role-only tasks and a worker-specific credential for policy-bound tasks.
- For worker-bound tasks, it authenticates through Foundation with the task Scope and requires authenticated `TrustedPrincipal.employee_id == worker_id`; it checks requested capabilities against Foundation with that same Scope and revokes the temporary session.
- AgentExecutionService requires immutable policy, selected worker, attempt and live lease validation for policy-bound execution before constructing AgentExecutionContext.
- ToolBroker audit actor is `worker_id or role_id`. Role-only calls therefore use workload-role metadata, not a human employee ID or Foundation principal ID. Adapter actor arguments and SecretAccessContext also use role metadata in the inspected secret-aware path.
- SecretAccessContext carries the exact Business key; no Group/Company widening is inferred. FoundationModelUsageActorResolver is a separate actor-resolution path and does not automatically resolve ToolBroker/Secret audit actors.

### Open
- Prove production runtime composition and that callers cannot bypass the concrete authorizer by constructing AgentExecutionContext directly or supplying an untrusted `worker_identity_verified` value.
- Prove full real Foundation-to-ToolBroker-to-Secret audit actor/scope continuity and exact append read-back.
- Keep role_id, principal_id, employee_id, worker_id, attempt_id and Owner identity distinct. No universal cross-stream actor/scope resolver is accepted.

**Disposition:** worker-bound identity checks are source-confirmed; role-only attribution, production reachability and cross-stream identity/scope continuity remain PARTIALLY EVIDENCED / OPEN.

## 5. A3 — Invocation identity and start-audit acknowledgement

### Implemented boundary
- ToolInvocationLedger binds task ID, full tool contract reference, idempotency key, exact structured Scope and payload digest.
- After a `started` audit append raises, ToolBroker no longer calls `release_unstarted`. It retains the existing `started` claim because the sink contract cannot distinguish definite rejection from commit-then-lost-ack.
- A same-identity retry encounters the existing incomplete claim and is blocked by `ToolReconciliationRequired`; adapter and Secret gateway are not entered on the failed first attempt.
- Current regression tests include append-then-raise and definite-rejection cases and assert claim retention/no same-key re-entry.

### Remaining
- ToolAuditSink still has no typed COMMITTED / REJECTED / UNKNOWN acknowledgement, stable event identity or exact-event read-back.
- A retained `started` claim has no accepted automatic reconciliation/release path in this review.
- On successful adapter result, the invocation ledger is completed before the terminal `completed` audit append. If that append fails, caller receives reconciliation error while business result remains committed; exact audit delivery remains unresolved.
- SQLiteTIAToolInvocationLedger is explicitly a reference adapter. Production durability, backup/restore and restart conformance remain unproven.

**Disposition:** bounded no-blind-replay fix implemented; exact audit resolution and A3 acceptance remain OPEN.

## 6. A4 — Secret denial preservation and exception channel

### Current-source correction
The stale A4 draft described a defect in which SecretAccessService denial-audit append failure replaced AccessDeniedError. Current main no longer has that behavior:
- `SecretAccessService._record_denial` catches append exceptions.
- It emits a fixed diagnostic code and exception type only; logger failure is swallowed.
- `_authorize` then raises the intended AccessDeniedError.
- The SecretStore is not entered after a denied authorization.

### Existing test characterization
- `test_denial_audit_append_failure_preserves_access_denied_and_emits_safe_diagnostic` checks the denial remains visible, no store read occurs, and the diagnostic excludes secret ID, scope and raw exception text.
- `test_logging_failure_does_not_replace_secret_access_denial` checks diagnostic logger failure also preserves denial.
- These tests were inspected, not executed by this increment.

### Remaining
- The diagnostic is best-effort logging, not durable exception capture, alert delivery, acknowledgement, operator assignment or an independent failure channel.
- Allowed operations have a separate ambiguity: SecretAccessService mutates/reads the SecretStore before appending the corresponding allowed/staged/active/retired event. If that append fails, the operation may already have occurred although the caller receives an exception. Existing tests explicitly characterize staged, activated and retired mutations persisting after audit failure, and retrieved material being withheld after allowed-read audit failure.
- No accepted typed append result, stable event read-back or production SecretStore/audit failure-domain proof is established.

**Disposition:** caller-visible denial preservation is implemented in current main; durable exception handling and post-operation audit ambiguity remain OPEN.

## 7. A5 — Provider failure and UNKNOWN outcome

### Current source facts
- GovernedProviderExecutor validates Business/provider/service policy identity and reserves usage before provider operation entry.
- In the async path, failure/cancellation while emitting the pre-invocation reservation event can release the exact reservation only through the explicit release path and source-bound release audit; otherwise it raises ProviderAccountingFailed and leaves the reservation unresolved.
- Once the async provider operation is entered, exceptions and cancellation become ProviderOperationFailed; the reservation remains retained and a best-effort reconciliation-required event is attempted.
- A typed ProviderUsageReceipt must match provider, service, attempt/idempotency key and currency before settlement. Receipt shape is not cryptographic proof of remote provider state.
- The synchronous `execute` path is separate and coarser: it maps operation exceptions to ProviderOperationFailed but does not implement the async pre-invocation audit-release sequence.
- ToolBroker marks adapter-entry failures UNKNOWN and retains its invocation claim. Same-key replay is blocked locally.
- Discovery passes the derived attempt key to its registered provider, but remote provider idempotency/status/receipt lookup is not proven.
- Website Inspection performs pinned HTTP fetch before the governed parser reservation. The fetch and parser are distinct operations; parser usage reservation does not meter or prove the fetch outcome. The current provider binding rejects URL-fetching external browser adapters and uses the pinned fetcher plus document parser path.

### Open
- No provider-specific authoritative definitive-rejection/no-effect or exact request-status contract has been established.
- No remote provider-side deduplication, cryptographic receipt verification, remote effect read-back or task fencing at every provider destination is proven.
- Website fetch has a separate pre-parser effect/network boundary and no corresponding governed usage reservation in the reviewed path.
- Production usage guard, outbox relay, ledger durability and cross-store/restart behavior remain unproven.

**Disposition:** reservation-before-provider, local non-replay and typed receipt checks are evidenced; provider-specific no-effect/status proof and complete operational accounting remain OPEN.

## 8. A6 — Caller outcome and wrapper semantics

The current source distinguishes:
- pre-start local/authorization rejections;
- trusted known-not-entered gateway denial;
- provider-specific `ProviderInvocationNotStarted`;
- post-entry invocation `outcome_unknown`;
- completed business result with terminal audit append failure.

These are not interchangeable. In particular, a terminal audit failure must not relabel a committed business result as if the provider did not execute; an adapter-entry exception must not be called a definite no-effect; and a trusted pre-provider signal must not be collapsed into generic UNKNOWN.

Remaining A6 evidence includes deterministic dual-failure precedence, exact state-transition proof, append-then-error/read-back, durable exception notification and production caller/restart behavior across wrappers.

## 9. Required next proof sequence

1. D02 accepts exact TIA local/Foundation/Secret source ownership and actor/scope mapping.
2. D01 defines append-UNKNOWN, exception-channel failure, operator review and caller-visible precedence without a parallel queue.
3. D04 settles retention/minimization for source-specific exception and audit metadata.
4. Add exact fault tests only after the above contracts are accepted; do not change runtime semantics as part of this revalidation.
5. Architecture/Security verifies production composition, durable adapters, failure domains, identity binding and recovery/read-back evidence.

## 10. Status and non-authorization

A1–A6 remain OPEN / NOT ACCEPTED. A3 start-claim retention is implemented; A4 Secret denial preservation is implemented in current main. Neither closes the wider evidence, caller, exception, identity or production proof requirements.

This packet is documentation/source revalidation only. Tests were inspected, not run. No runtime/test/schema/API/permission/provider/credential/key/telemetry/retention/export/replay/restore/deployment/production behavior changed. No external communication, paid provider use or production activation is authorized. W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 NOT ACCEPTED; production gates NOT PROVEN.
