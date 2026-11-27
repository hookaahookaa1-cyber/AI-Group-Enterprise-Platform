# FastAPI API Foundation — Implementation Notes

**Status:** Initial reference implementation; not production-ready.  
**Architecture decision:** ADR-001 (Approved).  
**Scope:** HTTP adapter foundation only.

## Implemented in this increment

- FastAPI is added as a bounded project dependency (fastapi>=0.115,<1).
- src/ai_group_api/app.py provides an application factory and an importable ASGI app.
- API documentation is versioned under /api/docs and /api/openapi.json.
- GET /api/v1/health/live reports only that the HTTP process responds; it makes no dependency-readiness claim.
- GET /api/v1/health/ready uses the existing provider-neutral HealthRegistry. It returns HTTP 503 until at least one explicitly registered critical check is healthy, and returns 503 when a critical check is unhealthy or unknown.
- The health registry and an optional health-check callback are injected into the app factory, allowing the composition root to run real platform probes without coupling the API to storage or providers.
- Readiness fails closed if a probe raises an exception; internal exception details are not returned.
- ASGI correlation middleware validates an incoming X-Correlation-ID against a bounded character/length policy, generates a new ID for invalid or absent values, binds it to the existing Foundation ContextVar for downstream audit correlation, and returns it in the response header.
- Unit tests cover route registration, liveness semantics, empty-registry behavior, healthy readiness, critical dependency failure, probe exceptions, and correlation ID propagation/replacement.
- CI installs the declared project dependencies before running the existing full unittest suite.

## Deliberate non-goals

This increment does not implement authentication, authorization middleware, Owner enrollment, OAuth callback/session handling, CSRF, business routes, request persistence, production health probes, deployment, hosting, CORS policy, rate limiting, or external provider integrations. No business operation is exposed by this API increment.

## Security and architecture boundaries

- The API layer is an adapter; domain/application services remain framework-independent.
- No client-supplied tenant or Business scope is trusted.
- No identity is inferred from email, headers or first registration.
- No framework-default user or role is treated as platform authority.
- Liveness is intentionally separate from readiness.
- Readiness must be composed from actual, bounded platform checks before deployment; the default empty registry is not ready.
- Long-running agent, browser, search and analysis work remains worker/queue work, not HTTP request-bound execution.

## Next implementation increments

1. Define a composition root that injects existing platform services and health probes without creating a second system of record (the callback seam now exists).
2. Add request correlation and structured error handling with bounded request metadata.
3. Implement authentication integration only after the platform OIDC authorization-code/PKCE and secure session design is completed.
4. Add authorization dependencies that call the Foundation's trusted identity and Business-scoped access services; never accept raw caller scope as authority.
5. Expose narrowly scoped read-only endpoints first, then approved write workflows with idempotency and audit requirements.
6. Add HTTP-level integration tests for authorization, isolation, validation, rate limits and failure behavior before any deployment.

**Acceptance boundary:** CI passing for this increment would verify the API foundation code and tests only. It would not establish live authentication, production readiness, public exposure or launch approval.