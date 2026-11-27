# Phase 3 — Group Operating Systems: Modular Architecture Baseline

**Status:** Phase 3 authorized by Owner on 2026-11-27; initial design baseline.  
**Scope:** Provider-neutral, zero-cost reference implementation. This document is an implementation boundary, not evidence that the systems described here have been built or deployed.

## 1. Architecture objective

Deliver the Group's operating capabilities through small, cohesive modules with explicit responsibilities and stable interfaces. The system must remain understandable, testable, and maintainable as the Group adds businesses. Enterprise governance must not become an excuse for premature microservices, duplicated frameworks, or a monolithic application.

## 2. Modularity rules

1. **Modular monolith first:** begin with one deployable application boundary and independently testable modules. Do not introduce networked microservices unless scale, isolation, ownership, security, or availability requirements demonstrate a real need.
2. **One responsibility per module:** each module owns a cohesive business capability and its application rules. Avoid giant files, catch-all managers, and cross-module implementation imports.
3. **Explicit contracts:** modules communicate through typed application interfaces and versioned events where asynchronous interaction is justified. No module reaches into another module's private tables or internal classes.
4. **Dependency direction:** domain rules do not depend on databases, web frameworks, Telegram, AI providers, or hosting vendors. Adapters implement interfaces at the edges.
5. **Data ownership:** each module owns its records and repository boundary. Cross-module reads use published query interfaces; cross-module changes use explicit commands/events.
6. **Shared kernel stays small:** identity, authorization, audit, approval references, business scope, time/ID utilities and event contracts may be shared foundations. Business-specific rules remain in their owning module.
7. **No automatic agent-per-function design:** organizational roles and software modules are not the same thing. Creating a department, job, or workflow does not automatically create a separate AI agent or service.
8. **No premature infrastructure:** use the simplest adequate local/reference adapters. No broker, distributed database, microservice fleet, paid provider, production host, or external monitoring is introduced without a demonstrated requirement and required Owner approval.
9. **Fail safely:** authorization, business isolation, approval gates, idempotency and audit evidence are enforced at module boundaries, not left to UI behavior.
10. **Replaceable adapters:** persistence, identity, messaging, search, AI, browser, storage and notification providers remain replaceable without rewriting domain logic.

## 3. Initial logical module map

| Module | Owns | Explicitly does not own |
|---|---|---|
| Group Registry & Structure | Group/business registry, organizational units and reporting relationships | Employee lifecycle or access grants |
| Workforce | Employee, job, assignment, lifecycle and performance records | Permission policy or approval decisions |
| Task & Workflow | Tasks, assignments, status transitions, workflow orchestration references | Final authority rules or business data owned elsewhere |
| Governance & Decisions | Policies, decision register, delegation references and approval evidence | Execution of the underlying business task |
| Finance & Commitments | Budgets, cost records, commitments and financial control workflows | Provider billing activation or payments without approval |
| Knowledge & Records | Documents, knowledge records, version/provenance metadata and retention references | Unapproved production object storage |
| Operations Control | Incidents, operational status, service health references and escalation | Provider-specific telemetry implementation |
| Executive & Mobile Operations | Mobile-first views, summaries, command intake and notifications | System of record or bypass of authorization |
| Shared Platform Foundation | Authentication boundary, authorization checks, business scope, audit, event contracts and configuration interfaces | Department-specific business workflows |

This is a logical boundary map, not a requirement for nine deployable services. Modules may share a process and database initially while retaining ownership and interface boundaries.

## 4. Repository and code organization

Use a capability-oriented package structure. Keep each module's domain, application interface, and infrastructure adapter separated where the module's complexity justifies it. Prefer small files organized by concept over one file per system or one giant file for the entire platform.

Illustrative target structure (adapt to the repository's existing conventions; do not mechanically move working code without tests):

```text
src/
  group_registry/
    domain/
    application/
    infrastructure/
  workforce/
    domain/
    application/
    infrastructure/
  task_workflow/
    domain/
    application/
    infrastructure/
  governance/
    domain/
    application/
    infrastructure/
  finance/
    domain/
    application/
    infrastructure/
  knowledge/
    domain/
    application/
    infrastructure/
  operations/
    domain/
    application/
    infrastructure/
  executive_operations/
    application/
    adapters/
  platform/
    identity/
    authorization/
    audit/
    events/
    configuration/
tests/
  unit/
  integration/
  architecture/
```

The structure is illustrative, not a mandate to create empty directories or over-layer simple code. Existing repository language and conventions remain authoritative.

## 5. Testing and review boundaries

- Unit-test each module's domain rules independently.
- Integration-test only the contracts and persistence boundaries that connect modules.
- Maintain architecture tests for forbidden dependency directions, cross-business data isolation, and prohibited imports across private module internals.
- Review changes by module and responsibility. A pull request should represent one cohesive change, not a batch of unrelated subsystems.
- Keep migrations additive and owned by the relevant data module; shared schema changes require explicit cross-module review.
- Run focused tests during development and the agreed integrated batch suite at the planned checkpoint. CI must run on every PR and after merge.
- A completed module is not automatically accepted: record implementation evidence, test runs, known limitations and the relevant Owner gate.

## 6. Phase 3 delivery slices

1. Group Registry & Organizational Structure.
2. Workforce records and assignment lifecycle.
3. Task management and workflow lifecycle.
4. Governance/policy/decision/approval integration with existing Foundation controls.
5. Knowledge and records metadata, provenance and access boundaries.
6. Finance and commitment control references, with no payment execution.
7. Mobile-first executive operations and Telegram adapter contracts, without making Telegram a database.
8. Cross-module integration, architecture checks, acceptance evidence and Phase 3 gate.

Sequence and split slices further based on actual dependencies. Do not implement every module in one giant PR.

## 7. Definition of done for each slice

- Clear module owner, responsibility and public interface.
- Business scope and authorization enforced on every protected operation.
- No direct writes to another module's private persistence.
- Unit and relevant integration tests pass in CI.
- No secrets or provider-specific assumptions embedded in domain code.
- Documentation states what is implemented, what is only designed, and what remains deferred.
- PR scope is cohesive and independently reviewable.
- No paid service, deployment, external commitment or regulated action is activated without explicit Owner approval.

## 8. Explicit non-goals

This baseline does not authorize production identity provider selection, paid hosting, database/broker/storage procurement, external AI/search/browser subscriptions, autonomous 24/7 operation, financial transactions, legal incorporation, or commercial commitments. It does not require microservices, Kubernetes, or one AI agent per department.

---
**End of Phase 3 Modular Architecture Baseline**
