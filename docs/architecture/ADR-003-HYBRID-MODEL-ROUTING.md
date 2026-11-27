# ADR-003: Workload-Centric Hybrid Model Routing and Control Plane

**Status:** Proposed implementation baseline — Owner direction recorded; no provider activation authorized.  
**Date:** 2026-11-27  
**Scope:** Shared AI Group model routing, model registry, workload assignment, evaluation, and dashboard control requirements.

## Decision direction

AI Group will use a provider-neutral, workload-centric model gateway. A workload is a stable business/agent capability (for example, TIA outreach drafting or commercial analysis), not a vendor name. The active provider/model is configuration data, so an authorized administrator can change it from the central management surface without changing agent code.

Model routing is independent of agent identity and must support assignment at role, skill, or task-class level. A workload can have one primary target and an explicitly configured ordered fallback list. No unconfigured fallback is permitted.

## Initial candidate allocation for evaluation (not production activation)

| Workload / capability | Initial candidate | Rationale and constraints |
|---|---|---|
| High-volume friendly correspondence, tone variants, multilingual drafting | Gemini 3.5 Flash-Lite | Evaluate for speed and cost on bounded, factual drafts; output must be checked against source facts and approved templates. |
| Routine extraction, normalization, classification, summaries, first-pass research synthesis | Gemini 3.5 Flash-Lite | Suitable pilot hypothesis for repetitive, schema-bound tasks; every output remains subject to deterministic validation and evidence checks. |
| Moderate-complexity reasoning and structured analysis | Gemini Flash family | Route only after task-specific evaluation; use strict contracts, bounded context and confidence/unknown handling. |
| Complex commercial analysis, quantitative/technical analysis, code generation and engineering | GPT family | Higher-capability candidate; quantitative calculations must be deterministic code where possible, not model arithmetic alone. |
| Independent final assessment / high-impact review | Claude family | Optional second-opinion reviewer for selected high-impact tasks; not a universal last step and not an authority override. |
| Deterministic calculations, policy enforcement, schema validation | Application code / SQL / rules engine | Do not spend model tokens on work that deterministic software can perform more reliably. |

This allocation is a hypothesis for evaluation, not a claim that a particular model has passed TIA benchmarks. The exact model IDs, versions, prices, quotas, privacy terms and context limits must be verified at the time of each pilot.\n\n**Important pricing clarification:** Google DeepMind's Gemini 3.5 Flash-Lite model card lists a price of $0.30 per 1M input tokens and $2.50 per 1M output tokens. Google's Gemini API pricing page currently lists free-tier access for selected models (including Gemini 3.1 Flash-Lite and Gemini 3.5 Flash) but does not list Gemini 3.5 Flash-Lite in its model pricing table. Therefore, this project must treat Gemini 3.5 Flash-Lite as **paid-priced / free-tier availability unconfirmed**, not promise that its API use is free. The lower-cost free-tier comparator can be evaluated separately, subject to the exact currently available model and data-use policy. See:\n- https://deepmind.google/models/model-cards/gemini-3-5-flash-lite/\n- https://ai.google.dev/gemini-api/docs/pricing

## Control plane and Owner Dashboard

The central AI Group management dashboard must expose an **AI Model & Agent Management** area with:

- Agent/workload registry: business, department, agent role, skill/task class, input/output contract and data classification.
- Model/provider registry: provider, exact model/version, local/free/paid tier, capabilities, context window, availability, privacy/data-use classification, pricing, quota, rate limits, status and last verification date.
- Workload assignment matrix: primary model, ordered approved fallbacks, allowed data classifications, quality threshold, latency target and spend policy.
- Safe model switching: versioned configuration changes, validation, preview/dry-run, approval where required, audit log, effective time and one-click rollback.
- Evaluation cockpit: common synthetic/anonymized benchmark sets, accuracy, factuality, evidence discipline, structured-output pass rate, Arabic/English quality, latency p50/p95, quota use and cost per accepted task.
- Operations: provider health, quota remaining, rate-limit state, error rates, queue/degraded status, usage by business/agent/model and alerting.
- R&D recommendations: candidate models, source-backed comparison, privacy/security review, evaluation results, estimated ROI and pilot recommendation.

The dashboard changes configuration records, never source code. Secrets are stored separately in the approved secret store; they are never displayed in the dashboard or logs.

## Routing and safety rules

1. Choose by workload policy, data classification, model capability, current availability, quota, latency, measured quality and cost.
2. Free-tier services are never eligible for business-confidential or restricted data. A provider's published data-use terms must be checked before classification approval.
3. Paid targets require a separately verified Owner approval and spend policy. No automatic paid fallback, quota overrun or subscription activation.
4. Fallbacks must be explicit in the route configuration and independently satisfy data, capability and spend rules.
5. If no target is eligible, pause, queue or use a documented degraded/manual path. Never silently send data to a less trusted provider.
6. The model cannot relax agent contracts, evidence rules, tool permissions or human approval gates.
7. Tool calls remain mediated by the Tool Broker. Model selection never grants a capability.
8. Every execution records workload, provider/model/version, route position, data classification, policy decision, latency, usage, evaluation/validation outcome and cost where known.
9. Keep deterministic calculations and hard policy decisions in application code; use models for interpretation, extraction, drafting and bounded reasoning.
10. Model quality is task-specific. Do not route every request through Claude for a final opinion; invoke it only for selected review classes with measurable benefit.

## Continuous AI Research & Development

The AI Research, Innovation & Technology Intelligence function owns continuous market scanning and comparative evaluation, and supplies evidence-backed recommendations to the CEO/Owner. It does not activate providers, grant access, alter production routes or authorize paid use. Technology & AI Systems implements only approved changes. Learning & Development receives validated guidance and training updates.

Research cadence should be configurable (weekly scan, monthly comparative report, and event-triggered alerts for material model releases, pricing, quota or policy changes). Research records must include source/date, model version, benchmark dataset/version, reproducible results, costs, privacy terms, risks, and recommendation status.

## Implementation sequence

1. Add workload/target/route contracts and deterministic routing tests.
2. Add persisted, versioned configuration with approval, audit and rollback.
3. Expose read/write APIs under existing Owner/authorized-admin permissions.
4. Add the dashboard management and evaluation views.
5. Add provider adapters one at a time after privacy and cost review.
6. Run synthetic/anonymized evaluations before any real-data pilot.
7. Enable live usage only after separate explicit provider, data-handling and spend approvals.

## Explicit non-authorization

This ADR does not approve any paid provider, provider credentials, free-tier use with confidential data, production routing, or outbound commercial communications. Gemini 3.5 Flash-Lite is the first low-cost candidate to evaluate, not an activated dependency.
