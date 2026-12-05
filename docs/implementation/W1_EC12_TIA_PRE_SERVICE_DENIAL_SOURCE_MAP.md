# TIA EC-12 Pre-Service Denial Source Map and Test Gaps

**Prepared:** 2026-12-05  
**Inspected branch:** `main`  
**Status:** SOURCE-BASED REVIEW NOTE — not D02 acceptance, runtime authorization, or production approval

## 1. Purpose and boundary

This note traces the TIA secret retrieval path from `ToolBroker.invoke` through `TIAFoundationSecretGateway.retrieve_for_adapter` and `SecretAccessService.retrieve_jit`. It distinguishes denials before SecretAccessService from attempts that reach the Secret service. It does not introduce a new audit stream or authorize a fabricated SecretAccessAuditEvent for a pre-service denial.

## 2. Current source path

### 2.1 ToolBroker checks before its invocation-start audit

In `src/tia/agents/tool_broker.py`, `ToolBroker.invoke` performs the following before the `started` audit event:

1. Current lease validation.
2. Registered ToolSpec lookup.
3. Task capability and task effect-class checks.
4. Idempotency-key and JSON payload validation.
5. Required Owner approval verification for external side effects.
6. Adapter presence check.
7. Fresh `capability_authorizer.authorize_tool(context, spec.capability)` call.
8. Invocation-ledger claim (including fenced claim where applicable).
9. Only then, `audit_sink.record_attempt(..., outcome="started")`.

**Finding:** a failure in the first Foundation capability-authorizer call occurs before ToolBroker writes its `started` event. The concrete `FoundationAgentCapabilityAuthorizer` obtains a fresh workload credential, calls `FoundationApplication.authenticate_virtual_agent`, and calls `check_scope_access_as` for each mapped permission. Those Foundation calls are the authoritative source for Foundation authentication/assignment/scope denial evidence. The ToolBroker does not append its own denial event for this early authorizer exception in the inspected path.

Other local ToolBroker rejections before the `started` event (for example missing task capability, invalid approval, missing adapter or stale lease) also do not pass through the same terminal audit path in every case. Some fenced-entry branches explicitly append a not-executed event; the early task/approval checks do not.

### 2.2 Secret gateway checks after ToolBroker has written `started`

For a secret-aware ToolSpec, ToolBroker writes the TIA invocation-start event, then calls the adapter's `invoke_with_secret` path. The adapter obtains material through `TIAFoundationSecretGateway.retrieve_for_adapter`.

The gateway performs local checks before invoking the Secret service:

- execution context type;
- task-requested capability;
- role-profile capability;
- exact Business scope;
- pre-registered alias bound to that exact Business.

It then repeats a fresh Foundation authorization call. Foundation exceptions are caught and wrapped as `TIASecretAccessDenied`. Only after these checks does the gateway construct a `SecretAccessContext` and invoke `SecretAccessService.retrieve_jit`.

**Finding:** the gateway has no dedicated TIA audit-sink dependency and does not itself append a typed denial record. If a gateway-local rejection or its second Foundation check fails after ToolBroker has entered the adapter, the exception escapes the adapter. ToolBroker's generic exception handler marks the invocation ledger `outcome_unknown` and records a generic `outcome_unknown` ToolAudit event. This generic terminal classification does not distinguish a known pre-Secret-service denial from an uncertain provider/adapter outcome.

### 2.3 Secret service boundary

`SecretAccessService.retrieve_jit` applies its own explicit deny-by-default policy. It writes a `SecretAccessAuditEvent` for a denial or a known read result after service entry.

The existing gateway tests establish that:
- Foundation denial at the gateway leaves the Secret audit event list empty;
- unknown alias, cross-Business alias and missing task capability are rejected before Secret service access;
- successful retrieval and the second Secret policy denial are audited by the Secret sink.

These tests use a fake Foundation authorizer and call the gateway directly. They do not exercise the complete ToolBroker → gateway → Secret service path or prove the corresponding TIA/ Foundation source event and terminal classification for each denial.

## 3. Required source attribution

| Rejection point | Authoritative source expected | Current evidence / gap |
|---|---|---|
| ToolBroker local pre-entry checks | TIA ToolBroker/application audit where the action is in scope | Several early checks raise before `started`; explicit denial event coverage is incomplete |
| First Foundation per-call authorization | Foundation authentication / scoped authorization audit | Foundation path performs authentication and scope check; source-level event existence must be verified for each failure class |
| Gateway local capability / role / Business / alias checks | TIA gateway/application audit | Gateway has no audit-sink port; direct gateway tests assert only no Secret event |
| Second Foundation authorization in gateway | Foundation authentication / scoped authorization audit | Foundation authorizer is called again; gateway wraps the denial; ToolBroker records generic `outcome_unknown` after adapter entry |
| SecretAccessService policy denial or known result | SecretAccessAuditEvent | Existing service emits metadata-only event; append-failure and durable-history controls remain open |

No pre-service denial should be fabricated as a SecretAccessAuditEvent. Absence from the Secret stream is not proof that no attempt occurred. Until source inventory, mapping, enumeration and terminal proof are complete, coverage and absence remain UNKNOWN / NOT_PROVABLE.

## 4. Required EC-12 acceptance probes

| ID | Probe | Required result |
|---|---|---|
| EC12-PRE-01 | ToolBroker first Foundation authorization rejects before invocation claim/start | Foundation denial remains attributable; no Secret event; no false ToolBroker started row |
| EC12-PRE-02 | ToolBroker missing task capability / invalid approval / absent adapter | TIA source records the known denial with explicit not-executed outcome where policy requires; no Secret event |
| EC12-GW-01 | Gateway rejects missing task capability or role capability after ToolBroker start | TIA source records known pre-service denial; ToolBroker terminal state is not mislabeled as provider UNKNOWN |
| EC12-GW-02 | Gateway rejects exact Business mismatch or unknown alias | Same as above; no Secret event and no provider access |
| EC12-GW-03 | Second Foundation authorization rejects after ToolBroker start | Foundation denial and TIA invocation are correlated by trusted identifiers; no fabricated Secret event; known pre-service outcome is distinguishable from provider ambiguity |
| EC12-SECRET-01 | SecretAccessService policy denies after service entry | Secret denial event remains source-attributed; denial remains denial if audit append fails |
| EC12-FAULT-01 | TIA/Foundation/Secret audit append unavailable at each respective boundary | Preserve the authorization/operation decision; expose append uncertainty separately; never fail open or misclassify as success |
| EC12-ENUM-01 | Cross-source enumeration interrupted or lacks terminal proof | UNKNOWN / NOT_PROVABLE; no absence inference |

## 5. Sequencing and constraints

1. Reconcile D02 A1–A10 and the D05 source-boundary decision before defining accepted event names, correlations or denial outcome taxonomy.
2. Define which pre-entry ToolBroker checks require TIA audit records and which Foundation checks are authoritative.
3. Add full-path tests using the concrete `FoundationAgentCapabilityAuthorizer`, a fault-injectable TIA audit sink and the Secret service audit sink.
4. Introduce typed known-not-executed versus outcome-unknown classification only through the accepted contract; do not reinterpret existing generic `outcome_unknown` records as proof of provider invocation.
5. Test each source's append failure independently and prove no secrets or raw exception payloads enter metadata.
6. Run focused tests and Enterprise Batch on the exact implementation SHA; obtain required reviews and AD-040 independent assurance.

## 6. Open status

- D02 revision 1.1 remains a review-reconciliation draft; A1–A10 remain open.
- D05 EC-12 source-boundary policy is conditional policy-class approval only.
- Architecture/Security EC-12 review remains REVIEWED-WITH-BLOCKERS.
- Formal AD-040 remains NOT ASSIGNED / NOT STARTED.
- No runtime, schema, audit-source, permission, provider, credential, retention, deployment or production activation change is made by this note.
- Production remains NOT READY / NOT PROVEN; mandatory recovery-store independence, administrative privilege separation, and Owner-approved retention/backup/restore evidence remain open.
