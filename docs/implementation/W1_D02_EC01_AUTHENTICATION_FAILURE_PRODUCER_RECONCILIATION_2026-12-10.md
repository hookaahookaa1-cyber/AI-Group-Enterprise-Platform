# W1 D02 — EC-01 Authentication Failure Producer and Append Semantics Reconciliation (2026-12-10)

**Evidence baseline:** `main` at `03823104f1e65c31eed534ad36c9460c0e55d325`  
**Related:** D05-W1-EC01-001; FND-032; FND-033; `W1_D02_FND033_CURRENT_MAIN_APPEND_FAILURE_REVALIDATION_2026-12-10.md`; Issue #521  
**Status:** CURRENT-MAIN SOURCE / TEST RECONCILIATION — NO RUNTIME CHANGE; D02 OPEN  
**Purpose:** distinguish the separate producers that emit `identity.authentication.failure`, preserve the exact request-boundary and application failure ordering, and identify the untested append-failure precedence without changing D05 classification.

## 1. Current-main source evidence

| Source | Blob SHA | Relevant behavior |
|---|---|---|
| `src/group_foundation/request_boundary.py` | `c2849cd7aa149527340b4f8b699201f785835a39` | Missing/blank credential event; FND-033 request-context denial event |
| `src/group_foundation/application.py` | `a7ad3ff99c1b89224b6db3aa3fe7e403c2275a4a` | Authentication verifier failure, workforce-identity denial, success/session transaction |
| `tests/test_request_boundary.py` | `106a302a17b64801dcea64437e2f78c8765e8078` | Missing credential, malformed claims and request-boundary positive-path characterization |
| `tests/test_session_administration_atomicity.py` | current-main source inspected | Authentication failure audit persistence across SQLite reopen |

The current D05 row schedule lists FND-032 at `request_boundary.py` and FND-033 as a separate request-context/session revalidation action. This review found another source constructor in `FoundationApplication.authenticate` that emits the same `identity.authentication.failure` action and resource tuple as the missing-credential branch. This is a **producer-row census reconciliation finding**, not a new action or a D05 reclassification.

## 2. Distinct authentication outcomes

### 2.1 Missing or blank credential — RequestAuthenticationGuard

Source: `RequestAuthenticationGuard.authenticate` → `_audit_authentication_failure`.

- Event ID: `audit:authentication:missing:{uuid4().hex}`.
- Actor: `SYSTEM`.
- Action: `identity.authentication.failure`.
- Resource: `authentication_attempt / credential_attempt`.
- Scope: `identity`.
- Outcome/reason: `denied` / fixed `Credential is required`.
- Correlation: `authenticate` binds `correlation_context(request_id)`; the AuditEvent obtains correlation from the ambient default rather than an explicit constructor argument.
- Ordering: append is attempted before the guard raises `AccessDeniedError("A valid authentication credential is required")`.

**Failure behavior:** the repository append is direct and not caught. If it raises, the append exception replaces the intended missing-credential denial. There is no typed receipt, exact same-event read-back or focused append-failure test for this branch.

### 2.2 Credential verification / trusted identity resolution failure — FoundationApplication

Source: `FoundationApplication.authenticate`, when `AuthenticationBoundary.authenticate` raises `AuthenticationError`.

- Event ID: `audit:authentication:failure:{uuid4().hex}`.
- Actor: `SYSTEM`.
- Action: `identity.authentication.failure`.
- Resource: `authentication_attempt / credential_attempt`.
- Scope: `identity`.
- Outcome/reason: `denied` / fixed `Credential verification or trusted identity resolution failed`.
- Correlation: inherited from the caller's ambient context when one is bound; the constructor does not pass it explicitly.
- Ordering: `_append_audit_in_transaction` runs inside the exception handler; the original `AuthenticationError` is re-raised only if the append transaction returns normally.

**Failure behavior:** `_append_audit_in_transaction` opens/joins `repository.transaction()` and directly calls `append_audit`. If append or transaction handling raises, that exception replaces the original `AuthenticationError`. No typed receipt or exact event read-back resolves commit-then-error ambiguity. The current focused request-boundary tests exercise malformed claims on the success-path audit, not injected append faults for this failure branch.

The two `identity.authentication.failure` producers are semantically distinct attempts but currently share the same action/resource/scope tuple. Their source identity prefixes and fixed reasons distinguish them in the stored event; they must not be collapsed into one producer row or treated as the same event.

### 2.3 Workforce identity missing or inactive — FoundationApplication

After credential verification succeeds, `FoundationApplication.authenticate` checks for a registered employee and matching Active workforce identity. If that check fails, it emits:

- Event ID: `audit:authentication:workforce-denied:{uuid4().hex}`.
- Action: `identity.authentication.denied`.
- Resource: `principal_identity / principal_id`.
- Scope: `employee:{employee_id}`.
- Outcome: `denied`.

This is not `identity.authentication.failure` and must remain separate from credential-verifier rejection and from FND-033 trusted-context revalidation. Its append uses the same transaction helper; append failure can replace the intended workforce-identity denial. Focused append-failure and lost-ack tests were not identified in the reviewed test files.

### 2.4 Trusted context/session revalidation — FND-033

FND-033 remains the separate `request.authentication_boundary.denied` producer documented in `W1_D02_FND033_CURRENT_MAIN_APPEND_FAILURE_REVALIDATION_2026-12-10.md`.

It records a trusted-context/session denial after a context exists. It is not a credential-verification failure and must not be merged with either `identity.authentication.failure` producer or with the separate session-revocation event.

## 3. Correlation is not event identity

- The request boundary binds a correlation ID around the credential attempt.
- Foundation AuditEvent correlation defaults to the current correlation context when not explicitly supplied.
- The event IDs above are independently randomized for each append attempt.
- A repeated request correlation does not prove the same source attempt or provide idempotency.
- Correlation linkage must not be used as an event ID, replay key or proof that two distinct source events are duplicates.

Preserve `scope_key="identity"` exactly. It is an identity-domain scope, not an incomplete Group/Company/Business scope to be inferred from the request ID.

## 4. Test evidence and missing fault coverage

The inspected current tests establish positive-path event presence, fixed reason/actor fields, correlation propagation and credential minimization. The focused files did not establish:

1. Missing-credential append rejection while preserving the original AccessDeniedError.
2. AuthenticationError append rejection while preserving the original AuthenticationError.
3. Workforce-identity-denial append rejection and failure precedence.
4. Append-then-error / lost-COMMIT-ack resolution for any of these producers.
5. Stable source-attempt identity, exact event read-back or restart reconciliation.
6. A typed outcome separating known authentication denial from audit-delivery UNKNOWN.

Normal-path persistence across SQLite reopen is not a substitute for these fault cases.

## 5. D02 / D01 closure requirements

| Area | Required evidence / contract |
|---|---|
| Producer census | Add the `FoundationApplication.authenticate` constructor as a distinct source row under the existing `identity.authentication.failure` action; retain the RequestAuthenticationGuard missing-credential producer separately. |
| D02 identity | Define a stable opaque source-attempt identity before append; do not reuse correlation as idempotency identity or retry with a new random event ID. |
| D02 append | Define typed COMMITTED / REJECTED / UNKNOWN result and exact same-event immutable read-back, including append-then-error and restart behavior. |
| Failure precedence | Preserve the known authentication denial independently from audit-delivery outcome; raw storage exceptions must not silently replace the source authentication classification under the accepted contract. |
| Transaction | Preserve the distinction between the standalone request-boundary append and FoundationApplication's transaction-wrapped append; define ownership and ambiguous commit behavior. |
| D04 | Retain fixed reasons and credential minimization; no credential, raw verifier exception, token, claims payload or session secret may enter audit fields. |
| D05 | No new action, event class, witness eligibility or policy scope is selected by this source review. Existing exact D05 classifications remain unchanged pending formal row reconciliation. |

No new operational incident, notification, retry, permission, witness mapping or external alert channel is proposed here. Do not blindly retry an ambiguous append.

## 6. Status and non-authorization

- `identity.authentication.failure`: two distinct source producers identified; D05 row/callsite reconciliation remains open.
- `identity.authentication.denied`: separate workforce identity producer; append failure precedence remains uncharacterized by focused fault tests.
- FND-033: separate trusted request-boundary revalidation denial; existing D02 review remains applicable.
- Stable event identity, typed acknowledgement and exact read-back: NOT IMPLEMENTED for these legacy producers.
- D02 / D01 / D04 technical and operational closure: OPEN.
- No runtime, test, schema, API, permission, provider, credential, key, retention, export, deployment or production behavior changed or authorized.
- W0 remains ACTIVE / NOT CLOSED; W1 / Issue #521 remains OPEN / BLOCKING W2.

Documentation/source review only. Tests were inspected, not executed by this increment.
