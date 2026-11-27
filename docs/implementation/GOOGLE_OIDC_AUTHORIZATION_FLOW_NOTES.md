# Google OIDC Authorization-Code Flow — Implementation Notes

**Status:** Framework-neutral reference flow with deterministic tests; no OAuth client is configured and no browser/API login route is enabled.

## Implemented

- GoogleOIDCClientConfig validates a configured client ID, HTTPS authorization endpoint and HTTPS redirect URI.
- The initial scope allowlist is limited to openid, email and profile; additional Google API scopes are rejected.
- GoogleOIDCLoginService.start creates a server-side single-use state/nonce/PKCE transaction and builds the Google authorization URL with S256.
- The callback service consumes state before processing success or provider error, preventing replay.
- The injected authorization-code exchanger receives the exact redirect URI, client ID and PKCE verifier. Any client secret must be loaded by the concrete adapter from a secret manager/environment, never from source code or chat.
- The returned ID token is verified by GoogleCredentialVerifier and its nonce is compared in constant time with the original transaction nonce.
- Only after nonce validation does the flow delegate to FoundationApplication.authenticate, which resolves the verified issuer+subject to an explicitly enrolled active internal identity, persists the bounded reference session and writes the authentication audit event.
- Tests cover authorization URL parameters, PKCE, nonce match/mismatch, provider error, missing code, state replay, redirect URI binding and minimum scopes.

## Optional FastAPI transport adapter

An opt-in FastAPI router now exposes the start and callback paths only when a configured GoogleOIDCLoginService is injected. The callback returns a generic authentication result and sets a host-only Secure/HttpOnly/SameSite=Lax session cookie. The router is not mounted by default. It does not add protected business routes, session-resume middleware or logout; those must be implemented with CSRF and live session validation before any authenticated business API is exposed.

## Security boundary and remaining gaps

- The flow service is not an HTTP route. A future FastAPI callback must validate query parameters, handle provider errors, avoid reflecting untrusted values, set Secure/HttpOnly/SameSite cookies, rotate session identifiers and enforce CSRF on state-changing cookie-authenticated routes.
- No OAuth client ID/secret, allowed origin, production redirect URI, cookie domain, session timeout policy or deployment configuration is committed or activated.
- No client secret is required by this interface signature; a concrete confidential-client exchanger must load and use its secret from approved secret storage.
- The Foundation reference session store is currently SQLite or in-memory; production distributed session/rotation/revocation controls and MFA/step-up remain outstanding.
- Explicit Owner issuer+subject enrollment remains mandatory. The flow does not infer Owner identity from email or first login.
- The callback must be mounted only behind the trusted authentication boundary. Do not expose a generic endpoint that accepts raw Google ID tokens from clients.

**Acceptance boundary:** The code and tests validate a provider-neutral OAuth code/PKCE orchestration and nonce check using injected test adapters. They do not prove a live Google authorization, production browser login, secure cookie session or launch readiness.