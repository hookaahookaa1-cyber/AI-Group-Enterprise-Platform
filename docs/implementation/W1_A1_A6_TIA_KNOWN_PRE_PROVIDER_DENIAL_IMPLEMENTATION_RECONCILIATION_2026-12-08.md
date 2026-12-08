# W1 A1/A6 — TIA Known Pre-Provider Denial Classification Implementation Reconciliation

**Status:** BOUNDED KNOWN-NO-PROVIDER-ENTRY CLASSIFICATION IMPLEMENTED AND VALIDATED; A1/A6 ACCEPTANCE OPEN  
**Merged PR:** [#1091](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/1091)  
**Merge commit:** fe4ecec8ff1acf885dd9c38f43e1556211d7bae8  
**Exact PR head:** f36d4676e9f380c94ce759f639ceb37d2f23aad3  
**Related:** W1_EC12_TIA_PRE_SERVICE_DENIAL_SOURCE_MAP.md; D05-W1-EC08-001; D05-W1-EC12-001; D02 EC-12 source reconciliation; A1–A10 crosswalk

## 1. Source problem

Before PR #1091, ToolBroker treated every exception escaping the secret-aware adapter path as outcome_unknown. That included failures from TIAFoundationSecretGateway.retrieve_for_adapter, which runs before the provider adapter is called.

The gateway can reject locally (context, alias, capability, exact Business scope), fail the second Foundation authorization check, or receive a SecretAccessService denial/unavailability. In each case the provider adapter has not been entered. The old generic handling therefore conflated a known pre-provider boundary with a potentially ambiguous provider effect.

## 2. Bounded implementation

A trusted ToolAdapterNotStarted signal is defined in ToolBroker. TIASecretAccessDenied now derives from it.

The signal is only valid when the trusted adapter/gateway can prove the provider operation was not entered. It must never be raised after a provider call may have started.

When ToolBroker receives this signal:
- it attempts to transition the existing invocation claim to not_executed_before_provider;
- it attempts the existing tia.tool.invoke audit event with outcome not_executed_before_provider;
- it preserves and re-raises the original TIASecretAccessDenied even if ledger finalization or terminal audit append fails;
- it emits only payload-free diagnostics with fixed failure codes and exception type names;
- if ledger finalization fails, the prior started claim remains non-replayable;
- if terminal audit append acknowledgement is lost after ledger transition, the not_executed_before_provider claim remains non-replayable.

No new event action, schema, permission, effect journal, provider, API or production wiring is introduced. The existing outcome value is reused.

## 3. Integrated regression coverage

Updated tests/test_tia_ec12_broker_gateway_integration_probes.py now verifies:
1. First Foundation denial occurs before TIA start and remains represented by the Foundation source; no TIA or Secret event and no adapter call.
2. Gateway-local alias rejection after TIA start is recorded as not_executed_before_provider, with no Secret event or provider adapter call.
3. Second Foundation authorization denial after TIA start is not_executed_before_provider, not outcome_unknown.
4. Secret policy denial creates the Secret denied event and a TIA not_executed_before_provider event; provider adapter is not called.
5. Secret denial-audit append failure preserves TIASecretAccessDenied; no provider adapter call.
6. TIA terminal audit append acknowledgement loss after a known pre-provider denial preserves the caller denial and non-replayable ledger state.
7. A provider/adapter failure after actual entry remains outcome_unknown and non-replayable.

The existing A4 SecretAccessService fix preserves the AccessDeniedError when the Secret denial append itself fails; this PR carries the resulting pre-provider classification through ToolBroker and the TIA caller boundary.

## 4. Exact-head CI

- TIA Agent Runtime: [48069342417](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48069342417) — SUCCESS.
- TIA Reconciliation: [48069342303](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48069342303) — SUCCESS.
- TIA Governed Provider Integration: [48069342357](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48069342357) — SUCCESS.
- TIA Governed Tool Broker: [48069342465](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48069342465) — SUCCESS.
- Final Enterprise Batch: [48069342440](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48069342440) — **SUCCESS; 1,007 tests, 0 failures, 0 errors, 0 skipped**.
- Project Activity Ledger: [48069342514](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48069342514) — SUCCESS.

No separate Audit Witness workflow result is claimed.

## 5. Remaining A1/A6 gaps

This implementation does not establish:
- the exact Foundation source event, append-failure behavior and authenticated actor/scope for the first authorizer denial; the integrated test uses a sequenced fake authorizer;
- a complete TIA denial reason taxonomy for local alias/capability/scope/second-authorizer failures;
- fine-grained caller distinction between gateway authorization denial and Secret service unavailability, which are still wrapped as TIASecretAccessDenied;
- a durable independent operational exception channel or guaranteed delivery;
- exact same-event audit read-back and typed append COMMITTED/REJECTED/UNKNOWN acknowledgement;
- complete denial/terminal-append failure matrix, end-to-end redaction and D02/D05/Architecture-Security acceptance.

The first Foundation authorizer denial remains pre-start and relies on the Foundation source. The TIA terminal event is a no-provider-entry classification, not a substitute for the authoritative Foundation denial event or SecretAccessAuditEvent.

## 6. Scope and phase status

No provider, external dispatch, credential, key, paid usage, new permission, deployment or production activation was enabled. Provider/adapter failures after actual entry remain outcome_unknown.

A1/A6 are advanced only for the trusted secret-gateway pre-provider boundary. D02/D05 and W1/#521 remain OPEN / NOT ACCEPTED. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; W2–W7 unaccepted; TIA production integration remains after accepted W7.
