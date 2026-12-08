# FND-033 — Request-Boundary Denial Source Characterization

**Date:** 2026-12-08  
**Baseline:** `main` at `2a8115d3f52fcb7146dabdad26d0d167d1a30f47`  
**Review type:** bounded source / D02 technical characterization  
**Status:** SOURCE CHARACTERIZED; D05 ROW-LEVEL POLICY DISPOSITION OPEN; D02 APPEND-FAILURE CONTRACT OPEN  
**Related:** `D05-W1-EC01-001`; `D05-W1-ROW-001` / FND-033; `W1_D02_UNRESOLVED_FOUNDATION_PRODUCER_ROW_CLOSURE_QUEUE_2026-12-08.md`; `W1_D05_FOUNDATION_PRODUCER_ACTION_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`

## 1. Decision boundary

This note records source facts and technical gaps only. It does not grant a D05 policy disposition, change the EC-01 class boundary, authorize a witness mapping, or approve runtime/schema/API/production changes.

The exact observed action is:

`request.authentication_boundary.denied`

The bounded source row remains **EC-01 candidate / UNKNOWN / NOT_PROVABLE** under D05-W1-ROW-001 FND-033. The EC-01 class-level decision D05-W1-EC01-001 is APPROVE-WITH-CONDITIONS, but it does not individually name this action. Its §5 condition 1 explicitly requires D02 to enumerate generic request-boundary events and map each to EC-01 or a related class. That condition is not itself an action-level approval.

## 2. Exact source behavior

Source: `src/group_foundation/request_boundary.py`.

### 2.1 Emission branches

The shared `_audit_request_denial(correlation_id)` helper is reached in two bounded situations:

1. **Immediate post-authentication validation failure:** `authenticate()` has received a context from `FoundationApplication.authenticate()`, then `_trusted_employee_id(context)` raises `AccessDeniedError`. The guard optionally calls `revoke_context_after_validation_failure()` for the newly issued context; only if that call returns does it emit the request-boundary denial and re-raise. The revocation method itself mutates the session and appends a separate `identity_session.revoke_boundary_validation_failure` event inside a repository transaction. If that earlier append/transaction fails, control does not reach `_audit_request_denial()`.
2. **Revalidation of an authenticated request:** `require_context()` first validates the request envelope type and correlation-ID syntax. It then calls `_trusted_employee_id(request.context)`; if that trusted-context/session/workforce validation raises `AccessDeniedError`, `_audit_denial()` binds the request correlation ID and emits the event before re-raising.

The underlying `_trusted_employee_id` checks application-issued context provenance, expiry, presence and active state of the session, session/principal/employee/issuer/subject/time consistency, active external-identity binding, and active workforce identity. Therefore the observed event is a generic denial of an already-issued or newly-issued trusted request context at the request boundary. It is not the credential-verifier failure event.

### 2.2 Non-emission boundaries

- Missing/blank credentials take the separate `_audit_authentication_failure()` path and emit `identity.authentication.failure`.
- Credential-verifier exceptions occur in `FoundationApplication.authenticate()`; this helper is not their substitute classification.
- Invalid request-envelope type or invalid correlation-ID syntax is rejected before the `_trusted_employee_id` try/except in `require_context()`; those early validation errors do not reach this event constructor.
- A context-validation `AccessDeniedError` from the two branches above is the bounded trigger. Do not broaden this row to every `AccessDeniedError` in the application.

## 3. Exact event fields and provenance

| Field | Observed value/source | Technical interpretation |
|---|---|---|
| `event_id` | `audit:request-boundary:denied:{uuid4().hex}` | New random event ID on each emission; no stable retry key is passed. |
| `actor_id` | `SYSTEM` | The boundary emits without attributing the denied request to an untrusted/failed employee identity. |
| `action` | `request.authentication_boundary.denied` | Exact fixed action string. |
| `resource_type` | `authenticated_request` | Request-envelope resource, not a Group/Company/Business record. |
| `resource_id` | supplied `correlation_id` | Correlation reference reused as resource ID; it is not an organizational entity identifier. |
| `scope_key` | `identity` | Identity-domain scope. It is not an organizational Group/Company/Business scope and must remain opaque. |
| `outcome` | `denied` | Fixed denial outcome. |
| `reason` | `Trusted request context or session validation failed` | Fixed non-secret description; raw exception text is not copied. |
| `correlation_id` | `AuditEvent` default reads `current_correlation_id()` | The helper runs within `correlation_context(correlation_id)`; the emitted event correlation matches the request correlation ID. |

The event has two separate references to the same request correlation value: `resource_id` and `correlation_id`. Neither field supplies organizational scope or proves the identity of the denied person.

## 4. Append and caller-result behavior

- The helper calls `repository.append_audit(event)` directly. The request-boundary call site does not wrap this append in its own `repository.transaction()`.
- The repository Protocol declares `append_audit -> None`; no typed COMMITTED / REJECTED / UNKNOWN acknowledgement or same-event read-back is available through this call.
- The inspected `SQLiteRegistryRepository.append_audit` performs one INSERT and updates the in-memory read model after the INSERT. It does not create a transaction or return a typed acknowledgement. Actual transaction/durability behavior depends on the selected repository adapter and connection configuration; no production binding is established here.
- Both callers invoke the audit helper while handling an `AccessDeniedError`. Because append exceptions are not caught in `_audit_request_denial()`, an append exception can replace/mask the original caller-facing denial. In the immediate post-authentication branch, the preceding session-revocation call also performs a mutation+audit transaction; if that call fails, the request-denial event is never attempted, and its append failure can replace the original validation denial. Existing request-boundary tests prove event creation for selected denial scenarios, but the inspected tests do not inject append rejection, append-then-error, or lost-ack behavior for either the session-revocation event or this helper.
- The random event ID is regenerated for each helper invocation. No stable retry identity, duplicate resolution, exact event read-back or restart reconciliation is established.

These are source-derived risks and test gaps, not proof that a particular production append failure has occurred.

## 5. Classification separation

Keep three questions independent:

1. **D05 policy membership:** unresolved for this exact action. The action concerns trusted request-context/session/workforce revalidation and is a plausible EC-01 candidate under the broad identity/session class boundary, but the row-level decision must be made explicitly by D05. Do not silently promote the schedule draft's EC-01 label to approval.
2. **D02 technical mapping:** source fields and two bounded emission branches are now characterized above. Append-failure preservation, stable event identity/retry semantics and adapter-specific transaction/acknowledgement behavior remain open.
3. **Organizational scope:** the source uses `scope_key="identity"`. This is an identity-domain scope, not an incomplete Group/Company/Business scope to be inferred or repaired. Preserve it exactly; do not synthesize organizational ancestry or attach a business scope from the request correlation ID.

Do not merge this event with `identity.authentication.failure`: missing credentials / credential-verification failures and trusted-context/session revalidation denials are distinct source branches and actions. Do not merge it with `identity_session.revoke_boundary_validation_failure`: the session revocation is a separate source event describing a state mutation; this event records the request-boundary denial. Where the events share a request correlation, preserve separate source identities and correlate without merging or double-counting.

## 6. Closure evidence required

1. **D05:** issue an explicit row-level disposition for the exact action `request.authentication_boundary.denied` under EC-01 or a named related class, while preserving the existing EC-01 class boundary and the distinction from credential-verification failure.
2. **D02:** enumerate all reachable callers of the helper and all underlying context/session denial causes; verify whether alternate implementations or adapters change the source behavior.
3. **D02:** define and fault-test caller-denial preservation across both writes in the immediate-validation branch: the session-revocation mutation/event transaction and the subsequent request-denial append. Also fault-test the revalidation-only branch when audit append rejects, appends then raises, or loses its commit response. The original known denial must not be silently replaced by an evidence-channel failure; any ambiguous persistence state must remain UNKNOWN.
4. **D02:** decide event identity/retry and same-event resolution semantics. A random new ID per attempt is not proof of idempotent retry.
5. **D02 / D04 / Architecture-Security:** preserve `SYSTEM`, `authenticated_request`, correlation-as-resource-ID and opaque `identity` scope; assess whether the fixed reason is the minimum necessary. Do not add identity or organizational fields without source-backed need and approval.
6. **AD-040:** independently assess the eventual accepted policy/technical mapping and fault evidence; this source note is not independent assurance.

## 7. Current disposition and non-authorization

**FND-033 remains OPEN / UNKNOWN / NOT_PROVABLE.** This note closes only the bounded source-characterization question. It does not approve EC-01 row membership, D02 contract acceptance, witness eligibility, complete producer coverage, phase acceptance or production readiness.

No application source or tests were changed or executed. No schema, API, permission, provider, credential, key, retention, export, deployment, production setting or external integration was changed or authorized. W0 remains ACTIVE / NOT CLOSED; W1 / Issue #521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.
