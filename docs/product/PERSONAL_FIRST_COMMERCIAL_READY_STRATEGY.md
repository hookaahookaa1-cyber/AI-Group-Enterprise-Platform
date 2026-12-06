# Personal-First, Commercial-Ready Strategy

**Decision status:** Owner-confirmed strategic direction (`DEC-GROUP-002`)  
**Date:** 2026-12-06  
**Applies to:** AI Group Enterprise Platform and its implementation planning  
**Related product baseline:** `docs/product/GROUP_ENTERPRISE_WORKSPACE_PRODUCT_AND_ARCHITECTURE_VISION.md`  
**Execution authority:** `docs/implementation/MASTER_EXECUTION_PLAN.md`

## 1. Executive decision

AI Group will be built and operated **first as the Owner's private Group operating system** for the Owner's own companies, projects and activities.

Commercialization for external customers is a **conditional future option**, not a current product objective, delivery commitment or implementation phase. The system should avoid unnecessary architectural choices that would make a future isolated customer edition prohibitively difficult, but it must not incur the cost, complexity or delivery delay of building a SaaS platform before internal value has been demonstrated.

The governing principle is:

> **Personal First. Commercial-Ready by Architecture. Commercialization Only if Financially Justified.**

The Owner may ultimately decide to keep AI Group permanently private even if a commercial edition is technically possible.

## 2. Why the first deployment is personal

The first real operating environment is the Owner's own Group and companies. The immediate objective is to prove that the platform can perform useful, governed work end to end, including:

- Group and company workspaces, CEO-mediated and direct instruction routes.
- Company Factory assessment and the project-versus-company decision.
- Shared departments and reusable specialist capabilities serving the appropriate companies.
- Company-specific digital identity and operational execution.
- Websites, channels, lead handling, marketing, sales, bookings/orders and follow-up where approved integrations and human approvals permit.
- Financial and operational visibility, evidence, audit, costs and recovery.

The platform must be evaluated on actual operating outcomes, not the number of agents, dashboards, integrations or generated documents.

## 3. Commercialization is conditional

A future external offering may be considered only after the Owner has sufficient evidence from internal operation to judge its value and economics.

The Owner's future decision should consider, at minimum:

- Measured business value and financial results produced by the internal system.
- Total cost of operation, including model/API usage, hosting, storage, external services, support and human review.
- Reliability, security, data isolation, recovery and operational workload.
- Whether external customer demand and willingness to pay are demonstrated.
- Whether a customer edition would create more value than retaining the system solely for the Owner's Group.

No fixed financial threshold is created by this document. The Owner will define any go/no-go threshold using observed results when the decision becomes relevant.

If the evidence is insufficient or the economics are unattractive, AI Group remains an internal system. No commercialization work is implied.

## 4. Future customer entry points: same engines, isolated workspaces

The Owner's observation is that a future customer experience may be introduced through a different entry point into the shared platform. This is a useful product direction, but an entry point alone is not sufficient to make a safe multi-customer service.

If commercialization is later approved, the target model may provide:

- An Owner/personal entry point for the Owner's private Group.
- A separate customer entry point for each external customer or customer organization.
- A customer-scoped workspace, identity, users, roles, permissions, companies, files, records, agents, workflows, integrations, credentials, budgets, usage and audit history.
- Reusable underlying engines and capability packs, without exposing one customer's context, data, credentials, prompts, outputs or operational history to another.
- Customer-specific configuration and branding where commercially justified.

The future customer entry point must resolve the authenticated customer and authorized tenant/workspace on the trusted server side. It must never rely only on a client-supplied tenant identifier or UI-level hiding.

**Isolation is a backend and data-governance requirement, not merely a different login page.**

## 5. Architectural direction now — and what is not authorized

During personal-first implementation, preserve clean boundaries that support future evolution where doing so is consistent with current approved architecture:

- Keep Group-level and Company-level scopes explicit in domain concepts and access checks.
- Keep identities, roles, permissions and approval authority explicit.
- Keep provider integrations behind approved adapters and avoid embedding one provider's assumptions throughout business logic.
- Keep usage, costs, execution provenance and audit events attributable to the appropriate authorized scope wherever current contracts support it.
- Keep shared capabilities separate from company-specific workflows and data.
- Avoid assuming that every future customer will be part of the Owner's own Group.

These are design principles, **not authorization to change runtime behavior or contracts now**. Do not introduce tenant tables, tenant routing, billing schemas, subscription enforcement, customer onboarding, customer-facing authentication, commercial branding, pricing engines or multi-tenant deployment solely because of this future option.

Any required schema, API, permission, identity, isolation, provider, credential, infrastructure or deployment change must follow the repository's existing review and approval gates. Identify a concrete need, inspect the current implementation, document the impact and obtain the required approval before changing it.

## 6. Commercial features explicitly deferred

Unless separately approved by the Owner after internal validation, defer:

- External customer signup, onboarding and account lifecycle.
- Multi-tenant SaaS control plane and customer administration.
- Subscription plans, invoices, payment collection and entitlement enforcement.
- Per-customer consumption metering and commercial margin calculations.
- Customer billing portal, quotas, plan limits and overage handling.
- Commercial support operations, service-level commitments and customer success.
- Public marketing, sales funnel and external product launch.
- Commercial legal terms, privacy commitments and regulatory obligations.

A future pricing hypothesis may combine a base subscription for workspace/platform access with usage-based charges for models, media generation, search, API calls and automation. This is only a possible business model, not a pricing decision or implementation requirement. Any future charges and margins must be transparent, measurable and approved.

## 7. Separation between the private Group and a future commercial edition

If commercialization is approved, the private Owner-operated Group must not become an ordinary customer tenant or be exposed to customer administration.

The future design should preserve a clear separation between:

- The Owner's private Group, its authority, companies, records and reserved actions.
- External customer organizations, their independent administrators, data, users, policies and commercial entitlements.
- Shared platform engines and provider adapters, which may be reused only through explicit, governed boundaries.

No external customer, customer administrator, agent or service may gain visibility into or authority over the Owner's private Group.

## 8. Implementation priority and phase treatment

This strategy does not create a new delivery phase and does not reorder the existing execution plan.

1. Continue the currently approved W0–W7 sequence and its existing gates.
2. Preserve TIA's approved place and continuity in the roadmap.
3. Implement and validate the internal Group Workspace, Company Factory and real company operations in the order already governed by the Master Execution Plan and approved specifications.
4. Record commercial-only needs as deferred considerations; do not turn them into blockers for internal delivery.
5. Revisit commercialization only after the Owner has sufficient operational and financial evidence and explicitly requests the assessment.

If a future commercial requirement is discovered to be inseparable from a current foundational design decision, document the exact requirement and options for Owner review. Do not silently expand scope.

## 9. Acceptance and decision record

This strategy is being followed when:

- Current implementation effort is directed at the Owner's own Group and companies.
- Internal workflows and business outcomes are validated before commercial platform work begins.
- No SaaS onboarding, subscription, billing or customer launch is introduced without a separate Owner decision.
- Current architecture avoids needless lock-in while respecting existing security, company isolation, governance and phase gates.
- A future external-customer entry point, if ever approved, is backed by verified server-side identity, authorization, tenant isolation, usage attribution, audit and recovery—not merely a separate URL or login screen.

**Owner-confirmed direction:** Keep AI Group personal if its internal financial and operating results justify doing so. Consider an external commercial edition only if measured results and a separate business case justify the additional complexity.

---

**Change boundary:** Documentation and planning direction only. This document does not authorize runtime/API/schema/permission/provider/credential/billing/paid-service/data-transfer/deployment/production changes, customer onboarding, external publication or commercial launch.
