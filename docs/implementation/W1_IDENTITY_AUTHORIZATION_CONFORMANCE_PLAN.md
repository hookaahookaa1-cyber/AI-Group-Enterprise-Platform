# W1 — Group-Wide Identity & Authorization Conformance Plan

**Status:** Test plan / architecture preparation only — not an approved identity design or provider selection  
**Related:** Issue #521; Issue #455; PR #1263 (draft Foundation append/acknowledgement baseline); PR #1278 (merged D04 identifier-disclosure review packet); PR #454 (unmerged stacked Foundation/TIA reference implementation)  
**Scope:** Group-wide human and workload identity, exact-scope authorization, credential lifecycle, and fail-closed verification.

## 1. Purpose and boundary

W1 requires one provider-neutral identity and authorization foundation for all nine departments, Group operations, and Company Factory-created Company/Business scopes. TIA is a consumer of the shared contract, not a separate identity authority.

This document defines evidence that must be produced. It does not:
- select Supabase Auth or another issuer as the production identity provider;
- select a KMS/HSM, key custody service, or production credential store;
- create real user or workload credentials;
- widen any existing permission;
- authorize production activation, external action, or TIA production integration.

SQLite and Supabase remain test/reference candidates only. Existing Foundation/TIA reference work in PR #454 is not treated as production acceptance; its PR is unmerged and its scope is narrower than the Group-wide W1 gate.

## 2. Contract boundary

Identity proof and permission grant are separate facts.

A verified identity assertion should bind, at minimum:
- stable principal identifier and principal kind (human, service, agent, or other explicitly approved kind);
- issuer and signing-key identifier;
- audience and intended service;
- issued-at, not-before, and expiry;
- unique token/credential identifier for replay detection;
- credential/session identifier where revocation semantics require it.

An authorization decision should independently bind:
- exact principal;
- exact role;
- exact Group, Company, or Business scope;
- exact capability/action;
- target resource and operation;
- policy/version reference;
- decision time and expiry/validity;
- decision result and reason code.

Opaque scope identifiers must be treated as exact identifiers. Do not infer parent/child scope, wildcard access, or inheritance by parsing an ID or comparing string prefixes. Any hierarchy or delegation must be an explicit, versioned policy rule.

Credential issuance must not create or widen permission grants. A valid token proves who/what is calling; it does not by itself authorize the requested operation.

## 3. Required negative and positive test matrix

| Area | Positive proof | Required denial/failure proof |
|---|---|---|
| Issuer/signature | Trusted issuer and valid signature accepted | Unknown issuer, invalid signature, retired key outside approved overlap, malformed token rejected |
| Audience | Exact intended service audience accepted | Wrong, missing, or ambiguous audience rejected |
| Time | Within approved validity window accepted | Expired, not-yet-valid, invalid clock claims rejected |
| Principal | Stable registered principal accepted | Unknown, disabled, or mismatched principal rejected |
| Role | Exact role is resolved from trusted policy state | Caller-controlled metadata cannot self-assign Owner, CEO, department, or administrator role |
| Scope | Exact Group/Company/Business scope accepted when policy grants it | Sibling Company, unrelated Business, or wider parent scope denied unless an explicit delegation exists |
| Capability | Exact capability/action grant accepted | Similar name, wildcard, unknown, or broader capability denied |
| Replay | First use of a one-time credential/token ID follows policy | Reuse is rejected or safely idempotent according to an explicit replay contract |
| Revocation | Active credential and grant work within defined freshness rules | Revoked session, principal, key, or grant fails closed within the accepted revocation bound |
| Rotation | Old/new key overlap behaves exactly as specified | Retired key and malformed key transitions are denied |
| Outage | Verifier and policy source available -> deterministic decision | Issuer, verifier, key store, policy store, or authoritative database unavailable -> fail closed for protected operations |
| Separation | Identity verification and permission decision are independently observable | Identity success cannot bypass a missing or denied permission grant |

## 4. Group isolation scenarios

The conformance suite must exercise the same principal across multiple scopes and capabilities, not only one happy-path account.

Minimum synthetic scenarios:
1. Group Owner principal with an explicit Group-level capability.
2. Assistant/deputy principal with only the approved delegated capabilities; no ability to cancel/disable a project or phase.
3. Department service principal restricted to its exact department capability and approved resource scopes.
4. Company principal restricted to one Company.
5. Business principal restricted to one Business under a Company.
6. TIA workload principal restricted to an exact Business scope and operation.
7. A principal with a valid identity but no matching capability.
8. A principal with a valid capability name but the wrong scope.
9. A principal whose grant is revoked while an access token remains otherwise cryptographically valid.

For every case, prove both allowed and denied operations. A test that only proves successful login is not authorization evidence.

## 5. Revocation, replay, and outage acceptance

The implementation must state and test exact semantics for:
- immediate versus bounded-delay session revocation;
- credential/token ID replay detection and retention;
- principal disablement;
- role/capability grant revocation;
- signing-key rotation, overlap, retirement, and emergency compromise response;
- policy-store and verifier outages;
- stale authorization caches and concurrent revocation versus sensitive operation;
- restart behavior and invalidation of cached identity/authorization state.

Do not claim immediate revocation merely because a database row changed. Prove that the verifier checks the required revocation/session state on sensitive operations, or document and obtain approval for a bounded residual token-validity window.

## 6. Supabase candidate-specific checks

Supabase may be tested as one implementation candidate, but its features must be mapped to the provider-neutral contract rather than redefining the contract.

Candidate checks:
- Human authentication and trusted server-side principal resolution.
- JWT claim provenance: never use client-editable user metadata as an authorization source.
- RLS enabled on every exposed application table, with policies derived from the accepted principal/scope/capability model.
- Exact Company/Business isolation using synthetic identities and rows.
- Service-role/secret-key isolation: no privileged key in a browser, mobile client, logs, or general agent context.
- Session revocation and token freshness behavior, including the limits of already-issued JWTs.
- Workload/service identity for agents and internal services; do not assume human login alone supplies workload identity.
- Separate provider credentials and permission grants.

The temporary S1/S2 test schema was removed after each run. Its RLS-disabled state is not an accepted pattern for any exposed or production schema.

## 7. Dependencies and implementation order

Before identity implementation can be accepted:
1. Complete cross-domain review of the Group-wide Foundation contract baseline in PR #1263.
2. Complete D05 exact producer/action and actor/scope policy mapping, including indirect callers.
3. Resolve D04-approved identity/provenance field allowlists without treating the merged D04 review packet as a new policy decision.
4. Reconcile existing Foundation/TIA reference work in PR #454 and the production gaps in Issue #455; reuse shared contracts rather than create a second identity subsystem.
5. Define D01 operational revocation, UNKNOWN, quarantine, incident, and retry procedures.
6. Obtain Architecture/Security review of the concrete issuer/verifier and policy decision boundaries.

Then implement a provider-neutral issuer/verifier interface and run the same conformance suite against reference and candidate adapters. Do not start with Supabase-specific RLS policies before the exact policy model is accepted.

## 8. Acceptance evidence required for W1

W1 identity/authorization is complete only when:
- positive and negative tests cover exact principal, role, scope, capability, audience, expiry, token ID, replay, rotation, and revocation;
- wrong-scope and unknown-capability attempts fail closed;
- a valid identity without a permission grant is denied;
- revocation/outage behavior is demonstrated under concurrency and restart;
- no caller-controlled metadata can self-assign privileged authority;
- operational runbooks and key-custody interfaces are documented without selecting a production provider;
- the evidence is run on an exact commit and accepted through the Owner gate.

This plan is not a substitute for the provider-neutral Foundation contract or W1 acceptance.
