# Central Tool Execution, Provider Quota & Resource Governance

**Document type:** Cross-cutting architecture decision-support and implementation recommendation  
**Status:** Owner-requested design direction; proposed repository specification pending review/acceptance  
**Date:** 8 December 2026  
**Scope:** AI Group Shared Core, Tool Engine / ToolBroker, provider/model gateways, adapters, queues and shared execution infrastructure  
**Execution authority:** Existing W0–W7 plan and approved governance decisions remain controlling  
**Related:** DEC-ARCH-002; DEC-PROV-001; DEC-GROUP-004; Issue #510; Issues #521 and #455; `MASTER_EXECUTION_PLAN.md`; `EXTERNAL_PROVIDER_INTEGRATION_CATALOG_AND_ADAPTER_LIFECYCLE.md`; `TIA_TOOL_BROKER_NOTES.md`; `TIA_TOOL_ADAPTER_EFFECT_FENCING_MATRIX.md`; `W0_GROUP_INTELLIGENCE_DATA_DOMAIN_AND_SOURCE_REGISTER.md`

---

## 1. Executive decision

AI Group shall manage external tool, model and provider consumption through a **centrally governed execution path**, rather than allowing each department, company or agent to independently implement its own quota, cooldown, retry, caching, concurrency and resource policies.

The central path is a responsibility of the existing Shared Core execution architecture—principally the Tool Engine / ToolBroker and the provider/model gateway and adapter lifecycle—not a new standalone optimization engine and not nine separately configured departmental subsystems.

The target behavior is to:

- Reuse valid data and completed work before issuing another external request.
- Avoid duplicate or concurrent equivalent requests where safe.
- Respect provider, account, project, model, credential and organization limits.
- Schedule work around rate limits, cooldown windows and time-based free-tier quotas.
- Protect the Group's CPU, memory, connection pools, storage and worker capacity.
- Prioritize work and apply bounded queues, timeouts, retries and backoff.
- Route only to eligible providers under quality, privacy, availability, quota and approved-cost policies.
- Measure actual use and make routing/consumption decisions observable and auditable.
- Fail safely when limits, budgets, capacity or provider health do not permit execution.

**Important sequencing decision:** reconcile current implementation evidence during W0; incorporate the complete central requirements into the relevant Shared Core / Tool Engine design before that design is treated as final; implement only the missing pieces in the existing W1–W7 dependency order and appropriate execution slices; and prove behavior through acceptance tests before production use. This document does not create a new phase or authorize production activation.

## 2. Why this is an enterprise requirement

Consumption is not only a financial concern. A free API or self-hosted tool can still consume scarce resources and create operational risk.

The platform must manage at least four distinct constraint classes:

1. **Provider-side limits:** requests per second/minute/day, concurrent requests, token limits, account/project quotas, model-specific quotas, payload limits and provider maintenance/outages.
2. **Time-window entitlements:** free-tier hourly/daily/monthly allowances, rolling windows, reset times, cooldown periods and trial restrictions. A quota that resets after a window must not be treated as an unlimited resource.
3. **Local infrastructure capacity:** CPU, RAM, disk, database connections, sockets, worker slots, queue depth, network bandwidth and process/runtime limits.
4. **Business and governance limits:** task priority, data classification, company/business scope, approved spend, permitted providers, human approvals and operational deadlines.

A service being free does not mean that unlimited calls are safe. Repeated calls can exhaust quotas, slow other workflows, increase memory and connection pressure, create queue backlogs or make critical tasks wait behind low-value work.

## 3. Architecture placement and boundaries

### 3.1 Required execution path

The intended logical path is:

`Department / Agent workflow`
→ `Canonical task and execution context`
→ `Central Tool Engine / ToolBroker`
→ `Policy and admission controls`
→ `Provider / Model router`
→ `Provider-neutral contract and adapter`
→ `External provider or approved internal capability`

Shared supporting services provide usage records, quota state, cache/reuse, scheduling and resource telemetry. They must be consumed through stable contracts and must not become separate policy implementations inside every department.

### 3.2 Responsibilities

| Layer | Responsibility |
|---|---|
| Department / company workflow | Declare business intent, task priority, required capability, deadline and data classification; do not implement vendor quota logic |
| Tool Engine / ToolBroker | Enforce common invocation policy, authorization, admission, execution limits, audit and safe outcome handling |
| Provider/model gateway and router | Select an eligible provider/model/adapter using capability, health, remaining quota, rate limits, privacy, latency, quality and approved cost |
| Provider adapters | Translate the stable platform contract; expose provider-specific limits and error semantics; implement provider-specific idempotency/reconciliation where supported |
| Shared usage/quota state | Track reservations, confirmed use, reset windows, cooldowns and uncertainty at the correct scope |
| Shared cache/reuse layer | Return only data/results that satisfy the request's scope, freshness, provenance and authorization requirements |
| Runtime/worker infrastructure | Enforce local capacity limits, bounded concurrency, queue limits, timeouts and graceful degradation |
| Finance / governance | Own approved financial limits and policy; do not duplicate runtime enforcement in departmental workflows |

The central policy must be lightweight and must not become a serial bottleneck. It should use short, bounded admission checks and the existing persistence/transaction contracts. Expensive work must not be performed while holding shared database locks. Do not introduce a permanently running scheduler, new broker product, distributed cache or separate service unless measured requirements demonstrate that the existing runtime cannot meet them.

### 3.3 Do not confuse centralization with one global counter

Limits must be tracked at the scope at which they actually apply. Depending on the provider, that may be:

- Provider-wide public limit.
- Account, organization or project.
- Credential/API key.
- Model or service/endpoint.
- Region or deployment.
- Individual adapter or capability.
- Local AI Group runtime / worker pool.
- Group-approved financial budget.

A single provider may impose several simultaneous limits. The admission decision must respect all applicable scopes. Separate departments must not each believe they own the full quota of the same shared account or credential.

## 4. Required central capabilities

The following are target requirements, **not claims that every capability already exists**.

### 4.1 Provider and model quota registry

Maintain versioned provider capability and limit metadata, including provider/service/model identity, account/project reference, credential reference (never the secret itself), applicable scopes, quota dimensions, reset semantics, concurrency caps, verification time, source/evidence and activation state.

Limits may be documented, configured, observed or inferred. Preserve the evidence type and confidence; do not silently treat an observed temporary limit as a guaranteed provider contract. Revalidate limits when provider behavior changes.

### 4.2 Usage reservation and settlement

Where an operation consumes a scarce quota, reserve capacity before dispatch when the provider's semantics permit it. Record a stable operation identity and distinguish:

- Reserved / admitted.
- Dispatched.
- Confirmed usage.
- Rejected before dispatch.
- Failed with known non-consumption.
- Outcome unknown / reconciliation required.
- Released or expired reservation.

Do not release a reservation merely because the client timed out: the provider may have processed the request. Unknown outcomes require provider-specific reconciliation or conservative accounting. Do not claim exact token/cost settlement unless provider receipts and metering support it.

### 4.3 Rate limits and cooldown scheduling

Support request-rate and concurrency limits separately. Respect fixed, rolling and provider-signaled reset windows, including `Retry-After` or equivalent response metadata when available.

When a limit is reached:

1. Stop new requests that would violate the limit.
2. Calculate the earliest eligible retry/admission time from verified limit data.
3. Queue, defer, downgrade to an approved local path, or return a clear unavailable/degraded result according to task priority.
4. Avoid synchronized retry storms by applying bounded exponential backoff and jitter where appropriate.
5. Re-check the quota at dispatch time; a queued task must not assume that a previous admission remains valid indefinitely.

Cooldown is scoped to the affected provider/account/key/model/endpoint as applicable, not automatically to every provider or every workflow.

### 4.4 Concurrency and queue admission

Use bounded concurrency at the correct resource scope. Queue policies must define maximum depth, maximum wait, task expiry, priority/fairness, cancellation, deduplication interaction and behavior when full.

Protect critical work from starvation. A large low-priority batch must not consume every worker or hold every connection. Avoid unbounded in-memory queues. Queue persistence and distributed coordination must follow W1/W2 decisions rather than introducing a parallel task system.

### 4.5 Resource budgets and backpressure

Define configurable operational ceilings and warning thresholds for applicable resources, including CPU, memory, database connections, worker slots, queue depth, disk and network/egress where measurable.

The runtime should use admission control and backpressure before saturation. It must be possible to pause or shed low-priority work while preserving essential health, recovery, audit and control-plane operations. Do not promise precise per-task CPU or RAM attribution unless the runtime can measure it reliably.

Resource policies must distinguish:
- Hard safety limits that reject or defer work.
- Soft thresholds that reduce concurrency or trigger warnings.
- Reserved capacity for critical control/recovery work.
- Per-workflow limits where needed to prevent one workload from monopolizing shared capacity.

### 4.6 Request deduplication and idempotency

Detect equivalent in-flight or recently completed requests only when their semantic identity is safely defined. A deduplication key must include all material inputs: capability/operation, canonical payload digest, relevant scope, provider/model/version and freshness requirements.

Never merge requests across Group/Company/Business authorization boundaries or across different data classifications. Never reuse a result for a different payload merely because the text looks similar.

For effectful operations, local request deduplication is not a substitute for destination-side atomic idempotency and monotonic fencing. Continue to apply the stricter contracts in `TIA_TOOL_ADAPTER_EFFECT_FENCING_MATRIX.md`. Ambiguous external effects remain non-replayable until reconciled.

### 4.7 Cache and result reuse

Before making a new external call, check whether a valid result or source record already exists and can be reused.

A cache/reuse decision must consider:
- Exact scope and authorization.
- Canonical request identity and material parameters.
- Source/provider and adapter version.
- Data timestamp, freshness policy and expiry.
- Provenance and evidence references.
- Data classification and retention rules.
- Whether the result is safe to reuse for the current purpose.

Support explicit freshness classes (for example, immutable/reference data, slowly changing data, time-sensitive market/operational data and live status). A cache hit must not be treated as proof that data is still current when the business decision requires fresh evidence.

Prefer reusing canonical records and existing repositories over copying data into another store. Cache only where it improves performance without creating a competing source of truth.

### 4.8 Retry, circuit breaker and degraded operation

Retries must be limited, classified and idempotency-aware. Retry only errors that are plausibly transient and safe to retry. Respect provider retry guidance. Do not retry authorization failures, malformed requests, policy denials or ambiguous side effects blindly.

Circuit breakers should temporarily stop calls to a failing provider/adapter after defined failure signals, allow controlled recovery probes, and expose a clear degraded state. Provider fallback is allowed only when the alternative satisfies the same capability, data/privacy, scope and approval requirements.

**No automatic fallback to a paid provider or paid model without the required Owner approval.** This preserves the existing Owner-confirmed provider-agnostic Bridge rule.

### 4.9 Usage metering and observability

Record enough metadata to answer:
- Which task/workflow/company and authorized scope consumed the resource?
- Which provider/account/project/model/adapter and contract version were used?
- Why was this provider selected or rejected?
- Was the request served from canonical data/cache or dispatched externally?
- What quota was reserved/consumed/released, and what remains uncertain?
- How many retries occurred, what latency/result class was observed, and why was work deferred?
- Which local resource threshold or queue policy affected admission?

Avoid secrets, raw sensitive payloads and unnecessary personal data in logs. Usage/cost attribution must be honest about estimated versus provider-confirmed values.

## 5. Data reuse and freshness policy

The preferred order for a workflow is:

1. Read the authorized canonical record or evidence already held by AI Group.
2. Reuse a valid previously retrieved result if its scope, provenance and freshness satisfy the current task.
3. Reuse an existing in-flight request for the exact same safe semantic operation, if permitted.
4. Retrieve a missing or stale subset rather than re-fetching an entire dataset.
5. Call an external provider only for the remaining information gap.
6. Persist the new result and its provenance/freshness so later workflows can reuse it.

Batch retrieval is encouraged when the provider and business contract support it, but batch size must remain bounded. Large responses should be paginated/streamed or processed in controlled chunks rather than loaded without limits into memory.

A freshness policy must be domain-specific. For example, stable company identity data and a live shipment status cannot share the same time-to-live. The responsible business domain owns the meaning of freshness; the central engine enforces the declared policy and records the decision.

The W0 Group Intelligence source register remains the source inventory and data ownership reference. This document does not create a new Group-wide data warehouse, bypass company/business authorization, or replace source repositories.

## 6. Routing policy

The router may select among already approved and configured providers based on:

1. Required capability and contract compatibility.
2. Data classification, privacy, jurisdiction and allowed processing location.
3. Authorization and task scope.
4. Provider health and functional readiness.
5. Remaining quota and cooldown state.
6. Local capacity and concurrency.
7. Quality/accuracy and task-specific evaluation evidence.
8. Latency/deadline.
9. Approved financial policy and measured cost.

Routing must be explainable and auditable. A cheaper or free provider is not automatically better if it is unreliable, unsafe or materially lower quality. A paid provider is never enabled merely because free quota is exhausted.

## 7. Implementation sequence and change-control decision

This work is integrated into the existing W0–W7 plan. It is not a new phase, parallel engine or reason to reorder the accepted dependency graph.

### Stage A — W0: current-state reconciliation (now)

- Inventory the current ToolBroker, ToolRegistry, provider/model gateways, provider adapters, usage reservations/receipts, invocation ledgers, task/worker coordination, caches, source repositories and runtime controls.
- For every capability in Section 4, record exact source files, contracts, tests and evidence.
- Classify each item as implemented and tested, partially implemented, design-only, absent, or unknown.
- Identify overlapping mechanisms and decide which existing component owns each responsibility.
- Trace current usage reservation ordering, including costs incurred before a reservation is made.
- Record known gaps without assuming that absence from one search proves absence from the repository.

**Exit:** a source-backed gap matrix exists and no duplicate subsystem is proposed without a documented reason.

### Stage B — Before finalizing the relevant Shared Core / Tool Engine design

- Add the central admission, quota, cooldown, concurrency, resource, deduplication, cache/freshness, retry, circuit-breaker and metering contracts to the existing design.
- Define transaction boundaries, failure semantics, persistence ownership and coordination requirements consistently with W1/W2.
- Define provider/account/key/model quota scopes and how multiple limits compose.
- Define the interface between ToolBroker, provider router/adapters and usage accounting.
- Define which policies are centrally enforced and which facts are declared by domain workflows/providers.

**Gate:** do not mark the relevant Tool Engine/provider-gateway design final until these cross-cutting requirements and their owners/interfaces are reconciled. This is a design-completeness gate, not permission to start a new implementation stream.

### Stage C — Implement only verified gaps in the existing execution order

- Reuse existing usage reservations, typed receipts, invocation ledger, audit and provider contracts where they already satisfy the requirement.
- Extend existing components through backward-compatible contracts and focused slices.
- Implement the smallest missing shared capability at the dependency-safe point in W1/W2 or the relevant later gate.
- Keep provider-specific behavior in adapters; keep business workflows free of vendor-specific quota logic.
- Do not add a second task queue, second invocation/effect ledger, parallel cache source of truth or separate quota microservice without an evidence-backed architectural need.
- Do not block unrelated W0 reconciliation or approved Group-engine work while a future production provider remains unselected.

### Stage D — Pre-production verification

Run deterministic tests and, when authorized, sandbox/infrastructure tests for:
- Simultaneous requests competing for the same quota.
- Multiple departments sharing one account/key quota.
- Fixed and rolling quota windows and reset boundaries.
- Cooldown and provider-supplied retry timing.
- Reservation, success, known failure and ambiguous timeout accounting.
- Duplicate in-flight and repeated completed requests.
- Same idempotency key with changed payload.
- Cache freshness, invalidation and authorization isolation.
- Queue saturation, cancellation, expiry, fairness and recovery after restart.
- CPU/memory/connection/worker pressure and backpressure.
- Provider outage, circuit opening/recovery and safe fallback.
- Prohibition of unapproved paid fallback.
- Usage/audit completeness without secrets or sensitive payload leakage.

**Acceptance:** tests must run against the actual integrated execution path and relevant persistence/coordination adapters. Unit tests alone or a design document do not establish production readiness. Record test evidence, environment, limitations and exact commit/PR. Production acceptance remains subject to the existing W1–W7, security, operational and Owner gates.

## 8. Non-goals and explicit prohibitions

This specification does not:

- Create a new department, phase, agent, standalone optimization engine or duplicate ToolBroker.
- Select or activate a paid provider, model, hosting service, database, queue or cache product.
- Authorize spending, credentials, external data transfer, production deployment or live external side effects.
- Replace the canonical task/workforce, persistence, authorization, audit or provider integration architecture.
- Permit cross-company data reuse without the required authorization.
- Permit stale cached data to replace fresh evidence where freshness is material.
- Treat a local deduplication record as proof of remote idempotency.
- Promise exact resource attribution where measurement is unavailable.
- Automatically route to a paid provider when free quota is exhausted.
- Reorder W0–W7 or move TIA production integration ahead of accepted W7.

## 9. Current evidence and known boundaries at document creation

The repository already contains meaningful foundations, but they must not be overstated:

- `TIA_TOOL_BROKER_NOTES.md` documents per-call Foundation-backed authorization, capability checks, audit requirements and exact approval/payload binding. It explicitly states that no live tool adapters are configured and that broker contract tests do not prove production readiness.
- `TIA_TOOL_ADAPTER_EFFECT_FENCING_MATRIX.md` documents usage identity/reservation and typed receipts for the Discovery provider path, plus the website-inspection parser reservation. It also identifies a gap where the pinned HTTP fetch occurs before parser usage reservation, and it does not establish destination-side monotonic fencing for the relevant adapters.
- The same effect-fencing matrix states that the invocation ledger and SQLite coordination are reference/development foundations, not production distributed coordination; ambiguous outcomes remain non-replayable and require reconciliation.
- `OWNER_DECISIONS_AND_CONTINUITY_RECORD.md` confirms the provider-agnostic Bridge direction, including routing by remaining quota, provider health, latency, task class, model quality, data sensitivity and cost, with controlled pause/queue/degraded modes and no automatic paid fallback.
- `W0_GROUP_INTELLIGENCE_DATA_DOMAIN_AND_SOURCE_REGISTER.md` documents existing source domains and reuse opportunities while explicitly warning that its inventory is bounded and does not prove production cross-company reads or production persistence.
- `EXTERNAL_PROVIDER_INTEGRATION_CATALOG_AND_ADAPTER_LIFECYCLE.md` already requires provider-neutral contracts, provider registry/policy routing, conformance tests, quota/rate-limit handling, cost/usage accounting and controlled pause/switch behavior.

These foundations should be reused. The exact extent of central quota/cooldown, cache/freshness, global deduplication and local resource-budget enforcement remains a source-and-test reconciliation task; this document does not assert those capabilities are complete.

## 10. Definition of done

This requirement is ready for production consideration only when all applicable conditions are evidenced:

- One centrally governed invocation/admission path is used by relevant tools and providers.
- All applicable quota scopes are represented and enforced without departments double-spending shared limits.
- Reservations and ambiguous outcomes are handled conservatively and reconciled.
- Cooldown, rate limits, concurrency, bounded queues and backpressure behave correctly under contention.
- Reuse and caching honor scope, authorization, provenance and freshness.
- Duplicate requests are controlled without weakening effect idempotency/fencing.
- Local resource ceilings protect critical control and recovery operations.
- Retries and circuit breakers avoid storms and unsafe replays.
- Routing decisions and usage are observable and attributable to the degree supported by evidence.
- Paid fallback and provider activation remain governed by existing Owner approvals.
- Failure, restart, recovery and load tests pass on the integrated path.
- No duplicate source of truth or unnecessary parallel subsystem has been introduced.
- Existing Group-engine gates and Owner acceptance are satisfied.

---

**Decision summary:** Centralize consumption governance in the existing Shared Core Tool Engine / ToolBroker and provider gateway. Reconcile current code during W0, complete the design before finalizing the relevant engine contracts, implement only evidence-backed gaps in the existing W1–W7 sequence, and require integrated pre-production tests. Preserve provider neutrality, data authorization, evidence freshness, cost controls and the ban on unapproved paid fallback.
