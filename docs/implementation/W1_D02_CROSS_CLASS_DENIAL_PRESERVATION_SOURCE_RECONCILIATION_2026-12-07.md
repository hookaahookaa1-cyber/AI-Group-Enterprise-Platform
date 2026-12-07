# W1 D02 Cross-Class Denial-Preservation Source Reconciliation — 2026-12-07

**Status:** Current-source finding and contract reconciliation proposal; not runtime approval.  
**Source baseline:** Current repository default branch at review time.  
**PR:** #1067 Draft.  
**Policy basis:** D05-W1-EC01-001, EC02-001, EC12-001; D02-W1-EC12-001 r1.1; D01-W1-EC12-001; ARCHSEC-W1-EC12-001; existing D02 cross-class reconciliation draft.  
**Purpose:** Resolve the exact meaning and source boundaries of the P0 denial-preservation invariant without inventing a common audit sink or making routine internal collaboration approval-gated.

## 1. Decision statement for D02 drafting

When an authoritative source has already determined a request is denied (or a target is not found), failure to append its evidence must not change that already-determined result into allow, nor replace the caller-visible result with an unrelated audit-sink exception. The append failure is a separate evidence/operational condition.

This is a **result-preservation invariant**, not an instruction to ignore audit failure, to continue a protected operation, or to fabricate an event in another stream.

- A denied authorization remains denied; protected operation does not proceed.
- A not-found result remains not-found; it must not be relabelled as an authorization denial.
- A credential-verification failure remains the source authentication failure; it must not become successful authentication.
- The source event append outcome is tracked separately as APPENDED / REJECTED / UNKNOWN only where that source contract can establish those states.
- If append fails, preserve the original source decision and raise/record a separate bounded operational exception through an already governed channel. Do not claim that channel exists or delivered unless exact source, acknowledgement and failure-domain evidence proves it.
- No raw exception text, credentials, secret bytes, provider payloads or unnecessary business data are copied into the operational exception.

This rule is already explicit in the EC-12 D02 contract §2(8), D01 §3.2 and the cross-class D02 draft §5(6). The remaining task is to reconcile the exact producers, exception-channel evidence and tests, not to invent a new policy.

## 2. Exact current-source findings

### 2.1 EC-01 — human authentication and request boundary

**FoundationApplication.authenticate** (`src/group_foundation/application.py`):
- The verifier/binding stage raises `AuthenticationError`; the facade catches it, appends `identity.authentication.failure`, then re-raises.
- If `_append_audit_in_transaction` raises, the append exception replaces the original AuthenticationError.
- Inactive/unregistered workforce identity similarly appends `identity.authentication.denied` before raising AccessDeniedError; append failure replaces the intended denial.
- Successful session creation and `identity.authentication.success` are already enclosed in one repository transaction. This successful path is not the same problem as denial evidence failure.

**RequestAuthenticationGuard** (`src/group_foundation/request_boundary.py`):
- Missing/blank credential appends `identity.authentication.failure` directly before raising AccessDeniedError. Append failure replaces the intended denial.
- Immediate trusted-context validation failure first attempts session revocation, then appends `request.authentication_boundary.denied`, then re-raises. Append failure may replace the validation denial. The revocation itself may already have committed as a separate transaction.
- `require_context` catches AccessDeniedError, calls `_audit_denial`, then re-raises; append failure may replace the original context denial.
- The correlation context is bound around initial authenticate; the helper accepts correlation_id but does not explicitly assign it to AuditEvent. Exact propagation relies on ambient correlation behavior and needs a focused test.

**Workload authentication** (`FoundationApplication.authenticate_virtual_agent`):
- Verifier AuthenticationError, inactive/non-virtual principal, and missing role/scope assignment each append a Foundation denial event before raising AccessDeniedError.
- Append failure can replace the intended rejection.
- Replay-marker consumption is an independent boundary and may already have committed; preserving the denial does not mean restoring/reusing a consumed credential or asserting no earlier effect.

### 2.2 EC-02 — legacy and structured authorization

**AccessController.require** (`src/group_foundation/access_control.py`):
- Target Business missing appends a denied audit event then raises RecordNotFoundError.
- Missing/inactive permission catalogue, unknown employee, missing assignment, role-permission or grant each append a denied event before raising AccessDeniedError.
- Each direct append can raise before the intended RecordNotFoundError/AccessDeniedError is returned.
- The allowed path also appends inline before returning. Its append failure must not be treated as an authorization denial; this separate allowed-path behavior needs its own exact contract and must not be conflated with denial preservation.

**ScopedAccessMixin.require_scope** (`src/group_foundation/scoped_access.py`):
- Inconsistent/missing Group/Company/Business target appends a denied event then raises RecordNotFoundError.
- Missing/inactive permission, unregistered actor, missing assignment, role permission, scoped grant, inactive workforce identity and missing Owner approval each append denied event then raise AccessDeniedError.
- `_audit_scope_denial` calls Foundation `append_audit` directly. An append exception can replace the original result.
- The allowed path also appends inline; it has a distinct append-failure question.
- The existing scope key is produced from structured Scope in this source. This does not authorize a generic resolver for other Foundation producers.

### 2.3 EC-12 — SecretAccessService

**SecretAccessService._authorize** (`src/group_foundation/secrets.py`):
- Scope mismatch or policy denial calls `SecretAuditPort.record(denied)` before raising AccessDeniedError.
- If `record` fails, its exception replaces the intended AccessDeniedError.
- This is a SecretAccessAuditEvent source only because the request has reached SecretAccessService. TIA gateway local rejection and Foundation authorization denial before service entry must not be fabricated as Secret events.
- `SecretAuditPort.record` returns None and the included store is in-memory; no durable exception/alert channel or append receipt is established by this module.

**TIA pre-service boundary** (`src/tia/agents/secret_gateway.py`):
- Invalid execution context, missing capability, role capability denial, missing Business scope, unregistered alias, and Foundation authorization denial are raised before SecretAccessService.
- Existing assessment records these branches as not proven to append a dedicated TIA application audit event. ToolBroker's generic started/outcome_unknown invocation record must not be re-labelled as a classified denial.
- Exact local-denial source mapping remains UNKNOWN / NOT_PROVABLE until each branch is bound to an existing authoritative source and its failure behavior is evidenced.

### 2.4 EC-05 distinction

The EC-05 source map states that metadata/history access append failure prevents returning the requested result. This is a fail-closed return behavior, but it is not identical to a known authorization denial. D02 must preserve the distinction between:
- an authorization decision that is DENIED;
- a resource lookup that is NOT_FOUND;
- a permitted read whose access evidence append failed before return;
- a read/provider operation that may have occurred before a terminal append failed.

Do not flatten all four into one denial code.

## 3. Cross-class result/evidence state model — proposal only

This is a semantic separation for future source-specific contracts, not an accepted common enum or API.

| Decision / operation result | Evidence append result | Caller-facing result must preserve | Operational/evidence state |
|---|---|---|---|
| Authorization DENIED | APPENDED | DENIED | denial evidence confirmed |
| Authorization DENIED | REJECTED | DENIED | evidence write failed; bounded exception handling required |
| Authorization DENIED | UNKNOWN | DENIED | evidence commit unknown; same-source identity resolution required |
| Target NOT_FOUND | REJECTED / UNKNOWN | NOT_FOUND | separate evidence-write failure; do not relabel as DENIED |
| Credential AUTHENTICATION_FAILED | REJECTED / UNKNOWN | original authentication failure | separate evidence-write failure |
| Operation ALLOWED, before effect | append fails | Do not infer denial or execute a protected effect whose required evidence gate is unmet | exact source contract must define whether operation is blocked |
| External/provider effect may have occurred | terminal append REJECTED / UNKNOWN | UNKNOWN, not denial and not rollback | quarantine/status resolution under same operation identity |

**Critical:** For mutation classes with a required durable intent-before-effect contract (EC-12), the operation must not begin without the intent acknowledgement required by the accepted contract. Denial-preservation semantics do not waive that separate fail-closed intent gate.

## 4. Exception/incident channel boundary

D01 EC-12 §3.2 requires a separate bounded operational exception/alert when denial evidence append fails. D01 also states that the channel's own unavailable/unknown state must remain separate and must not be represented as delivered merely because a local incident/notification row exists.

The current reviewed source evidence does **not** establish a single concrete, independently separated, production exception channel for all EC-01/EC-02/EC-12 producers. The D01 EC-12 review refers to reuse of the existing Platform Incident Registry and internal notification/work-assignment capability where their authorized exact-Business interfaces are available, while also leaving production delivery, acknowledgement and failure-domain evidence unresolved.

Therefore D02 must:
1. identify the already existing incident/notification source and exact callsite per producer/composition; do not create a parallel queue or duplicate source store;
2. establish which metadata can be recorded without raw exception or secret content;
3. record source decision and evidence-append failure as separate facts;
4. prove the exception channel's own append/ack/lost-response behavior and distinguish local incident creation from notification delivery;
5. preserve UNKNOWN if the exception channel's own result is ambiguous;
6. keep routine internal commercial reads/research/analysis outside this exception path unless an actual denial or evidence failure occurred.

Until these exact composition and acknowledgement facts are proven, operational-channel availability is UNKNOWN / NOT_PROVABLE. Do not claim D01's conditions are technically implemented.

## 5. Required fault matrix

The following cases are required for source-specific conformance. They are not claims that tests currently exist or have been executed.

| Source path | Injected fault | Required assertion |
|---|---|---|
| EC-01 human auth failure | Foundation append raises | Original AuthenticationError preserved; no session or allow result |
| EC-01 workforce identity denial | Foundation append raises | AccessDeniedError preserved; no session created |
| EC-01 missing credential | Request-boundary append raises | AccessDeniedError preserved |
| EC-01 immediate context denial | revoke succeeds, boundary append raises | denial preserved; session revocation remains separately visible; no false rollback |
| EC-01 resumed context denial | denial append raises | original context AccessDeniedError preserved |
| EC-01 workload verifier/principal/assignment denial | Foundation append raises | original denial classification preserved; consumed replay marker remains consumed if already committed |
| EC-02 legacy Business authorization | append raises for each denial branch | AccessDeniedError or RecordNotFoundError preserved exactly |
| EC-02 structured scope authorization | `_audit_scope_denial` append raises for each denial branch | AccessDeniedError or RecordNotFoundError preserved exactly; exact scope remains unchanged |
| EC-02 allowed evaluation | allowed-event append raises | no false denial; exact allowed-path behavior separately specified |
| EC-12 Secret policy denial | SecretAuditPort.record raises | AccessDeniedError preserved; secret provider not invoked |
| EC-12 TIA local pre-service rejection | existing source append/incident channel fails | no Secret event fabricated; TIA denial remains denial; channel failure remains separate |
| D01 exception channel | append/notification ack lost | denial remains; incident/notification status UNKNOWN; no claim of delivery |

For every case, assert no secret bytes, credentials, tokens, raw provider exception text or unnecessary payload are exposed. Verify no denied request reaches a protected provider/adapter. Where no stable event ID exists today, the test should characterize the missing identity rather than invent one in production code.

## 6. Existing test evidence inspected (not executed)

The source maps and EC-12 reviews identify focused suites around request-boundary authentication, scoped access/authorization, SecretAccessService and TIA secret gateway. The current source review inspected `tests/test_request_boundary.py` test names for missing credential audit, correlation and immediate context revocation, plus the EC-12 technical assessment's focused denial and gateway tests.

Correction from the current-main test inventory: `tests/test_secret_provider.py::test_denial_audit_append_failure_replaces_access_denied` exists and directly proves the EC-12 SecretAccessService F-02 defect: the sink RuntimeError replaces AccessDeniedError while the SecretStore is not read. The same suite also contains the three mutation-after-append-failure probes and the allowed-read append-failure probe. PR #961 records exact-head CI success for its tested head (Final Enterprise Batch run 47672668759, TIA Reconciliation 47672668778, Project Activity Ledger 47672668721). These are historical reference-fixture tests, not production evidence and were not re-run in this increment.

The bounded searches did not locate equivalent append-failure fault tests for FoundationApplication authentication denial, RequestAuthenticationGuard missing credential/context denial, or AccessController/ScopedAccessMixin denied authorization. This is a bounded search finding, not proof no test exists elsewhere. No application tests were executed in this increment.

## 7. D01 / D04 / Architecture-Security reconciliation

- D01 EC-12 is ACCEPT-WITH-CONDITIONS for operational handling, including preserving denial and separately tracking exception-channel failure. It does not prove a production exception channel exists.
- D04 EC-12 is ACCEPT-WITH-CONDITIONS for records remit. Historical read authorization, purpose, source completeness and lifecycle values remain open; no retention/deletion values are set.
- Architecture/Security EC-12 is REVIEWED-WITH-BLOCKERS. A4 requires denial-preserving F-02 behavior and separate exception-channel failure tests; A10 specifically requires Foundation scope-denial preservation.
- EC-01/EC-02 D01 operational review remains open; no EC-12 acceptance is transferred to those classes.
- DEC-GROUP-003 governs the external independent reviewer question: AD-040 appointment is not an internal W1 delivery prerequisite. Owner-led internal verification, source review, fault testing and evidence reconciliation remain required. Do not describe this document as independent assurance or certification.

## 8. Throughput and collaboration invariant

Denial preservation is not a reason to add authorization checks to already-authorized internal commercial knowledge sharing, or to require per-record approvals for routine research, buyer/supplier discovery, comparison, verification, analysis or coordination.

Use existing group-wide commercial knowledge-sharing decisions. Keep access decisions tied to the actual protected resource/action. The additional exception path is invoked only when an actual denial-evidence append failure occurs. Secret material, credentials, protected evidence and external commitments remain subject to proportionate controls.

## 9. Status and non-authorization

This document records a current-source reconciliation and future fault-test requirements only. It does not authorize code/runtime changes, a common audit sink, exception queue, incident/notification API, schema, event identity, provider, key custody, permission, retention/legal hold/deletion, history export, witness bridge, replay/restore, deployment or production activation.

D02 cross-class contract remains DRAFT / unaccepted. EC-12 D02 v1.1 remains a review-reconciliation draft with A1–A10 conditions. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 unaccepted; three mandatory production gates NOT PROVEN; TIA production integration remains after accepted W7.
