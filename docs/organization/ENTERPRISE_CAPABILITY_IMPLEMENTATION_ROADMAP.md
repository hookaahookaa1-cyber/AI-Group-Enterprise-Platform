# AI Group Enterprise Capability Implementation Roadmap

**Status:** Proposed dependency-ordered roadmap  
**Owner direction:** Reconcile the active TIA implementation stack first; continue W0–W7 only in their approved order and within current phase gates; complete the shared AI Group engine before TIA production integration and operational acceptance. Parallel specialist-domain review must not pause or reorder active W0–W7 work.

## 1. Guiding sequence

Do not implement nine isolated software stacks. Complete the common enterprise operating contract first, then build specialist domain systems on shared platform services, then prove cross-department workflows.

The order is dependency-driven:
1. Reconcile and close the active implementation stack safely, preserving useful work and respecting W0–W7 dependencies.
2. Complete provider-neutral shared AI Group capabilities, Foundation controls and the minimum viable nine-department operating workflows.
3. Complete the Company Factory and cross-department acceptance using existing systems and approved architecture.
4. Resume/complete TIA production integration and operational acceptance against the accepted Group-engine gate, then prepare Day-One production readiness.

This sequence does not suspend already-authorized W0/W1 work or permit phase skipping. Continue bounded work whose dependencies are satisfied; W2 remains blocked until W1 is accepted. Do not let the broader specialist-domain review pause or reorder W0–W7.

## 2. Workstreams and gates

### Workstream A — Specification baseline and traceability
**Artifacts:** audit method, nine DOS drafts, capability register, architecture traceability, task/prompt/tool standard, repository findings.

**Exit:** each source responsibility maps to a capability, task type, output and owner; gaps and unknowns are explicit; Owner/CEO review completed.

### Workstream B — Canonical enterprise execution model
**Artifacts:** WorkItem, ExecutionRun, ExecutionResult, TaskDefinition, PromptPackage, ToolManifest, EvaluationSuite, Handoff and Review/Approval contracts.

**Exit:** current Group TaskRecord, TIA AgentTaskEnvelope/Result and EventEnvelope are reconciled; migration/compatibility plan and schema tests approved; Foundation remains permission authority.

### Workstream C — Shared operating systems
Implement in order:
1. Service catalogue and department ownership.
2. Task intake, workflow, dependencies, handoff acceptance/rejection and escalation.
3. Workforce eligibility/capacity interface.
4. Evidence/document/knowledge lifecycle and permission-aware retrieval.
5. Approval/review and audit integration.
6. Prompt/tool/evaluation registries and version lifecycle.
7. Reporting, KPI and usage/cost read models.
8. Internal communication/announcement adapter only after native task/decision semantics are complete.

**Exit:** representative shared services integrated and tested; no duplicate systems of record; cross-scope and approval controls verified.

### Workstream D — Department domain systems

| Order | Department | First implementation focus | Dependencies |
|---|---|---|---|
| D01 | Operations | Service catalogue, task contract, handoffs, status, escalation and process improvement | Workstream B/C |
| D02 | Technology | SDLC/security/release, service inventory, runtime integration and operations | Workstream B/C |
| D03 | AI Research | Evidence/source registry, research briefs, tool comparison, experiment and innovation portfolio | Knowledge, Technology, Finance, Legal |
| D04 | Learning/Knowledge | Content/document lifecycle, retrieval, SOP/prompt registry and learning paths | Evidence/storage, permissions, HR |
| D05 | Legal/Governance | Jurisdiction/source registry, contract obligations, compliance calendar and counsel escalation | Evidence, approval, Finance, Operations |
| D06 | Finance | Budget/forecast, accounting integration, cost models, tax profiles and reconciliations | Legal entity facts, evidence, approvals |
| D07 | Strategy | Market/sector intelligence, opportunity qualification, business case and portfolio | Research, Finance, Legal, Operations |
| D08 | Marketing | Audience research, creative assets, campaigns, listings, leads and analytics | Strategy, Legal, Finance, evidence |
| D09 | HR/Talent | Competency registry, skills/capacity matching, agent profiles and human workforce lifecycle | Foundation identity, Knowledge, privacy/legal |

**Exit:** each department's P0 task types have registered schemas, tool manifests, prompt packages, evaluation cases and owner-approved procedures.

### Workstream E — Tool/provider evaluation and controlled pilots
- Evaluate candidate SaaS/tools only after task use cases and data classes are known.
- Score terms, privacy, security, API, quotas, cost, exportability, fallback and human workflow.
- Prefer existing platform capabilities and free/manual processes when adequate.
- Pilot only in bounded, approved, non-production scope.
- Paid activation, credentials, external data transfer and production deployment require separate Owner approval.

**Exit:** every adopted tool has a decision record, owner, integration boundary, permission model, cost/limit policy and exit path.

### Workstream F — Evaluation, training and acceptance
- Build normal, incomplete, ambiguous, conflicting, adversarial, permission-denied, cross-scope, tool-failure, duplicate and recovery test cases.
- Run prompt/tool/model regression against approved synthetic/authorized datasets.
- Train Agents and any human operators using versioned playbooks.
- Measure quality, evidence discipline, repeatability, cycle time, cost and error rates.
- Run SCN-001 through SCN-006 from the cross-department scenario pack.

**Exit:** scenarios pass, defects resolved or accepted, dashboards and runbooks available, CEO/Owner sign-off recorded.

## 3. Priority classification

- **P0 — Blocking:** identity/scope/permissions, task contracts, service ownership, evidence, approvals, audit, handoffs, prompt/tool/evaluation versioning, critical security and data integrity.
- **P1 — Needed for core commercial operations:** finance costing/tax inputs, legal/regulatory source capability, research/market intelligence, strategy qualification, marketing communications, knowledge and operational reporting.
- **P2 — Expansion:** advanced LMS, advanced BI, automated marketplace publishing, broader HRIS, advanced collaboration products, advanced campaign automation and additional provider integrations.
- **P3 — Deferred until justified:** virtual office/avatars, unnecessary real-time communication features, complex autonomous loops and speculative integrations.

Priority is about dependency and business risk, not the perceived prestige of a department.

## 4. TIA active-phase and production-integration gates

The existing minimum DOS/P0 sufficiency and Group-engine acceptance gates remain relevant to **TIA production integration and operational acceptance**. They must not be misread as a blanket pause on already-authorized bounded work in the active W0–W7 sequence.

**Active-phase rule:** continue W0/W1 work and any other currently authorized increment only where its approved dependencies and phase gates permit. W2 remains blocked until W1 is accepted. Do not skip, reorder, or declare a phase complete based on documentation or broad enterprise review. The parallel Specialist Domain Coverage review for all nine departments is not a prerequisite to continuing active W0–W7 work and must not pause or reorder it. Only an evidenced finding directly affecting an active component, security, authorization, data isolation or operational correctness may be promoted into that component's current scope; other findings remain in the Specialist Domain Coverage Backlog.

**TIA production integration / operational acceptance** requires, at minimum:
- All nine DOS are reviewed and accepted as sufficient for the initial operating scope.
- P0 task definitions and service catalogues are approved.
- Group Work Item ↔ Agent Execution contracts are reconciled and tested.
- Foundation identity, scope, permission, secret and approval boundaries are verified end-to-end.
- Required evidence/document/knowledge path is secure and traceable.
- Required Finance, Legal, Strategy, Research, Marketing, Operations and Technology workflows exist at minimum viable level.
- Prompt/tool/evaluation packages are versioned and regression-tested.
- SCN-003 TIA commercial cycle passes in controlled test conditions with real evidence inputs and correct approval stops.
- No unresolved critical security, legal, financial or operational risk remains.
- The Owner explicitly accepts readiness and authorizes the applicable production integration/operational step.

Passing these conditions does not itself authorize provider activation, paid usage, external outreach, deployment or production cutover; those retain their separate approvals.
## 5. Not required before TIA production integration

The following are not blockers unless the initial business model proves they are needed:
- Fully automated HRIS/payroll for future human workforce.
- Every possible accounting ERP module if an approved external accounting system will be system of record.
- Fully autonomous marketplace/social publication.
- Paid CRM/marketing automation platform.
- Video calls, avatars or virtual office.
- Full enterprise automation of every AD-001..AD-073 architecture.

## 6. Governance and change control

- Existing merged TIA work is preserved; no rewrite or rollback is implied.
- No new central department or employee role is created by this roadmap.
- Shared services are implemented once; departments own domain processes and data.
- Architecture decision changes remain subject to the Architecture Master Register process.
- Paid services, production providers, external outreach, legal/financial commitments, production deployment and launch require explicit approval.
- Every milestone reports design, specification, implementation, test, integration and operational state separately.


## 7. Enterprise Company Factory capability — approved design direction

The Enterprise Company Factory is a Group-level orchestrating capability governed by AD-066 (New Business Venture Development, Incubation & Commercialization). It is not a tenth department, a new central employee, or a replacement for D07 Strategy. D07 remains the venture/portfolio decision owner; the Factory coordinates existing central departments and shared services and, only after the relevant approvals, provisions the company-specific operating model.

### 7.1 Classify before building

Extend the existing D07 pre-evidence VentureIntakeBrief and evaluation workflow with an explicit, versioned classification outcome:

- **Idea:** an opportunity or hypothesis that may be researched, clarified, deferred or closed. No company structure is implied.
- **Bounded project:** finite objective, deliverables, duration and closure/hand-off criteria. Use a project workspace, temporary work packages and proportionate team capacity; do not create a Company record merely because a project exists.
- **Continuing operating business:** recurring customer/value delivery or ongoing commercial activity. It may initially operate within an existing Company scope and consume shared services; a separate Company record is justified only where independent ownership, data/permission isolation, management, risk, reporting or operating autonomy requires it.
- **Platform Company record:** a separately scoped organizational container inside AI Group. It is not proof of legal incorporation and must be created only through the approved registry workflow.
- **Legal Entity:** a distinct, evidence-backed legal record linked when established and verified. It is never inferred from an Idea, Project, Operating Business or platform Company record.

Classification is not a mandatory one-way sequence. An idea may become a bounded project, a pilot may validate a continuing business, and a continuing business may justify a separate Company record. It may also remain inside an existing Company. Every transition records rationale, evidence, assumptions, owner, timestamp and approval state.

### 7.2 Decision and routing

The classifier recommends the smallest suitable operating form using duration, recurrence, customer/value delivery, revenue model, continuity, resource needs, independent management, risk, data isolation, brand/channel needs, partner/customer interfaces and legal/regulatory characteristics. It must expose missing evidence and confidence, permit an authorized reviewer/Owner override with rationale, and avoid a single opaque score.

Possible outcomes include clarify, research, defer, reject/close, run as a bounded project, run a limited pilot, continue within an existing business scope, or propose a separately scoped operating business/Company. D07 coordinates the evaluation under DEC-VENTURE-001; mandatory and conditional departmental participation remains unchanged.

### 7.3 Company blueprint and controlled provisioning

For a venture approved to become a separately scoped operating business, produce a versioned Company Blueprint before provisioning. At minimum it covers:

- business model, products/services, target customers, markets and revenue logic;
- operating model, value streams, service catalogue, workflows, controls, SLAs and escalation;
- company-specific departments/functions only where justified, with reporting lines and central shared-service dependencies;
- workforce/agent role profiles, stable identities, competencies, capacity, assignments and least-privilege permission requirements;
- domain systems, data ownership/System of Record, integrations, provider requirements, security/privacy and continuity;
- internal management workspace and the required external experiences: customer, supplier/manufacturer, vendor, partner or regulator interfaces as applicable;
- website/app/portal scope, content and brand requirements, accessibility, support, analytics and release plan;
- budget proposal, milestones, risks, legal/regulatory questions, evidence gaps and launch acceptance plan.

The Factory must not create a generic website or copy all nine central departments into every company by default. It selects the minimum viable company-specific structure and composes it with central shared services. Interfaces must reflect real approved workflows and data; a customer-facing experience may be interactive and domain-specific (for example, configurable product/finishing selections with validated alternatives, cost and implications), not merely a brochure site.

Provisioning proceeds through explicit stages: approved blueprint → scoped Company/business registry records → approved organization and role packages → permissioned workforce/agent provisioning → systems/workflows/data setup → interface build in non-production → security/accessibility/domain acceptance → controlled pilot → readiness review. Registry creation, permission grants, external publication, contracts, payments, hiring and production activation each retain their own approval boundaries.

### 7.4 Readiness is multidimensional

Never collapse readiness into one AI-generated "ready" flag. Report separate states and evidence for:

1. **Digital platform readiness:** systems, data, interfaces, security, integrations, observability, backup and recovery tested.
2. **Operational readiness:** accountable roles, capacity, workflows, suppliers/partners, quality, support, incidents and continuity tested.
3. **Commercial readiness:** customer proposition, pricing, demand validation, fulfillment, unit economics, working capital and customer/vendor experience validated.
4. **Legal/regulatory authorization:** applicable entity, jurisdiction, licenses, registrations, contracts, tax and professional sign-offs evidenced by qualified sources/people.

A venture can be digitally ready but not legally authorized to operate. Final production/commercial launch remains an explicit Owner-reserved decision after evidence and residual-risk review.

### 7.5 Delivery sequence and non-blocking boundary

The Owner has directed that the Company Factory is part of the AI Group engine to be completed before TIA production operational acceptance; it is not deferred until after TIA launch. Reconcile the active implementation stack first, then complete the shared Group engine and Company Factory through provider-neutral, testable increments. The Factory does not require building every future venture's domain systems: it must be capable of classifying, evaluating, blueprinting and safely provisioning an approved company scope using existing D07 venture intake/evaluation, D01 task/handoff, Foundation registries/identity/approvals, D09 workforce, D02 technology, D05 legal, D06 finance, D08 marketing and shared services. TIA production integration and operational acceptance follow the Group-engine acceptance gate. Do not duplicate systems of record or reopen approved architecture numbering.

### 7.6 Acceptance evidence

- A small finite project can be approved and managed without creating a Company or Legal Entity.
- A recurring business can be recommended to remain within an existing Company scope when separate isolation/management is not justified.
- A separate Company record is denied before Owner-approved formation/provisioning and remains distinct from Legal Entity evidence.
- Department selection follows DEC-VENTURE-001 and does not create a new department or employee.
- Company-specific organization, agent roles, permissions, workflows and interfaces are generated from an approved blueprint and pass exact-scope/least-privilege tests.
- No automatic hiring, paid-provider activation, contract, payment, public publication or launch occurs.
- Digital, operational, commercial and legal readiness are independently evidenced; launch is blocked while a required gate is incomplete.
- Post-launch KPIs, budget variance, incidents, customer/vendor performance and scale/pivot/stop recommendations are traceable to evidence and remain within approval authority.


## 8. Future-company vertical profile validation — Housing & Property

The Housing & Property fit/gap profile is part of the Company Factory design baseline only. It covers interior design/furnishing, outsourced finishing coordination, custom product development with outsourced manufacturing, and property brokerage/management. It maps those requirements to existing architecture and identifies the domain workflows, records, interfaces, controls and acceptance tests still needed.

The Company Factory must classify whether the umbrella and its brands are service lines, business scopes or separate Companies; it must not create four Companies automatically. Standard catalogue goods remain distinct from custom manufacturing. No owned factory, inventory, contractor workforce, importing or materials trading is assumed. Client selections must expose valid alternatives and price/availability/impact before approval. Property mandates, commissions, vendor disclosures, IP and customer/property data require evidence and appropriate review.

Sequence: specification now; discovery/business case only after TIA acceptance and explicit Owner go-ahead; then a bounded pilot; expand only after service-line-specific readiness evidence. This does not block TIA Phase 6 or Day-One.


## 9. Company Factory executable delivery status

The first code increment is the D07 venture classification capability: explainable, versioned outcomes; exact-scope Foundation authorization and audit; and a hard API gate requiring classification before continuing-business evaluation planning. It distinguishes finite projects from ongoing businesses and Company proposals, and keeps Legal Entity status separate. This is a reference implementation increment, not operational acceptance.

The active Company Factory stack now includes the Owner-gated Company Blueprint, approval-verified planned registry provisioning, Company Operating Plan, role/workflow/environment specifications, four-dimensional readiness, non-activating preflight and exact post-preflight Owner decision linkage. The next increment is D09-owned workforce operating-model preparation; actual assignment/identity/permission provisioning, domain systems/workflows activation, fit-for-purpose interfaces, pilot, final readiness and end-to-end operational acceptance remain separate future gates. Do not provision from a recommendation alone.


### 9.2 Company Blueprint increment

A versioned Company Blueprint can be recorded only after a matching Owner-approved `approve_proceed` or `approve_limited_pilot` decision for the same brief/report/scope. The exact classification ID is propagated through evaluation plan, report, Owner decision and blueprint; reclassification invalidates the old report/decision for blueprint creation. Continuing businesses require an explicit existing Company scope; a separate Company proposal remains a proposed scope only. Limited pilots require bounded scope and measurable success/stop criteria.

The blueprint stores explicit business/operating model, customers, offerings, value streams, workflows, minimum-fit functions, workforce roles, systems, interfaces, data domains, integrations, risk controls, dependencies, budget assumptions, evidence refs, assumptions and unknowns. It is append-only/versioned and Foundation-authorized/audited. All blueprints remain DRAFT; no registry creation, permission grants, hiring, provisioning, external commitments or launch occurs.


### 9.3 Approval-verified Company Factory registry provisioning

The third increment uses the Foundation Group/Company approval path. The exact action is Owner-reserved `company.registry.create`; the approval must bind the exact versioned blueprint reference, exact Group scope for a proposed platform Company or Company scope for a Business under an existing Company, active permission and active `OWNER_ONLY` rule with independent review. A live Owner-authenticated invocation revalidates the approval inside the same transaction as registry writes.

Provisioning creates planned platform Company + Business records atomically for a new platform Company, or a planned Business under an existing Company. The operation is idempotent per blueprint version and audited. It does not form a Legal Entity, grant permissions, assign agents/workforce, provision domain systems/interfaces, or launch. Existing Business records are not duplicated.


## Cross-cutting provider-neutral integration constraint

DEC-ARCH-002 applies to the AI Group engine and TIA. All replaceable infrastructure and external capability integrations use platform-owned versioned contracts, adapters, validated configuration/policy selection, explicit capability/readiness checks, conformance tests, controlled switching/rollback and data/security continuity. This constrains implementation choices but does not select providers, require multiple providers, authorize paid usage, or promise zero-downtime switching. See `docs/architecture/DEC-ARCH-002_PROVIDER_AGNOSTIC_PLUGGABLE_ARCHITECTURE.md`.

### 9.4 Post-preflight Owner decision and workforce preparation

The exact persisted READY_FOR_OWNER_DECISION preflight is linked to a distinct immutable Owner decision through the existing Foundation Approval Workflow. It requires independent review and final Owner approval and authorizes only the named workforce operating-model preparation stage.

The preparation stage is D09-owned and requires an active Group-scoped HR workforce-planning assignment. It maps exact company role packages to accountable workflow steps, data domains, systems, integrations and interfaces. Staffing eligibility and capacity remain NOT_ASSESSED until D09 has evidence-backed profile, competency, identity and capacity inputs. The artifact is DRAFT and non-activating; it does not assign workforce, create identities, grant permissions, reserve capacity or activate tools/systems/workflows. The eight-central-employee/nine-department baseline is preserved.


## 10. Dynamic Company Factory profiles — select only the operating model each Company needs

AD-066 must provide a Group-wide catalogue of reusable business-model and operating-capability frameworks, then tailor each versioned Company Blueprint to the specific Company's facts and obligations. The catalogue is broad; the Company's activated/planned scope is selective. Do not assume every Company owns products, holds inventory, rents storage, operates warehouses, arranges transport or fulfills customer orders.

The profile must separate (a) commercial role, (b) product/sales ownership, and (c) physical fulfillment/logistics responsibility. Existing TIA commercial patterns include brokerage/intermediation, commercial representation/agency, trade facilitation, direct introduction and future principal trading. A Company may market a third party's product while the principal remains owner/seller and directly delivers from its own premises to the customer. Where the Company has no contractual logistics duty, warehouse, inventory handling, carrier procurement, freight cost and delivery execution are marked Not Applicable for that Company's scope; only actual contracted customer coordination/status visibility remains if required.

Every capability family in the reusable catalogue is classified in the Company Blueprint as Selected/Required, Not Applicable (with rationale), Deferred, or Unknown/To Be Validated. Ownership/custody, seller of record, marketing/intermediary role, carrier responsibility, delivery obligation, cost/liability allocation and commission/service-fee logic must be explicit and evidence-linked. If logistics is contracted to the Company, its operational capabilities and costs must instead be included.

This is a W4/AD-066 design clarification only. It does not create a new phase, department, architecture ID, activate capabilities or change W0–W7 sequence. The existing TIA acceptance and Owner authorization gates remain unchanged.
