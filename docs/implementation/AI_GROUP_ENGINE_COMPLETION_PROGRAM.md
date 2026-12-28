# AI Group Enterprise Engine Completion Program

**Status:** Owner-directed execution baseline  
**Owner direction:** 30 November 2026  
**Tracking issue:** #510  
**Architecture boundary:** Preserve AD-001 through AD-073. The Enterprise Company Factory is implemented under AD-066; it is not a tenth department or additional central employee.

> **Canonical execution reference:** [`docs/implementation/MASTER_EXECUTION_PLAN.md`](MASTER_EXECUTION_PLAN.md). This program defines the W0-W7 Group-engine gate; the Master Execution Plan reconciles it with the wider Blueprint, current repository evidence and TIA-after-Group sequence.

## 1. Objective

Complete the AI Group as a functioning, governed, multi-company enterprise operating engine before completing TIA production operational acceptance. The target is not merely a collection of reference contracts or documents: required capabilities must be implemented, integrated, tested, operable and supported by acceptance evidence.

The sequence is:

1. Reconcile the currently open implementation stack and preserve valid work.
2. Complete the AI Group shared engine, departmental P0 capabilities, cross-department workflows and Company Factory.
3. Accept the Group engine against explicit evidence and end-to-end scenarios.
4. Complete TIA integration and operational acceptance on top of the accepted Group engine.
5. Prepare Day-One production readiness; launch remains a separate explicit Owner decision.

## 2. Delivery principles

- Keep design, implementation, test, integration, operational acceptance and production activation as separate states.
- Reuse shared capabilities and systems of record; do not create duplicate departmental engines.
- Build in dependency order and merge independently safe increments when review and required CI evidence are complete.
- Do not merge a PR only to reduce the open-PR count. Reconcile stacked/replacement PRs in dependency order and close superseded work only after its replacement is verified.
- Defer unresolved choices that do not block safe progress. Use provider-neutral contracts, local/fake adapters and conformance tests until an actual provider decision is required.
- Do not invent missing architecture details; recover source-approved intent and record unknowns.
- No paid provider, live credential, permission widening, external commitment, legal formation, human hiring, public release, production cutover or financial commitment without its applicable Owner approval.
- Future venture implementation, including Housing & Property, remains deferred until TIA is operationally accepted and running and a separate Owner go-ahead is received.

## 3. Workstreams

### W0 — Active-stack reconciliation

- Inventory all open PRs, replacement PRs, base/head relationships, checks, review comments and unresolved dependencies.
- Identify canonical replacement branches and obsolete originals.
- Complete source recovery and the AD-001–AD-073 catalogue crosswalk; attach per-AD code/test/CI/operations evidence and explicit unknowns before W0 closure.
- Review security-sensitive changes (especially website SSRF boundaries), persistence/audit semantics, identity and provider-usage controls.
- Merge only dependency-safe, reviewed, passing increments; preserve unmerged work that still contains unique changes.
- Keep production blockers visible; do not convert reference adapters into production claims.

**Exit:** a clean, documented active stack with each retained PR having a clear purpose, base, dependency, validation evidence and next action; source reconciliation and per-AD implementation evidence are complete, with unknowns explicitly retained.

### W1 — Enterprise Foundation and authority

Complete the operational contracts and integration for:
- stable Group, Company, Business, agent/employee, role and assignment identity;
- exact-scope authorization, permission catalogue, Owner-reserved authority and approval lifecycle;
- authenticated Owner-only reserved decisions, scoped accountability and auditable control; no mandatory independent human reviewer under DEC-AUTH-005;
- secret access boundaries, short-lived workload identity contracts and revocation;
- durable evidence references, audit history, immutable event identity and correlation;
- recovery, idempotency, transaction semantics and failure-closed behavior.

Production persistence, workload identity issuer, external audit anchoring and infrastructure remain provider/implementation choices governed by their own decisions. Build and test provider-neutral ports and conformance suites without pretending a reference SQLite adapter is production-grade.

### W2 — Canonical enterprise execution and shared services

Reconcile Group WorkItem/TaskRecord with agent execution envelopes/results and event contracts. Establish one canonical task lifecycle and shared services for:
- service catalogue and accountable ownership;
- task intake, decomposition, dependencies, scheduling, handoff, review, rejection, escalation and closure;
- workforce eligibility, capability, availability and capacity, including the two separate human execution principals;
- shared human task requests published to both eligible dashboards, atomic claim/acceptance, duplicate-execution prevention, expiry/reassignment, evidence hand-back and AI workflow resumption;
- evidence/document/knowledge lifecycle and permission-aware retrieval;
- approvals, audit and operational exceptions;
- versioned prompt, tool, model and evaluation registries;
- reporting, KPI, cost/usage read models and management decisions;
- internal communications as an adapter, never as a replacement for task/decision systems of record.

### W3 — Nine departmental P0 operating capabilities

Implement the minimum professional operating capability for every approved central department, preserving the eight-central-employee/nine-department baseline:

| Department | P0 operating capability |
|---|---|
| D01 Operations | Service catalogue, work ownership, workflow/handoffs, SLA, escalation, process control and operational reporting |
| D02 Technology | SDLC, architecture traceability, security, release/change, service inventory, runtime operations and recovery |
| D03 AI Research | Evidence/source registry, research briefs, tool/provider evaluation, experiments and innovation portfolio |
| D04 Learning & Knowledge | Governed content/document lifecycle, retrieval, SOPs, prompt knowledge and learning/evaluation paths |
| D05 Legal & Governance | Jurisdiction/source evidence, obligations, compliance calendar, contract/legal review workflow and escalation |
| D06 Finance & Administration | Budget proposals, cost models, usage/cost controls, finance evidence, reconciliation and tax-profile boundaries |
| D07 Strategy & Business Development | Venture intake/classification, evaluation coordination, portfolio decisions and business-case synthesis |
| D08 Marketing & Communications | Audience/market insight, brand/content assets, campaign/lead workflows and controlled publication requests |
| D09 HR & Talent | Agent identity/profile, competencies, workforce lifecycle, assignments, eligibility, capacity and human-workforce extension points |

Each P0 capability requires owned records, task definitions, versioned tools/prompts/evaluations where applicable, access rules, audit events and acceptance cases. Advanced HRIS, payroll, LMS, BI and marketing automation remain deferred unless a proven operating need makes them a blocker.

### W4 — Enterprise Company Factory (AD-066)

The Company Factory is a Group-level capability coordinated through D07 and existing departments. It must be implemented as part of the Group engine, not as a separate department.

#### 4.1 Classify before evaluation or provisioning

Support evidence-backed, explainable classification among:
- **Idea:** hypothesis/opportunity; research, clarify, defer or close; no company structure.
- **Bounded Project:** finite deliverables, duration and closure/hand-off; project workspace and proportionate temporary resources; no Company record by default.
- **Continuing Operating Business:** recurring value delivery; may remain within an existing Company scope.
- **Platform Company record:** separately scoped platform container only where independent ownership, data/permission isolation, management, risk, reporting or autonomy justifies it.
- **Legal Entity:** separate evidence-backed legal record; never inferred from a platform Company record.

These are not mandatory linear states. The classifier records criteria, evidence, assumptions, unknowns, confidence, rationale, actor, time and approval state. It exposes missing evidence and allows authorized review/Owner override. It must not hide decisions behind one opaque score.

#### 4.2 Evaluate and route

Use the approved DEC-VENTURE-001 policy: D07 coordinates; D03, D06, D05 and D01 are mandatory; D02, D08, D09 and D04 are selected conditionally; independent risk/audit challenge remains outside the preparation team. Evaluation and recommendation are distinct from Owner decisions and execution authority.

#### 4.3 Produce a versioned Company Blueprint

Before provisioning, generate a venture-specific blueprint covering:
- proposition, customers, market, business model, pricing and revenue logic;
- value streams, services, workflows, quality, controls, SLAs and escalation;
- justified company-specific functions and central shared-service dependencies;
- workforce/agent profiles, skills, capacity, assignments and least-privilege requirements;
- domain systems, data ownership, systems of record, integrations, security, privacy and continuity;
- internal management workspace and required customer/vendor/partner/supplier/manufacturer/regulator interfaces;
- website/app/portal requirements appropriate to actual workflows;
- budget proposal, milestones, risks, dependencies, evidence gaps and acceptance plan.

Do not copy all nine departments into each company or create a generic brochure interface where an interactive workflow is required.

#### 4.4 Controlled provisioning

After separate approvals, provision in stages: platform registry scope; operating model; justified roles/agents and assignments; explicit permission grants; domain systems and workflows; data and integrations; internal/external interfaces in non-production; security and acceptance tests; controlled pilot; readiness review. Company registry provisioning does not create a legal entity. AI agents are not legal persons or signatories.

#### 4.5 Four independent readiness dimensions

Report evidence-backed status for digital platform, operational, commercial and legal/regulatory readiness separately. A green digital status cannot mask an unready or unauthorized business. Launch is a separate Owner-reserved decision.


#### 4.6 Non-activating Company Factory preflight

Before any separately governed activation decision, compose the exact planned registry record, Company Operating Plan, company-scoped role package set, workflow specification set, non-production environment plan and evidence-backed readiness snapshot into a cross-artifact preflight. Verify Blueprint/version and Group/Company/Business scope bindings, exact registry scope-mode equality, exact role/workflow/system/data/integration/interface coverage, workflow accountability and role-package accountability for data domains, systems, integrations and interfaces, all four independent READY gates, freshness against the latest persisted readiness snapshot through a provider-neutral read port, and absence of activation side effects. The result is either BLOCKED or READY_FOR_OWNER_DECISION. It is a consistency/readiness result only: Owner launch authorization remains absent, and the preflight itself cannot grant permissions, activate workforce, deploy systems, connect integrations, publish interfaces, create a Legal Entity or launch. The result is stored as an append-only preflight evidence record; it remains non-authorizing. Implementation: `src/group_operating_systems/strategy/company_factory_preflight.py` and `SQLiteCompanyFactoryPreflightRepository`; tests: `tests/test_strategy_company_factory_preflight.py`.

### W5 — Cross-department end-to-end operating scenarios

Prove the Group can operate as one enterprise, not nine disconnected department modules. Minimum scenarios:
1. Venture intake → classification → research/finance/legal/operations evaluation → decision → blueprint → gated provisioning.
2. New task → ownership → AI/human eligibility and capability/capacity match → shared human request publication → atomic claim → execution → evidence submission → functional assessment and Owner approval where reserved → originating workflow resumption → audit/reporting.
3. Agent onboarding/change/suspension/revocation → assignment and permission recalculation → active-session revocation → audit.
4. Budget/usage request → authority check → approval → reservation/settlement or rejection → reconciliation → reporting.
5. Incident → triage → containment → cross-department escalation → recovery → post-incident review.
6. Document/evidence intake → classification → access control → review/versioning → retention/export and audit.
7. Company isolation → shared-service use without cross-company data or permission leakage.
8. Human-required task → eligibility check → one shared request on both eligible dashboards → concurrent claim race → exactly one accountable executor → result/evidence submission → AI validation → originating workflow resumes without duplicate work.

### W6 — Operational platform, security and continuity

Implement and test the runtime operations needed by the Group engine: configuration and secret lifecycle, health/readiness, observability, alerting, backups, restore, incident handling, change/release control, disaster recovery, data retention/export and operator runbooks. Keep hosting, database, messaging, AI, search, browser and observability provider selection open until evidence and the applicable Owner decision justify a choice.

### W7 — Enterprise acceptance gate

The Group engine is accepted only when:
- required shared services and all nine departmental P0 capabilities are implemented and integrated;
- Company Factory scenarios prove correct classification, blueprinting, approval boundaries and safe provisioning;
- identity, scope isolation, least privilege, exact Owner authority, audit and applicable statutory controls pass adversarial tests;
- persistence, concurrency, restart, backup/restore, outage and recovery tests pass against the selected acceptance environment;
- cross-department scenarios pass end-to-end with evidence;
- operational dashboards, runbooks, support/escalation and known-risk registers are available;
- no unresolved critical security, data-integrity, legal, financial or operational blocker remains;
- the evidence package is reviewed and the Owner accepts the Group-engine gate.

A successful test suite alone does not prove deployment, production operation or legal authorization.

## 4. TIA completion gate after AI Group acceptance

Only after W7:
- complete remaining TIA business workflows and provider integrations through approved, replaceable adapters;
- validate discovery/search, website inspection, counterparty verification, RFQ preparation/approval, offer intake, landed-cost/margin analysis and commercial risk review;
- prove TIA consumes Group identity, scope, tasks, evidence, approvals, audit, finance, workforce and reporting without parallel systems of record;
- execute end-to-end TIA scenarios, security tests, failure/recovery tests and operational runbooks;
- verify provider receipts, usage accounting, reconciliation and audit delivery;
- prepare the production-readiness evidence package.

TIA production activation and Day-One launch remain subject to explicit Owner authorization and any required provider, legal, financial and security approvals.

## 5. Status reporting format

For every workstream, record separately:
- **Designed** — approved contracts and scope;
- **Implemented** — code and records exist;
- **Tested** — named tests and results;
- **Integrated** — exercised with dependent systems;
- **Operationally accepted** — runbooks, monitoring, recovery and evidence accepted;
- **Production activated** — only when explicitly authorized.

Never report a later state from evidence of an earlier state.


## DEC-AUTH-005 operating rule

No independent human reviewer is a mandatory project-wide gate. Use assistant-led functional assessment, evidence-backed verification, automated tests and authenticated Owner decisions for reserved matters. Preserve legal/statutory qualified-person requirements only where specifically applicable. See `docs/governance/DEC-AUTH-005_OWNER_ONLY_NO_MANDATORY_INDEPENDENT_HUMAN_REVIEW.md`.
