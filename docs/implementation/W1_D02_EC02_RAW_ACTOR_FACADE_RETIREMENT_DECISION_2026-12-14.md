# D02-W1-EC02-007 — Retire the raw-actor Foundation application facade

**Date:** 14 December 2026  
**Status:** APPROVED UNDER OWNER-DELEGATED D02 TECHNICAL DECISION-SURROGATE AUTHORITY  
**Authority:** DEC-AUTH-001/002/003/004; TIA-DEC-2026-12-10-01  
**Scope:** `FoundationApplication.check_business_access(actor_id, permission, business_id)` only

## 1. Decision

Remove the legacy public `FoundationApplication.check_business_access` facade because it accepted a caller-supplied `actor_id` without a `TrustedRequestContext` and passed that string directly to `AccessController.require`.

The current supported Foundation application entrypoints for Business authorization derive the actor from the application-issued trusted context through `_trusted_employee_id(context)`. The low-level `AccessController.require` remains an internal authorization component; direct unit tests may exercise it with controlled fixture actors, but it is not a substitute for a trusted application/API boundary.

## 2. Evidence and rationale

- The bounded repository search found the raw facade's callers only in tests; no non-test source caller was identified.
- The repository already exposes trusted-context methods such as `check_business_access_as`, `get_business_as`, and `transition_incident_as`.
- Keeping a public facade that accepted arbitrary actor strings creates an avoidable confused-deputy/actor-attribution risk and undermines the distinction between source callsites and trusted actor provenance.
- Tests that characterize low-level authorization semantics now call `app.access.require(...)` directly. They no longer imply that a raw actor string is an accepted Foundation application boundary.

## 3. Implementation requirements

1. Remove `FoundationApplication.check_business_access`.
2. Update low-level tests to call `AccessController.require` through the application-owned `app.access` component.
3. Preserve the trusted-context application entrypoints unchanged.
4. Do not create a new public endpoint, compatibility alias, identity, permission, or runtime composition.
5. Re-run the full Enterprise Acceptance suite and the W1 D05 producer census on the exact PR head.

## 4. W1 effect and limitations

- The direct Foundation `AccessController.require` facade-call population is reduced by one: the removed raw-actor method no longer contributes a FoundationApplication caller expression.
- Three direct trusted-context facade paths remain; six injected `AuthorizedPlatformCommandService` expressions remain unbound candidates.
- This does not close D02 global R8, prove external ingress completeness, establish active permission-catalogue membership, prove a production composition root, or promote any of the 11 D05 EC-02 rows from UNKNOWN / NOT_PROVABLE.
- The low-level AccessController still accepts an actor identifier by design; its safety depends on remaining behind a trusted application/service boundary. No claim is made that a direct external caller may use it safely.

**Disposition:** bounded hardening of one untrusted application facade; no phase-gate change. W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2.
