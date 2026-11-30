# Production Workload Credential Issuer and Verifier Contract

**Status:** Provider-neutral Phase 6 engineering contract  
**Related:** ADR-002 Virtual Agent Workload Identity; Issue #455  
**Scope:** Internal short-lived workload credentials issued after a registered runtime proves its bootstrap identity  
**Decision boundary:** This document does not select a hosting provider, authorization server, signing algorithm, KMS/HSM, database, or key-management product.

## 1. Purpose and trust boundary

The existing workload exchange separates two credentials:

1. A runtime bootstrap proof, verified by its hosting identity adapter (for example, the Google-signed Cloud Run ID token).
2. An internal AI Group workload credential, issued only after the bootstrap subject is matched to an active, Owner-provisioned workload registration.

The bootstrap proof is not an internal agent credential. The internal credential proves a bounded workload identity to Foundation; it does not grant capabilities or replace Foundation authorization. Foundation remains authoritative for principal resolution, role assignment, Group/Company/Business scope, permission grants, approvals, and per-call authorization.

The current `InternalWorkloadCredentialIssuer` is a Protocol. A fake issuer in tests or a provider-neutral contract does not constitute a production signer, verifier, key store, or deployed identity service.

## 2. Credential profile

A conforming internal credential MUST be cryptographically integrity-protected and MUST bind:

- `iss`: exact configured internal issuer identifier;
- `sub`: exact registered workload principal identifier (never caller-supplied task actor text);
- `aud`: exact intended Foundation service or explicitly bounded audience;
- `iat`: issued-at time;
- `nbf`: not-before time, where supported;
- `exp`: expiry, with a maximum lifetime no greater than the approved policy (the current exchange reference bounds requested lifetime to 60–900 seconds);
- `jti`: unpredictable, unique credential identifier used for one-time/replay control;
- `kid`: signing-key identifier resolved only through trusted, preconfigured key metadata;
- a versioned credential/profile identifier so incompatible claim semantics can be rejected.

Any additional claims must be allow-listed, documented, and minimized. Business authority, permission grants, approval state, spend limits, or arbitrary capabilities MUST NOT be embedded as self-authorizing claims. Those are resolved and checked through Foundation on every protected operation.

The verifier MUST reject missing, malformed, duplicated, ambiguous, wrong-type, or unsupported critical claims. Boolean values must not be accepted where integer timestamps are required. Audience matching must be exact; substring or wildcard matching is not permitted unless a separately approved profile explicitly defines it.

## 3. Signing and verification requirements

The production signer and verifier MUST:

- use a reviewed, interoperable cryptographic format and an explicit algorithm allow-list;
- reject algorithm substitution, unsigned tokens, unsupported algorithms, malformed signatures, and unknown key IDs;
- obtain signing keys and trusted verification material from a governed trust configuration, never from untrusted token headers or claims alone;
- bind the signature to the exact serialized protected header and claims;
- validate issuer, audience, subject, time bounds, credential profile/version, and key status before returning verified claims;
- avoid logging or persisting bearer credentials, private keys, signing inputs, or secret key material;
- return a typed authentication failure without exposing cryptographic internals or token contents.

The adapter boundary MUST keep cryptographic-library and key-provider types out of Foundation domain services. Provider-specific SDKs and key APIs remain behind a replaceable adapter.

## 4. Key lifecycle and rotation

The key lifecycle MUST be explicit and independently auditable:

| State | Signing | Verification | Required behavior |
|---|---:|---:|---|
| ACTIVE | Yes | Yes | Current issuance key |
| VERIFY_ONLY | No | Yes | Retained only for credentials issued before rotation |
| REVOKED | No | No | Immediate denial; no grace-period acceptance |
| RETIRED | No | No | Removed from active trust configuration after retention obligations are met |

Rotation MUST support a controlled overlap in which the new key is active for signing while the prior key is verify-only, bounded by the maximum credential lifetime and an approved clock-skew allowance. The old key MUST then be retired. Emergency compromise revocation overrides overlap and causes immediate rejection.

Key identifiers MUST never be reused for different key material. Trust configuration changes, key activation, rotation, revocation, and retirement require separate authorized administrative actions and immutable audit evidence. The application MUST NOT create, activate, or rotate production keys automatically as a side effect of startup.

No specific KMS/HSM or key custody service is selected by this contract. Production key custody, backup, access separation, rotation operations, and recovery evidence remain Owner-governed decisions.

## 5. Replay, revocation, and session behavior

The verifier and Foundation boundary MUST provide:

- atomic one-time consumption of `jti` (or an equivalent collision-resistant credential identifier) within the credential validity window;
- replay-store failure treated as authentication failure, never as permission to skip replay checks;
- bounded clock skew and explicit time-source requirements;
- rejection of expired, not-yet-valid, revoked-key, wrong-audience, wrong-issuer, wrong-subject, and inactive-registration credentials;
- immediate denial after workload registration or Foundation identity/session revocation, including on subsequent tool calls;
- no fallback to a human Owner session, shared static API key, local development identity, or test fake.

Credential issuance and permission grants MUST remain separate. Issuing a valid credential must not create or widen a Foundation permission. The Tool Broker and protected Foundation service must revalidate exact scope and capability at the time of each operation.

## 6. Failure and unknown-outcome behavior

The system MUST fail closed when signing, verification, trusted key metadata, replay storage, registration lookup, Foundation authorization, or required audit recording is unavailable or unverifiable.

A timeout during credential issuance is an unknown outcome. The caller MUST NOT infer that no credential was issued, retry with broadened claims, or silently mint a second identity. The issuance interface must define a stable request/idempotency correlation strategy that does not expose bearer material and permits safe reconciliation where the underlying issuer supports it.

Error responses to callers must be generic. Security audit records may include bounded reason codes, issuer/key identifiers where safe, workload principal reference, correlation ID, and timestamps, but never raw tokens, signatures, private key data, or confidential task/provider payloads.

## 7. Test-only fake adapter requirements

Before any production signer is selected, the platform may establish protocol behavior with deterministic fake keys and a fake clock. Such tests MUST be explicitly marked test-only and MUST NOT be importable through production runtime composition.

The conformance suite must cover:

1. valid issue/verify round-trip with exact issuer, subject, audience, and lifetime;
2. tampered header, claim, payload, or signature;
3. algorithm substitution, unsigned credential, unknown `kid`, and wrong key material;
4. missing, malformed, duplicated, wrong-type, or unsupported claims;
5. wrong issuer, subject, audience, profile version, and workload registration;
6. expired, future-issued, and not-yet-valid credentials, including clock-skew boundaries;
7. duplicate `jti`, concurrent replay attempts, replay-store outage, and replay-store restart;
8. ACTIVE to VERIFY_ONLY rotation, overlap expiry, retirement, and emergency revocation;
9. registration/session revocation between task start and a later Tool Broker call;
10. issuer, verifier, Foundation, database, and audit-sink outage behavior;
11. redaction proving credentials and key material never appear in logs, task records, or audit payloads;
12. proof that a valid credential alone cannot authorize an ungranted capability or another Business scope.

Fake-key tests prove claim and protocol handling only. They do not prove production cryptographic implementation, key custody, hardware protection, cloud IAM, distributed replay durability, or operational availability.

## 8. Production acceptance evidence

A production implementation is not accepted until the review package includes:

- selected adapter and version, with the governing architecture/Owner decision reference;
- cryptographic algorithm/profile review and independent security assessment;
- key custody, administrator separation, rotation, emergency revocation, backup, and recovery evidence;
- production replay-store and registration-store durability/concurrency evidence;
- deployment composition proof that production cannot select test fakes;
- restart, outage, replay, revocation, wrong-scope, and incident exercises;
- monitoring, alert delivery, operator ownership, and recovery runbooks;
- evidence that no credential issuance path creates or widens Foundation permissions;
- explicit Phase 6 operational acceptance and any required Owner approval.

## 9. Explicit non-authorization

This contract does not:

- select or procure a signing, identity, hosting, database, KMS, or HSM provider;
- authorize production keys, live credentials, subscriptions, paid usage, or financial commitments;
- create or widen Foundation permissions or provision production agent identities;
- authorize confidential-data transfer, production deployment, cutover, or launch;
- claim that current fake adapters or the existing issuer Protocol provide production cryptographic assurance.

The provider-neutral workload identity boundary in ADR-002 remains the governing design. Production implementation must remain behind the existing governance and Phase 6 acceptance gates.
