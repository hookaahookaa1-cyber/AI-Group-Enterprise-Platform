# W1 A1 / A6 TIA Pre-Service Denial and Caller-Outcome Source Reconciliation

**Date:** 2026-12-07  
**Status:** Bounded source and test reconciliation — DRAFT / NOT ACCEPTANCE  
**Inspected branch:** docs/w1-d02-d05-current-main-reconciliation-20261207  
**Source files:** src/tia/agents/tool_broker.py, src/tia/agents/secret_gateway.py, src/tia/agents/foundation_authorizer.py, src/tia/agents/audit_sink.py  
**Existing test file:** tests/test_tia_ec12_broker_gateway_integration_probes.py  
**Related:** A1–A10 closure crosswalk; EC-08/EC-12 source maps; D02 v0.2.

## 1. Correction to prior evidence characterization

The A1–A10 crosswalk's A1 evidence summary was too broad when it said that only direct gateway tests had been located and that complete ToolBroker→gateway→Secret integration characterization was absent.

The current working branch contains tests/test_tia_ec12_broker_gateway_integration_probes.py, which uses the real ToolBroker, TIAFoundationSecretGateway and SecretAccessService with test-only in-memory stores/sinks and a sequenced fake Foundation authorizer. It contains seven tests:
1. first Foundation denial before ToolBroker start;
2. second Foundation denial after start;
3. Secret policy denial;
4. successful dual-stream retrieval;
5. adapter failure after secret retrieval;
6. started-audit append failure;
7. terminal TIA append acknowledgement loss after adapter entry.

This is meaningful integrated characterization. It is not production evidence, does not use the concrete FoundationAgentCapabilityAuthorizer, and does not establish complete coverage of every local rejection branch. No tests were run during this review.

## 2. Exact call-site classification

### 2.1 ToolBroker pre-start checks

In ToolBroker.invoke, before audit_sink.record_attempt(outcome="started"), the observed order is:

1. _assert_current_lease(context);
2. registered ToolSpec lookup;
3. task requested-capability check;
4. immutable task effect-class check;
5. idempotency-key validation;
6. JSON-compatible payload validation and digest creation;
7. Owner approval requirements and verifier result for external effects;
8. adapter presence;
9. fresh capability_authorizer.authorize_tool;
10. invocation-ledger claim (including fenced claim);
11. append TIA invocation started.

The first nine checks are not all the same kind of denial:
- malformed/unregistered tool, invalid payload/key and missing adapter are local contract/configuration/input errors, not necessarily authorization decisions;
- task capability/effect and Owner-approval rejection are task/authority decisions;
- lease/fence rejection is an execution-ownership decision;
- fresh Foundation authorizer rejection is a Foundation authentication/assignment/scope/permission decision;
- invocation-ledger conflict/reconciliation/unavailability is a lifecycle/availability decision.

Do not force all these into a single audit outcome or invent a new TIA event for malformed input. The accepted D05 EC-08 action boundary and exact producer/action schedule must decide which business-relevant attempt/denial outcomes are auditable and which existing source is authoritative.

### 2.2 First Foundation authorization

The ToolBroker catches any exception from the first authorize_tool call and raises a generic ToolAccessDenied to its caller. The concrete FoundationAgentCapabilityAuthorizer obtains a fresh role- or worker-bound credential, calls FoundationApplication.authenticate_virtual_agent, checks each mapped Foundation permission at the task scope, and attempts to revoke the temporary session.

The EC-08 source decision expects Foundation authentication/scoped authorization events to remain authoritative for these failures; ToolBroker does not write its own started event before this check. The integration probe proves only that a fake authorizer denial yields no TIA start, no Secret event, no adapter call and no invocation-ledger claim. It does not prove that the concrete Foundation path emitted the expected source event or that Foundation append failure preserves the original denial at this callsite.

### 2.3 Gateway-local checks after ToolBroker start

After started is appended, a secret-aware adapter calls TIAFoundationSecretGateway.retrieve_for_adapter. Before Secret service entry, the gateway can reject:
- non-AgentExecutionContext;
- blank/unregistered alias;
- task missing secret.read;
- role profile missing secret.read;
- missing exact Business scope;
- alias not registered for the exact business:{business_id};
- second Foundation authorization denial.

The gateway has no TIA audit-sink dependency. Local checks raise TIASecretAccessDenied; the second Foundation failure is wrapped as the same exception. No SecretAccessAuditEvent is emitted because SecretAccessService has not been called.

When this exception escapes the adapter, ToolBroker's broad adapter-path exception handler marks the invocation ledger outcome_unknown, appends TIA outcome_unknown, and re-raises the original exception if the audit append succeeds. Therefore:
- the adapter was not called in the current gateway implementation when a gateway-local check or second Foundation check fails;
- the persisted ToolBroker terminal classification is nevertheless generic outcome_unknown;
- that classification does not prove the provider was invoked and does not distinguish a known pre-provider denial from an ambiguous adapter effect;
- a later retry is blocked by the non-replayable invocation ledger state.

The integrated probes explicitly characterize the second Foundation denial as started → outcome_unknown, no Secret event, no adapter call, ledger outcome_unknown. They also characterize Secret policy denial as TIA outcome_unknown plus Secret denied, because the Secret service denial exception is wrapped by the gateway and then caught by ToolBroker's generic adapter exception handler.

### 2.4 SecretAccessService boundary

Only after gateway-local checks and its second Foundation authorization succeed does the gateway call SecretAccessService.retrieve_jit using SecretAccessContext(principal_id=context.role.role_id, scope_key=business:{business_id}).

The Secret service is authoritative for its own policy denial/read event. Its errors are wrapped as TIASecretAccessDenied("Secret retrieval was denied or unavailable"); the Secret sink event may already have been written before the exception is raised. Do not turn a gateway-local denial into a Secret event, or treat absence from the Secret stream as proof that no TIA attempt occurred.

## 3. Caller-facing outcome mapping (A6)

| Source condition | Current caller-facing behavior | Persisted evidence observed | A6 concern |
|---|---|---|---|
| ToolBroker local task/lease/input/config denial before Foundation authorization | Specific ToolBrokerError subclass/message | Usually no started TIA invocation event; selected fenced branches may append a not_executed_* event | No single audit outcome; classify only business-relevant decisions under accepted D05 boundary |
| First Foundation authorizer denial | Wrapped as generic ToolAccessDenied | No TIA started; Foundation source is expected to be authoritative | Safe generic wrapper, but concrete Foundation source/append-failure behavior not proven by integrated probe |
| Gateway-local rejection after start | TIASecretAccessDenied re-raised if terminal audit succeeds | TIA started, then generic outcome_unknown; no Secret event | Known pre-Service rejection is hidden behind UNKNOWN persisted state |
| Second Foundation denial in gateway | TIASecretAccessDenied re-raised if terminal audit succeeds | TIA started, then generic outcome_unknown; no Secret event | Same known-denial vs unknown misclassification; Foundation event existence not proven in integrated probe |
| Secret policy denial | TIASecretAccessDenied generic message | Secret denied plus TIA outcome_unknown | Secret denial is known, but TIA ledger/outcome remains UNKNOWN; preserve both source facts without false provider invocation |
| Adapter/provider exception after adapter entry | Original adapter exception re-raised if terminal audit succeeds | TIA outcome_unknown; ledger non-replayable | UNKNOWN is appropriate unless adapter proves no invocation/effect; raw exception safety must be assessed at caller boundary |
| TIA terminal append failure after adapter returns | Generic ToolBrokerError says result committed but final audit failed | Ledger already completed; sink may have appended but acknowledgement was lost | Read-only cached replay may proceed despite unresolved terminal audit acknowledgement; source contract must explicitly decide whether this is acceptable |

No source evidence currently authorizes a common caller-facing result enum. A future accepted contract must preserve source-native distinctions and not expose raw secret/provider details.

## 4. Test coverage and remaining exact tests

### Existing integrated probes (present, not executed in this review)

- test_first_foundation_denial_is_pre_start_and_never_reaches_secret_service
- test_second_foundation_denial_after_started_is_unknown_not_secret_event
- test_secret_access_policy_denial_is_recorded_only_by_secret_service
- test_successful_secret_retrieval_completes_both_audit_streams_without_leak
- test_adapter_failure_after_secret_retrieval_becomes_non_replayable_unknown
- test_started_audit_failure_prevents_gateway_and_adapter_entry
- test_terminal_tia_append_ack_loss_after_adapter_entry_is_not_resolved

These are characterization probes with fake Foundation authorization and test-only persistence. The terminal-ack test specifically shows that the ledger is marked completed before TIA terminal audit append; when the fake sink records then raises, a later read-only replay returns the cached result and appends idempotent_replay. This is not evidence that the audit acknowledgement ambiguity is resolved.

### Remaining A1 tests

1. Exercise each gateway-local rejection branch through the real ToolBroker and assert: TIA start exists; no Secret event; no adapter call; exact gateway denial reason class is preserved for caller; current outcome_unknown is recorded as a known classification limitation, not provider invocation.
2. Use the concrete FoundationAgentCapabilityAuthorizer with a fault-injectable Foundation audit repository for first-call and second-call authentication, assignment, permission and session-revocation failures. Assert exact Foundation source event/action/scope/actor and no fabricated Secret event.
3. Inject TIA terminal audit append failure after a known gateway-local rejection. Determine whether the known denial remains caller-visible and whether the ledger's UNKNOWN state is recoverable by same identity without adapter entry.
4. Exercise local ToolBroker task-capability, task-effect, approval, lease, missing-adapter, invalid-key and invalid-payload branches. For each, decide whether it is a business attempt under D05 EC-08 or an input/configuration rejection outside the audit event boundary; assert no unauthorized adapter entry.
5. Verify no raw provider exception, alias secret, secret bytes or credential enters caller-facing errors, audit metadata, logs or traces.

### Remaining A6 tests

1. Assert caller-visible result and persisted state separately for every row in §3.
2. Test Secret policy denial plus Secret audit append failure; preserve denial while recording evidence-channel failure separately.
3. Test TIA outcome_unknown append failure after a known pre-provider gateway rejection; preserve the original denial and separately classify missing TIA terminal evidence.
4. Test adapter exceptions whose provider adapter proves ProviderInvocationNotStarted versus generic exception after entry; assert only the proven pre-invocation case is not_executed_before_provider.
5. Test terminal TIA append lost acknowledgement after successful adapter result for both read-only and effectful tools; define same-identity status/replay behavior without a second external effect or unsupported completion claim.
6. Test output/error redaction across ToolBroker, gateway, Secret service, provider adapter and reconciliation hook.

## 5. Design conclusions without premature implementation

- Do not add a second effect journal: the existing ToolInvocationLedger already records start/completion/unknown and prevents unsafe replay for UNKNOWN. The current gap is precise source/outcome classification and terminal acknowledgement resolution, not proof that another journal is needed.
- Do not fabricate a SecretAccessAuditEvent for a pre-Service denial.
- Do not label generic outcome_unknown as proof that the provider was invoked.
- Do not convert known gateway-local denial into success or expose raw exception details.
- A future source-specific terminal classification may distinguish not_executed_before_secret_service / known denial from provider-effect UNKNOWN only after D02/D05 exact action and identity contract is accepted. This document does not approve a new outcome value or schema.
- Preserve ordinary authorized Group-wide commercial knowledge access; none of these audit classifications is an access-control gate.

## 6. Status

A1: PARTIALLY EVIDENCED. Integrated characterization exists, but concrete Foundation source proof and exhaustive local rejection mapping/tests remain open.

A6: PARTIALLY EVIDENCED. Wrapper paths are source-mapped, but source-specific caller/ledger outcome conformance, terminal acknowledgement resolution and end-to-end redaction remain open.

D02 v0.2: DRAFT / NOT ACCEPTED. A1–A10 remain open. No tests were executed for this review. No runtime/API/schema/permission/provider/credential/key/retention/bridge/replay/restore/deployment/production change is authorized.

W0 ACTIVE / NOT CLOSED. W1/#521 OPEN / BLOCKING W2. W2–W7 NOT ACCEPTED. Three mandatory production gates NOT PROVEN. TIA production integration remains after accepted W7.
