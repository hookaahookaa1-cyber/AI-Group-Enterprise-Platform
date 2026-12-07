# W1 D02 — EC-01 Identity, Authentication & Session Exact Producer / Outcome Mapping

**Date:** 2026-12-07  
**Status:** BOUNDED SOURCE MAPPING / REVIEW FINDINGS — NOT RUNTIME ACCEPTANCE  
**Source baseline:** PR #1067 head `0a6f27113f947f02f3df33fb9aff025f7d0d6480`  
**Policy authority:** D05-W1-EC01-001  
**Related:** D05-W1-EC02-001; GAP-06/GAP-07; D02/D04 metadata and scope decisions

## 1. Scope and controlling policy boundary

D05-W1-EC01-001 approves EC-01 as a standalone policy class covering:
- workforce and workload authentication outcomes, including credential-verification failure, inactive/unregistered principal denial, assignment denial and successful authentication/session creation;
- identity-session lifecycle, including self/admin/bulk/boundary-validation revocation and session inventory access;
- external identity binding and active/inactive state transitions;
- workforce principal identity lifecycle transitions insofar as they describe the identity's own lifecycle.

The EC-02 boundary is explicit: `access.revoke.identity_lifecycle` describes the permission-grant revocation side effect and belongs to EC-02; `identity.lifecycle.transition` is the EC-01 identity-state event. Keep both source events, correlate only through trusted references, and do not merge/double-count.

This is a source mapping against the bounded D05 inventory and inspected code, not a repository-wide census, final schema, complete coverage assertion, witness approval or production implementation approval.

## 2. Exact observed producer/action matrix

| Producer / entry point | Exact Foundation action | Outcome | Actor / scope / resource | Observed transaction and notes |
|---|---|---|---|---|
| `RequestAuthenticationGuard.authenticate`: missing/blank credential | `identity.authentication.failure` | `denied` | SYSTEM / `identity` / `authentication_attempt:credential_attempt` | Direct repository append in request boundary; not wrapped by application transaction. |
| `FoundationApplication.authenticate`: verifier, claims, issuer/audience/time or binding failure raised as `AuthenticationError` | `identity.authentication.failure` | `denied` | SYSTEM / `identity` / `authentication_attempt:credential_attempt` | Appends via repository transaction, then re-raises AuthenticationError. Append failure currently replaces original auth failure. |
| `FoundationApplication.authenticate`: bound principal has no registered employee/identity or identity is not Active | `identity.authentication.denied` | `denied` | SYSTEM / `employee:{employee_id}` / `principal_identity:{principal_id}` | Append via repository transaction, then raises AccessDeniedError. Append failure replaces the intended denial. |
| `FoundationApplication.authenticate`: successful human/workforce authentication and session creation | `identity.authentication.success` | `authenticated` | Employee ID / `employee:{employee_id}` / `identity_session:{session_id}` | Session creation and event share repository transaction. SQLite-focused test proves rollback on audit append failure for this tested adapter; not production durability. |
| `RequestAuthenticationGuard`: post-auth immediate trusted-context validation failure | `identity_session.revoke_boundary_validation_failure` (when an issued active context is revoked); then `request.authentication_boundary.denied` | `revoked`; `denied` | SYSTEM / employee scope / session ID; then SYSTEM / `identity` / correlation ID | Session revocation+event use repository transaction; generic boundary-denial append is direct and can replace the original denial. |
| `FoundationApplication.authenticate_virtual_agent`: workload verifier, claim, replay or binding failure | `identity.workload.authentication.failure` | `denied` | SYSTEM / `identity:workload` / `workload_credential:credential_attempt` | Standalone application transaction; append failure replaces AccessDeniedError returned for rejected workload credential. |
| `authenticate_virtual_agent`: principal missing, non-virtual or not Active | `identity.workload.authentication.denied` | `denied` | SYSTEM / `employee:{employee_id}` / `workload_identity:{principal_id}` | Append then AccessDeniedError; append failure replaces denial. |
| `authenticate_virtual_agent`: no active role/scope assignment | `identity.workload.assignment.denied` | `denied` | Employee ID / `business:{requested_business_id}` / `workload_identity:{principal_id}` | Append then AccessDeniedError; append failure replaces denial. Assignment matching is exact to requested role and covered Group/Company/Business Scope. |
| `authenticate_virtual_agent`: successful workload authentication and session creation | `identity.workload.authentication.success` | `authenticated` | Employee ID / `employee:{employee_id}` / `workload_identity:{principal_id}` | Session creation and event share repository transaction. |
| `FoundationApplication.revoke_current_session_as` | `identity_session.revoke_self` | `revoked` | Authenticated employee / `employee:{employee_id}` / session ID | Session revoke+event in one repository transaction; SQLite fault test verifies rollback on append failure. |
| `revoke_session_as_owner` | `identity_session.revoke_admin` | `revoked` | Authenticated Owner employee / target employee scope / session ID | Owner-only, required reason; mutation+event in one repository transaction; fault tests verify rollback for append failure and BaseException. |
| `list_employee_sessions_as_owner` | `identity_session.inventory` | `read` | Authenticated Owner employee / target employee scope / employee ID | Owner-only, redacted summary; append occurs before returning inventory. SQLite fault tests verify rollback/connection-idle behavior when append acknowledgement fails. |
| `revoke_employee_sessions_as_owner` | `identity_session.revoke_employee` per active session | `revoked` | Authenticated Owner employee / target employee scope / session ID | Bulk changes and per-session events share repository transaction; focused tests cover rollback on partial failure. |
| `revoke_context_after_validation_failure` | `identity_session.revoke_boundary_validation_failure` | `revoked` | SYSTEM / target employee scope / session ID | Transactional with session revocation. Only contexts issued by this application instance are eligible. |
| `bind_external_identity` | `external_identity.bind` | `active` | Owner employee / target employee scope / principal ID | Owner-only; binding insert and event share repository transaction. |
| `set_external_identity_active(active=True/False)` | `external_identity.state` | `active` / `inactive` | Owner employee / target employee scope / principal ID | State mutation and event share repository transaction. Deactivation additionally revokes every active session and emits `identity_session.revoke_external_identity` per session in same transaction; reactivation does not restore old sessions. |
| `set_external_identity_active(active=False)`: linked session side effects | `identity_session.revoke_external_identity` per session | `revoked` | Owner employee / target employee scope / session ID | Same transaction as binding deactivation and terminal `external_identity.state`. |
| `IdentityLifecycleService.transition` | `identity.lifecycle.transition` | target identity status (e.g. `provisioned`, `active`, `suspended`, `revoked`) | Owner ID / `employee:{employee_id}` / principal identity ID | Identity state and event share repository transaction. Suspension/revocation also revokes active grants with separate EC-02 events. |

## 3. Source validation and workload identity semantics

### 3.1 Human/workforce authentication

`AuthenticationBoundary.authenticate` validates verifier output shape, issuer, audience, issued/expiry/not-before times, and an active exact external identity binding. It then creates a trusted context with an internal principal, employee, session ID and CSRF token. It deliberately does not implement JWT/OIDC cryptography; provider verifier owns signature/provider verification.

`FoundationApplication.authenticate` performs the second-stage Foundation workforce check: registered employee, matching principal identity and Active identity state. Only then does it create the persisted session and append `identity.authentication.success`.

Credential attempts that cannot be attributed are recorded under SYSTEM with a generic attempt resource; the event does not copy credential values. The reviewed tests assert credential strings are absent from event representations.

### 3.2 Workload authentication

`WorkloadIdentityBoundary` wraps the verifier with issuer/audience, bounded lifetime, time validity, unique credential ID and one-time replay consumption, then resolves the external identity binding. `FoundationApplication.authenticate_virtual_agent` separately requires:
- registered employee workforce type `virtual`;
- matching principal identity type `virtual_agent` and Active state;
- active assignment covering the exact requested role and scope;
- bounded session context and CSRF state.

The in-memory replay store is explicitly process-local/test-development only. SQLite replay store owns an independent consume commit and requires an idle connection. A successful replay-marker consume followed by later identity/assignment denial is still a denied authentication attempt; no business permission is granted by this mechanism.

### 3.3 Session and external identity

Session inventory returns a redacted summary (session/principal/employee references, timestamps and revocation metadata); issuer and external subject are withheld by the summary type. The inventory event records target employee scope, not every individual session.

External binding/state operations require an already authenticated enrolled Owner. Normal deactivation of the enrolled Owner's only binding is prohibited and refers to a separately approved break-glass process. Do not infer that the break-glass process is implemented or approved by this source review.

### 3.4 Identity lifecycle and EC-02 side effects

When an identity is suspended or revoked, `IdentityLifecycleService.transition` revokes active permission grants. For each grant it emits `access.revoke.identity_lifecycle` (EC-02) and then emits `identity.lifecycle.transition` (EC-01). The events are distinct; current event records may be correlated through transaction context but the exact durable causation/reference contract remains to be established under D02/D04.

## 4. Material gaps and failure semantics

### G1 — Denial/failure audit append can replace the original authentication denial

In `FoundationApplication.authenticate`, an `AuthenticationError` is caught and then the failure audit append is attempted; if append raises, the original authentication error is replaced. The same pattern appears for inactive/unregistered workforce identity denial, workload authentication failure, workload principal denial and workload assignment denial.

In `RequestAuthenticationGuard`, missing-credential and generic request-boundary-denial events are appended directly before the intended `AccessDeniedError`; append failure can replace that denial too.

D05-W1-EC01-001 requires preserving a known denial/action result while separately recording the evidence failure. These paths do not yet demonstrate that condition. This is a known implementation gap; no fix is authorized in this documentation task.

### G2 — Workload replay consumption and downstream terminal evidence are separate boundaries

The SQLite replay store commits a credential replay marker independently before Foundation identity/assignment/session checks. If later Foundation audit append or session creation fails, the credential ID may already be consumed. This may be a safe anti-replay outcome, but caller-visible retry and UNKNOWN handling must be specified; do not blindly retry a consumed credential or claim successful workload authentication without the terminal session+audit outcome.

### G3 — Request-boundary denial is a distinct action and has mixed correlation treatment

`request.authentication_boundary.denied` is an additional observed generic boundary action, separate from credential verification failure and workforce identity denial. The request guard binds a correlation context, but `_audit_request_denial` itself accepts a correlation ID and appends directly; missing-credential helper similarly receives correlation ID but does not explicitly set it on the event outside the active correlation context. The exact correlation propagation must be verified against `correlation_context` implementation and every adapter composition.

### G4 — Session resume has no distinct observed EC-01 event

`resume_session` validates session format, active/expiry/CSRF state, external binding and active workforce identity, then creates a new in-process context. No dedicated resume/success/failure AuditEvent is emitted by this method in the inspected source. D05 specifically names session inventory access and lifecycle, but the exact policy treatment of resume/revalidation should be confirmed against the bounded EC-01 action schedule; do not silently invent an action.

### G5 — In-memory transaction is not durable atomicity

The in-memory repository's transaction context is a no-op. Several tests exercise SQLite reference transactions and rollback, but that does not prove production adapter durability, cross-store atomicity between registry/session/binding/replay stores, or independent witness receipt.

### G6 — Coverage and attribution are not repository-wide proven

The reviewed paths are the FoundationApplication, RequestAuthenticationGuard, AuthenticationBoundary, WorkloadIdentityBoundary, IdentityLifecycleService and focused tests. Injected provider verifiers, binding stores, session stores and replay stores have different trust/atomicity contracts. Production composition and all callers are not fully inventoried. Any missing source, event, actor binding, scope lineage or historical proof remains UNKNOWN / NOT_PROVABLE.

## 5. EC-01 action boundary and non-duplication

- EC-01: `identity.authentication.failure`, `identity.authentication.denied`, `identity.authentication.success`, workload authentication failure/denied/assignment-denied/success, session lifecycle and inventory actions, external identity bind/state, `identity.lifecycle.transition`.
- EC-02: `access.revoke.identity_lifecycle` only for the permission-grant revocation side effect. Do not double-count it as EC-01.
- `request.authentication_boundary.denied` is observed at the request boundary. D05 EC-01 includes generic request-boundary denial in its required source-path enumeration conditions; its final exact policy-class action disposition should remain tied to the D05 record and not expanded by inference.
- No new action should be inferred for `resume_session`, CSRF verification or raw verifier failures unless D05 explicitly approves it.

## 6. Required next evidence

1. Complete a finite producer/call-site inventory for human authentication, workload authentication, request boundary, session lifecycle, external identity and workforce identity lifecycle; include every composition root and store adapter.
2. Add/inspect focused fault cases for failed-authentication and all denial-event append failures. The caller-visible authentication/authorization denial must remain a denial; evidence failure is separately observable, and ambiguity is UNKNOWN.
3. Verify correlation propagation for missing credential, generic boundary denial, application authentication failure and workload authentication.
4. Characterize replay-marker consumption, lost acknowledgement and downstream session/audit failure without blind replay or credential reuse.
5. Verify session create/revoke, binding mutation, identity transition and linked EC-02 grant revocations are atomic on the selected adapter; SQLite is reference-only absent production approval.
6. Resolve session resume/revalidation policy classification against D05; do not create a new event action by inference.
7. Verify secrets never appear in audit events, logs, traces, exceptions, metrics or test output; no credential/token/session/CSRF raw material may enter the witness envelope.
8. Keep source identity, actor, employee and scope opaque/source-specific. Do not infer a Group/Company/Business scope from employee or identity-domain references.
9. Keep routine authorized Group-wide collaboration and ordinary internal reads/research/analysis independent of witness service and per-record approvals.

## 7. Authority and non-authorization

This is D02 source mapping under D05-W1-EC01-001 and existing EC-02 boundary. It does not approve new event classes/actions, schema/API, resolver, bridge, witness coverage, provider, database, permission, credential or key custody, retention, export, replay/restore, deployment or production operation. It does not close GAP-06/GAP-07, W1/#521 or any production gate. Tests were read as evidence; no application tests were run in this work.
