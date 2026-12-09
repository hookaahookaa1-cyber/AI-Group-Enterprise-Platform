# D04 W1 — EC-08 Correlation-ID Default Semantics: Current-Main Source Correction

**Document ID:** D04-W1-EC08-CORRELATION-DEFAULT-DELTA-001  
**Date:** 2026-12-09  
**Evidence baseline:** `main` at `38467d9b299c094baa636d21414a6422c8d988ad`  
**Status:** SOURCE CHARACTERIZATION / D04 PROPOSAL CORRECTION — NOT ACCEPTED  
**Related:** `D04_W1_EC08_TIA_COMMERCIAL_APPLICATION_AUDIT_PROVENANCE_PROPOSAL_2026-12-09.md`; `W1_D02_EC08_APPLICATION_AUDIT_TEST_COVERAGE_DELTA_2026-12-09.md`; `W1_D02_EC08_PRODUCER_MAPPING_RECONCILIATION_ADDENDUM_2026-12-09.md`

## 1. Purpose

This note corrects one narrow interpretation in the D04 EC-08 TIA Commercial Application Audit Provenance Proposal: `TIAApplication._audit` does not explicitly pass a `correlation_id`, but the Foundation `AuditEvent` model supplies one through a default factory. The value is not necessarily absent.

This is a source-semantics correction only. It does not establish that every TIA operation is executed under a trusted request-scoped correlation context, that correlation is complete across all side effects, or that correlation provides idempotency or causation proof.

## 2. Current-main source identity

The following exact blobs were fetched from `main` at the evidence baseline:

| Source | Blob SHA | Relevant behavior |
|---|---|---|
| `src/tia/application.py` | `2458c58494dee81448590f70d490ddb1bd2dfe64` | `TIAApplication._audit` constructs `AuditEvent` without an explicit `correlation_id` argument |
| `src/group_foundation/repository.py` | `af4ec7413a4a4f634fe77f022322256adea49528` | `AuditEvent.correlation_id` uses `field(default_factory=current_correlation_id)` |
| `src/group_foundation/correlation.py` | `17aaa6cef64d73148d955b04da6d65f569590f77` | `current_correlation_id()` returns the active ContextVar value or a fresh UUID hex value |
| `src/ai_group_api/middleware.py` | `e24c6a35499f6af76ade27a14cac648e53fb3e74` | HTTP middleware validates/synthesizes a correlation ID and binds it around the ASGI app |
| `src/ai_group_api/app.py` | `54e5a90440295c21f1e215e3ee0ed1a171d5f8be` | API factory installs `CorrelationIdMiddleware`; its exposed routes/services do not establish a TIA application route/composition |
| `src/group_foundation/request_boundary.py` | `c2849cd7aa149527340b4f8b699201f785835a39` | `RequestAuthenticationGuard.authenticate` and `bind` establish request-scoped correlation contexts |
| `tests/test_api_app.py` | `bdb1c00aea41aec1d15c996527472a0d8d40bd7b` | Middleware tests assert valid-ID propagation and replacement of malformed input |

PR #1161 was documentation-only and did not change these source files.

## 3. Exact default semantics

The current source establishes the following:

1. `TIAApplication._audit` supplies event ID, actor, action, resource type/ID, Business scope key and fixed `completed` outcome. It does not pass `correlation_id`.
2. `AuditEvent.correlation_id` has a default factory calling `current_correlation_id()`.
3. `current_correlation_id()` returns the active `ContextVar` value when one exists; otherwise it generates a new `uuid4().hex` value.
4. Consequently, the constructed Foundation event receives a correlation string even when the TIA helper does not pass one explicitly.
5. Under `CorrelationIdMiddleware`, a valid `x-correlation-id` is propagated; malformed/untrusted header text is replaced with a generated value. The middleware binds that value while the ASGI app executes and returns it in the response header.
6. `RequestAuthenticationGuard.authenticate` binds its request ID while authenticating; `RequestAuthenticationGuard.bind` binds the authenticated request's correlation ID while protected handler work executes.
7. Direct TIA application calls outside either context receive a fresh default correlation ID for each constructed event. The inspected TIA application tests call the facade directly and do not explicitly bind a shared correlation context.

Therefore, the prior proposal's wording that the correlation value follows Foundation defaults is incomplete if read as “absent optional value.” The precise statement is: **the producer does not supply correlation explicitly; the Foundation model derives it from ambient context or generates a fresh fallback ID.**

## 4. What this does and does not prove

| Question | Current evidence | Disposition |
|---|---|---|
| Is the correlation field omitted by `TIAApplication._audit`? | No explicit argument is passed, but the dataclass default factory runs | NOT OMITTED at event construction |
| Can an HTTP request correlation be propagated by the API middleware? | Yes; middleware and focused tests cover validation, binding and response propagation | PROVEN for middleware behavior |
| Is every TIA application operation shown to run under that middleware context? | API factory installs middleware, but the inspected factory does not expose a TIA application route/composition | NOT PROVEN |
| Does the request guard provide a binding mechanism for downstream work? | `RequestAuthenticationGuard.bind` binds the request correlation around its yielded context | SOURCE CAPABILITY; TIA caller integration NOT PROVEN |
| Do current TIA tests assert the persisted event correlation value? | The inspected TIA authorization/E2E tests assert action membership and selected actor/business outcomes, not per-event correlation values | NOT PROVEN |
| Does correlation establish stable event identity, retry idempotency or exact causation? | Correlation is separate from fresh random `tia-audit:{uuid4().hex}` event IDs and operation/resource IDs | NO |
| Does correlation prove a complete history across Foundation, TIA repositories and adapter side effects? | No complete cross-store/adapter correlation-chain or history proof is present in the inspected tests | UNKNOWN / NOT_PROVABLE |

The middleware test evidence is not a TIA end-to-end integration test. It proves the middleware's own context propagation, not that a TIA operation was invoked inside that context and that the resulting persisted Foundation event retained the same value.

## 5. D04 field-disposition correction

For the EC-08 TIA commercial application producer only:

- Preserve the exact `AuditEvent.correlation_id` value emitted by the Foundation model; do not describe the field as necessarily absent.
- Record its provenance as **ambient correlation context when bound; otherwise Foundation-generated fallback UUID**.
- Do not claim the value is a caller-supplied request ID unless a trusted request-boundary source is demonstrated for that invocation.
- Do not substitute request ID, resource ID, RFQ ID, approval ID or event ID for correlation.
- Do not infer causation, retry identity, cross-store atomicity, adapter-effect completion or complete history from correlation equality alone.
- Keep correlation distinct from the fresh source-event ID and any future stable semantic transition ID selected through D02.

This correction does not decide whether future D02 should require explicit correlation injection, preserve the Foundation default, or define a versioned correlation contract. That remains a D02 technical decision informed by the actual approved runtime boundary.

## 6. Required evidence before stronger claims

A future authorized test/design package should:

1. Invoke one TIA operation through the approved request boundary with a known valid correlation ID and assert the exact persisted Foundation event carries that value.
2. Invoke a TIA operation under a generated request correlation and assert the same value is retained end-to-end.
3. Invoke the facade directly without an active context and assert the event receives a non-empty Foundation-generated fallback; do not assume it equals an operation ID.
4. Assert separate TIA events created within one bound request share the expected correlation only where that request context is intentionally retained.
5. Exercise concurrent requests to prove ContextVar isolation.
6. Keep event-ID retry, append acknowledgement, exact-event read-back and history completeness tests separate from correlation tests.
7. Prove the actual TIA route/composition boundary before claiming HTTP request correlation is inherited by TIA application operations.

No such TIA-specific correlation integration test is claimed by this note.

## 7. Governance and non-authorization

This note corrects source interpretation only. It does not accept the D04 proposal, D02 correlation policy, D05 event scope, a runtime composition, a new event field, API/schema changes, permissions, retention/export settings, or any production integration. It does not close FND-061, D02, D04 lifecycle decisions, Architecture/Security findings or W1/#521.

No runtime, test, API, schema, migration, permission, provider, credential, key, retention, export, deployment or production behavior is changed.

**Status: SOURCE CHARACTERIZATION / D04 PROPOSAL CORRECTION — NOT ACCEPTED.** W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; AD-040 remains NOT ASSIGNED / NOT STARTED.
