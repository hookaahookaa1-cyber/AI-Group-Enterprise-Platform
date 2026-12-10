# W1 D02 — FND-033 Request-Boundary Denial Current-Main Revalidation (2026-12-10)

**Evidence baseline:** `main` at `3b04d2c7862e510bbb9a602d3ae67bbdf7c8f34d`  
**D05 disposition:** D05-W1-EC01-002 — exact action `request.authentication_boundary.denied`, EC-01 / WITNESS_REQUIRED for future implementation only  
**Status:** SOURCE REVALIDATED; D02 APPEND/IDENTITY/FAILURE CONTRACT OPEN  
**Scope:** the two exact `RequestAuthenticationGuard._audit_request_denial` paths only  
**Purpose:** refresh FND-033 source and focused-test evidence after the latest W1 documentation merges; do not widen D05 scope or authorize a witness mapping.

## 1. Current-main source evidence

| Source | Current blob SHA | Relevant lines |
|---|---|---|
| `src/group_foundation/request_boundary.py` | `c2849cd7aa149527340b4f8b699201f785835a39` | `authenticate:47–78`; `_audit_request_denial:93–105`; `require_context:114–125` |
| `src/group_foundation/application.py` | `a7ad3ff99c1b89224b6db3aa3fe7e403c2275a4a` | `revoke_context_after_validation_failure:329–356` |
| `src/group_foundation/repository.py` | current-main file re-read | `AuditEvent` correlation default uses `current_correlation_id` |
| `src/group_foundation/correlation.py` | `17aaa6cef64d73148d955b04da6d65f569590f77` | `correlation_context` ContextVar binding/reset |

The source implementation remains consistent with the bounded characterization and D05-W1-EC01-002. The source re-read did not identify a new event action or additional D05-covered path.

## 2. Exact event tuple and correlation behavior

The helper constructs:
- `event_id`: `audit:request-boundary:denied:{uuid4().hex}`
- `actor_id`: `SYSTEM`
- `action`: `request.authentication_boundary.denied`
- `resource_type`: `authenticated_request`
- `resource_id`: the request correlation ID
- `scope_key`: `identity`
- `outcome`: `denied`
- `reason`: fixed generic text, not raw exception/credential/session material

The helper does not pass `correlation_id` explicitly to the `AuditEvent` constructor. The current `AuditEvent` dataclass defaults it from `current_correlation_id()`. Both characterized callers execute the helper within `correlation_context(request_id)`, and the existing tests verify the resulting correlation ID. This implicit context dependency is part of the source behavior and must be preserved or replaced explicitly by an accepted D02 contract; it must not be mistaken for a stable event identity.

The event ID is newly randomized per call. The request correlation ID is a linkage value, not an idempotency key and not an event ID.

## 3. Two characterized paths — distinct ordering

### Path A — immediate validation after authentication

1. `authenticate()` binds the request correlation ID.
2. `FoundationApplication.authenticate()` returns a context.
3. Immediate `_trusted_employee_id(context)` validation raises `AccessDeniedError`.
4. The guard invokes `revoke_context_after_validation_failure()` when present.
5. That method checks the issued-context reference, re-reads the session inside `repository.transaction()`, revokes the active session and appends a separate `identity_session.revoke_boundary_validation_failure` event in that transaction.
6. Only if that method returns does the guard call `_audit_request_denial()`.
7. The guard re-raises the original `AccessDeniedError` only if both preceding audit operations return normally.

**Failure boundary:** if session revocation or its audit append/transaction fails at step 5, the request-boundary denial event is not attempted. If the FND-033 append fails at step 6, the append exception replaces/masks the original known denial. The FND-033 append is outside the session-revocation transaction.

### Path B — revalidation of an existing AuthenticatedRequest

1. `require_context()` validates envelope type and correlation-ID syntax.
2. It calls `_trusted_employee_id(request.context)`.
3. On `AccessDeniedError`, `_audit_denial()` binds the request correlation ID and calls `_audit_request_denial()`.
4. The original denial is re-raised only if the append returns normally.

**Failure boundary:** the FND-033 append is a direct repository call with no local transaction, catch, typed acknowledgement or same-event read-back. If it raises, it replaces/masks the known denial.

The invalid-envelope and invalid-correlation-ID branches are rejected before this trusted-context revalidation and are not FND-033. Missing/blank credential and credential-verifier failures remain their separate `identity.authentication.failure` source path. The session-revocation event remains a separate event and must not be merged or double-counted.

## 4. Focused tests revalidated

**Test file:** `tests/test_request_boundary.py`  
**Current blob SHA:** `106a302a17b64801dcea64437e2f78c8765e8078`

Existing positive-path coverage includes:
- `test_immediate_context_validation_failure_revokes_new_session`: proves the session becomes inactive and both the distinct session-revocation event and FND-033 event are present.
- `test_revoked_session_cannot_reenter_protected_request_boundary`: proves revalidation denial, FND-033 tuple fields, correlation linkage and absence of credential text.
- `test_missing_credential_is_audited_with_request_correlation` and `test_malformed_provider_claims_are_audited_as_authentication_failure`: exercise the separate authentication-failure family, not FND-033.

The focused test file does not contain an injected audit append rejection, append-then-error, lost-commit-acknowledgement or exact same-event read-back test for either FND-033 path. The normal-path tests do not prove failure behavior or durable delivery.

## 5. D02 technical closure matrix

| Scenario | Current source/test evidence | Required D02 result |
|---|---|---|
| Path A, session revocation and its audit succeed; FND-033 append succeeds | Positive path covered | Preserve two distinct correlated events and original denial |
| Path A, session-revocation transaction/append fails | No focused FND-033 fault test | Record revocation state as unresolved; FND-033 not yet attempted; do not claim it exists |
| Path A, FND-033 append rejects before commit | No focused test; append exception masks denial | Preserve known denial separately from evidence delivery; classify append outcome only with source proof |
| Path A, FND-033 append commits then raises / lost ack | No focused test; random event ID prevents deterministic same-event retry | UNKNOWN until same immutable event identity/content is resolved |
| Path B, FND-033 append rejects before commit | No focused test; append exception masks denial | Preserve known denial separately from evidence delivery |
| Path B, FND-033 append commits then raises / lost ack | No focused test; random event ID prevents deterministic same-event retry | UNKNOWN; no new identity or blind append |
| Repeated request with same correlation ID | Correlation is not the event identity | Define whether repeated denials are distinct attempts and how each attempt receives a stable source event identity |
| Event read-back unavailable or incomplete | Foundation list API has no exact event-ID/completeness contract | UNKNOWN / NOT_PROVABLE; filtered absence is not proof of non-commit |

A future contract must preserve exact opaque `identity` scope; no Group/Company/Business scope is to be inferred from the request correlation. D04's existing metadata allowlist remains applicable; this revalidation does not approve actor, resource ID, correlation ID or reason for a witness envelope/fingerprint.

## 6. Required D01 / D02 / D04 / Architecture follow-through

- **D02:** define source-stable event identity for each denial attempt, typed append acknowledgement, same-event read-back and conflict handling; specify the two-write Path A ordering and one-write Path B behavior; add append rejection, append-then-error, lost-ack and restart tests.
- **D01:** preserve known denial and separate evidence-delivery UNKNOWN; no blind retry, replacement identity or replay. The separate session-revocation transition must remain independently visible.
- **D04:** preserve the exact field minimization decision; no new personal/identity metadata, raw reason or credential/session material is introduced.
- **Architecture/Security:** validate opaque-scope handling, correlation context propagation, source/identity binding and the transaction boundary between session revocation and FND-033.
- **AD-040:** this source review is internal technical review only; it is not an independent assurance certificate.

## 7. Status and non-authorization

- D05 classification for the exact FND-033 action: **CLOSED — WITNESS_REQUIRED for future implementation only**.
- D02 source ordering, stable identity, typed acknowledgement, read-back and fault coverage: **OPEN**.
- D04 metadata minimization and opaque-scope conditions: **OPEN**.
- No live witness mapping, Foundation bridge, schema/API, resolver, permission, provider, key, retention, export, production operation or deployment is authorized.
- W0 remains ACTIVE / NOT CLOSED; W1 / Issue #521 remains OPEN / BLOCKING W2.

Documentation/source revalidation only. No application code or tests were changed or executed.
