# Central Tool Execution & Resource Governance

**Document type:** Shared Core architecture specification and implementation alignment  
**Status:** Owner-approved design direction; implementation remains governed by W0–W7 and existing approvals  
**Date:** 8 December 2026  
**Scope:** Shared Core tool execution, provider/model integration, usage governance and runtime capacity  
**Authority:** DEC-ARCH-002, applicable Owner decisions, Architecture Master Register and the canonical `MASTER_EXECUTION_PLAN.md`  
**Related:** `EXTERNAL_PROVIDER_INTEGRATION_CATALOG_AND_ADAPTER_LIFECYCLE.md`; `docs/implementation/TIA_TOOL_ADAPTER_EFFECT_FENCING_MATRIX.md`; `MASTER_EXECUTION_PLAN.md`; Issue #510; Issue #521

---

## 1. Decision

AI Group will govern external tool/provider consumption and shared runtime capacity through its **existing Shared Core execution, provider-integration, usage-accounting and runtime foundations**.

This is a cross-cutting responsibility, not a new engine, department, phase, microservice or parallel infrastructure stack. Departments and companies declare business intent, scope, priority and required capability; they do not create their own vendor quota, retry, cache or worker-management systems.

The implementation objective is deliberately practical:

1. Reuse existing authorized records and completed work when they meet the current task's scope and freshness needs.
2. Avoid unsafe duplicate execution and repeated external calls.
3. Respect the limits that actually apply to a provider account, project, credential, model or endpoint.
4. Prevent one workflow from exhausting shared workers, connections or other measurable runtime capacity.
5. Defer or stop work safely when quota, approval, provider health or local capacity does not permit execution.
6. Record usage and execution outcomes to the level supported by actual provider receipts and platform evidence.

**No new phase is created. No existing W0–W7 dependency is reordered. No provider, paid service, credential, external transfer or production operation is activated by this document.**

## 2. Architecture placement — use what already exists

The logical flow remains:

`Department / Company workflow`
→ `Canonical task and execution context`
→ `Existing Group Tool Engine / ToolBroker path`
→ `Authorization, policy and usage controls`
→ `Provider/model routing`
→ `Provider-neutral adapter`
→ `External provider or approved internal capability`

The repository currently has two distinct broker implementations with different scopes:

- **GroupToolBroker:** `src/group_operating_systems/tools/broker.py`, composed through `src/group_operating_systems/tools/foundation_context.py`. This is the Group operating-system tool boundary.
- **TIA ToolBroker:** `src/tia/agents/tool_broker.py`. This is a TIA-specific broker and must not be described as the universal Group broker.

The architecture must preserve these responsibilities and connect them through the approved Shared Core contracts where required. Do not create a third broker or duplicate authorization, audit, invocation-ledger or usage-accounting systems merely to make the paths look uniform.

### Existing components to reuse

| Existing component | Current responsibility | Governance use |
|---|---|---|
| GroupToolBroker and TIA ToolBroker | Tool invocation boundaries for their respective scopes | Preserve ownership; align common policy through existing contracts |
| Provider usage policy/guard: `src/ai_group_platform/usage.py` | Usage reservations, settlement and release semantics | Reuse and extend only for verified missing quota dimensions/scopes |
| Governed provider executor: `src/ai_group_platform/provider_execution.py` | Reserve-before-call and receipt-based settlement | Reuse as the provider execution accounting path where applicable |
| TIA model usage guard: `src/tia/agents/model_usage_governance.py` | Model-specific usage states and accounting | Keep distinct where model accounting semantics differ; do not duplicate provider usage records |
| Provider/model registries and routing: `src/tia/provider_tool_adapters.py`, `src/tia/agents/model_provider_registry.py`, `src/tia/agents/model_routing.py`, `src/tia/provider_registry.py` | Provider/adapter metadata, readiness and routing foundations | Extend routing inputs only where reliable quota/health/capacity data is available |
| TIA invocation ledger: `src/tia/agents/invocation_ledger.py` | Invocation identity, idempotency and uncertain outcomes | Reuse; do not create another effect ledger |
| Shared runtime: `src/ai_group_platform/runtime.py` | Outbox/inbox, scheduler, workers, leases, bounded retries and runtime health primitives | Reuse for task coordination and bounded execution; do not mistake worker backoff for provider rate limiting |
| Website fetch controls: `src/tia/website_intelligence/pinned_http.py` | Pinned website fetching and request safety | Preserve fetch/network controls and account for their resource cost separately from parser-provider usage |

These are implementation foundations, not proof that every central governance capability is complete or production-ready. The canonical execution plan and exact-head tests remain authoritative for status.

## 3. Governance requirements — minimum necessary behavior

### 3.1 Provider quota and usage

Track limits at the scope where the provider enforces them: provider, account, project, credential, model, service or endpoint as applicable. Several scopes may apply to one call. A shared credential must not be counted independently as a full quota by multiple departments.

Reuse the existing usage reservation and settlement contracts. Reserve before dispatch where the existing provider contract supports it. Distinguish confirmed usage from known non-consumption and uncertain outcomes. A client timeout alone is not proof that the provider did not process the request; preserve uncertainty for reconciliation rather than releasing the reservation blindly.

Do not create a new universal quota database or registry. Add only missing fields or scope behavior to the existing provider/usage contracts when a real provider integration demonstrates the need. Never store secret values in quota or usage records.

### 3.2 Rate limits, cooldown and routing

Rate limits and concurrent-request limits are different constraints. Respect documented/configured limits and provider response signals such as `Retry-After` when supplied. Apply bounded delay/backoff and re-check eligibility when queued work is dispatched.

A cooldown applies only to the affected provider/account/credential/model/endpoint scope supported by the evidence. Do not disable unrelated providers or workflows.

The existing router may use quota, readiness, health, latency, task class, quality, data sensitivity and approved cost where these inputs are available and trustworthy. Do not build speculative predictive routing or a separate routing service.

If no eligible provider is available, pause, queue, use an already approved compatible alternative, or return a clear degraded/unavailable result. **No automatic paid fallback** is permitted without the required Owner approval.

### 3.3 Local resource protection

Reuse existing worker, lease, queue, scheduler, health and runtime bounds. Apply bounded concurrency, queue depth, task lifetime and retry behavior at the narrowest shared resource boundary that can enforce them reliably.

Use measurable runtime signals (for example worker occupancy, queue age/depth, connection availability and process-level resource pressure) to defer or shed lower-priority work before saturation. Preserve capacity for essential health, recovery, audit and control operations where the runtime supports that separation.

Do not add precise per-task CPU/RAM accounting, a new resource-management service, a distributed scheduler or a second queue unless measured operating evidence shows the existing runtime cannot meet a necessary requirement. CPU/RAM attribution must not be promised where it cannot be measured reliably.

### 3.4 Deduplication and effect safety

Reuse the existing invocation identity, payload digest, idempotency and fencing mechanisms. A reusable request identity must include the material operation inputs and authorization/business scope. Never share results across Group/Company/Business boundaries or different data classifications.

For effectful operations, local deduplication is not destination-side idempotency. Preserve the stricter rules in `TIA_TOOL_ADAPTER_EFFECT_FENCING_MATRIX.md`: uncertain external effects are not blindly replayed and require reconciliation. Do not create a second invocation ledger.

### 3.5 Existing data before new calls

The execution path should first read the authorized canonical record/evidence, then reuse an existing result only when scope, provenance and task-specific freshness requirements are satisfied. Fetch only missing or stale information.

Use existing canonical repositories and evidence stores as the source of truth. This document does **not** require a new cache product, Redis, a parallel cache database or universal TTL values. Introduce a cache only if a measured workload demonstrates value and the design preserves authorization, provenance, freshness and invalidation semantics.

Freshness is domain-owned and task-dependent. A live shipment status and stable company identity data cannot share an assumed freshness rule. Do not invent universal expiry thresholds in the Tool Engine.

### 3.6 Retry, circuit breaking and observability

Reuse the existing worker retry/backoff and provider error contracts. Worker retry/backoff is not automatically provider rate limiting. Retry only transient failures that are safe to retry; do not blindly retry policy denials, malformed requests, authorization failures or uncertain external effects.

A provider-specific circuit breaker is optional, not a mandatory new subsystem. Add one only if observed failure patterns and recovery requirements justify it, using existing provider health/readiness and runtime mechanisms where possible.

Record provider/adapter identity, task correlation, routing reason, reservation/settlement state, result class, latency and deferral reason where existing audit/usage contracts support them. Separate estimated usage/cost from provider-confirmed values. Never log secrets or unnecessary sensitive payloads.

## 4. Known implementation boundaries to preserve

The following points must remain explicit in design and implementation:

- Provider usage governance already exists in `src/ai_group_platform/usage.py` and `src/ai_group_platform/provider_execution.py`; it is not yet evidence of one universal quota counter covering every Group department, provider account and local resource.
- TIA model usage governance is a distinct accounting concern. Do not collapse it into provider usage without a demonstrated contract need.
- The Event Worker has bounded retry/backoff and runtime coordination primitives. These do not, by themselves, establish provider rate limiting, cooldown, fair admission or global concurrency control.
- The TIA invocation ledger and broker idempotency controls provide local invocation/effect safety foundations. They do not prove atomic idempotency at every external destination or production-grade distributed coordination.
- In website inspection, the pinned HTTP fetch occurs before parser-provider usage reservation in the inspected adapter path. Treat website/network fetch consumption and parser/model consumption as distinct resource boundaries; do not double-charge the parser quota for the fetch.
- Existing provider registries and routing do not by themselves prove that shared quota remaining, provider cooldown and runtime congestion are all enforced in every routing decision.
- No common cache/freshness layer or universal local CPU/RAM budget enforcement should be claimed without exact implementation and test evidence.

The old reference to `TIA_TOOL_BROKER_NOTES.md` is intentionally removed because that exact repository document path was not located in the reviewed baseline. Use the actual broker source paths and the existing effect-fencing matrix instead.

## 5. W0–W7 implementation placement

This work is absorbed into the existing roadmap. The following mapping allocates responsibilities; it does not add gates or make every optional capability a prerequisite for unrelated work.

| Existing stage | Work relevant to this specification | Boundary / acceptance evidence |
|---|---|---|
| **W0 — Baseline reconciliation (active)** | Keep the source-backed inventory of brokers, usage guards, provider routing, invocation ledger, runtime controls and tests current. Record verified gaps and overlaps. | Documentation and evidence reconciliation only. Do not hold unrelated W0 work for speculative cache, circuit-breaker or resource-metering designs. |
| **W1 — Shared Foundation (open; Issue #521 blocks W2)** | Complete only the existing Foundation prerequisites: persistence/transaction ownership, trusted identity and exact-scope authorization, audit/witness/outbox and recovery contracts. Reuse existing usage and audit foundations where they fit. | This document adds no new W1 blocker and does not expand Issue #521. |
| **W2 — Canonical execution and shared services (after W1 acceptance)** | Place common execution/admission interfaces and cross-cutting policy at the existing Shared Core boundary. Connect Group and TIA broker paths to shared contracts without creating a third broker. Integrate provider usage reservations and existing runtime coordination where required. | Contract and integration tests prove scope, reservation ordering, uncertain outcomes, bounded execution and no duplicate ledgers/queues. |
| **W3 — Departmental P0 capabilities** | Departments declare capability, priority, scope and data requirements and consume the shared contracts. | No department-owned provider quota engine, cache or worker scheduler. Prove relevant P0 workflows against shared services. |
| **W4 — Company Factory (AD-066)** | Provision only selected shared capabilities and isolate Company/Business provider configuration, credentials, usage scopes and records. | Company isolation tests; no automatic credential or paid-provider activation. |
| **W5 — Cross-department scenarios and integrations** | Implement provider-specific quota/rate-limit/error behavior in the relevant adapters; address measured fetch, retry, deduplication or freshness gaps in the workflows that need them. | Adapter conformance and end-to-end tests for the accepted scenarios, including known failure and uncertain-outcome paths. |
| **W6 — Operations, security and continuity** | Monitor usage, quota exhaustion, queue age, worker pressure, provider health and degraded operation. Add only justified operational controls and runbooks. | Evidence from failure, restart, contention, recovery and representative load tests. Resource metrics must match what is actually measurable. |
| **W7 — Group enterprise acceptance** | Include applicable provider/resource governance evidence in the existing Group acceptance package. | Owner acceptance under the existing W7 criteria; this document does not redefine W7. |
| **After accepted W7 — TIA production integration** | Apply the same Group contracts to TIA's production commercial sources and outbound channels under TIA's separate approval gates. | Preserve the canonical execution plan: TIA production integration remains after accepted W7. |

## 6. Minimum acceptance checks

Only test capabilities that are implemented or required by an accepted workflow. At the relevant W2/W5/W6/W7 gates, the evidence should cover:

- Shared-account quota reservation and settlement where a provider quota is configured.
- Known non-consumption versus uncertain timeout handling.
- Rate-limit response and cooldown behavior where the provider exposes those semantics.
- Bounded worker/queue behavior under contention and saturation.
- Scope-safe invocation deduplication and no unsafe replay of uncertain effects.
- Reuse of canonical evidence without bypassing authorization or material freshness requirements.
- Provider failure/degraded handling and no unapproved paid fallback.
- Usage/audit records without secrets or sensitive payload leakage.
- Restart/recovery and representative load behavior on the integrated path.

Do not create a large standalone test program before the relevant integration exists. Add focused tests with each implementation slice, then include them in the existing canonical acceptance runners. A document, a unit test in isolation or a reference implementation does not establish production readiness.

## 7. Explicit non-goals

This specification does not authorize or require:

- A third ToolBroker, a universal optimization engine or a new department.
- A separate quota microservice, distributed cache, scheduler, queue or invocation ledger.
- Universal TTL values, speculative predictive routing or mandatory circuit breakers.
- Per-task CPU/RAM cost attribution where measurement is unavailable.
- Provider, model, hosting, database or cache product selection or activation.
- Paid usage, credentials, external data transfer, production deployment or live external effects.
- Cross-company reuse without the required scope and authorization.
- Reordering W0–W7 or advancing TIA production integration ahead of accepted W7.

---

**Decision summary:** Use the existing Group and TIA broker boundaries, provider usage/model accounting, invocation ledger, provider adapters and shared runtime. Close only evidence-backed gaps at their existing W0–W7 dependency point. Keep the design lean: no duplicate engine, ledger, queue, cache or quota service; no speculative controls; no new roadmap gate; and no automatic paid fallback.
