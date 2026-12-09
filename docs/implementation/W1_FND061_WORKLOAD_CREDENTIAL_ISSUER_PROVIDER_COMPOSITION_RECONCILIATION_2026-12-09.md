# W1 FND-061 — Workload Credential Issuer / Provider and Runtime Composition Reconciliation

**Date:** 2026-12-09  
**Baseline:** `main` at `5c3379f80d57febb65b193af64d9fe4a1ca0147e`  
**Status:** BOUNDED SOURCE/TEST CHARACTERIZATION — CONCRETE ISSUER / PROVIDER AND PRODUCTION COMPOSITION NOT ESTABLISHED  
**Related:** Issue #521; FND-061 source characterization; W1 A2 trusted actor/scope reconciliation; D02 EC-01 / EC-08; AD-040.

## 1. Scope

This review isolates the external workload credential issuer/verifier and injected TIA credential-provider boundary used by the Foundation-backed TIA agent authorizer. It does not select an issuer, provider, signing-key custody model, production composition or deployment.

## 2. TIA credential-provider contract

Source: `src/tia/agents/foundation_authorizer.py`.

- `AgentWorkloadCredentialProvider` is a Python Protocol with two methods:
  - `get_credential(role_id)` for a role credential;
  - `get_credential_for_worker(worker_id, role_id)` for a credential intended to be bound to the exact worker and role.
- `FoundationAgentCapabilityAuthorizer` receives the provider through its constructor. Role-only authorization requests the role credential. Policy-bound authorization requires the worker-specific method, authenticates the returned credential with Foundation for the exact role and task Scope, and requires the authenticated `employee_id` to equal the claimed `worker_id`.
- The model-usage actor resolver and provider-usage-overrun authorizer also receive the same Protocol by injection; their use does not supply a concrete implementation.

No concrete implementation of `AgentWorkloadCredentialProvider` was found in the bounded production-source search. The Protocol is an interface contract, not an issuer, token minting service, secret store or proof of fresh credential issuance.

## 3. Runtime composition boundary

Source: `src/tia/agents/runtime.py::build_tia_agent_runtime`.

- The builder requires a non-null caller-supplied `credential_provider` and passes it into the Foundation authorizer and model-usage actor resolver.
- The builder does not instantiate, select, provision or configure a credential provider.
- It does not configure Foundation's workload verifier, expected issuer or expected audience; those are already-bound properties of the caller-supplied `FoundationApplication`.
- The module describes itself as an explicit reference composition helper. It does not select a model, start a worker process or activate tools; lifecycle remains caller-owned.

Therefore, presence of this builder and its tests does not establish the actual host process, credential provider instance, Foundation verifier, issuer/audience values or production worker lifecycle.

## 4. Foundation verifier and trusted identity boundary

Sources: `src/group_foundation/application.py` and `src/group_foundation/trusted_identity.py`.

- `FoundationApplication` accepts `workload_credential_verifier`, `workload_expected_issuer` and `workload_expected_audience`. Workload authentication is configured only when all three are supplied; partial configuration raises `ValueError`. With none supplied, `workload_authentication` remains unset and virtual-agent authentication fails closed.
- `trusted_identity.py` explicitly states that it does not implement JWT/OIDC cryptography. A provider adapter must verify the credential and return `VerifiedIdentityClaims`; Foundation then resolves the issuer/subject binding to an internal principal.
- The verifier is a Protocol. The claims contract carries issuer, subject, audience, issued/expiry times and optional not-before, nonce and credential ID. The boundary also applies expected issuer/audience, lifetime and replay checks and maps the external identity to an internal active virtual-agent employee.
- Foundation then checks active virtual-agent identity and active assignment matching the requested role and Group/Company/Business Scope before the authorizer checks the requested Foundation capability and closes the temporary session.

These are concrete Foundation-side validation/binding mechanics. They do not establish which external issuer or cryptographic adapter is used by a deployed host.

## 5. Test evidence and limits

Source: `tests/test_tia_foundation_authorizer.py`.

- Tests construct `StubVerifier` / `RotatingVerifier`, `StubCredentialProvider` / `RotatingCredentialProvider`, in-memory identity bindings and a reference Foundation application.
- Replay protection, bounded lifetime, active virtual-agent identity, exact role assignment, scoped grant denial, worker equality and temporary session closure have focused test coverage.
- The test `WorkerCredentialProvider` delegates role credential retrieval to its base provider and returns that same base credential from `get_credential_for_worker` for accepted worker IDs. The test demonstrates that Foundation's authenticated employee equality check rejects a different worker; it does not demonstrate a real per-worker credential issuance service.
- No concrete production verifier, JWT/OIDC library adapter, issuer discovery/metadata, key-set retrieval, signing-key rotation/retirement, provider-side revocation channel, secret/key custody, host environment configuration or production composition is established by these tests.

## 6. Bounded search and uncertainty

A bounded current-main code search for `AgentWorkloadCredentialProvider`, `get_credential_for_worker`, `workload_expected_issuer` and `workload_credential_verifier` found the TIA Protocol/runtime, Foundation constructor and trusted-identity boundary, and focused test fixtures. No concrete provider or issuer configuration was found in the inspected repository source.

This is not proof of absence from an external host, private deployment repository, runtime secret manager or infrastructure configuration that is not represented in this repository.

## 7. Closure evidence required

1. Identify the authoritative host/composition owner and exact runtime entry point that constructs `FoundationApplication` and calls `build_tia_agent_runtime`.
2. Identify the concrete `AgentWorkloadCredentialProvider` and `CredentialVerifier` instances, including their trust relationship, token subject mapping and worker-specific issuance guarantees.
3. Prove issuer/audience pinning, expiry/not-before validation, credential-ID replay protection, key rotation/retirement, revocation and fail-closed outage behavior through provider-neutral conformance tests.
4. Prove the identity binding and active Foundation assignment are consistent with the exact role and Group/Company/Business Scope at each authorization decision.
5. Establish the authorized operational custody and rotation/revocation workflow for credentials and signing keys. Any provider, key-custody or production activation decision remains subject to explicit Owner approval.

## 8. Disposition and non-authorization

**FND-061 remains PARTIAL / OPEN.** This credential-provider finding does not close task-scope provenance, role-only actor policy, Foundation audit durability, typed append acknowledgement/lost-ack recovery, exact-event read-back, production composition or AD-040. No application source or test was changed or run. No issuer/provider, credential, key, permission, schema, API, telemetry, retention, export, deployment or production setting was selected, activated or changed. W1 / Issue #521 remains OPEN / BLOCKING W2.
