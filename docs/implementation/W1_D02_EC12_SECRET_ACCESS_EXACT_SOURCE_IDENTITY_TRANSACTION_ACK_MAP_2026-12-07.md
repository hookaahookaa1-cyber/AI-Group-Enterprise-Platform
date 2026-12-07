# W1 D02 EC-12 Secret Access Exact Producer, Identity, Transaction and Acknowledgement Map — 2026-12-07

**Class:** D05-W1-EC12-001 — Secret Access & Credential Material Lifecycle Audit  
**D02 contract:** D02-W1-EC12-001 v1.1 review-reconciliation draft  
**Status:** Exact source map for review; not acceptance of D02 v1.1, not runtime authorization, and not production approval  
**Source baseline reviewed:** current `main` at review time; source hashes listed in §10  
**Related reviews:** D01-W1-EC12-001 ACCEPT-WITH-CONDITIONS; D04-W1-EC12-001 ACCEPT-WITH-CONDITIONS; ARCHSEC-W1-EC12-001 REVIEWED-WITH-BLOCKERS  
**Scope:** SecretAccessService, TIA secret gateway, ToolBroker and concrete Foundation workload authorization source boundary. This map does not expand D05 policy class membership.

## 1. Purpose and mapping rules

This document closes the documentary gap for an EC-12 exact producer/source matrix. It maps observed producer callsites, action/outcome, actor and scope provenance, identity, transaction/effect order, append acknowledgement and known test evidence.

It does not approve a shared event model, common audit sink, new event name, identity synthesis, scope parser, queue, API, schema, provider, permission, retention, key custody, cross-source bridge, replay/restore or production deployment.

Source boundaries remain distinct:
- TIA ToolBroker invocation audit is a TIA tool-activity stream.
- Foundation authentication and scoped authorization emit Foundation AuditEvent records at their own boundaries.
- SecretAccessService emits SecretAccessAuditEvent only after the request reaches that service.
- D01 operational incident, outbox and internal-notification records are separate operational sources.
- No pre-service rejection is fabricated as a SecretAccessAuditEvent. No stream is treated as complete without its own source inventory and completeness evidence.

## 2. SecretAccessService exact producer map

Source: `src/group_foundation/secrets.py`.

| Producer / method | Action | Current outcome(s) | Actor source | Scope/resource source | Effect and append order |
|---|---|---|---|---|---|
| `SecretAccessService._authorize` | Requested action: `secret.read`, `secret.write`, `secret.activate`, or `secret.retire` | `denied` | `SecretAccessContext.principal_id` | Context scope compared to `SecretReference.scope_key`; event records reference scope and secret ID | Policy/scope denial calls `SecretAuditPort.record(denied)` before raising AccessDeniedError. Sink exception replaces denial. No SecretStore operation follows denial. |
| `put_version` | `secret.write` | `staged` | Context principal ID | SecretReference secret ID + opaque scope key | Store writes staged version first; then `_record`. Append failure reaches caller after provider mutation. |
| `activate_version` | `secret.activate` | `active` | Context principal ID | SecretReference secret ID + opaque scope key | Store activation (including old-active to inactive transition) first; then `_record`. Append failure follows mutation. |
| `retrieve_jit` | `secret.read` | `not_found` or `allowed` | Context principal ID | SecretReference secret ID + opaque scope key | Store read first. On RecordNotFound, records not_found then re-raises; otherwise records allowed before returning SecretMaterial. Audit failure hides material from caller but occurs after provider read. |
| `list_versions` | `secret.list_versions` | `allowed` | Context principal ID | SecretReference secret ID + opaque scope key | Store listing first; then append; append failure prevents returning metadata although list already occurred. |
| `retire_version` | `secret.retire` | `retired` | Context principal ID | SecretReference secret ID + opaque scope key | Store retirement first; then append. Append failure follows mutation. |

### 2.1 Important action/outcome distinctions

- `list_versions` is authorized using policy action `secret.read`, while its emitted event action is `secret.list_versions`.
- `retrieve_jit` emits `not_found` only for the caught `RecordNotFoundError`; other provider exceptions are not normalized or recorded by the current service.
- Write/activate/retire provider exceptions are not recorded by the current service.
- Policy denial event `version_id` is null. Successful/known lifecycle events include version ID where available.
- Current event timestamp is generated when the event object is constructed, after the provider operation for terminal events. It is not an operation start timestamp or ordering authority.
- The existing event field `outcome` must not be silently reinterpreted or rewritten. Existing values observed: `staged`, `active`, `not_found`, `allowed`, `retired`, `denied`.

## 3. TIA gateway and ToolBroker exact source map

Sources: `src/tia/agents/secret_gateway.py`, `src/tia/agents/tool_broker.py`.

### 3.1 ToolBroker before the invocation-start event

`ToolBroker.invoke` checks current lease, registered ToolSpec, task-authorized capability, task execution-effect policy, idempotency key, JSON-compatible payload, external approval when required, adapter presence, and then calls the injected `ToolCapabilityAuthorizer.authorize_tool`.

Only after these checks and the invocation-ledger claim does it append the TIA ToolAuditSink `started` event. Therefore:
- early local ToolBroker denials may occur before a `started` event and before a terminal ToolAuditSink event;
- the first Foundation capability authorization denial is wrapped as ToolAccessDenied before ToolBroker writes `started`;
- exact source attribution for these early rejections belongs to the source that made the decision; a generic later event must not be invented where the callsite never reaches it.

### 3.2 After `started`: secret gateway checks

For a secret-aware ToolSpec, ToolBroker writes `started`, then calls `TIAFoundationSecretGateway.retrieve_for_adapter`.

The gateway rejects locally, before SecretAccessService, when:
1. execution context type is invalid;
2. alias is blank/invalid;
3. task did not request the secret-read capability;
4. role profile lacks the capability;
5. exact Business scope is absent;
6. alias is not registered for that exact Business.

It then invokes Foundation `authorize_tool` again. Any exception is wrapped as `TIASecretAccessDenied`. Only after that does it construct `SecretAccessContext(principal_id=context.role.role_id, scope_key=business:<id>)` and call `SecretAccessService.retrieve_jit`.

The gateway has no dedicated TIA audit-sink dependency and does not append a typed local-denial event. When a gateway-local rejection or second Foundation denial escapes after ToolBroker has entered the adapter, ToolBroker marks its invocation ledger `outcome_unknown` and writes generic ToolAuditSink `outcome_unknown`. That generic status does not distinguish known pre-Secret-service rejection from an uncertain provider/adapter result. It must not be relabelled as a Secret denial or treated as proof the provider was invoked.

### 3.3 Secret material and adapter boundary

On successful SecretAccessService return, ToolBroker holds the bytes only around adapter invocation, clears local references in a finally path, and checks serialized adapter output for the secret byte sequence. The code explicitly notes Python bytes cannot be reliably zeroized. This is a useful boundary control, not proof of memory erasure, process isolation or complete leak prevention.

## 4. Foundation authorization source boundary

Concrete implementation: `src/tia/agents/foundation_authorizer.py`.

- `FoundationAgentCapabilityAuthorizer.authorize_tool` checks the capability against role and task requested capabilities, requires the worker identity when task execution policy requires it, and delegates to `_authorize_capabilities`.
- `_authorize_capabilities` obtains a workload credential (role-bound or worker-bound), calls `FoundationApplication.authenticate_virtual_agent` for the task's structured Scope, verifies authenticated employee identity against worker ID where applicable, then calls `FoundationApplication.check_scope_access_as` for the mapped Foundation permission.
- Authentication/assignment/scope denials therefore belong to Foundation's own authentication and scoped-authorization event sources. They do not become SecretAccessAuditEvent when the SecretAccessService was not entered.
- Role ID, employee/worker ID, authenticated principal ID and ToolBroker actor ID are different identity concepts. The TIA ToolBroker event actor is worker ID when present, otherwise role ID; SecretAccessAuditEvent actor is the role ID passed as SecretAccessContext.principal_id by the gateway. The underlying Foundation workload identity has its own principal/employee linkage. No universal actor substitution is justified.
- The gateway performs a second fresh authorization check after ToolBroker's first call-time check. One logical invocation may therefore touch multiple source boundaries. Do not count source events as distinct commercial attempts without a trusted common operation/correlation mapping.

## 5. Actor, scope and stable identity matrix

| Source | Actor currently supplied | Scope representation | Stable event / operation identity | Correlation |
|---|---|---|---|---|
| SecretAccessAuditEvent | SecretAccessContext.principal_id; TIA gateway currently sets role_id | Opaque `business:<id>` from task Business for TIA; generic service accepts SecretReference scope | No event ID, operation ID, sequence, stream ID or schema version | None on Secret event |
| TIA ToolAuditSink invocation | `worker_id or role_id` | Structured Scope passed to sink (Group/Company/Business fields) | task_id, attempt_id, idempotency_key are supplied; exact sink persistence semantics are a separate contract | task correlation_id |
| Foundation authentication/audit | Foundation source-specific authenticated principal/employee or actor | Producer-specific scope; no Secret scope inference | Foundation event_id exists; no shared operation identity is supplied by Secret gateway | Ambient/source-specific; no explicit Secret causation link |
| Foundation scoped authorization | Validated Foundation context actor | Structured Scope at call boundary; serialized Foundation scope key follows that producer's implementation | Foundation event_id; no Secret operation ID | Source-specific |

The Secret event's `actor_id` currently denotes the Secret policy principal, which is the TIA role ID in the gateway composition. It must not be described as the authenticated employee, worker or Foundation principal without an explicit approved identity-link record.

The TIA task's correlation ID is available to ToolBroker but is not copied into SecretAccessAuditEvent. Do not synthesize a Secret correlation ID from task ID, request ID, attempt ID or wall-clock time. A future trusted correlation binding requires a reviewed contract.

## 6. Transaction, mutation and acknowledgement matrix

| Boundary | Current transaction/effect fact | Acknowledgement semantics | Consequence |
|---|---|---|---|
| Secret policy decision + denied Secret audit | No shared transaction/typed receipt in the port; in-memory `record` returns None | Exception or normal return only; no COMMITTED/REJECTED/UNKNOWN receipt | Sink failure replaces AccessDeniedError today |
| Secret provider mutation + terminal event | Provider and audit ports are separate; no transaction composition is established | Provider method returns metadata, then audit `record` returns None or raises | Provider may be changed while caller receives audit exception |
| Secret read/list + terminal event | Read/list occurs before audit append | No typed receipt | Material/list is withheld on append exception, but provider read/list already occurred |
| TIA ToolBroker started + gateway/provider | TIA invocation ledger and ToolAuditSink are separate injected ports; exact shared transaction is not established by this source | `started` audit must return before adapter entry; after adapter entry exceptions are classified generic `outcome_unknown` | Local gateway denial can be represented as generic unknown despite known pre-provider rejection |
| Foundation authentication/authorization + Secret gateway | Separate Foundation call and Secret event call; no cross-store transaction | Foundation APIs raise or return; Secret event is not a receipt for Foundation | Foundation denial may happen before Secret service and is absent from Secret stream |
| D01 exception/incident/notification | Existing platform incident/outbox/notification reference systems are separate | Local record creation is not proof of notification delivery or independent durability | Exact production failure domain/ack remains unproven |

No exact shared database connection, atomic transaction, durable audit acknowledgement, stable same-identity append lookup or provider status/idempotency contract is established for SecretAccessService. Do not infer atomicity from in-memory tests or a common process.

## 7. Current conformance/test evidence (historical exact-head evidence, not re-run here)

### 7.1 Focused tests inspected

`tests/test_secret_provider.py`:
- deny-by-default policy and ordinary denial event;
- denial-audit append failure currently raises the sink RuntimeError instead of AccessDeniedError, and asserts the SecretStore was not read;
- allowed JIT read followed by audit append failure: provider read occurred, material is not returned, and secret sentinel is absent from exception/event repr;
- write, activate and retire mutation each persist in the in-memory provider before audit append failure is raised;
- JIT lifecycle, rotation ordering, scope isolation, metadata redaction and version-list permission.

`tests/test_tia_foundation_secret_gateway.py`:
- fresh Foundation authorization plus explicit Secret policy;
- Foundation denial prevents SecretStore read and leaves Secret event list empty;
- unknown alias, cross-Business alias and missing task capability are rejected before provider access;
- second Secret policy denial is recorded by Secret audit;
- material/event repr redaction.

`docs/implementation/W1_EC12_TIA_PRE_SERVICE_DENIAL_SOURCE_MAP.md` records ToolBroker pre-start and post-start gateway rejection probes, and the missing concrete end-to-end source attribution/terminal classification evidence.

### 7.2 Executed characterization evidence

`docs/implementation/W1_EXECUTED_AUDIT_FAILURE_CHARACTERIZATION_RESULTS_2026-12-06.md` records that PR #961 merged at `1611a9692920d03217e25ce9b323fcd00dd39860`. For its tested head `f467820ea2e0aa2bc5a9c9f376b3afe37682ba72`, TIA Reconciliation Tests, Final Enterprise Batch Acceptance Tests and Project Activity Ledger completed successfully (run IDs 47672668778, 47672668759 and 47672668721). The configured Final Enterprise Batch included EC-12 ToolBroker pre-start probes, SecretAccessService append-failure probes and ToolBroker-to-secret gateway integration probes.

These runs establish repository/reference characterization only. They do not establish production provider behavior, durable independent audit, provider rollback/idempotency/status lookup, cross-store atomicity, alert delivery, retention, backup/restore or complete source history. This review did not execute tests.

## 8. D01, D04 and Architecture/Security reconciliation

- D01 ACCEPT-WITH-CONDITIONS: F-01 ambiguity requires preserve operation identity, UNKNOWN, quarantine/hold, no blind mutation retry, and status resolution only if a future provider contract proves it. F-02 denial must remain denial; a separate bounded operational exception must not contain secret/raw exception data. Reuse existing Platform Incident Registry and internal notification/work-assignment capability where authorized; local row creation is not delivery proof. No parallel queue, invented severity or timing threshold.
- D04 ACCEPT-WITH-CONDITIONS: keep audit records distinct, preserve source provenance and immutable identity where present, minimize metadata, govern historical reads and keep sensitivity label, ownership, retention, legal hold and deletion unresolved. No permission or lifecycle value is granted here.
- Architecture/Security REVIEWED-WITH-BLOCKERS: A1 TIA local denial attribution, A2 actor/scope binding, A3 durable intent/provider idempotency, A4 denial preservation and separate exception path, A5 provider failures, A6 read wrapper/UNKNOWN, A7 historical read, A8 failure domains, A9 minimization, A10 Foundation denial preservation remain conditions. The review is not independent certification.
- Under DEC-GROUP-003, Owner-led internal verification is required, but AD-040/external reviewer appointment is not an internal W1 delivery prerequisite. No independent assurance is claimed.

## 9. Exact unresolved items and next proof

| ID | Current status | Exact evidence still needed |
|---|---|---|
| A1 | OPEN | Full-path tests for each pre-service ToolBroker/gateway rejection with concrete Foundation authorizer, TIA sink and Secret sink; known-not-executed vs generic unknown classification; no duplicate Secret event |
| A2 | OPEN | Approved identity-link semantics for workload principal, worker/employee, role and Secret actor; exact scope/correlation provenance |
| A3 | OPEN | Durable intent COMMITTED receipt before provider mutation; provider idempotency/status contract per write/activate/retire; same-operation UNKNOWN resolution |
| A4 | OPEN | Denial remains AccessDeniedError when Secret audit append fails; bounded separate operational exception and its own unavailable/UNKNOWN tests |
| A5 | OPEN | Normalized provider-failure and effect-uncertainty semantics for each operation; no raw error leakage |
| A6 | OPEN | Internal typed outcome preserved while safe generic TIA exception is surfaced; read/list append-failure policy and tests |
| A7 | OPEN | Separate historical-read authorization, purpose attribution, read-access event evidence, snapshot/page/cursor/terminal completeness contract |
| A8 | OPEN | Actual common-mode failure-domain analysis across Secret audit, D01 incident/notification, Foundation, witness/recovery, identity, backup and admin planes |
| A9 | OPEN | Field-level minimization tests across success/denial/provider/UNKNOWN, wrapper, export and exception-channel paths |
| A10 | OPEN | Foundation scope-denial append failure preserves the original denial and records separate bounded operational exception; exact fault test |

## 10. Source and test hashes

| Path | SHA at review |
|---|---|
| `src/group_foundation/secrets.py` | `f6ddc7da7a00e7741ec2ae412c16e04fbac07bbc` |
| `src/tia/agents/secret_gateway.py` | `e4a1e8beff01c35d31aea6c02a8e7c6b6136ea87` |
| `src/tia/agents/tool_broker.py` | `c554c0c38f39dc444ec2f45d70d44db8beb1ddac` |
| `src/tia/agents/foundation_authorizer.py` | `a114ab2012b583db7cd02110f2338b1d87607005` |
| `tests/test_secret_provider.py` | `08acef04ab60a4331d00b8af822410b65d68900f` |
| `tests/test_tia_foundation_secret_gateway.py` | `a3e722f8f256a806890a90dcef9f943648814d0b` |
| `docs/implementation/SECRET_ACCESS_AUDIT_D02_TECHNICAL_CONTRACT.md` | `a3d603cc331a9e1512954082a5346b5f1fb0347a` |
| `docs/implementation/SECRET_ACCESS_AUDIT_D02_TECHNICAL_ASSESSMENT.md` | `b185f82145db08e9a7262249b655757df1ab3e0a` |
| `docs/implementation/D01_W1_EC12_OPERATIONAL_REVIEW.md` | `237cbb10ff17d8ffe8e57d6dee2bd0a29a338d36` |
| `docs/implementation/D04_W1_EC12_RECORDS_REVIEW.md` | `2ddea894df693c74948035bad635f58d66998756` |
| `docs/architecture/ARCHSEC_W1_EC12_TECHNICAL_REVIEW.md` | `ac9e09550a32105d13d9d68fa6f1fd37efc44019` |

## 11. Status and non-authorization

This map fills the missing documentary EC-12 source matrix only. It does not close A1–A10, accept D02 v1.1, establish production durability or complete history, or authorize runtime/schema/API/provider/permission/key/retention/bridge/restore/deployment/production changes.

W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 unaccepted; three mandatory production gates NOT PROVEN; TIA production integration remains after accepted W7.
