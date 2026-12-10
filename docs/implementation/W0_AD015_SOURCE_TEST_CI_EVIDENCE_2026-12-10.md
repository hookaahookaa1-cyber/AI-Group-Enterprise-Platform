# W0 AD-015 — Unified Enterprise Resource, Capacity & Cost Management: source/test evidence

**Source baseline:** `102098cbea49d5de221d1b7fc96add448fb41506`  
**Inspection date:** 10 December 2026  
**Disposition:** PARTIALLY IMPLEMENTED — Business-scoped provider-usage guard and bounded human/AI workforce fit/capacity components exist; Group-wide resource ledger and consolidated actual-cost attribution remain unproven.

## 1. Source evidence

| Source | Inspected behavior | Established | Not established |
|---|---|---|---|
| `src/ai_group_platform/usage.py` (blob `cdae7d2d0b7d8e94ef9e54f243c1cfaec475aaaf`) | Provider-neutral Business-scoped usage policy and SQLite reservation/settlement/release guard; unit/spend limits, explicit paid-usage approval, idempotency and RECONCILIATION_REQUIRED state. Module explicitly says it does not connect to providers, estimate prices, authorize payments or activate paid services. | Local reference control for provider usage limits and reservation lifecycle. | Actual provider pricing, paid service activation, payment authorization, Group-wide cost ledger or consolidated actual spend. |
| `src/group_operating_systems/hr/matching.py` (blob `d25d1ab68b7f24687e6a97e4f40eefa3eff056f4`) | Explainable human talent matching against one approved task definition; competency, qualification, experience, conflict and remaining-capacity assessment. | Bounded employee eligibility/capacity evaluation for task assignment. | Group-wide workforce capacity planning, live shared task dispatch or all resource classes. |
| `src/group_operating_systems/workforce/fit_assessment.py` (blob `a824093f61e66ef6bfef2fc7efd7bc9ee3b05af9`) | Non-activating D09 workforce fit assessment over already-resolved human/AI profiles; module explicitly says it never discovers, assigns, reserves, activates or merges human and AI evidence. | Human/AI capability-fit assessment with explicit boundary between fit and activation. | Assignment, reservation, live staffing, or unified human/AI resource ledger. |
| `src/group_operating_systems/tasks/lifecycle_application.py` (blob `9dc9acd6febd6756287374d23ed0a5564cf0b6d2`) | Injected assignee eligibility verifier resolves an eligible assignee and reserves/releases capacity within the task lifecycle transaction. | Task-specific capacity port in a governed task lifecycle. | Enterprise-wide capacity aggregation or actual resource availability outside the configured adapter. |

## 2. Test evidence

| Test module | Current-main blob SHA | Coverage evidenced |
|---|---|---|
| `tests/test_platform_usage.py` | `2cfaf0d0efd92c6766de362304174870cf428f44` | Business-scoped usage policy, free/paid approval, quota/budget limits, reservation/settlement/release, idempotency and overrun/reconciliation. |
| `tests/test_human_talent_registry.py` | `7c972529df1d7bbc6e8214a193c76c4f440ea908` | Human talent profile, competency/qualification/experience, scope, conflict and capacity matching; selected task assignment integration. |
| `tests/test_company_factory_workforce_fit_assessment.py` | `8a2108f55415d577617dca3b09d81fd7e1b8b3ea` | Non-activating human/AI fit assessment, Foundation candidate verification and explicit role/effort/slot requirements. |

The canonical D01–D09 runner includes `tests.test_human_talent_registry` and `tests.test_company_factory_workforce_fit_assessment`; it does not list `tests.test_platform_usage`. The usage test therefore must not be claimed as part of the canonical D01–D09 run unless a separate exact-head workflow proves it.

## 3. Exact-head CI evidence

PR #1266 exact head `1e5071d63bed82b245b9b31be2214e2257afd0c3` ran Final Enterprise Batch #3038 (run ID `48425025180`): **1,017 passed, 0 failures, 0 errors, 0 skipped**. The canonical runner includes the workforce talent/fit assessment modules. Project Activity Ledger run #8858 (run ID `48425025181`) also succeeded.

This is regression evidence for the modules included by the runner, not proof that `tests/test_platform_usage.py` ran, and not production provider/cost/resource evidence. No exact-head run of `tests.test_platform_usage` is claimed in this AD-015 slice.

## 4. Gaps and acceptance boundary

1. **Group-wide resource ledger:** no consolidated authoritative ledger was established for human/AI workforce, compute, cash, inventory, warehouse, production, logistics, facilities or company-level allocations.
2. **Capacity aggregation:** selected task/workforce components do not prove a Group/Company/Business-wide capacity plan, demand forecast, utilization history or cross-company allocation.
3. **Actual cost attribution:** usage policy limits/reservations are not actual provider invoices or payments. A consolidated actual cost, forecast, accrual, reconciliation and unit-economics view remains unproven.
4. **Commercial/financial separation:** Finance remains the authority for budgets, ledger, cost and commitments; usage guards do not authorize payments or replace accounting evidence.
5. **Physical assets/inventory:** no physical stock, warehouse, production or logistics capacity is inferred from provider usage or workforce fit.
6. **Operations:** no complete budget-to-outcome reporting, resource consumption SLA or production capacity review process is established by this evidence.

## 5. Dependency-safe next actions

- W0: map each applicable AD-015 requirement to D06 Finance, D09 Workforce, D02 runtime, and the relevant operating Business owner; mark absent resource classes explicitly.
- W1: preserve exact-scope authorization, paid-usage approval, usage outbox acknowledgement and audit requirements; no permission or spend widening.
- W3/W5: test task-specific human/AI capacity and cost-control scenarios only within approved scopes and existing domain owners.
- W6: prove operational utilization, actual cost reconciliation, provider billing evidence, capacity monitoring and budget controls after approved provider/spend decisions.
- W7: obtain Owner acceptance from consolidated, source-backed resource/cost evidence.

**Safety boundary:** Documentation/source inspection only. No paid service, provider, spend, budget, payment, inventory, warehouse, staffing, permission, API, schema, credential, deployment or production behavior changed. No AD-015, W0 or W1 closure is claimed; W2 remains gated.
