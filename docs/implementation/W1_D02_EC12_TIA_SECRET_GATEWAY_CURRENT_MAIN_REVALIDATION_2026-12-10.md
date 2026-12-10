# W1 D02 — EC-12 TIA Secret Gateway and SecretAccess Current-Main Revalidation (2026-12-10)

**Evidence baseline:** `main` at `03823104f1e65c31eed534ad36c9460c0e55d325`  
**Policy:** D05-W1-EC12-001 — APPROVED EC-12 policy boundary  
**Operations:** D01-W1-EC12-001 — ACCEPT-WITH-CONDITIONS for F-01/F-02 only  
**Technical contract:** D02-W1-EC12-001 v1.1 — REVIEW-RECONCILIATION DRAFT / NOT ACCEPTED  
**Status:** CURRENT-MAIN SOURCE/TEST REVALIDATION — NO RUNTIME CHANGE  
**Purpose:** update the older EC-12 pre-service denial and gateway exception-context notes against current ToolBroker, TIA gateway, SecretAccessService and end-to-end test behavior.

## 1. Current-main source and test evidence

| Source | Blob SHA | Revalidated fact |
|---|---|---|
| `src/tia/agents/tool_broker.py` | `3cf8f1d422fc27115fd5a6146c36df7f95be40b6` | Distinguishes `ToolAdapterNotStarted` from post-entry `outcome_unknown`; writes `not_executed_before_provider` terminal outcome |
| `src/tia/agents/secret_gateway.py` | `68fd84b53cf0758541dffdbd0371d1630e971d13` | Local alias/capability/scope checks, second Foundation check, SecretAccessService call; `TIASecretAccessDenied` subclasses `ToolAdapterNotStarted` |
| `src/group_foundation/secrets.py` | `95530d21de77a9b40e9d72a4262631b78adc24a2` | Metadata-only SecretAccessAuditEvent; best-effort denial append; mutations/read occur before ordinary audit append |
| `tests/test_tia_ec12_broker_gateway_integration_probes.py` | `55dcb94cc8d0eaa9a18f03585ecd39d635061782` | Twelve full ToolBroker → gateway → SecretAccess test probes |
| `tests/test_secret_provider.py` | `824a426183d73807e202ba2c5f19f40fdd02d9f6` | Secret denial append failure, read-after-access append failure and post-mutation append failure characterization |
| `tests/test_tia_foundation_secret_gateway.py` | `a3e722f8f256a806890a90dcef9f943648814d0b` | Direct gateway local denial and Secret stream boundary tests |
| `docs/implementation/W1_EC12_TIA_PRE_SERVICE_DENIAL_SOURCE_MAP.md` | `54e6c49f1da265f0882ad0147739a5cd0169d514` | Earlier source map; its generic post-start `outcome_unknown` characterization is stale |
| `docs/implementation/W1_A9_SECRET_GATEWAY_EXCEPTION_CONTEXT_REDACTION_IMPLEMENTATION_2026-12-08.md` | `faa23f958ce9c7a28738f0a437798dbfe30bd0b9` | Earlier exception-context note; its statement that `__context__` remains is stale against current code/tests |

## 2. Current ToolBroker → gateway ordering

### 2.1 Pre-start checks

Before the ToolBroker writes its `started` audit attempt, it performs lease/fence, tool registration, task capability/effect class, idempotency/payload, approval, adapter-presence and first Foundation authorization checks, then claims the invocation ledger and attempts the `started` event.

Current pre-start characterization establishes that local ToolBroker rejections (for example missing task capability, invalid effect class, malformed key/payload, invalid approval or absent adapter) can occur before any invocation-ledger row or TIA audit event is created. These branches do not enter the gateway or provider adapter.

The first Foundation per-call authorization also occurs before `started`. Its authorization decision belongs to the Foundation authentication/authorization source; absence of a TIA `started` row is not evidence that Foundation recorded or did not record that decision. The exact Foundation failure class and corresponding Foundation event remain subject to the Foundation source/ack contract.

**Open EC-12 question:** decide which pre-start ToolBroker local rejections on a secret-aware tool are in the EC-12 attempt boundary and, if included, which existing TIA application source records them. Do not fabricate a SecretAccessAuditEvent for a request that never reached SecretAccessService.

### 2.2 Post-start gateway checks

After the `started` audit attempt and invocation claim, the secret-aware adapter calls `TIAFoundationSecretGateway.retrieve_for_adapter`.

The gateway then checks:
- validated execution-context type;
- task-requested capability;
- role-profile capability;
- exact Business scope;
- pre-registered alias for that exact Business;
- a second fresh Foundation authorization.

`TIASecretAccessDenied` is a subclass of `ToolAdapterNotStarted`. Therefore, when one of these gateway checks rejects after `started` but before the external provider adapter is invoked, current ToolBroker code records `not_executed_before_provider` and sets the invocation ledger to that terminal state. It does **not** use the generic post-entry `outcome_unknown` branch for this known pre-provider rejection.

This corrects the older `W1_EC12_TIA_PRE_SERVICE_DENIAL_SOURCE_MAP` statement that the second Foundation/gateway rejection is recorded as generic `outcome_unknown`.

### 2.3 SecretAccessService denial

If the gateway passes its checks and SecretAccessService policy denies:
- SecretAccessService attempts a metadata-only `SecretAccessAuditEvent(outcome="denied")`;
- the gateway wraps the denial as `TIASecretAccessDenied`;
- ToolBroker records `not_executed_before_provider`;
- the external provider adapter is not called.

The Secret event and TIA invocation event are distinct source records for one logical attempt. They must not be merged or double-counted as separate secret retrieval attempts.

## 3. SecretAccessService failure ordering

### 3.1 Denial audit append

Current `SecretAccessService._record_denial`:
- attempts the denial event;
- catches audit append failure;
- logs a fixed failure code and exception type only;
- suppresses logging-handler failure;
- preserves the original `AccessDeniedError`.

This is caller-visible denial preservation, not durable denial-event delivery and not an operational exception channel. The D01 EC-12 requirement for a separate operational exception/alert remains unimplemented by this source path.

### 3.2 Allowed read and version listing

For `retrieve_jit`, the Secret store read completes before `_record(..., "allowed", ...)`. For `list_versions`, the list is retrieved before the audit append.

If the Secret audit append fails:
- the data was read/listed internally;
- the normal material/list result is not returned by SecretAccessService;
- the gateway catches the exception and raises normalized `TIASecretAccessDenied`;
- ToolBroker classifies the external provider adapter as `not_executed_before_provider`.

That ToolBroker outcome describes the **external provider adapter boundary**. It must not be misread as proof that the Secret store read did not occur. The operation/read outcome and Secret audit-delivery outcome remain separate facts. The current Secret port has no typed append result or exact read-back to express that distinction.

### 3.3 Not-found and provider failures

For `RecordNotFoundError`, SecretAccessService attempts to append `secret.read / not_found` and then re-raises. If that audit append itself raises, the append exception can replace the original not-found result.

Other provider/storage exceptions from `get_active`, `put_version`, `activate_version`, `list_versions` or `retire_version` are not uniformly normalized into a SecretAccessAuditEvent. The TIA gateway catches and wraps exceptions from SecretAccessService, so the outer ToolBroker event alone does not provide the D05-required Secret source outcome taxonomy.

### 3.4 Mutations after provider/store effect

Current `put_version`, `activate_version` and `retire_version`:
1. authorize;
2. perform the store mutation;
3. append the Secret audit event;
4. return metadata.

If the audit append fails after the store mutation, the mutation remains persisted while the caller receives an exception. There is no operation ID, durable intent receipt, operation-status lookup or same-identity resolution API in the current SecretAccessService/SecretAuditPort.

The D02 EC-12 v1.1 draft §3.3 requires durable audit-intent acknowledgement before a new sensitive mutation starts, then a terminal event. That intent API/sequence is **not implemented** by the current `SecretAuditPort.record(event)` interface. If an operation may already have taken effect, D05 requires UNKNOWN and no blind retry.

## 4. Current exception-context suppression

The current gateway no longer relies on `raise ... from None` inside the original exception handler. It:
- catches the exception;
- sets a bounded boolean outcome flag;
- exits the exception handler;
- raises the normalized `TIASecretAccessDenied` afterward.

The current end-to-end tests assert both `__context__ is None` and `__cause__ is None` for the tested Foundation and SecretAccessService exception paths, and assert raw exception sentinels and secret sentinels are absent from the formatted traceback.

This closes the narrow in-memory exception-context retention issue for these two tested gateway paths. It does **not** prove a global sanitizer for logs, traces, metrics, framework telemetry, crash reports, CI output, other exception wrappers, recovery records, exports or witness evidence. The earlier A9 note's statement that Python `__context__` remains is stale for this current implementation.

## 5. Current EC-12 integration test coverage

The current end-to-end test file contains twelve probes:
- first Foundation denial before start;
- second Foundation denial after start, classified not-executed-before-provider;
- Secret policy denial recorded only by the Secret service;
- local gateway alias denial after start;
- gateway denial with terminal TIA audit acknowledgement loss;
- Secret denial audit append failure;
- raw Foundation exception-context suppression;
- raw Secret exception-context suppression;
- successful retrieval across both audit streams without secret leakage;
- adapter failure after secret retrieval, producing non-replayable UNKNOWN;
- started-audit failure preventing gateway/adapter entry and retaining the claim;
- terminal TIA append acknowledgement loss after adapter entry.

The Secret provider tests additionally characterize:
- denial append failure preserves AccessDenied;
- allowed read audit append failure occurs after store read and withholds material from the caller;
- write/activate/retire mutations persist when the later audit append fails.

These are source/test definitions, not a claim that this documentation PR ran them. Their in-memory stores/sinks do not prove production durability.

### Terminal TIA append acknowledgement nuance

The terminal-ack-loss probe uses a sink that records the terminal event and then raises. The invocation ledger is already `completed`; the same idempotency key subsequently returns the cached result without a second adapter call and emits an `idempotent_replay` audit attempt.

This is not a second provider side effect, but it also does not prove the original terminal audit acknowledgement was resolved by exact-event read-back. The business result may be cached while the audit-delivery dimension remains UNKNOWN. D02 must preserve these as separate states.

## 6. Relationship to the older draft probe PR #902

The old PR #902 contains two expected-failure probes:
- denial remains AccessDenied when denial append fails — this behavior is now covered by `tests/test_secret_provider.py` and the end-to-end EC-12 integration probes;
- mutation does not start when durable audit intent append is unavailable — this remains a required D02 F-01 acceptance condition, but the current SecretAuditPort has no durable intent operation, so the probe cannot pass until the accepted contract/API exists.

The old PR is not implementation evidence and must not be merged as if it proves conformance. Its missing pre-mutation intent test requirement is preserved in §3.4 and the D02 contract. A future implementation should add the test against the accepted intent interface rather than keep a stale standalone test branch.

## 7. Remaining EC-12 blockers

1. **Durability:** SecretAuditPort is `record(event) -> None` with an in-memory test store; no durable independently administered audit anchor exists. D05 makes that anchor mandatory before production secret-material operations.
2. **Identity/enumeration:** SecretAccessAuditEvent has no stable event ID, stream ID, sequence, correlation/causation identity, snapshot/page/read/completeness port.
3. **Mutation intent:** no durable intent acknowledgement before write/activate/retire; post-mutation append failure leaves persisted mutation plus caller exception and no status-resolution API.
4. **Read outcomes:** read/list can occur before append failure; not-found can be masked by append failure; generic provider failures are not uniformly audited.
5. **Pre-service source coverage:** pre-start ToolBroker local rejections have no TIA invocation event; post-start gateway rejections are now terminal `not_executed_before_provider`. D05 source mapping must distinguish these branches.
6. **Operational exception:** denial append failure logs only; D01 EC-12 requires a separate operational exception/alert. The trusted incident/notification creation boundary gap remains documented in D01 operational work.
7. **Cross-source completeness:** Foundation authorization, TIA invocation and SecretAccessAuditEvent remain distinct. No bridge or complete enumeration is established.
8. **Production eligibility:** no production Secret provider, durable independent audit anchor, credential/key custody, retention/backup/restore evidence or production composition is approved.

## 8. Status and non-authorization

- D05 EC-12 policy boundary: APPROVED.
- D01 EC-12 operational handling: ACCEPT-WITH-CONDITIONS for F-01/F-02 only; trusted operational exception creation/alert delivery is not implemented.
- D02 EC-12 technical contract: v1.1 REVIEW-RECONCILIATION DRAFT / NOT ACCEPTED.
- Gateway exception-context suppression: narrow tested behavior present; global A9 closure NOT PROVEN.
- ToolBroker known pre-provider terminal classification: present in current source/tests; pre-start local rejection evidence remains incomplete.
- Secret audit durability, intent/terminal acknowledgement, stable identity, enumeration and provider-failure coverage: OPEN.
- Production secret-material operations: NOT READY / NOT PROVEN under D05's mandatory independent durable audit anchor requirement.
- W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2.

Documentation/source revalidation only. No runtime, API, schema, permission, provider, credential, key, retention, export, deployment, external communication or production behavior is changed or authorized.
