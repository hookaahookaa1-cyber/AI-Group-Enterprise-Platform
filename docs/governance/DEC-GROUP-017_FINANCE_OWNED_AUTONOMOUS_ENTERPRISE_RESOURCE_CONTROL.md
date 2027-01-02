# DEC-GROUP-017 — Finance-Owned Autonomous Enterprise Budget & Resource Control

**Status:** Approved — explicit Owner direction, 2 January 2027  
**Scope:** Group-wide organizational and architectural decision  
**Business owner:** D06 Finance & Administration  
**Shared-system implementation owner:** D02 Technology & AI Systems, using existing Group/Foundation capabilities  
**Canonical decision register:** `docs/governance/DECISION_REGISTER.md`

## 1. Decision

The AI Group shall develop a Group-wide **Enterprise Budget & Resource Control** capability owned functionally and financially by **D06 Finance & Administration**. It is not a new department and must not become a manual operational approval queue.

D06 owns financial policy, budget envelopes, department/business allocations, cost taxonomy, financial monitoring, profitability and realized-value analysis, and financial control reporting. Shared Group services and engines provide the common technical mechanisms for estimation, reservation, consumption metering, settlement, release, policy enforcement and reporting. D02 implements and operates those shared technical capabilities under D06 policy and the existing Group authority model.

This is an approved target principle and implementation direction. It does **not** claim that a complete enterprise budget controller, autonomous resource optimizer or production Finance operating system currently exists.

## 2. Production-first operating principle

**Financial governance must enable production execution, not become an operational bottleneck.**

- Routine work proceeds autonomously when it is within an approved enterprise, department, Business or task-level envelope and the actor/service has the required authorization.
- Owner or Finance staff approval is not required for every task, estimate, reservation, provider call or routine reallocation already covered by delegated policy.
- The system should use available authorized free resources and existing allocations before requesting additional funding.
- Unclear expected profitability is not, by itself, a reason to suppress useful discovery, research, testing or safe operational learning.
- Work is prioritized using expected business value, probability and value of information, evidence confidence, urgency, risk, cost and remaining capacity—not expected profit alone.
- When a limit is reached, the system should first optimize, reprioritize, use an already-approved eligible alternative, narrow or stage the work, or continue safe zero-cost work. It should hold only the affected additional spend or action, not unrelated workflows.
- A missing task-specific allocation does not automatically stop work if a valid higher-level delegated envelope covers it. If no valid authority or safe limit can be established, do not incur additional spend; continue unaffected safe work and request the minimum necessary decision.
- Finance reporting, forecasting or optimization outages must not silently revoke already-established authority. Continue only where the applicable authorization and spending ceiling can still be reliably established; otherwise isolate additional spend while preserving safe, non-spending work.

This decision does not authorize exceeding approved limits, bypassing provider terms, weakening identity or tenant isolation, or proceeding with an otherwise gated production/external action.

## 3. Functional ownership and boundaries

### D06 Finance & Administration — policy and financial ownership

D06 owns:
- Enterprise financial envelope proposals and monitoring.
- Department, Business, project, initiative and cost-center budget allocations within Owner-approved authority.
- Budget policy, thresholds, reservation rules, cost categories and allocation methodology.
- Cost estimation standards, forecast/actual/commitment distinctions and variance analysis.
- Financial usage and settlement reconciliation, cost attribution and management reporting.
- Profitability, contribution margin, unit economics, ROI and realized-value analysis, with explicit assumptions and evidence.
- Financial approval routing and escalation rules, consistent with Owner-reserved authority.

D06 does not become the operator of every technical task and does not manually approve routine resource reservations that policy already authorizes.

### D02 Technology & AI Systems — shared technical implementation

D02 owns the engineering and operation of reusable Group mechanisms, including:
- Budget and resource policy enforcement interfaces.
- Concurrency-safe reservations and idempotent settlement/release.
- Provider/account/service quota controls and technical usage metering.
- Shared cost-basis and usage-evidence integration.
- Resource allocation/orchestration interfaces, observability and failure recovery.

D02 must not invent financial limits, grant spending authority or change D06 policy by implementation convention.

### Departments and Businesses

- Each department identifies demand, outcomes, priorities and expected resource needs; it operates within its allocation and may autonomously sequence work inside delegated limits.
- Agents and orchestrators estimate, request/reserve, consume and reconcile resources through the shared controls. They cannot approve their own requests where a distinct approval is required.
- TIA owns trade-specific commercial semantics and deal economics (including quote comparability and landed-cost analysis). D06 owns enterprise financial policy, accounting/costing standards and consolidated financial reporting. TIA does not own a parallel enterprise budget engine.
- D07 Strategy & Business Development may inform portfolio priorities and expected value; it does not replace D06 financial ownership or Owner authority.

## 4. Resource and financial lifecycle

The target lifecycle is:

1. **Estimate** — calculate expected monetary cost, quota/capacity use, uncertainty and value drivers. Keep provider-reported actuals, provider estimates, fixed-rate estimates, zero-cost and unknown costs distinct.
2. **Authorize** — resolve the applicable pre-approved enterprise/department/Business/task envelope and policy. This is policy evaluation, not a manual approval for every task.
3. **Reserve** — create a concurrency-safe, idempotent reservation before a governed billable or quota-limited operation.
4. **Consume** — record actual use and preserve provider, service, account, task, scope and evidence lineage.
5. **Settle** — reconcile actual usage/cost against the reservation and record the applicable cost basis.
6. **Release** — return unused reservation capacity and update available balances.
7. **Learn and optimize** — compare estimate, reservation, actual cost, outcome and realized value; improve future planning without rewriting immutable financial evidence.

Free resources still consume quota, compute, time and opportunity capacity. Record zero monetary cost only when supported; do not mislabel unknown or estimated cost as zero. Quota limits and monetary budgets are related but distinct controls and must not be conflated.

## 5. Delegation and Owner-reserved decisions

The system may autonomously estimate, reserve, consume, settle, release and reallocate within valid approved envelopes and delegated thresholds.

The following remain subject to explicit Owner authority and applicable legal/contractual controls:
- Creating or activating a new paid subscription, provider account or paid service.
- Enabling billing, auto-recharge or a new payment instrument.
- Increasing the enterprise-level spending envelope or changing Owner-reserved financial thresholds.
- Entering a new external financial commitment, borrowing, guarantee, investment, financing or other material obligation.
- Executing payments, transfers, bank instructions, tax filings or legally binding financial instruments.
- Any production activation, external disclosure or other action independently gated by existing decisions.

An internal budget reservation or usage settlement is not a payment, purchase order, subscription activation, bank instruction or authority to make an external commitment. Existing Owner approvals and prohibitions remain in force.

## 6. Production-first safeguards and performance measures

The capability must optimize for productive throughput subject to valid authority and evidence integrity. It must not optimize merely for minimum spend.

Required measures include:
- Useful tasks completed and outcomes delivered per unit of resource.
- Planned, reserved, consumed, settled and released amounts, by cost basis.
- Budget utilization, forecast variance and reservation contention.
- Free-tier/quota utilization and unused authorized capacity.
- Cost per useful result and cost per completed workflow.
- Discovery coverage and useful leads/findings retained when budget or source constraints apply.
- Work deferred, narrowed or stopped, with exact reason and affected scope.
- Reallocation frequency, fallback use, provider reliability and failed/ambiguous settlement recovery.
- Expected value and value-of-information assumptions versus observed outcomes.

A low spend figure is not success if useful production work was unnecessarily suppressed. A high completion count is not success if it bypassed approved limits or misrepresented costs.

## 7. Incremental implementation direction

Implementation should proceed when the relevant Group/Foundation and D06 workstreams reach their natural integration points, without interrupting current production-first delivery:

1. Inventory existing D06 finance-control, budget-planning and approval records alongside Group usage guards, provider/account quotas, reservation/settlement and cost-basis evidence.
2. Define canonical ownership, policy inputs, cost centers, budget envelopes, delegation thresholds and interfaces; reuse existing records and engines rather than duplicate them.
3. Connect D06-approved allocations to shared reservation and settlement mechanisms with concurrency, idempotency, audit and recovery guarantees.
4. Add department/Business/task forecasting, cost attribution, variance and profitability/value-of-information reporting.
5. Introduce autonomous reallocation and optimization only within explicit policy and bounded envelopes.
6. Validate representative end-to-end workflows, failure recovery, isolation, financial evidence and production observability before any production activation.

Do not invent legal entities, accounting bases, tax rules, FX rates, provider prices, approved quotas, budgets or retention periods. Apply the existing legal-entity, jurisdiction, professional-review, provider-term, data-classification, security, audit and production gates.

## 8. Current-state distinction

Existing Group code already includes selected usage guards, provider/account quota controls, reservations, usage receipts, settlement/outbox evidence and explicit cost-basis handling. D06 also has finance-control reference records and budget-planning work described in its Department Operating Specification.

Those components are foundations, not proof of a complete enterprise-wide budget allocation, autonomous resource optimization, accounting/ERP or production Finance workflow. Their exact current integration and readiness must be verified during implementation. No new paid service, provider activation, billing, payment, production deployment or external commitment is authorized by this decision.

## 9. Acceptance direction

The future implementation is acceptable only when:
- D06 is the unambiguous financial policy and budget owner.
- Shared Group mechanisms are reusable across all departments and Businesses.
- Existing usage/quota/reservation/settlement mechanisms are reused where appropriate.
- Routine in-envelope work does not wait for manual Finance/Owner approval.
- Limits are enforced before unauthorized spend, with no double reservation or double settlement.
- Free, estimated, unknown and provider-reported costs remain distinguishable.
- Budget exhaustion affects only the constrained work; safe unrelated work and useful discovery continue.
- Owner-reserved financial, external and production actions remain gated.
- End-to-end evidence proves reservation, consumption, settlement, release, auditability and recovery.

---

**Decision effect:** Approves the Group-wide ownership and target design principle only. Implementation is deliberately staged; no current runtime, budget, account, payment or production capability is activated by this document.
