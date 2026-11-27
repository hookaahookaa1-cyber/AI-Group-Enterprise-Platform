# ADR-006: AI Intelligence & Model Operations as a Shared Enterprise Domain

- **Status:** Proposed — requires Owner review and approval
- **Date:** 2026-11-27
- **Scope:** AI Group shared platform; all current and future companies, departments, agents, and approved AI-enabled workflows
- **Related decisions:** ADR-003 (Hybrid Model Routing), ADR-004 (Evidence-backed Model Candidate Catalogue), ADR-005 (Model Evaluation History)

## 1. Context and problem

AI Group is designed as an AI-native enterprise. AI agents are part of its workforce and depend on model capabilities for interpretation, research, reasoning, extraction, drafting, analysis, and task execution. Model choice, availability, quality, privacy, cost, and operational reliability therefore affect the capability and continuity of the enterprise itself.

Treating model selection as a small setting inside an individual agent or business application would create duplicated provider integrations, fragmented policy, inconsistent evaluation, weak cost visibility, and avoidable provider lock-in. TIA is the first business using these capabilities, but the underlying intelligence infrastructure must be shared and governed centrally.

The existing model catalogue, routing configuration, evaluation archive, recommendation service, and Owner dashboard are useful foundations. They do not yet constitute a complete operational domain: provider adapters, ongoing source research, secure runtime composition, metering, operational health, and end-to-end production controls remain incomplete.

## 2. Proposed decision

Establish **AI Intelligence & Model Operations (AIMO)** as a first-class shared platform domain under central AI Group governance.

AIMO provides governed intelligence capabilities to every AI Group company and agent through stable, provider-neutral contracts. Business systems consume the service; they do not independently own provider credentials, invent routing policies, or bypass shared data and spend controls.

AIMO is a shared enterprise capability, not a separate business company and not a synonym for a model-provider account.

## 3. Mission and outcomes

AIMO is responsible for:

1. Maintaining an evidence-backed, versioned registry of model and provider capabilities.
2. Researching the AI market and monitoring official changes to models, prices, limits, terms, and availability.
3. Selecting eligible models for each workload using explicit policy and measured evidence.
4. Providing provider-neutral adapters and consistent request/response contracts.
5. Evaluating models against versioned, task-specific benchmark datasets.
6. Enforcing data classification, privacy, security, and provider eligibility before data leaves AI Group.
7. Metering usage, latency, failures, quotas, and attributable costs.
8. Providing reliability controls, explicit fallbacks, circuit breaking, and safe degraded paths.
9. Giving the Owner a clear view of intelligence capability, quality, cost, risks, and pending decisions.
10. Recommending improvements without self-authorizing provider activation, paid spend, or production policy changes.

## 4. Capability boundaries

AIMO consists of the following coordinated capabilities. These are logical capability areas; they do not require one microservice per area.

### 4.1 Model and Provider Registry
- Provider and model identities, exact version identifiers, lifecycle status, and supported modalities.
- Context limits, structured-output/tool support, throughput and rate-limit observations.
- Pricing, quota, region, retention, training-use, and data-processing terms where verified.
- Source URL, publisher, checked/retrieved timestamps, source revision, verification state, and freshness.
- Append-only revisions; unknown facts remain explicitly unknown.

### 4.2 AI Research & Technology Intelligence
- Official-source monitoring for releases, deprecations, pricing, policy, quotas, and incidents.
- Candidate discovery and comparative research.
- Reproducible benchmark plans and source-backed recommendation reports.
- Configurable periodic scans and event-triggered alerts.
- Research recommendations are advisory; they cannot change runtime configuration.

### 4.3 Workload Registry and Model Routing
- Stable workload identifiers independent of vendor/model names.
- Assignment at business, agent role, skill, or task-class level.
- Explicit primary target and ordered, policy-eligible fallback targets.
- Routing based on capability, data classification, measured quality, availability, latency, quota, and cost policy.
- Versioned configuration, validation, preview, approval, audit, and rollback.
- No silent or unconfigured fallback.

### 4.4 Provider Adapter Runtime
- Provider-neutral request and response contracts.
- Provider-specific adapters isolated behind the shared interface.
- Timeouts, bounded retries, idempotency where applicable, cancellation, and normalized errors.
- Structured output validation and evidence/contract checks.
- Provider credentials held only in an approved secret-management boundary.
- Model output never grants tools or permissions; tool access remains controlled by the Tool Broker and application policy.

### 4.5 Evaluation & Quality Assurance
- Versioned benchmark datasets and workload-specific acceptance criteria.
- Synthetic/anonymized evaluation by default; controlled real-data evaluation only after approval.
- Schema validity, factual/evidence discipline, task quality, language quality, latency, usage, and cost.
- Comparable reports only where dataset and evaluation conditions match.
- Separate model-generated self-assessment from independently verified ground truth.
- Evaluation results inform recommendations; they do not automatically promote or activate models.

### 4.6 Security, Privacy & Governance
- Data classification before provider selection and before any outbound transmission.
- Provider eligibility based on approved data categories, region, retention, training-use, and contractual terms.
- Least-privilege access, secret isolation, audit trails, retention rules, and incident handling.
- Restricted/confidential data is denied by default unless the Owner-approved policy explicitly permits the provider and processing path.
- Free-tier access is not presumed safe for business-confidential data.
- Provider/model approval, data-transfer approval, and spend approval are separate controls.

### 4.7 Cost, Quota & Usage Operations
- Usage attribution by company, business, department, agent, workload, provider, and model.
- Input/output tokens or provider-equivalent units, request counts, latency, estimated/actual cost, and currency.
- Budgets, per-workload limits, provider caps, alerts, and hard-stop behavior.
- Unknown or unverified prices must not be reported as exact cost.
- Paid usage requires explicit Owner approval and configured limits; no automatic paid fallback or quota overrun.

### 4.8 Reliability & Continuity
- Provider health and availability observations.
- Timeouts, bounded retries, circuit breakers, and explicit fallback eligibility.
- Queue/pause/manual degraded paths when no safe target is available.
- No fallback may weaken data classification, security, evidence, quality, or spend requirements.
- Provider outages must not cause duplicate commercial actions or lost business tasks.

## 5. Ownership and governance

- **Owner / CEO:** approves domain policy, provider activation, confidential-data eligibility, paid spend ceilings, material routing changes, and production readiness.
- **AI Group central platform governance:** owns shared contracts, domain standards, access boundaries, audit requirements, and cross-company consistency.
- **AI Research, Innovation & Technology Intelligence:** researches, verifies sources, benchmarks, and submits recommendations.
- **Technology & AI Systems:** implements adapters, routing, security controls, observability, and approved changes.
- **Business owners / department leads:** define workload outcomes, acceptance criteria, and business-specific constraints.
- **AI agents:** consume approved workload capabilities and may report issues; they cannot approve providers, spend, data transfers, or policy changes.

A recommendation, benchmark score, catalogue status, or successful test is not itself an authorization.

## 6. Shared-service contract and isolation

Every consumer invokes AIMO through an explicit workload identity and a governed request contract containing, at minimum:
- business/company and agent/workload identity;
- task class and requested capability;
- data classification and permitted processing boundary;
- input schema and expected output schema;
- correlation/idempotency metadata;
- applicable deadline and cost policy reference.

AIMO returns a normalized result with:
- validated output or a typed failure/degraded result;
- provider/model/version actually used;
- route and fallback position;
- validation/evaluation metadata where applicable;
- usage and cost metadata where available;
- correlation and audit references.

Company and business boundaries must be enforced in authorization, configuration, usage reporting, and audit queries. Shared infrastructure must not imply shared access to another business's prompts, source documents, outputs, or commercial records.

## 7. Lifecycle and change control

The proposed model lifecycle is:

1. **Discovered:** candidate identified; source evidence may be incomplete.
2. **Verified:** material provider/model facts checked against authoritative sources.
3. **Evaluated:** benchmarked on a named dataset and workload.
4. **Recommended:** research/evaluation evidence supports a proposed use.
5. **Approved:** Owner or delegated authority approves the defined scope, data class, and spend policy.
6. **Configured:** versioned workload assignment is prepared and validated.
7. **Pilot:** limited, monitored, reversible usage within the approved scope.
8. **Active:** explicitly enabled for the approved workloads and data classes.
9. **Restricted / Deprecated / Retired:** eligibility reduced or removed with migration and audit history.

Transitions are governed and auditable. No automatic transition from discovered, verified, evaluated, or recommended to approved or active is permitted.

## 8. Operating model and automation

AIMO should support event-driven operations and scheduled research/health work. Existing recurring-scheduler infrastructure stores fixed-interval schedules and publishes due events, but does not itself run a background process. A separately supervised worker/runner must invoke scheduler ticks and process the resulting events.

Scheduled work must be idempotent, observable, retry-bounded, and auditable. Research jobs should use official sources and documented access methods. No paid data feed, provider API, browser automation, or external crawling service is implied by this ADR.

## 9. Architecture and implementation principles

- Provider-neutral contracts; no business agent imports a provider SDK directly.
- Shared control plane with independently scalable workers/adapters where justified.
- Explicit separation of research catalogue, workload routing configuration, runtime secrets, evaluation evidence, and usage ledger.
- Durable event/outbox processing for scheduled and asynchronous work.
- Append-only evidence and audit history for material decisions.
- Deterministic code for arithmetic, policy enforcement, permissions, and schema validation.
- Model outputs are untrusted inputs and must be validated before downstream action.
- Observability includes quality, latency, availability, cost, queue health, and policy denials.
- Portability and reversibility are design requirements, not optional future clean-up.

## 10. Security and financial non-authorization

This proposed ADR does **not**:
- select or activate any provider or exact model version;
- authorize API credentials, paid subscriptions, paid API calls, or spend;
- authorize sending confidential or restricted business data to any provider;
- authorize automatic paid fallback, quota overrun, or self-modifying routing;
- authorize production deployment or external commercial communications.

Each of those requires a separate, explicit Owner approval with scope and limits.

## 11. Delivery phases

### Phase A — Domain foundation
- Confirm domain ownership, contracts, data classifications, lifecycle, and decision rights.
- Map existing catalogue, routing, evaluation, recommendation, and dashboard components to AIMO.
- Resolve Owner application composition and supported Foundation session identity APIs.

### Phase B — Evidence and research operations
- Build the official-source registry, source freshness model, and append-only observation history.
- Connect scheduled refresh to a supervised worker/runner.
- Surface stale facts, material source changes, and recommendations for Owner review.

### Phase C — Secure runtime and measurement
- Complete provider-neutral adapter contract, policy gate, usage ledger, budgets, and observability.
- Add provider adapters only after separate provider/data/spend approval.
- Validate with synthetic or explicitly approved non-confidential test data.

### Phase D — Controlled pilots and operational readiness
- Run scoped pilots with hard budgets and manual stop controls.
- Validate failure, fallback, audit, isolation, and recovery behavior.
- Connect the Owner dashboard to the composed runtime.
- Require end-to-end operational evidence before production designation.

## 12. Acceptance criteria

The domain is not considered operational until all applicable criteria are demonstrated:

1. A business agent can request a named workload without depending on a vendor SDK.
2. Policy rejects a request whose data classification is not eligible for the selected provider.
3. Routing selects only configured, eligible targets and never silently falls back.
4. Paid calls are impossible without explicit approval and an enforced budget.
5. Every attempt has a durable audit/correlation record and attributable usage metadata.
6. Source facts show provenance and freshness; stale or unknown facts are not presented as verified.
7. Benchmark reports identify dataset version, workload, model version, and limitations.
8. Provider failure results in a safe retry, eligible explicit fallback, or documented degraded path.
9. Company/business access boundaries are tested.
10. Owner can inspect and approve material changes, and can roll back safely.
11. Integration and security tests cover the composed application, not only isolated service units.
12. Operational dashboards and alerts expose failures, spend, latency, and policy denials.

## 13. Open questions for Owner review

These remain deliberately open and should be decided only when the relevant implementation stage is ready:

- Whether AIMO is named as a central platform department or a platform domain reporting directly to the Owner.
- Which approval rights, if any, may later be delegated to named human executives.
- Which providers and data classifications may be approved for each pilot.
- Initial spend ceilings, alert thresholds, and hard-stop policy.
- Whether model research cadence should be weekly, monthly, or event-driven by category.

## 14. Consequences

**Positive:** one governed intelligence foundation for all AI Group businesses; consistent quality and privacy controls; transparent costs; reduced lock-in; reusable research and evaluation; safer model changes.

**Trade-offs:** additional central governance and platform work; slower activation where evidence or approval is missing; operational complexity for usage accounting, data classification, and provider reliability.

**Decision required:** Owner review and approval of the domain direction and its governance boundaries before treating this ADR as an approved architecture decision.
