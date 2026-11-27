# Phase 1 — Identity & Authentication Integration Design

**Status:** Design baseline plus partial provider-neutral identity/session application wiring; production authentication remains unimplemented  
**Scope:** Holding Foundation identity boundary  
**Decision status:** Provider-neutral design. No identity provider, credential store, production session service, or deployment target is selected or configured by this document.

## 1. Purpose

Replace application-supplied actor identifiers with authenticated, trusted principals before any production use of authorization, approval, audit, or Owner-reserved controls.

The existing workforce registry and identity lifecycle remain domain records. They are not credentials and do not prove that a caller is the employee named in a request.

## 2. Security boundary

The production request path must be:

1. An external identity provider authenticates the human or service account.
2. The application validates the provider-issued credential using the provider's documented mechanism.
3. The application resolves the immutable external subject to exactly one internal PrincipalIdentity.
4. The application derives actor_id exclusively from that resolved identity.
5. Authorization evaluates identity status, workforce registration, active assignment, role-permission mapping, individual grant, business scope, and any required Owner approval.
6. The application records the derived actor, correlation ID, decision outcome, and relevant resource in the audit trail.

Caller-provided actor_id, reviewer_id, approver_id, owner_id, employee_id, role, or scope must never be accepted as proof of identity or authority. Such fields may be resource selectors only after independent authorization.

## 3. Identity mapping

Introduce a provider-neutral external identity mapping with these logical attributes:

- internal principal_id (stable, opaque identifier)
- provider_id / issuer
- external_subject (issuer-scoped immutable subject)
- principal_type (human or service)
- linked employee_id (nullable for non-workforce service principals)
- lifecycle status
- created_at / updated_at
- last_authenticated_at (optional operational metadata)

Uniqueness constraints:
- (provider_id, external_subject) is unique.
- A workforce employee may not be linked to multiple active human principals unless an explicit Owner-approved account-linking policy is later defined.
- Email, display name, phone number, Telegram username, and mutable profile claims are not identity keys.
- Provider subject changes require a controlled relinking workflow; never silently match by email.

The existing PrincipalIdentity model must be reconciled before implementation. Do not create a second competing identity registry if the current model can be extended safely.

## 4. Authentication adapter contract

Define an interface independent of any provider:

- authenticate(credential) -> AuthenticatedPrincipal
- validate_issuer_and_audience(principal)
- resolve_internal_principal(issuer, subject)
- revoke_or_disable_session(session_reference)
- health_check()

AuthenticatedPrincipal contains only verified claims required by the application: issuer, subject, audience, issued-at, expiry, authentication time, and approved authentication-strength metadata where available.

The adapter must reject:
- invalid signature or failed provider verification
- wrong issuer or audience
- expired or not-yet-valid credentials
- missing subject
- unsupported algorithms or key material
- revoked/disabled principals where revocation status is available
- ambiguous or unmapped external subjects

No custom password storage or home-grown token-signing system is to be introduced.

## 5. Session and token handling

- Prefer provider-supported authorization-code flow with PKCE for interactive clients, or the provider's recommended secure flow.
- Use short-lived access credentials and provider-supported refresh/session controls.
- Keep tokens in secure platform storage; never local logs, source code, Git history, query strings, or Telegram messages.
- Use Secure, HttpOnly, SameSite cookie protections when browser cookies are used.
- Apply CSRF protection to cookie-authenticated state-changing requests.
- Rotate session identifiers after authentication and privilege changes.
- Enforce idle and absolute session expiry according to an Owner-approved security policy.
- Logout must invalidate the local session and invoke provider revocation where supported.
- Service-to-service identities must use separate non-human principals and least-privilege credentials.

Exact token lifetimes, MFA requirements, session duration, and provider-specific settings remain open decisions until the provider and threat model are approved.

## 6. Owner authority

The current development identifier "OWNER" is not a production credential and must not confer production authority.

Production Owner authority requires:
- a verified authenticated principal explicitly mapped to the Owner authority record;
- a separate, auditable Owner enrollment/activation procedure;
- strong authentication and MFA where supported;
- explicit recovery and emergency lockout procedures;
- no inference from email address, repository ownership, Telegram identity, employee title, or first-user status.

Owner enrollment, transfer, suspension, recovery, and replacement are reserved decisions requiring the Owner's explicit approval and independent audit evidence. No bootstrap Owner is to be auto-created in production.

## 7. Authorization integration

All application entry points must receive a trusted request context created by authentication middleware. Domain services must not accept arbitrary actor strings from untrusted callers.

Authorization continues to require the existing independent gates:
1. active mapped principal and permitted identity lifecycle state;
2. registered employee (for workforce actions);
3. active assignment covering the target business;
4. active role-permission mapping;
5. active individual business grant;
6. exact-scope Owner approval for Owner-reserved actions;
7. any required separation-of-duties constraints.

Authentication does not imply authorization. A valid login alone grants no business access.

## 8. Telegram boundary

Telegram remains an interface/notification channel, not an identity provider or system of record.

Before Telegram commands can invoke privileged actions:
- bind the Telegram account/chat identity to an already authenticated internal principal through a one-time, expiring, single-use pairing flow;
- require explicit Owner approval for initial binding and sensitive account changes;
- verify Telegram webhook authenticity using the configured secret-token mechanism and restrict accepted update types;
- enforce an allowlist of bound accounts and chats;
- require step-up authentication or an out-of-band confirmation for sensitive Owner-reserved actions;
- prevent forwarded messages, usernames, display names, or chat IDs alone from proving Owner authority;
- audit pairing, unpairing, rejected commands, and sensitive command confirmations.

Telegram pairing must not bypass the main identity provider or turn a bot token into a human credential.

## 9. Audit and privacy

Record authentication success/failure, principal resolution, session creation/revocation, identity mapping changes, authorization allow/deny, Owner enrollment changes, and privileged actions.

Audit records must include timestamp, correlation ID, internal principal ID where known, action, resource/scope, outcome, and reason code. Never log raw credentials, access/refresh tokens, session cookies, private keys, or full sensitive authentication payloads.

Apply retention and access controls to authentication logs; avoid collecting unnecessary personal claims.

## 10. Failure behavior

- Authentication provider unavailable: fail closed for protected actions; do not fall back to caller-supplied actor IDs.
- Unknown or ambiguous principal: deny and create a security audit event.
- Revoked, suspended, or disabled identity: deny; preserve the existing rule that reactivation does not silently restore prior business grants.
- Invalid provider metadata or key rotation failure: deny protected access and raise an operational alert.
- Audit persistence unavailable: deny privileged state-changing actions rather than silently proceeding without required audit evidence.
- Emergency access: no implicit backdoor. Any break-glass process requires a separately approved, time-bounded, strongly authenticated, fully audited design.

## 11. Migration plan

1. Inventory every public application/service method that accepts actor_id, reviewer_id, approver_id, owner_id, or similar identity assertions.
2. Introduce a TrustedRequestContext type that can only be constructed by the authentication boundary.
3. Add provider-neutral external identity mapping and repository constraints.
4. Add authentication adapter contract and test doubles; keep test identities explicitly test-only.
5. Refactor authorization/governance entry points to consume trusted context rather than caller-supplied actor identifiers.
6. Add integration tests for invalid tokens, wrong issuer/audience, expiry, unmapped identities, spoofed actor IDs, cross-business access, suspended/revoked identities, Owner impersonation, SoD, replay, logout/revocation, and provider outage.
7. Select and configure a real identity provider only after comparing security controls, mobile usability, data handling, free-tier limits, exportability, and cost. Any paid service or billing activation requires explicit Owner approval.
8. Run security review and migration rehearsal before production credentials or real business data are introduced.

## 12. Acceptance criteria

- No protected route trusts actor identity supplied in request payloads or headers outside the verified authentication protocol.
- Issuer, audience, signature, expiry, and subject are validated.
- External subject maps unambiguously to one internal principal.
- Authentication and authorization are tested as separate controls.
- Suspended/revoked principals are denied across all entry points.
- Owner authority cannot be claimed through a string, username, email, Telegram chat ID, or first-user bootstrap.
- SoD and exact-business-scope controls remain effective after trusted identity integration.
- Credentials never appear in repository content, logs, or audit payloads.
- Provider outage and audit-store outage fail closed for privileged operations.
- All tests and security review evidence are linked to a commit before implementation is marked accepted.

## 13. Implemented reference controls and explicit remaining gaps

The following provider-neutral reference controls have been added to the Phase 1 FoundationApplication and supporting stores:

- External identity binding persistence in the SQLite reference repository, plus an in-memory development adapter.
- A CredentialVerifier protocol boundary; issuer, audience, subject, issued-at, not-before and expiry checks after the provider adapter returns verified claims.
- Resolution to an existing registered Employee and Active PrincipalIdentity; no auto-provisioning or Owner bootstrap.
- Context-derived authorization and governance entry points, with legacy actor-string APIs retained only for compatibility/development.
- Bounded identity sessions with SQLite persistence, expiry checks, self-logout, Owner-only administrative revocation, employee-scoped session inventory and bulk revocation.
- Automatic revocation of all active sessions when the linked workforce identity is suspended or revoked; reactivation does not revive old sessions.
- Authentication success/failure and session lifecycle audit events without recording raw credentials or bearer values.

These controls are reference implementation only. They do not create an identity-provider account, register a production Owner, provision credentials, configure MFA, implement a real provider cryptographic verifier, deploy HTTP/API middleware, implement browser cookie/CSRF protections, refresh-token rotation, provider back-channel logout, Telegram pairing, distributed session infrastructure, or establish a production security boundary. The trusted request context is still issued and validated in-process by the FoundationApplication instance.

## 14. Open Owner decisions

- Identity provider selection.
- Whether interactive access is web-only initially or includes a native/mobile client.
- MFA strength and step-up policy for privileged actions.
- Session idle/absolute timeout values.
- Owner enrollment and recovery procedure.
- Telegram pairing and step-up policy details.
- Audit/authentication event retention period.
- Whether service principals are required in the first production increment.

No provider or paid option is approved by this document.


## Provider Claim Shape Validation — Phase 1 Follow-up

- The reference authentication boundary now rejects verifier outputs that are not `VerifiedIdentityClaims`, malformed issuer/subject/audience values, non-integer or boolean time claims, inconsistent issued-at/expiry bounds, and not-before values outside the credential lifetime.
- Non-text credentials and malformed expected issuer/audience configuration are rejected explicitly. Malformed provider claim results are normalized to authentication failures so the application records the normal credential-free, correlation-aware failure audit event.
- This validates the shape and consistency of claims returned by the verifier; it does not implement or replace provider signature/cryptographic verification.
- External identity binding adapters now reject malformed or empty identifier fields and non-boolean active-state values; activation/deactivation cannot rely on Python truthiness (for example, the string `"false"`).
- The authentication boundary also verifies that the binding returned by the configured store is the expected binding type, matches the exact verified issuer and subject, has non-empty internal principal/employee IDs, and carries a real boolean active state.
- Every protected request now revalidates the resolved binding's exact issuer, subject, principal ID, employee ID and boolean active state against the trusted request context, not only at initial authentication.
- The in-process issued-context provenance registry now holds weak references and releases entries when callers drop request contexts, avoiding an unbounded strong-reference retention list. This remains process-local and does not replace production session infrastructure.


## External Identity Binding Deactivation — Phase 1 Follow-up

- Owner-controlled binding deactivation now requires a reason and atomically revokes every active session for the linked employee, with a per-session audit event and a binding-state audit event.
- Reactivating a binding changes only the binding state. Previously revoked sessions remain revoked; the employee must authenticate again to create a new session.
- On the SQLite reference repository, binding state, session revocations and audit events share one transaction. The in-memory adapter remains non-durable and does not claim rollback guarantees.
- The framework-neutral request boundary now records missing/blank credential attempts as `identity.authentication.failure` events with the validated request correlation ID and a generic reason; no credential material or caller-provided actor is recorded.
- If the request boundary's immediate post-authentication context check fails, the application now revokes the just-issued session (when the context is proven to have been issued by that application) and records a session-revocation audit event before recording the generic boundary denial. This prevents an unusable authentication attempt from leaving an active orphan session.


## Owner Decision — Google Sign-In Preparation — 2026-11-27

**Decision:** The Owner approved preparing Google OpenID Connect as the initial human sign-in provider for the Owner account. This approval is limited to implementation preparation and does not authorize paid subscriptions, billing activation, production credentials, production deployment, or launch.

- Google is the initial external authentication provider candidate for interactive Owner sign-in.
- The application must validate Google ID-token signatures and claims using the maintained google-auth library; it must verify issuer, exact OAuth client audience, expiry and immutable sub.
- Google issuer aliases are normalized to https://accounts.google.com only after successful library verification.
- The immutable Google sub is the external identity key. Email, display name and phone are profile/contact attributes only and must never be used for automatic account linking or Owner authority.
- Google authentication proves the external account identity only. The verified issuer+subject must be explicitly linked to an existing internal human PrincipalIdentity and workforce employee through a separately audited Owner enrollment procedure. No first-user bootstrap or email-based Owner inference is allowed.
- OAuth client ID, client secret (if required by the selected server flow), redirect URI and allowed origins are deployment configuration/secrets; they must never be committed to the repository.
- Interactive browser sign-in must use a supported secure OIDC flow with state, nonce and PKCE where applicable, plus HTTPS, CSRF protections, secure HttpOnly SameSite cookies, bounded local sessions, logout/revocation and MFA/step-up policy for Owner-reserved actions.
- The current implementation increment adds a Google ID-token verifier adapter and contract tests only. It does not yet provide an OAuth redirect/callback, nonce/state lifecycle, web/API middleware, browser session cookies, MFA enforcement, production Owner binding, or deployment.

**Pending Owner-supplied setup input:** the Google account to be enrolled must be identified during a secure enrollment ceremony. Do not ask for or store a Google password, verification code, ID token, client secret or recovery code in chat or GitHub. The Owner will complete Google account authorization through the eventual secure sign-in interface.

**Cost boundary:** No Google Cloud billing account, paid product, subscription or paid API is required or activated by this code change. The OAuth consent/client configuration step must be reviewed for applicable Google terms and any requested scopes before use. Use only the minimum openid, email, and profile identity scopes unless a separately approved feature requires more.


## Google OIDC verifier — merged and CI-verified — 2026-11-27

- PR #136 merged to `main` as commit `1b6d3af9dec7344ded37c85e352ccd1e15604f4e`.
- GitHub Actions run [46034356527](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46034356527) completed successfully; the Foundation `unit-tests` job and `Run foundation unit tests` step both succeeded.
- This confirms CI execution of the configured Foundation unit-test workflow and the deterministic Google adapter contract tests in that commit. It does not prove a live Google token exchange or production login.
- Remaining implementation sequence: (1) framework-neutral, durable, single-use OIDC authorization transaction handling for state, nonce and PKCE; (2) a reviewed HTTP callback/middleware integration using the repository's eventual application framework; (3) secure browser session cookie, CSRF, logout/revocation and session rotation; (4) Owner MFA/step-up and explicit issuer+subject enrollment; (5) production security review and deployment acceptance.
- Do not choose or activate an HTTP framework, hosting service, secret manager, paid provider or production OAuth client without an evidence-based architecture review and any required Owner decision. Keep all credential and Owner-binding operations out of chat and GitHub.


## OIDC authorization transaction core — merged and CI-verified — 2026-11-27

- PR #138 merged to `main` as commit `14867334b08d7e94e67d16bd50b73941b56da383`.
- GitHub Actions run [46035044415](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46035044415) completed successfully; the Foundation `unit-tests` job and test step succeeded.
- The reference implementation now persists a digest of random OIDC state, a random nonce and PKCE verifier; it derives an S256 challenge, enforces a bounded transaction lifetime and consumes each valid state atomically once against a configured HTTPS redirect URI.
- This is not an HTTP callback or a complete OAuth flow. Remaining work includes authorization URL construction, secure code exchange and nonce validation, callback error handling, application middleware, browser session/CSRF/logout controls, MFA/step-up, Owner enrollment and production infrastructure review.


## Secure Browser Session Resumption and CSRF — Reference Increment

- New authenticated sessions include a cryptographically random CSRF token. The Foundation session store persists only its SHA-256 digest; the raw value is never stored in the database or audit trail.
- The FastAPI login callback issues a host-only Secure/HttpOnly session cookie and a separate host-only Secure readable CSRF cookie, both SameSite=Lax and Path=/.
- Session resumption validates the opaque session ID, active session/expiry, exact external identity binding and active workforce identity before issuing a fresh in-process TrustedRequestContext.
- State-changing HTTP requests must present the CSRF token in both the CSRF cookie and X-CSRF-Token header; the value is then checked against the digest stored with the active session.
- Logout requires the CSRF dependency, revokes the current Foundation session and clears both cookies.
- Sessions created before CSRF digest support are rejected by the new session-resumption path; they must authenticate again.
- This remains a SQLite/in-memory reference session design. Distributed session storage, key management, cookie deployment review, MFA/step-up and production security acceptance remain outstanding. No protected business API route is enabled by this increment.
