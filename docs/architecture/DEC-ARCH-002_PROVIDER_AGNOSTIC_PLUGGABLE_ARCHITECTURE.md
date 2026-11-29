# DEC-ARCH-002 — Provider-Agnostic, Pluggable & Replaceable Architecture

- **Status:** Approved by the Owner
- **Decision ID:** DEC-ARCH-002
- **Scope:** TIA and shared AI Group Enterprise Platform capabilities
- **Decision date:** 2026-11-29
- **Related decision:** DEC-ARCH-001 (preserve AD-001 through AD-073; architecture closure remains subject to completion of details, dependencies, and tests)

## 1. Decision

The platform SHALL be designed so that infrastructure, platform services, and external capability providers can be selected, replaced, upgraded, or removed through explicit, versioned integration boundaries, without requiring business-domain logic to be rewritten around a provider's proprietary API.

Provider neutrality is a platform design constraint, not a commitment to support every provider or to operate multiple providers simultaneously.

The architecture SHALL avoid unnecessary dependence on any single vendor, model family, cloud, database, search engine, browser service, identity provider, messaging service, storage service, or observability stack.

## 2. Required architectural properties

1. **Stable contracts:** Each replaceable capability SHALL expose an internal, versioned contract owned by the platform. Provider-specific request/response formats, SDK types, errors, and lifecycle details SHALL remain inside its adapter.
2. **Ports and adapters:** Domain and application services SHALL depend on platform interfaces, not directly on provider SDKs or provider-specific data models.
3. **Configuration-driven selection:** Provider selection and routing SHALL be externalized into validated configuration and policy. Provider names, endpoints, model identifiers, and credentials SHALL NOT be scattered through business logic.
4. **Capability-aware routing:** An adapter SHALL declare its supported capabilities, constraints, limits, regions, data handling properties, and contract versions. The platform SHALL validate required capabilities before assigning work. It SHALL NOT silently downgrade required behavior.
5. **Conformance testing:** Every provider adapter SHALL pass the relevant contract/conformance suite, including success, failure, timeout, rate-limit, malformed response, cancellation, and retry/idempotency behavior where applicable.
6. **Health and readiness:** The platform SHALL distinguish configured, authenticated, healthy, ready, degraded, and unavailable states. A health check alone SHALL NOT establish functional compatibility.
7. **Controlled switching and rollback:** Provider changes SHALL be versioned, auditable, validated before activation, and reversible where technically safe. Switching SHALL define handling for in-flight work, retries, state, caches, and provider-specific artifacts.
8. **Data portability:** Platform-owned business data and canonical records SHALL remain exportable independently of a provider. Provider-specific data formats SHALL be mapped through explicit, versioned transformations. Data migration SHALL include validation and a recovery/rollback plan.
9. **Security continuity:** Replacing a provider SHALL NOT transfer, broaden, or implicitly grant permissions. Credentials remain in approved secret/identity systems; least privilege, tenant/business isolation, audit, data-residency, privacy, and retention controls continue to apply.
10. **Operational transparency:** The active provider, adapter version, contract version, configuration revision, routing decision, and switch/rollback events SHALL be observable and auditable without logging secrets or sensitive payloads.
11. **Graceful degradation:** When a compatible alternate is unavailable, the platform SHALL fail closed for security-sensitive or correctness-critical work, or expose an explicitly approved degraded mode. It SHALL NOT silently change semantics.
12. **Lifecycle independence:** Provider-specific implementation details SHALL be replaceable without changing stable business identifiers, task contracts, evidence provenance, or platform-owned domain records.

## 3. Capability coverage

The rule applies, where relevant, to:

- AI model inference, embeddings, reranking, and other AI capabilities;
- web search, discovery, crawling, extraction, and browser automation;
- database engines, queues, event buses, and workflow/runtime services;
- cloud hosting, compute, networking, and deployment services;
- object/file storage, backup, and archival services;
- identity, authentication, and authorization integrations;
- messaging, notifications, and user interaction channels;
- monitoring, logging, tracing, alerting, and audit export.

This list is illustrative and does not select or approve any vendor.

## 4. Switching classes

Each capability SHALL document its supported switching mode:

- **Hot switch:** safe to change without interrupting active work, where proven.
- **Rolling switch:** new work moves to the new provider while existing work drains under controlled rules.
- **Maintenance-window switch:** requires a planned pause, migration, or coordinated cutover.
- **Non-portable / constrained:** a provider-specific capability or data dependency prevents transparent replacement; the limitation, exit plan, and owner-visible risk SHALL be documented before adoption.

The term “seamless” means controlled change with preserved contracts, data integrity, security, and recoverability. It does not promise zero downtime or lossless migration where the underlying technology cannot guarantee it.

## 5. Provider onboarding and replacement acceptance

Before a provider is enabled for production use, the responsible team SHALL provide:

- capability and constraint declaration;
- adapter implementing the approved contract;
- conformance and integration test evidence;
- security, privacy, residency, retention, and terms review appropriate to the data and workload;
- cost, quota, rate-limit, and operational assessment;
- data export/import and exit assessment where state is stored externally;
- switching, in-flight work, rollback, and failure-handling runbook;
- monitoring and audit coverage.

A replacement SHALL additionally pass compatibility checks against existing task contracts and persisted data. Production activation and any paid commitment remain subject to the existing approval and financial-control decisions.

## 6. Non-goals and safeguards

- This decision does not require two providers for every capability.
- It does not require the platform to implement a universal lowest-common-denominator API.
- It does not guarantee that provider-specific advanced features are portable; such features must be represented as explicit optional capabilities and guarded by policy.
- It does not authorize provider selection, paid subscriptions, new permissions, data transfers, production cutovers, or external commitments.
- It does not override Foundation authorization, business isolation, evidence-first requirements, human approval gates, or audit controls.

## 7. Acceptance criteria for new or materially changed components

A component is not considered architecturally compliant unless reviewers can verify:

1. business logic consumes a platform-owned contract rather than a provider SDK;
2. provider-specific behavior is isolated in an adapter;
3. provider selection is validated configuration/policy, not hard-coded business logic;
4. required capabilities and unsupported behavior are explicit;
5. adapter conformance tests run and their results are recorded;
6. provider failure and unavailable-alternate behavior are defined;
7. state/data portability and switching class are documented;
8. security, authorization, audit, and rollback behavior remain intact during replacement.

Exceptions require a documented architecture decision with scope, rationale, risk, compensating controls, and an exit/reassessment condition.

## 8. Relationship to existing architecture

This decision establishes a cross-cutting architectural principle. It does not renumber, replace, or silently amend AD-001 through AD-073. Detailed Architecture Decisions and their implementation dependencies remain governed by DEC-ARCH-001 and the architecture review process.

