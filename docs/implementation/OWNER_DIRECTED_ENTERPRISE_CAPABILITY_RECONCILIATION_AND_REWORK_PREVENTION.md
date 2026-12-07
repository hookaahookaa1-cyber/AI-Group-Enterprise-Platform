# Owner-Directed Enterprise Capability Reconciliation & Rework-Prevention Register

**Date:** 7 December 2026  
**Status:** Owner-directed capability reconciliation baseline refreshed against the merged W0 source/governance records and current repository evidence. The detailed code/test/read-path inventory remains in the W0 source register; this document is not a claim that every capability is implemented or operationally accepted.  
**Repository:** `hookaahookaa1-cyber/AI-Group-Enterprise-Platform`  
**Related:** DEC-GROUP-002 through DEC-GROUP-015; DEC-AUTH-001; DEC-W1-001; DEC-EXEC-001; AD-001 through AD-073; Issues #510, #521 and #455; Master Execution Plan v3.8.

## 1. Purpose

Create one traceable bridge between the full AI Group vision, the TIA business scope, the approved architecture catalogue, the existing repository implementation, current dependencies and the W0–W7 execution sequence. The objective is to reuse and complete existing systems, not rebuild them or create parallel models.

This register is a source-reconciliation and implementation-ordering aid. The canonical sources remain the Decision Register, source specifications, Architecture Master Register, Master Execution Plan, Phase Tracker, active issue acceptance criteria and exact implementation/test evidence.

## 2. Sources reviewed and authority

### 2.1 Owner-supplied source set

1. `01_MASTER_PROJECT_SPEC.md` — TIA purpose, Buyer First, Evidence First, commercial value, agent responsibilities, buyer/request workflow, discovery, verification, outreach, commercial analysis, REQ-0001 and TIA-specific historical phases.
2. `Appendix_A_TIA_Expanded_Business_Vision-1.md` — Demand-Driven and Capability-Driven Commerce, product/sector taxonomy, counterparties and service-provider network, geographic intelligence, trade models, contractual roles/rights, revenue models, aggregated procurement, multi-entity contracting and future principal trading.
3. `AI Group – Organizational & Leadership Manual.md` — Group identity, Owner/CEO, nine central departments, director responsibilities, shared services, workforce, reporting, governance, continuous intelligence and virtual-company model.
4. `Implementation_Master_Blueprint.md` — Group Foundation, shared platform, TIA systems, company scalability, workforce/task model, records, integrations, provider management, acceptance, historical phases, operational controls and gaps.
5. `Architecture_Master_Register.md` — AD-001 through AD-073, cross-architecture boundaries, data ownership, identity/access, integration, operations and decision-state rules. AD-012-A is a principle, not an additional architecture ID.

### 2.2 Repository authority and evidence

The live repository remains the code and formal implementation source of truth. Later explicit Owner decisions override earlier inconsistent wording only within their stated scope. The canonical execution order is W0–W7 from Issue #510 and the Master Execution Plan; TIA production integration follows accepted W7. PRs remain proposals until merged and reconciled.

The reviewed repository records include the Decision Register, Organization & Authority Baseline, Owner Decisions & Continuity Record, Unified Enterprise Vision & Execution Map, AI Group Engine Completion Program, Master Execution Plan, Phase Tracker, Departmental Capability Audit and Findings, Enterprise Capability Implementation Roadmap, D09 task/competency references, Phase 6 gap matrix and Issues #510/#521/#455.

## 3. Reconciliation of source conflicts and stale wording

| Earlier source wording / proposal | Later controlling interpretation | Required treatment |
|---|---|---|
| Organizational Manual reserves legal-entity formation and final business creation to Owner alone | DEC-GROUP-007 delegates broad VP executive/commercial authority, including lawful company formation, within binding Board decisions, approved strategy, budgets and law | Update organization/authority and Company Factory references; retain Owner institutional sovereignty and action-specific controls |
| Manual / Organization Baseline describes Owner as the sole human participant | DEC-GROUP-008 defines Owner/President and VP as the initial two-human execution pool | Distinguish two human principals from eight planned AI employees; update all “sole human” statements |
| Blueprint assignment lifecycle has Assigned/Accepted states but no shared broadcast-and-claim contract | DEC-GROUP-008 clarification requires one shared request delivered to both eligible dashboards and one atomic claim | Specify on canonical WorkItem/TaskRecord; no second HumanTask system |
| CEO/VP role authority might be mistaken for system permission | Role/decision authority and technical permission are separate | W1 identity, exact-scope authorization, audit and revocation must precede live role permissions |
| Appendix A proposes a standalone Contract & Entity Intelligence Agent | Architecture Master Register explicitly says not to create an independent agent by that name; distribute functions across existing systems | Reuse AD-018/030/036 and existing TIA/Company records; do not create duplicate agent or data store |
| TIA Master Spec Phase 0–7 and Blueprint Phase 0–8 are historical sequences | DEC-EXEC-001 / Issue #510 and current Master Execution Plan govern W0–W7, then TIA integration after W7 | Keep original TIA functional requirements; do not use historical phases to reorder current gates |
| Appendix A includes Principal Trading as future possibility | TIA Day-One remains Trade Facilitator & Commercial Intelligence; Principal Trading requires separate legal/financial/operational/Owner decisions | Keep architecture extensible; do not activate or infer principal trading |
| Earlier sources mention broad capabilities and future systems | Capability mention or design does not prove code, integration, operation or readiness | Apply evidence-state taxonomy below |
| Earlier architecture references may suggest one system/agent per capability | AD-001..AD-073 define reusable architecture boundaries; no duplicate engines or new AD are approved | Preserve existing catalogue; no AD-074, tenth department or parallel phase |

The eight planned AI employees and nine central departments remain unchanged. The Owner and VP are additional human principals in the initial human execution pool; this does not create a ninth central AI employee or tenth department.

## 4. Enterprise capability inventory and architecture alignment

The full target is the AI Group enterprise operating system and Company Factory, with TIA as the first operating business. Capabilities are reusable Group-wide but selected/activated per Company according to its approved business model, resources, stage, obligations, risk and economics.

| Capability domain | Existing architecture homes | Existing Group/department responsibility | Required operating outcome |
|---|---|---|---|
| Group identity, structure, operating model and Company isolation | AD-001–008, AD-045, AD-066, AD-073 | Group Core; D01/D02/D07 | Stable Group/Company/Business scopes, independent company records and reusable shared services |
| Workflow, task, decision and business rules | AD-009/010/019/020/073 | D01 with all departments | One canonical task lifecycle, accountable ownership, dependencies, approvals, handoffs, escalation, recovery and reporting |
| Human and AI workforce | AD-004/031/035 | D09, D01, D02 | Separate human/agent identities, competencies, permissions, assignments, capacity, performance and lifecycle |
| Knowledge, intelligence, evidence and data governance | AD-003/018/036/038/041 | D03/D04/D05/D07 and data owners | Source-backed knowledge, evidence, provenance, versioning, access-controlled retrieval, analytics and strategic decisions |
| Security, governance, risk, audit and quality | AD-005/012/016/017/033/039/040/042 | D02/D05/D01/D04 | Exact-scope authorization, SoD, Owner-reserved powers, audit, integrity, quality, privacy and controlled change |
| Infrastructure, integration, monitoring and continuity | AD-006/007/011/013/014/034/064/073 | D02/D01 | Provider-neutral interfaces, queues/events, observability, safe degradation, backup, restore and disaster recovery |
| Portfolio, ventures and Company Factory | AD-019/045/066/068 | D07 coordinated with D03/D05/D06/D01 | Idea/project/business/company/legal-entity classification, evidence-backed business cases, Blueprint and gated provisioning |
| Relationships, customer, sales and commercial operations | AD-021/022/023/032/058/067/069/070/072 | D07/D08/D01 | Ecosystem and counterparties, branding, marketing, sales, marketplace, partnerships, tenders and customer lifecycle |
| Sourcing, inventory, manufacturing, logistics and international trade | AD-024/025/026/027/028/053/054/055/056/057 | D01/D03/D05/D06; company operations | Supplier/buyer sourcing, product specs, inventory ownership/custody, production, shipping, delivery, traceability and market access |
| Finance, pricing, credit, risk and contracts | AD-029/030/048/050/059/060/061/062 | D06/D05 and relevant company functions | Cost/margin, cash, accounting, contracts, tax, insurance, trade finance, fraud/AML and responsible supply chain |
| Physical facilities, safety, field and public-sector activity | AD-046/047/051/064/071 | D01/D05/D06 and applicable Company | Lawful site operations, visits, field work, physical security, safety and institutional/government relationships |
| Geopolitical, country and regulated-market intelligence | AD-052/056/059/061/063/065/071 | D03/D05/D07 | Jurisdiction- and activity-specific analysis; identify genuine authorizations/exemptions and restrictions with evidence |
| Specialist and company-specific capability packs | Existing L2/L3 placement model; AD-018/023/045/066 and relevant domain ADs | Accountable department plus Company Factory | Generic Group Core + versioned specialist packs + company-specific configuration; no universal activation |
| Self-improvement and enterprise learning | AD-018/020/035/041/042/045 | D02/D03/D04/D07 | Measure outcomes, identify gaps, propose/test controlled improvements, obtain required approval, deploy/rollback and learn |

The Architecture Master Register contains AD-001 through AD-073; AD-012-A remains a principle, not an additional architecture. Subsequent source recovery has produced Owner-approved canonical specifications for AD-037, AD-042, AD-043 and AD-044 (DEC-GROUP-009..012). Preserve source-limited detail rather than inventing it for AD-047 and AD-057; keep the baseline catalogue approval of AD-048/AD-057/AD-058 distinct from their separately reviewed adaptation proposals; catalogue inclusion does not ratify added design elements. No new architecture ID is created by this reconciliation.

### 4.1 Current repository capability inventory — reference level, not operational acceptance

| Layer / department | Existing repository evidence identified | Remaining evidence gap / interpretation |
|---|---|---|
| Group Foundation | Group/company/business registry, identity/access, approvals, workforce identity/assignment, governance and evidence reference components | Production identity, durable production persistence/audit, exact-scope edge cases, retention/restore and operational acceptance remain gated under W1/#521 |
| Shared platform | Event/outbox/inbox, scheduler/workers, model/provider usage controls, health, incident and backup/recovery reference modules | Production infrastructure/providers, monitoring/on-call, external alert delivery, independent recovery source and restore drills remain open |
| D01 Operations | Task lifecycle, handoffs, meetings, SLA/incident, reports, performance and dashboard read models | Full service catalogue, canonical task/execution relationship, end-to-end handoff acceptance/rejection, capacity orchestration and live operations |
| D02 Technology & AI Systems | Tool Broker, runtime composition, API, events/queues, secrets, usage, backup, health and identity references | Full SDLC/security operations, production identity/providers/runtime, deployment, observability, recovery and release acceptance |
| D03 AI Research & Innovation | Official model-source registry/fetcher, research runner, model evaluation/report references | Broad market/sector intelligence, experiment/innovation portfolio, source coverage and benefits tracking |
| D04 Learning & Knowledge | Scoped knowledge metadata, review/evidence lifecycle and learning references | Document bytes/content pipeline, permission-aware retrieval, SOP/prompt registry, learning paths and effectiveness measures |
| D05 Legal & Governance | Foundation decision/policy/permission/approval controls and legal reference records | Jurisdictional source research, contract lifecycle, obligations/compliance calendar and qualified-counsel workflow |
| D06 Finance & Administration | Finance controls, ledger, budget/variance, tax evidence, AP/AR reference lifecycle and venture scenario calculator | Production accounting entity/jurisdiction, live tax/FX sources, banking/ERP, reconciliations and integrated cash/forecast operation |
| D07 Strategy & Business Development | Strategy reference OS, objectives, evidence-backed opportunities, TAM/SAM/SOM, business cases, Owner approval, revenue evidence and venture intake | Live market/competitor providers, full investment cash-flow/sensitivity, dynamic cross-department review, partnership diligence and subsidiary portfolio KPIs |
| D08 Marketing & Communications | Current-main marketing models, repository/application service and workflow tests | Complete DOS, approved publication lifecycle, campaign/lead outcomes, channel controls and external publication acceptance |
| D09 HR & Talent | Foundation workforce identity/assignment; `HumanTalentProfile`, competency taxonomy/matching, fit-assessment and Company Factory workforce-fit reference components | End-to-end eligibility/capacity integration with task dispatch, actual human task inbox/claim, full workforce operations and HRIS/performance/development maturity |
| Company Factory (AD-066) | Venture classification, Blueprint, readiness, preflight, workforce preparation/fit and Owner decision reference flows | Full governed provisioning, four independent readiness gates and operational acceptance; registry/preflight does not create a legal entity or activate a company |
| TIA | Request, discovery, counterparty, website intelligence, evidence, verification, outreach approval, offer intake, commercial analysis and reporting references | Live discovery/search/browser providers, outbound dispatch/receipts, real commercial evidence and operational acceptance remain after W7 |
| Executive / web interface | API/application routes, limited web frontend, dashboard read models and Owner workspace requirements | A complete responsive Owner and VP dashboard with shared human task inbox, live secure identity, notifications and approvals is not established by current frontend presence |

These findings are a consolidated starting inventory from the current Master Execution Plan, Departmental Capability Audit/Findings, Phase 6 matrix and bounded code searches. The underlying DOS and detailed source/test crosswalks remain the acceptance authorities. A code path or representative test is evidence of a reference component, not proof of a complete department or operating business. D09's existing HumanTalentProfile/matching components must be reused; their presence does not prove end-to-end two-human dispatch.


## 5. TIA business scope within the Group

Retain the TIA Master Spec's Buyer First, Evidence First and Real Commercial Value principles. Preserve both:
- **Demand-Driven Commerce:** buyer need/request → normalize → discover counterparties → inspect/verify → RFQ/offer → landed cost/margin/risk → controlled commercial decision.
- **Capability-Driven Commerce:** discover a product, service, supplier capability or market gap → validate it → assemble a viable offer → identify buyers/partners → assess commercial feasibility.

Appendix A extends TIA beyond buyer/supplier search to service providers, logistics, inspection, insurance, customs, geographic intelligence, relationships, contracting entities, rights, commissions, aggregated demand/procurement and future business models. Use existing architecture homes. Do not create a standalone Contract & Entity Intelligence Agent; its functions belong across existing systems and records.

Distinguish brokerage/facilitation from principal trading, product ownership, inventory ownership, custody, warehouse operation, transport contracting, seller-of-record and delivery obligations. A company may start lean and activate further capabilities later through Company Factory configuration; do not invent stock, warehouses, logistics, cost or readiness.

Global/regulated activity must be assessed by actual activity, product/service, jurisdictions, legal entity, counterparties, end users, authorizations and conditions. Do not reject entire sectors by label; do not assume a permit or exception applies outside its verified scope. Legitimate concessions/exemptions/authorizations require issuer, effective date, territorial reach, conditions and evidence. Do not facilitate evasion, concealment, falsification, sanctions circumvention or unlicensed prohibited activity.

REQ-0001 remains the initial historical test request; its removed 30 meq/kg limit must not be reintroduced.

## 6. Shared human task request — approved extension of DEC-GROUP-008

A human-required task suitable for either the Owner/President or VP is published once to both eligible dashboards as a Shared Human Task Request. It is not two independent task copies.

The request includes the job description: originating company/business/workflow, purpose, context, action, instructions, location where needed, deadline, expected effort, required competencies/qualifications, safety/privacy/legal constraints, prerequisites and approvals, deliverables/evidence, and completion criteria. Restricted/Owner-only tasks are delivered only to eligible humans.

Either eligible person may accept. The claim is atomic and concurrency-safe; exactly one executor is accountable unless explicit parallel work is required. The other dashboard reflects the claimant. Expiry, decline, reassignment, retries and duplicate claims are controlled and audited. The human submits the result/evidence to the originating AI workflow; the responsible department validates it and resumes execution. Task acceptance does not approve the underlying transaction, payment, contract, public publication or legal commitment.

Example: Marketing prepares the company page name, identity, assets, copy and setup instructions. If platform rules require a human to create the page, one shared request appears on both dashboards. Either eligible human creates it and submits the page URL and required evidence. AI Marketing validates the page and continues content and campaign setup. Paid advertising or public posting remains separately controlled.

**Implementation boundary:** do not create a second HumanTask database or separate task engine. W1 must establish identity, authority, scope, audit and durable evidence. W2 reconciles WorkItem/TaskRecord with agent execution envelopes and implements the canonical request/claim/hand-back lifecycle. W3 supplies D01/D09/D08 operating packages and dashboards. W5 proves end-to-end scenarios. W6/W7 prove operation and acceptance. No live dispatch is implied by this specification.

## 7. Approved online/offline operating direction

The product direction is online-first, offline-capable and bidirectional-sync:
- Online operation uses cloud AI, external research, APIs, integrations and scheduled work.
- Offline Read exposes authorized cached/local records and reports.
- Offline Work allows local drafts of tasks, notes, emails, RFQs and work items in a queue.
- Offline Intelligence may use a local model for suitable analysis where hardware permits; it is optional and bounded.
- Reconnect performs two-way synchronization with conflict detection/reconciliation, idempotency, provenance and audit.
- Offline-created external actions remain drafts/pending approval. Reconnection must revalidate authorization and must not automatically send external communications or execute financial/legal actions.

Repository traceability and implementation evidence for this direction must be completed in the existing W1/W2/W6 contracts; no separate offline subsystem or phase is presumed.

## 8. Evidence-based status and rework-prevention rules

Use the project audit maturity states:
- Concept.
- Designed.
- Specified.
- Implemented.
- Tested.
- Integrated.
- Operational.
- Deferred.

For the comprehensive post-W7 enterprise capability assessment, use the agreed status taxonomy:
- Implemented & Verified.
- Implemented, Not Fully Verified.
- Partially Implemented.
- Designed Only.
- Missing.
- Not Applicable (with reason).

Do not infer status from a document title, architecture ID, source file presence, UI mockup, reference adapter or unit test alone.

Before any implementation change:
1. Identify the approved source/decision and exact requirement.
2. Search the full repository for existing domain models, records, APIs, services, UI, tests, events and adapters.
3. Identify the canonical system of record and owner; do not duplicate task, identity, approval, audit, evidence, provider or Company records.
4. Map the requirement to existing AD IDs and capability placement (Group Core, department, specialist pack, company module or provider).
5. Confirm dependencies and the current W0–W7 gate; do not begin downstream work while a blocking gate is open.
6. Define input/output contracts, state transitions, authorization, idempotency, failure/retry/recovery and audit before coding.
7. Add acceptance cases first for normal, denied, duplicate, concurrent, stale, outage, recovery and cross-company cases as relevant.
8. Implement the smallest compatible change at the canonical boundary; preserve backwards compatibility or provide a governed migration where needed.
9. Run focused tests and required exact-head CI; record SHA, environment, results and limitations.
10. Update source docs, decision/traceability maps, execution plan and phase tracker in the same change set.
11. Do not merge, activate providers, widen permissions, deploy, publish or perform external/financial/legal actions without the applicable approval.

## 9. Dependency-ordered execution map

| Order | Stage | Work focus | Rework prevented |
|---|---|---|---|
| 1 | W0 — Active-stack reconciliation | Current main, PR stacks, code/tests, decisions, source conflicts and architecture mapping | Avoid implementing on stale branches or duplicating existing work |
| 2 | W1 — Foundation and authority (OPEN / BLOCKING W2) | Human/agent identity, VP/Owner authority contracts, exact scope, permissions, audit, persistence, evidence and recovery prerequisites | Avoid building task dispatch on untrusted identity/permissions or non-durable records |
| 3 | W2 — Canonical execution/shared services | One task lifecycle, service catalogue, workforce matching, shared human task request/claim/hand-back, approvals, evidence and reporting | Avoid separate task engines, inconsistent states and duplicate execution |
| 4 | W3 — Nine departmental P0 systems | D01–D09 professional service/task packages; D08 page workflow; D09 human competency/eligibility | Avoid superficial agents and one-off company workflows |
| 5 | W4 — Company Factory under AD-066 | Configure selected capabilities and human workflow requirements per approved Company Blueprint | Avoid universal activation and company-specific redesign |
| 6 | W5 — Cross-department scenarios | Venture, task/human handoff, permissions, budgets, incidents, documents, isolation and business scenarios | Avoid siloed components that fail end-to-end |
| 7 | W6 — Operations/security/continuity | Monitoring, queue health, notifications, recovery, offline sync, provider failures and runbooks | Avoid unsafe live operations |
| 8 | W7 — Group enterprise acceptance | Evidence package and Owner acceptance of Group engine | Avoid resuming TIA production integration prematurely |
| 9 | After W7 — TIA integration and operational acceptance | Complete TIA live integrations and end-to-end commercial operations on accepted Group services | Avoid parallel TIA foundations and rework |
| 10 | Separate Owner decision — Day-One | Production readiness and launch authorization | Avoid treating technical acceptance as launch approval |

Current gate status at this reconciliation: W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2. Three mandatory production gates remain NOT PROVEN: independent durable recovery-record store; separation of administrative privileges from the local DB administrator boundary; and Owner-approved retention/backup/restore policy with operational evidence. TIA production integration remains after W7; Day-One remains NOT AUTHORIZED / NOT STARTED.

## 10. Current human-task implementation evidence boundary

Existing repository material includes Group TaskRecord/lifecycle and handoff references under `src/group_operating_systems/tasks/`, separate TIA AgentTaskEnvelope/AgentTaskResult contracts under `src/tia/agents/contracts.py`, HumanTalentProfile and competency/matching/fit-assessment components under `src/group_operating_systems/hr/` and `workforce/`, and Company Factory workforce-fit references. The existing task reconciliation design explicitly keeps WorkItem, ExecutionRun, ExecutionResult, Assignment, Review/Approval, Handoff and EventEnvelope as separate linked concepts. The Departmental Capability Audit and dependency map still identify incomplete end-to-end task/handoff/capacity integration. Current reviewed evidence does not establish a shared Owner/VP dashboard inbox, atomic claim across both humans, or a complete human-to-AI workflow return path.

Therefore the shared human task capability is **Approved/Specified at the governance level; runtime implementation and operational acceptance are not proven**. It must be implemented after W1 exit evidence is accepted, within W2 and later gates. The one WorkItem/TaskDefinition audience is presented to both eligible humans; one atomic ExecutionRun claim binds the actual executor. Keep the Group WorkItem lifecycle, child execution lifecycle, Assignment, Result, Review/Approval and Event delivery separate. Existing HumanTalentProfile/matching/fit-assessment components are reuse points, not proof of an active two-human dispatch service. This report does not claim code changes or runtime readiness.

## 11. No-rebuild / no-rework constraints

- Reuse AD-001..AD-073 and the existing nine departments.
- Do not create AD-074, a tenth department, an extra central AI employee or a parallel HumanTask engine.
- Keep the eight planned AI employee identities separate from the two human principals.
- Keep human execution, executive decision authority, transaction approval, statutory signature and payment authority distinct.
- Preserve existing Group/Company/Business scopes and Company isolation.
- Use Company Factory to select relevant capabilities; a complete Group capability catalogue does not mean every Company activates all capabilities.
- Keep the private-first principle; no SaaS/customer billing/onboarding work without a separate Owner decision.
- Keep all external provider, paid usage, credentials, production, deployment, public publishing, legal formation and financial controls unchanged unless separately authorized.
- Do not reopen completed reference increments unless a current defect or dependency proves they must change; fix the smallest affected boundary.


## 12. AD-001–AD-073 capability-to-repository evidence crosswalk — W0 working inventory

**Source basis:** the uploaded `Architecture_Master_Register.md` was re-opened directly for this pass. The register's exact catalogue is AD-001 through AD-073; AD-012-A remains a principle, not an additional ID. The current repository `DEPARTMENT_ARCHITECTURE_TRACEABILITY.md` maps all 73 IDs to relevant Group/department/business owners, but explicitly says relevance mapping is not implementation evidence. Canonical Owner-approved specifications for AD-037, AD-042, AD-043 and AD-044 were recovered and merged through PR #1012 (DEC-GROUP-009..012); their approval is design-level, not implementation acceptance. AD-047 is approved under DEC-ARCH-001 and explicit Owner confirmation, but its full detailed source specification remains to be recovered. AD-048/AD-057/AD-058 are baseline entries in the approved 73-ID catalogue; their separate reviewed adaptation proposals remain unratified. AD-057's original detailed specification remains source-limited (Implementation Master Blueprint §19 GAP-03). Missing details are not reconstructed here.

**How to read the status:** this is an initial W0 crosswalk based on the repository audit, named reference components and known gaps. “Reference evidence” means source code/tests or documented reference workflows were identified; it does not mean integrated, operationally accepted or production-ready. “Not evidenced in inspected paths” is deliberately not a claim that no code exists anywhere. Per-AD exact code/test/PR/CI/operations evidence still has to be attached before W0 closure.

| AD | Source-approved architecture scope | Current repository evidence class | Reuse / remaining gap / execution placement |
|---|---|---|---|
| AD-001 | Unified Group Architecture | Reference evidence | Group/Company/Business identity and scope models exist; complete production registry/authority integration remains W1/W2. |
| AD-002 | Unified Operating Model | Reference evidence | Organization, task, department and Company Factory design components exist; complete live operating model and service catalogue remain W2/W3/W4. |
| AD-003 | Unified Data Architecture | Partial reference evidence | Scoped repositories, schemas and data contracts exist; enterprise ownership/lineage/retention and Group Intelligence read composition remain W1/W2. |
| AD-004 | Unified Agent & Workforce Architecture | Partial reference evidence | Agent/employee identity, assignments, task and human talent models exist; complete workforce orchestration and shared human inbox remain W2/W3. |
| AD-005 | Unified Security, Identity & Access Architecture | Strong reference evidence; W1 open | Foundation identity/session/authorization contracts and tests exist; production identity/key lifecycle, complete exact-scope policy and operational controls remain W1. |
| AD-006 | Unified System Infrastructure & Deployment Architecture | Partial reference/design | Runtime, environment and deployment-related code/workflows exist; hosting/provider decisions and production deployment/segregation evidence remain open. |
| AD-007 | Unified Integration & Communication Architecture | Partial reference evidence | API, event, queue, outbox/inbox and adapter contracts exist; provider receipts, complete event bridge and operational delivery remain W1/W2/W6. |
| AD-008 | Unified Business Application & Functional Systems Architecture | Reference evidence | Multiple bounded Group/TIA application packages exist; application catalogue, composition and end-to-end integration acceptance remain incomplete. |
| AD-009 | Unified Workflow & Business Process Architecture | Reference evidence | Task lifecycle, approvals and handoffs exist; canonical Group/TIA execution reconciliation and shared human claim remain W2. |
| AD-010 | Unified Business Rules & Decision Logic Architecture | Partial reference evidence | Eligibility, authorization, approval and commercial calculation rules exist; complete versioned enterprise rule catalogue and domain decision coverage remain incomplete. |
| AD-011 | Unified Monitoring, Observability & Operational Control Architecture | Partial reference evidence | Health, incident and usage components exist; production telemetry, alert delivery, SLOs and operator acceptance remain W6. |
| AD-012 | Unified Quality Assurance, Testing & Validation Architecture | Reference evidence | Extensive focused and enterprise test suites exist; exact-head evidence must be mapped per capability and operational acceptance remains separate. |
| AD-013 | Unified Enterprise Business Continuity, Disaster Recovery & Resilience Architecture | Partial reference evidence; W1/W6 gated | Backup/recovery and signed reference protocols exist; independent durable recovery source, approved retention/restore and exercised recovery remain unproven. |
| AD-014 | Unified Enterprise Configuration, Change & Release Management Architecture | Partial reference evidence | CI, migration/versioning and change records exist; production release governance, rollback and configuration operations remain incomplete. |
| AD-015 | Unified Enterprise Resource, Capacity & Cost Management Architecture | Partial reference evidence | Usage, budget, cost and capacity models exist; integrated resource/cost control and operational forecasting remain incomplete. |
| AD-016 | Unified Enterprise Risk Management & Internal Control Architecture | Partial reference evidence | Risk, approval, incident and control concepts exist; enterprise risk register, control testing and remediation lifecycle need full traceability. |
| AD-017 | Unified Enterprise Corporate Governance, Policy & Compliance Management Architecture | Reference evidence | Decision, policy, authority and approval reference components exist; policy lifecycle integration and operational evidence remain W1/W3/W6. |
| AD-018 | Unified Enterprise Knowledge, Intelligence & Strategic Decision Support Architecture | Partial reference evidence; single-record purpose/classification/audit read exists | Knowledge metadata/references are stored without document bytes; raw exact-scope repository listing has no authorized search/pagination contract; Group-wide discovery/reuse and cross-company principal remain W1/W3. |
| AD-019 | Unified Enterprise Planning, Portfolio & Strategic Execution Management Architecture | Partial reference evidence; exact-scope audited portfolio snapshot exists | Portfolio read fails closed at the 500-record cap; no cursor/snapshot pagination or typed TIA-to-D07 cross-company feed is established; complete Group execution/portfolio orchestration remains W3/W5. |
| AD-020 | Unified Enterprise Process Optimization, Automation & Operational Excellence Architecture | Limited reference evidence | Process/workflow and performance components exist; systematic bottleneck discovery, controlled optimization and measured improvement are not established. |
| AD-021 | Unified Enterprise Relationship, Stakeholder & Ecosystem Management Architecture | Partial reference evidence | TIA counterparties and partner/relationship records exist; complete Group stakeholder lifecycle and relationship intelligence remain incomplete. |
| AD-022 | Unified Enterprise Customer Experience, Sales & Commercial Operations Architecture | Partial business reference evidence | TIA buyer/request, RFQ and offer workflows exist; complete customer CRM, sales lifecycle, channel and order-to-cash operations remain incomplete. |
| AD-023 | Unified Enterprise Product, Service & Portfolio Management Architecture | Partial reference evidence | TIA product/request/specification and specialist-pack contracts exist; complete Group product/service lifecycle and portfolio management remain incomplete. |
| AD-024 | Unified Enterprise Procurement, Sourcing & Supply Chain Management Architecture | Partial TIA reference evidence | Supplier discovery, sourcing, RFQ and third-party inventory source contracts exist; production supplier integrations and procurement execution remain gated. |
| AD-025 | Unified Enterprise Inventory, Warehouse & Asset Management Architecture | Partial reference evidence | Third-party inventory and stock provenance contracts exist; no Group physical warehouse is evidenced; Group facility/location capability remains future activation. |
| AD-026 | Unified Enterprise Manufacturing, Production & Quality Operations Architecture | Not evidenced as an operating system in inspected paths | Preserve as a Company-specific capability; no manufacturing execution, production capacity or plant operation is claimed. Activate only for a relevant Business. |
| AD-027 | Unified Enterprise Logistics, Transportation & Distribution Management Architecture | Partial reference evidence | Logistics-provider records and third-party inventory/delivery semantics exist; live carrier booking, shipment tracking and delivery execution are not established. |
| AD-028 | Unified Enterprise International Trade, Import, Export & Customs Management Architecture | Partial TIA/domain reference | Trade terms, product/market and regulatory context exist; end-to-end customs filing, declarations and live trade execution are not established. |
| AD-029 | Unified Enterprise Financial Management, Accounting, Treasury & Tax Management Architecture | Multiple finance reference systems identified | Budget, invoice/AP-AR, ledger, tax evidence and scenario calculator exist; statutory production accounting, banking, live tax/FX and reconciliation remain open. |
| AD-030 | Unified Enterprise Legal Affairs, Contracts & Corporate Administration Management Architecture | Partial reference evidence | Legal entity/contract/obligation lifecycle and approval controls exist; jurisdictional legal OS, broad contract read/content retrieval and production counsel workflows remain incomplete. |
| AD-031 | Unified Enterprise Human Capital, Talent & Workforce Management Architecture | Partial reference evidence | Workforce/role assignment and human talent profile/matching references exist; full HRIS, development, performance and workforce lifecycle remain incomplete. |
| AD-032 | Unified Enterprise Marketing, Brand, Communications & Growth Management Architecture | Substantial bounded reference workflow; operational integration incomplete | `BrandProfile`, `ProductMarketingBrief`, `CreativeAssetRecord`, `CampaignPlan`, `MarketplaceListing`, `MarketingLeadRecord` and `CampaignPerformanceSnapshot` are represented in `src/group_operating_systems/marketing/models.py`; `MarketingApplicationService` enforces trusted context, scope permissions, evidence/rights checks, Finance review, Owner approvals and audit. `tests/test_marketing_communications_workflows.py` covers brand/product/asset/campaign, cross-border review, manual marketplace publication proof and leads/performance. However creative rendering is an external/manual step, publication is explicitly manual, and no live social/platform adapter or shared Owner/VP human-job dispatch is proven. The example “AI prepares the social presence, human creates initial page, human returns URL, AI resumes” must extend this existing Marketing workflow and Group Task/WorkItem boundary—not replace them.
| AD-033 | Unified Enterprise Cybersecurity, Privacy & Data Protection Management Architecture | Partial reference evidence | Identity, secret boundaries, authorization and security tests exist; full enterprise security/privacy operations and production controls remain W1/W6. |
| AD-034 | Unified Enterprise Service Management & IT Service Operations Architecture | Partial reference evidence | Health, incident, internal notification and service/task components exist; complete ITSM catalogue, external paging and accepted operator service levels remain incomplete. |
| AD-035 | Unified Enterprise AI Governance, Model & Agent Lifecycle Management Architecture | Partial reference evidence | Model registry/evaluation, usage and agent role components exist; complete prompt/tool release governance and production model lifecycle remain incomplete. |
| AD-036 | Unified Enterprise Data Governance, Master Data & Data Quality Management Architecture | Partial reference evidence | Foundation organization registries, scoped domain records and local provenance exist; no enterprise MDM/golden-record service, Data Owner/Steward/Custodian registry, unified quality/remediation or end-to-end lineage service was identified. |
| AD-037 | Unified Enterprise Collaboration, Communication & Digital Workplace Architecture | Approved design; bounded mobile dashboard, Telegram ingress and voice/call reference slices have focused tests; complete internal collaboration workplace is not delivered | Reuse existing identity, task, knowledge, records, event, notification and analytics services; source-read authorization remains caller-owned in the dashboard builder; no full Command Center UI, document center, outbound Telegram/media pipeline or production readiness is implied. |
| AD-038 | Unified Enterprise Document, Content & Records Management Architecture | Partial reference evidence | Evidence/document metadata and references exist; content pipeline, permission-aware retrieval, retention and full records lifecycle remain incomplete. |
| AD-039 | Unified Enterprise Ethics, Integrity & Responsible Conduct Management Architecture | Partial governance reference | Professional integrity, conflict-of-interest and conduct controls appear in governance/workforce references; complete ethics case/reporting workflow is not evidenced. |
| AD-040 | Unified Enterprise Internal Audit, Independent Assurance & Control Evaluation Management Architecture | Design/reference scope only; not accepted | Internal owner-led verification is approved; third-party assessor is not a prerequisite. Complete control-evaluation register and evidence lifecycle remain to be proven. |
| AD-041 | Unified Enterprise Business Intelligence, Analytics & Performance Measurement Architecture | Partial reference evidence | Scoped task-performance snapshots and domain-specific reports exist; no Group metric registry, semantic BI layer, reconciled cross-company analytics or live enterprise dashboard was established. |
| AD-042 | Unified Enterprise Quality Management, Assurance & Continuous Quality Improvement Architecture | Partial reference evidence | Test/acceptance and quality/incident mechanisms exist; full nonconformance, corrective/preventive action and enterprise quality system remain incomplete. |
| AD-043 | Unified Enterprise Sustainability, ESG & Responsible Impact Management Architecture | Approved design only; bounded code search did not identify a dedicated ESG/sustainability model, service, repository or focused tests | Applicability depends on actual Company/Business activity, jurisdiction and evidence; preserve AD-049 energy/resource boundary; do not infer facilities, emissions baseline or disclosure duties. |
| AD-044 | Unified Enterprise Innovation, Research & Experimentation Management Architecture | Approved design; partial source/evidence/finding/report research lifecycle and focused tests exist; no Experiment/PoC/Prototype lifecycle evidenced | Reuse D03 research, D07 portfolio, risk, finance, legal/IP, AI governance, quality and records; approval does not authorize experiments, spending or deployment. |
| AD-045 | Unified Enterprise Architecture, Business Capability & Architecture Governance Management Architecture | Reference/design evidence | Architecture baseline, traceability and Company Factory capability governance exist; full architecture repository/change impact governance remains incomplete. |
| AD-046 | Unified Enterprise Facilities, Workplace, Physical Security & Occupational Safety Management Architecture | Not evidenced as an operating system in inspected paths | Future Group/Company facilities and safety capability; no current Group facility/site operation is implied. |
| AD-047 | Unified Enterprise Travel, Mobility, Business Visits & Field Operations Management Architecture | Owner-approved canonical specification (2026-12-07); operating system not evidenced | Canonical specification is recorded in docs/architecture/AD-047_UNIFIED_ENTERPRISE_TRAVEL_MOBILITY_BUSINESS_VISITS_FIELD_OPERATIONS.md. Existing Owner/VP dual-dashboard atomic-claim boundary is preserved. Human visits/physical checks are task types; travel scheduling, expense and field-safety workflows are not thereby implemented. |
| AD-048 | Unified Enterprise Insurance, Claims, Compensation & Risk Financing Management Architecture | Approved baseline catalogue entry; separate reviewed adaptation proposal not ratified; no operating system evidenced | The approved catalogue establishes title/concise scope only; added proposal elements require Owner ratification. Preserve boundaries with AD-016 risk, AD-025 assets, AD-029 finance and AD-030 contracts; do not infer policies, coverage, claims or reserves. |
| AD-049 | Unified Enterprise Energy, Utilities, Environmental Sustainability & Resource Efficiency Management Architecture | Not evidenced in inspected paths | Preserve for applicable companies/assets; no utility/energy monitoring or sustainability operations are claimed. |
| AD-050 | Unified Enterprise Pricing, Costing, Margin & Profitability Management Architecture | Partial reference evidence | TIA landed-cost/margin and D06 scenario calculations exist; full actual transaction costing/profit reconciliation remains incomplete. |
| AD-051 | Unified Enterprise Physical Security, Site Safety & Protective Operations Management Architecture | Not evidenced as an operating system in inspected paths | Human visits must still use safe/legal task controls; no security operations or protective service is implied. |
| AD-052 | Unified Enterprise Market Entry, Country Expansion & Internationalization Management Architecture | Partial research/design evidence | Country/market research and TIA market-entry context exist; full jurisdiction/country-entry operating workflow remains incomplete. |
| AD-053 | Unified Enterprise Demand Planning, Forecasting & Supply-Demand Management Architecture | Partial TIA/business analysis evidence | Demand/request signals and commercial analysis exist; validated forecast models and supply-demand planning are not established as an operating system. |
| AD-054 | Unified Enterprise Customer Order Management, Fulfillment & Delivery Coordination Management Architecture | Partial TIA workflow evidence | Request/offer/commercial pipeline exists; confirmed order, fulfillment, delivery proof and order-to-cash lifecycle remain incomplete. |
| AD-055 | Unified Enterprise Returns, Reverse Logistics, Warranty & After-Sales Service Management Architecture | Not evidenced in inspected paths | Preserve for companies whose seller/customer obligations require it; no returns or warranty operation is claimed. |
| AD-056 | Unified Enterprise Product Regulatory Compliance, Certification & Market Access Management Architecture | Partial domain reference evidence | Product/market regulatory evidence and specialist-pack direction exist; certificate verification and jurisdiction-specific market-access workflow remain incomplete. |
| AD-057 | Unified Enterprise Product Traceability, Serialization, Provenance & Chain of Custody Management Architecture | Owner-approved canonical specification (2026-12-07); separate unapproved additions remain excluded; partial evidence/provenance references only | Canonical specification is recorded in docs/architecture/AD-057_UNIFIED_ENTERPRISE_PRODUCT_TRACEABILITY_SERIALIZATION_PROVENANCE_CHAIN_OF_CUSTODY.md; approval is not verbatim recovery of the historical original. No complete serialization, lot genealogy, physical custody or chain-of-custody system is established; keep event time, recorded time, custody, location and ownership distinct. |
| AD-058 | Unified Enterprise External Stakeholder Collaboration, Partner Portals & Business Interaction Management Architecture | Approved baseline catalogue entry; separate reviewed adaptation proposal not ratified; no dedicated external portal evidenced | The approved catalogue establishes title/concise scope only; added proposal elements require Owner ratification. TIA counterparty/RFQ and AD-037 internal collaboration do not constitute external identity, portal tenancy or partner workspaces. |
| AD-059 | Unified Enterprise Fraud Prevention, Financial Crime, AML & Trade-Based Financial Crime Management Architecture | Not evidenced as a complete specialist system | Preserve risk-screening requirement; no AML/sanctions/financial-crime production screening or clearance is claimed. |
| AD-060 | Unified Enterprise Credit Risk, Trade Credit, Receivables & Trade Finance Management Architecture | Partial finance references only | Invoice/receivable and finance models exist; credit scoring, trade-finance instruments and bank integrations are not established. |
| AD-061 | Unified Enterprise Responsible Business Conduct, Human Rights & Supply Chain Due Diligence Management Architecture | Not evidenced in inspected paths | Preserve as applicable due-diligence capability; no complete supplier human-rights audit workflow is claimed. |
| AD-062 | Unified Enterprise Intellectual Property, Intangible Assets & Innovation Rights Management Architecture | Not evidenced as a dedicated operating system | Brand/IP references do not equal IP ownership, licensing, assignment or intangible-asset management. |
| AD-063 | Unified Enterprise Information Manipulation, Disinformation & Coordinated Influence Risk Management Architecture | Partial research reference evidence | Source verification/research risk concepts exist; specialist disinformation monitoring and incident workflow remain incomplete. |
| AD-064 | Unified Enterprise Crisis Management, Emergency Response & Strategic Incident Command Architecture | Partial incident/continuity reference evidence | Health/incidents and recovery concepts exist; crisis command, emergency response and exercises remain incomplete. |
| AD-065 | Unified Enterprise Geopolitical, Macroeconomic & Global External Environment Intelligence Management Architecture | Partial research reference evidence | Research and external environment context exist; systematic global geopolitical/macro intelligence coverage is not established. |
| AD-066 | Unified Enterprise New Business Venture Development, Incubation & Commercialization Management Architecture | Design and reference implementation evidence | Company Factory/venture intake, blueprint and workforce-fit references exist; end-to-end company creation and operational readiness remain W4-gated. |
| AD-067 | Unified Enterprise Strategic Partnerships, Alliances, Joint Ventures & Collaboration Management Architecture | Partial strategic reference evidence | Opportunity/partner concepts exist; full partner diligence, alliance/JV lifecycle and monitoring are not established. |
| AD-068 | Unified Enterprise Mergers, Acquisitions, Strategic Investments & Corporate Development Management Architecture | Partial D07 business-case references only | Venture/business-case evaluation exists; acquisition, equity investment execution and portfolio ownership workflows are not established. |
| AD-069 | Unified Enterprise Digital Platforms, Marketplaces & Platform Business Management Architecture | Not evidenced as an operating platform in inspected paths | Marketplace/social listing and page creation are future workflow requirements; publishing automation is not live. |
| AD-070 | Unified Enterprise Franchise, Business Licensing & Network Operations Management Architecture | Not evidenced in inspected paths | Preserve as an optional company-specific model; no franchise/licensing network operation is implied. |
| AD-071 | Unified Enterprise Government, Public Sector & Institutional Relations Management Architecture | Not evidenced as a dedicated operating system | Government/public-sector opportunity research may be supported by general records; institutional relationship lifecycle is not established. |
| AD-072 | Unified Enterprise Tender, Bid, Proposal & Competitive Opportunity Management Architecture | Partial reference/design evidence | Tender/bid/proposal scope and TIA commercial workflows exist; complete tender discovery, compliance matrix, submission and result tracking remain incomplete. |
| AD-073 | Unified Enterprise Shared Services & Internal Service Delivery Management Architecture | Partial reference evidence | Shared Group services, tasks, internal notifications and Company scopes exist; complete service catalogue, SLA, service request and chargeback/measurement remain incomplete. |

### 12.1 Crosswalk conclusions and no-rebuild rules

1. This is a complete **catalogue crosswalk**, not yet a complete **per-AD implementation acceptance audit**. W0 must attach exact source paths, named tests, exact-head CI evidence and operational acceptance records to every AD before closure.
2. The strongest reusable implementation families are Foundation identity/authority, Group tasks/workforce, finance reference systems, D07 strategy/business-case, TIA commercial workflows, evidence/knowledge metadata, event/usage/health/incident/recovery reference components and AD-066 Company Factory. Extend their contracts; do not replace them with duplicate systems.
3. The largest gaps are not missing architecture IDs. They are the gap between reference components and complete departmental/Company workflows, governed integrations, content retrieval, operational controls and measured business outcomes.
4. Capabilities such as manufacturing, Group warehouses, logistics execution, physical facilities, travel, returns, insurance, energy, protective operations, external portals, AML/financial crime, human-rights due diligence, IP, franchise and government relations are preserved as reusable capability scope. They are activated only when a Company/business model actually needs them; “not evidenced” is not a reason to remove them.
5. Canonical design specifications for AD-037/042/043/044 are now recovered; approval remains design-level. AD-047 approval is recorded but its full specification remains to be recovered. AD-048/057/058 baseline catalogue entries remain in the approved 73-ID set; their separately reviewed adaptation proposals remain unratified until explicit Owner approval is evidenced. AD-057's original detailed specification remains source-limited. No AD-074 is created.
6. Company Factory selects each capability as Selected/Required, Not Applicable with rationale, Deferred or Unknown/To Be Validated. No inventory, facility, transaction, staff, provider, cost, license or workflow is assumed merely because an AD exists.
7. The next W0 pass must validate each “reference evidence” classification against exact code and test paths, and each “not evidenced” classification through a bounded repository search before finalizing. This register must be updated append-only with evidence and dates; do not convert assumptions into facts.



### 12.2 Historical bounded source-tree/test-path verification — 2026-12-07 (main baseline 1dd7d745)

A recursive tree inspection at the historical `main` baseline `1dd7d745804b18cbfe56226b3ede9be54c4616b4` (2026-12-06) returned 868 tracked files (tree response not truncated). This is a historical snapshot, not the current tree count. This confirms the following bounded path/test facts and refines the preliminary table above:

| Capability family | Current source paths identified | Focused test paths identified | Correct evidence interpretation |
|---|---|---|---|
| Foundation / AD-001–AD-017 | `src/group_foundation/*`, including organization, identity, access, approvals, governance, evidence, audit, workload identity and migrations | `tests/test_foundation.py`, `tests/test_trusted_identity.py`, `tests/test_approval_workflow.py`, `tests/test_audit_history.py`, `tests/test_cloud_run_workload_identity.py` and related migrations/security tests | Broad reference implementation exists; W1 operational/durable production gates remain open. The tree alone does not establish all AD-level behaviors. |
| Group tasks / AD-004, AD-009, AD-031, AD-073 | `src/group_operating_systems/tasks/*`, `hr/*`, `catalog/*`, `mobile/*`, `operations/*` | `tests/test_group_task_lifecycle.py`, `tests/test_group_task_handoff*`, `tests/test_human_talent_registry.py`, `tests/test_hr_lifecycle_workflows.py`, `tests/test_group_mobile_dashboard.py` | Task lifecycle, human fit/capacity, mobile/dashboard contracts and handoffs have reference code/tests; shared two-human inbox and atomic claim remain absent from bounded review. |
| Finance / AD-015, AD-029, AD-048, AD-050, AD-059, AD-060 | `src/group_operating_systems/finance/*` | `tests/test_finance_budget_planning.py`, `tests/test_finance_double_entry_ledger.py`, `tests/test_finance_invoice_lifecycle.py`, `tests/test_finance_tax_evidence.py` | Multiple reference finance workflows exist; no production bank/ERP/tax integration or complete financial crime/credit insurance OS is inferred. |
| Legal / AD-017, AD-030 and related | `src/group_operating_systems/legal/*`, `src/group_operating_systems/jurisdiction/*` | `tests/test_legal_governance_workflows.py`, `tests/test_department_activity_jurisdiction_context.py` | Legal entity/contract/obligation and jurisdiction context reference workflows exist; general contract/document read API and professional legal operating system remain incomplete. |
| Marketing / AD-032 | `src/group_operating_systems/marketing/models.py`, `repository.py`, `service.py` | `tests/test_marketing_communications_workflows.py` | A bounded marketing/communications reference package exists. Do not repeat the earlier “no dedicated package identified” wording; completeness, publishing integrations, campaign analytics and shared human page setup remain unproven. |
| Strategy / Company Factory / AD-019, AD-045, AD-066 | `src/group_operating_systems/strategy/*` (venture intake/classification/evaluation, Blueprint, preflight, provisioning, workforce preparation, readiness and operating plans) | `tests/test_strategy_business_development_workflows.py`, `tests/test_strategy_company_factory_lifecycle.py`, `tests/test_strategy_company_factory_preflight.py`, `tests/test_strategy_company_factory_workforce_preparation.py`, `tests/test_strategy_company_factory_readiness.py` | Significant reference implementation and focused tests exist. This is not proof of legal incorporation, production provisioning, complete Company operations or W4 acceptance. |
| Research / AD-018, AD-052, AD-063, AD-065 | `src/group_operating_systems/research/*` and model research modules | `tests/test_research_intelligence_workflows.py`, `tests/test_research_jurisdiction_context.py`, `tests/test_model_research_sources.py` | Bounded research/model intelligence exists; full global sector, macro/geopolitical, disinformation and market-entry intelligence remains broader than the inspected reference system. |
| Knowledge / AD-003, AD-018, AD-031, AD-036, AD-038, AD-041, AD-042 | `src/group_operating_systems/knowledge/*` | `tests/test_group_knowledge.py`, `tests/test_knowledge_learning_management.py` | Knowledge metadata and learning lifecycle reference packages exist; full document-content ingestion, permission-aware retrieval, SOP/prompt registry and enterprise LMS/metrics remain incomplete. |
| TIA commercial / AD-021–AD-028, AD-050, AD-052–AD-057, AD-060, AD-072 | `src/tia/requests/*`, `discovery/*`, `companies/*`, `website_intelligence/*`, `evidence/*`, `verification/*`, `outreach/*`, `offers/*`, `analysis/*`, `reporting/*` | TIA request, discovery, company, website, evidence, verification, outreach, offer and landed-cost/risk test families | A meaningful buyer-first commercial reference pipeline exists; external provider integration, real outreach, live trade/customs/logistics, actual orders/fulfillment and commercial outcome acceptance remain separately gated. |

**Correction log:** the recursive tree proves a Marketing package and a focused Marketing workflow test exist. Accordingly AD-032 is now classified as partial reference implementation, not “no package identified.” This is a good example of why path-level tree inspection must precede gap declaration. It does not change the higher-level finding that a complete departmental operating system is not yet evidenced.

**Next evidence step:** inspect service implementations and assertions for each package, then retrieve exact-head workflow results for the commits that introduced them. A filename or passing test name alone is not enough to classify an AD as integrated or operationally accepted.


### 12.3 AD-032 Marketing deep-check correction — 2026-12-07

The Marketing source and focused test were opened, not inferred from filenames alone. Findings:

- `MarketingApplicationService` is a trusted-context, scope-authorized application service with explicit permission references for brand, product brief, creative asset, campaign, marketplace listing, lead and performance actions. It audits record lifecycle actions.
- Brand approval is Owner-evidence-backed; product claims require product/source evidence; creative assets require rights evidence and rendered-output reference; campaigns require approved budget, Finance review and Owner approval; cross-border campaigns require a jurisdiction determination; listings require platform-policy review, Owner approval and publication proof; leads require consent verification; performance snapshots require source evidence.
- The test suite uses synthetic identity, authorization, audit and provider-verifier fixtures. It proves reference workflow behavior, not a production identity composition, live social network, external creative renderer or marketplace integration.
- The source docstring explicitly says creative generation and marketplace publication are ports/manual steps only and that the service does not activate paid campaigns or publish listings externally.

**Implication for the Owner's social-page example:** keep the existing Marketing records and approval lifecycle. Add the missing shared human job/claim/result loop to the canonical Group WorkItem/TaskRecord and link the human's page URL as evidence/artifact to the relevant Marketing/Company Blueprint record. The originating AI workflow validates the URL/page ownership or access evidence and resumes the already-prepared workflow. Do not create a separate social-media task engine, and do not claim automatic account creation/publishing is already implemented.


## 13. Post-merge W0 reconciliation update — 7 December 2026

The current detailed source/read-path and architecture evidence is maintained in `docs/implementation/W0_GROUP_INTELLIGENCE_DATA_DOMAIN_AND_SOURCE_REGISTER.md`, now through §6.106. PR #1012 merged the governance/architecture and AD-001..AD-073 source reconciliation at `6d192871cc6c911d6f41999301a80769c955cd6e`; PR #1016 removed a duplicate Decision Register row at `b1151f92410422f6e786677e266c1980c23dd381`; PR #1017 corrected W0 section numbering at `3b7517397dea959837217f61c972ef8adddf899a`; PR #1019 recorded the TIA third-party inventory source gap at `325e6aa9576bdc5c04e66d404a0c46abb7eef33f`; PR #1020 corrected the AD-047 approval trace at `511e3ce8583f6272417ad2271d51c720395dc5bc`; PR #1021 corrected the AD crosswalk and section numbering at `b30a964ba04f139dd3caea590c7b8e6b95b27e69`; PR #1022 recorded D05/D06 read-path completeness and focused-test gaps at `de35694b9015b7d1731c169a8235d297198f6902`; PR #1023 recorded the TIA freshness enforcement gap at `d632df64a89c8f8d9e383723d91f1ffa5ddd0692`; PR #1024 reconciled DEC-GROUP-004 with current Knowledge/Research services at `92131450ceece3e7aaee0f30185c465b41243b8f` and passed 983 exact-head Enterprise Batch tests; PR #1025 synchronized the W0-first resume state at `4fe0fbd9ec3d580da8de7e0d093421c8a9c88606`. These are documentation/governance changes, not runtime implementation or phase acceptance.

Current repository posture at main `4fe0fbd9ec3d580da8de7e0d093421c8a9c88606`: W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; Issues #510, #521 and #455 remain open. Seven older Draft PRs (#958/#950/#949/#910/#904/#902/#169) remain diverged and must not be merged wholesale; their source material is retained for targeted fresh-main reconciliation. The full current PR and issue state is recorded in W0 §6.106 and Master Execution Plan §17.14.

The W0 register, not this high-level capability inventory, is the detailed authority for exact source paths, tests, CI, architecture evidence classifications and unresolved read/source gaps. No code, runtime permission, provider, credential, external action, deployment or production behavior was activated by this update.


## 13.1 Owner-approved AD-047 / AD-057 specification and exact implementation reconciliation — 2026-12-07

This section supersedes the earlier statement in §4 that AD-047/AD-057 detailed specifications remain source-limited. Both now have Owner-approved canonical specifications under docs/architecture/ (approval recorded in W0 §6.120 and Master Execution Plan §17.25). They are newly authored specifications approved by the Owner, not verbatim recovery of unavailable historical originals.

W0 §6.122 contains exact named code/test mapping. AD-047 has reusable generic task/workforce and finance foundations, but the current TaskRecord/lifecycle model supports one assignee and does not evidence Owner+VP dual-dashboard atomic claim or dedicated travel/visit lifecycles/tests. AD-057 has TIA evidence, claim assessment, counterparty and offer records/tests, but no product/lot/unit identity, serialization, genealogy, custody-event lifecycle or dedicated tests were identified in inspected paths. These are partial reusable components, not architecture acceptance.

Do not describe either architecture as implemented or operational. Keep AD-048 and AD-058 adaptation proposals unratified. W0 remains ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; W2–W7 not accepted; production gates remain NOT PROVEN.
