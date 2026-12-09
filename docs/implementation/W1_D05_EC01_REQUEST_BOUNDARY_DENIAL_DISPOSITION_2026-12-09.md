# D05-W1-EC01-002 — Exact Request-Boundary Denial Policy Disposition

**Decision date:** 2026-12-09  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 as clarified by DEC-AUTH-002; D05 remit under DEC-W1-001  
**Status:** APPROVE-WITH-CONDITIONS — exact producer/action policy disposition only  
**Source baseline:** `main` at `7e9fc89ddd943a82006b332e7908cc33c3aa05e1`  
**Related:** D05-W1-EC01-001; D05-W1-ROW-001 / FND-033; FND-033 source characterization; D02 unresolved Foundation producer closure queue; D05/D04 metadata and opaque-scope guardrails.

## 1. Decision

Classify the exact Foundation action **`request.authentication_boundary.denied`** as part of **W1-EC-01 Identity, Authentication & Session** and assign the row-level policy disposition **WITNESS_REQUIRED** for future implementation, subject to the conditions in this decision.

This is a narrow application of the already-approved EC-01 class boundary to one characterized source action. It does not expand EC-01 to generic application denials or authorization failures.

## 2. Exact source boundary

The disposition applies only to the two characterized call paths of `RequestAuthenticationGuard._audit_request_denial` in `src/group_foundation/request_boundary.py`:

1. Immediate post-authentication validation when `FoundationApplication.authenticate` returned a context but the immediate trusted-context validation fails; the boundary-validation session revocation is a separate event and may prevent this denial event from being reached if that earlier operation fails.
2. Revalidation of an existing `AuthenticatedRequest` in `require_context`, when trusted request-context/session/workforce validation raises `AccessDeniedError`.

The following remain distinct and are **not** covered by this row:

- Missing/blank credentials and `identity.authentication.failure`.
- Credential-verifier failures emitted by `FoundationApplication.authenticate`.
- Invalid request-envelope type or invalid correlation-ID syntax rejected before trusted-context revalidation.
- Other `AccessDeniedError` outcomes elsewhere in the application.
- The separate `identity_session.revoke_boundary_validation_failure` state-mutation event.

## 3. Source attribution and scope preservation

Preserve the source values as characterized:

- `actor_id = SYSTEM`
- `action = request.authentication_boundary.denied`
- `resource_type = authenticated_request`
- `resource_id = correlation_id`
- `scope_key = identity`
- `outcome = denied`
- Fixed generic reason; never copy raw exception text or credential/session material.

The `identity` scope is an opaque identity-domain source value, not a Group, Company or Business scope. Do not parse it, coerce it, infer organizational ancestry, or widen it to Group scope. The correlation ID is a request linkage reference, not an identity or organizational identifier.

## 4. Conditions and limits

1. **D02 technical closure remains required:** enumerate reachable callers/denial causes and prove the exact mapping; define stable event identity and same-event resolution; fault-test append rejection, append-then-error and lost acknowledgement for both the revalidation-only path and the preceding session-revocation-plus-denial sequence. Preserve a known caller-facing denial separately from evidence-channel failure; ambiguous persistence remains UNKNOWN.
2. **D04 minimization remains required:** this decision does not approve `actor_id`, `resource_id` or `correlation_id` for a future witness envelope or metadata-linkage fingerprint. Apply the existing exact-field allowlist decision; no raw `reason`, reason digest, secret or payload.
3. **D02 scope resolution remains required:** `scope_key` remains opaque. No witness append or completeness claim may proceed until an authoritative exact-scope resolution path can handle this source value without inference or scope widening. If it cannot be resolved, preserve UNKNOWN / NOT_PROVABLE and fail closed.
4. **D01 operations, Architecture/Security review and AD-040 independent assurance** remain required under the existing W1 gates.

## 5. Non-authorization

WITNESS_REQUIRED is a future policy obligation, not a live witness mapping or runtime instruction. This decision does not approve a schema, migration, API, resolver, service, provider, key/trust root, retention, read/export permission, production setting, deployment or phase acceptance. Foundation remains the source of record. The event is not to be merged with credential failure or session-revocation events.

FND-033 is therefore closed only for the **D05 row-level classification question**. Its D02 source/identity/append-failure technical work remains OPEN. W1 / Issue #521 remains OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED; W2–W7 remain NOT ACCEPTED; AD-040 remains NOT ASSIGNED / NOT STARTED.
