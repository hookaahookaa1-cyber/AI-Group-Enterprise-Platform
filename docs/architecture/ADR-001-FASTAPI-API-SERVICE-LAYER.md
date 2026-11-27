# ADR-001: FastAPI for the Python API Service Layer

- **Status:** Approved
- **Decision date:** 2026-11-27
- **Decision owner:** AI Group Owner
- **Scope:** Python API/application service layer for the current platform increment

## Context

AI Group is a multi-company / multi-business enterprise platform. TIA is its first operating business. The platform already has a Python domain foundation and Python is the approved primary language for agents, discovery, analysis and integrations.

The architecture requires API-first interfaces, shared application services, asynchronous messaging/events where appropriate, provider-neutral adapters, and separation between lightweight interfaces and long-running Python business/agent workers. The API framework must not become the domain model, system of record, workflow engine or provider lock-in boundary.

## Decision

Adopt **FastAPI** as the framework for the Python API/application service layer in the current implementation phase.

Use it to expose versioned, validated HTTP interfaces and compose existing application/domain services through explicit adapters. Keep business rules, identity policy, authorization decisions, audit records, tenant/business scoping, workflows and persistence in framework-independent platform modules.

## Why FastAPI

- Aligns with the existing Python-first domain and agent foundation.
- API-first design with type-driven request/response validation and OpenAPI documentation.
- Supports asynchronous I/O for API operations that call network services.
- Smaller and more focused than adopting a full-stack web framework solely to expose APIs.
- Does not require replacing the existing application services or committing to a hosting provider.

## Alternatives considered

### Django

Django offers an integrated ORM, migrations, authentication, sessions and admin interface. It is a strong option if the platform decides to make a single full-stack Django application the center of its web operations. That is not the current architecture: identity, governance, authorization, records and business services are already separate platform capabilities. Introducing Django now would add a second set of integrated conventions and components without a demonstrated need.

### Django Ninja

Django Ninja is a good typed API layer when Django is already selected. It does not remove the need to adopt Django itself, so it is not preferred for the current modular foundation.

### TypeScript edge API (e.g. Cloudflare Workers)

A TypeScript edge API remains a valid future option for lightweight edge routing, web-facing concerns or event ingress if measured requirements and provider evaluation justify it. It is not selected by this ADR and must not duplicate domain logic or become a required dependency of the Python business engine.

## Architectural boundaries

1. FastAPI is an HTTP/API adapter, not the enterprise platform itself.
2. Domain and application services remain callable without an HTTP server.
3. Long-running discovery, browser automation, analysis and agent tasks execute through workers/queues, not as request-bound background work.
4. Authentication and authorization must call the platform's approved identity and access-control services; framework defaults are not the authority source.
5. Enforce tenant/business scope and least privilege at service boundaries; never trust client-supplied scope without authorization.
6. Sensitive actions require existing approval policies and immutable audit evidence.
7. API versioning, idempotency, correlation IDs, bounded request sizes/timeouts/rate limits, structured errors and observability are required before operational acceptance.
8. Keep provider-specific hosting, database, queue, secret manager and billing choices out of this decision.

## Consequences

- A focused Python HTTP layer can be implemented without restructuring existing domain modules.
- The platform still needs explicit session security, CSRF protection where cookie-based browser sessions are used, secure OAuth callback handling, MFA/step-up, Owner enrollment and production hardening.
- FastAPI does not provide a ready-made enterprise identity/governance system; those remain platform responsibilities.
- A separate TypeScript edge layer may be added later only when justified by measured needs.

## Acceptance gates

This ADR approves the framework choice only. It does not mean an API has been implemented, tested, deployed or exposed publicly. Implementation requires isolated routes, service adapters, tests for authorization/tenant boundaries, security review and CI evidence. Production activation requires separate operational acceptance and any necessary Owner approval.
