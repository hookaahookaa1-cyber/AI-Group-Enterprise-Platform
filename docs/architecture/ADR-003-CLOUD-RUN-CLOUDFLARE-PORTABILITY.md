# ADR-003 — Cloud Run Runtime, Cloudflare Edge, and Provider Portability

**Status:** Approved by Owner — architecture target only  
**Date:** 2026-11-27  
**Scope:** AI Group shared platform and all current/future businesses, including TIA.

## Context

AI Group requires a dependable execution environment for Python application services, asynchronous workers, browser automation and long-running agent tasks. It also benefits from an optional edge layer for user-facing delivery and request ingress. The platform must remain evolvable: infrastructure providers may change as workload, cost, security, latency, availability or product requirements change.

The approved platform principles already require provider-neutral domain/application logic, explicit adapters, externalized configuration/secrets, durable workflows, auditable authorization and no automatic paid fallback.

## Owner-approved decision

1. **Primary runtime target — Google Cloud Run.** Use Cloud Run as the initial target for containerized Python API services and asynchronous/background workers, including browser automation where operationally appropriate.
2. **Optional edge target — Cloudflare.** Cloudflare may provide edge-facing capabilities such as static/web delivery, edge routing, caching or request ingress where useful. It is not the system of record and is not required for core business logic or agent execution.
3. **Provider-neutral core.** Domain rules, application use cases, workflow state machines, authorization policy, audit contracts and business data models must not depend directly on Cloud Run, Cloudflare or any single infrastructure vendor.
4. **Replaceable adapters.** Hosting, queue, database, object storage, secrets, identity bootstrap, observability, browser execution and external provider integrations must be accessed through explicit contracts/adapters. Provider-specific code belongs in infrastructure/adapter packages and composition/configuration layers.
5. **Portable contracts and data.** Use documented interfaces, versioned event/task envelopes, stable identifiers, exportable data formats and migration/restore procedures. Avoid proprietary features in core domain models; where a managed feature is selected, isolate it behind an adapter and document an exit path.
6. **No hidden fallback.** Provider failover or migration must be an explicit, tested operational procedure. The system must not silently switch to a paid provider or create billable resources.
7. **Configuration-driven composition.** Environment-specific provider selection is performed at composition time. Business behavior and authorization semantics must remain consistent across adapters.
8. **Security remains Foundation-governed.** Provider-native identity is evidence of workload origin, not business permission. Foundation remains authoritative for principal binding, role assignment, scope, capability grants, approvals and audit.
9. **Applies beyond TIA.** These principles govern the shared AI Group platform and all businesses built on it, not only the first TIA deployment.

## Workload identity bridge for Cloud Run

Cloud Run's native service identity is the preferred initial bootstrap proof for a deployed workload. It must not be treated as the platform's internal single-use workload credential.

The intended exchange is:

1. A Cloud Run service obtains a Google-signed, audience-bound identity token for the internal credential-exchange endpoint using its dedicated service account.
2. The exchange endpoint validates signature, issuer, audience, service-account subject, time claims and the registered workload-to-agent binding. It fails closed for unknown, disabled or mismatched workloads.
3. After checking the configured workload registration, the endpoint issues a short-lived internal workload credential with a unique credential ID, bounded lifetime (target 10–15 minutes, never exceeding the current verifier policy), exact audience and workload subject.
4. Existing replay protection and Foundation authorization validate that internal credential and re-check the exact active agent identity, role assignment, business scope and capability at each tool invocation.
5. Credentials are obtained just in time and never persisted in tasks, prompts, logs or audit payloads. The exchange endpoint itself is protected and audited without recording bearer tokens.

This exchange is an architectural contract only. It does not yet exist as a production service.

## Portability and exit requirements

Before a provider adapter is accepted for production, it must demonstrate:
- contract conformance and the same authorization/audit behavior as the reference adapter;
- idempotency, retry, timeout, cancellation and dead-letter semantics;
- tenant/business isolation and least-privilege identity;
- backup, restore, export and a documented migration/rollback path;
- measurable cost, capacity, latency and reliability characteristics;
- observability and incident/reconciliation behavior;
- no provider-specific credential or secret leakage into core records.

A provider replacement requires a tested migration plan and explicit operational approval. Portability does not mean every provider is interchangeable without engineering work; it means dependencies are bounded, data is recoverable, and replacement is feasible without rewriting the domain core.

## Consequences

- Cloud Run is the approved initial hosting/runtime target; Cloudflare is an optional edge layer.
- This decision does not select a production database, queue, object store, secrets manager, model provider, browser provider or external data source.
- No cloud project, billing account, paid service, domain, DNS, production resource, credential or deployment is created or activated by this ADR.
- Cloud Run and Cloudflare adapters must be implemented and tested before any production operation.
- Local/reference implementations remain valid for development and deterministic testing.
- The platform must retain a documented route to alternative container runtimes, edge providers and managed infrastructure.

## Owner decision

**Approved by the Owner on 2026-11-27.** Approval covers Cloud Run as the initial runtime target, Cloudflare as an optional edge layer, and provider-neutral/replaceable architecture principles across AI Group. It does not authorize paid activation, cloud account/resource creation, production credentials, deployment, external outreach or launch.

## References

- Cloud Run service-to-service authentication: https://docs.cloud.google.com/run/docs/authenticating/service-to-service
- Cloud Run service identity: https://docs.cloud.google.com/run/docs/securing/service-identity
- Cloudflare Workers: https://developers.cloudflare.com/workers/
- Cloudflare Queues: https://developers.cloudflare.com/queues/
