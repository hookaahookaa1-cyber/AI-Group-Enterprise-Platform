# AI Group Enterprise Workspace — Product & Architecture Vision

**Status:** Owner-confirmed product direction; architecture/design baseline for progressive implementation  
**Date:** 2026-12-06  
**Applies to:** AI Group Enterprise Platform and all current/future companies hosted by the Group  
**Change class:** Documentation and product requirements only  
**Implementation authority:** This document records the Owner's confirmed target experience. It does not, by itself, authorize runtime changes, production integrations, provider selection, paid usage, credentials, external data transfer, deployment or launch.

## 1. Executive intent

AI Group is intended to become a unified enterprise operating and management system for a group of companies. It is not merely a collection of agents, a chatbot, or a reporting dashboard.

The Owner must be able to manage the Group from one advanced Enterprise Workspace: issue instructions, inspect the state of companies and shared departments, review evidence and results, monitor financial and operational performance, approve or reject decisions, and follow execution through completion.

The platform combines:

- One Group-level Owner workspace and executive command center.
- A coordinating CEO/orchestration function.
- The existing nine approved central departments, shared across applicable companies.
- Independent company workspaces with company-scoped operations, records, files, budgets and outcomes.
- Reusable specialist capability packs where justified.
- Provider-neutral integrations that let departments perform real work through external APIs, software and services.
- A unified workflow, artifact, evidence, decision, audit and reporting experience.

The target experience is **one Group, one dashboard, one governed operating environment**, with independent company workspaces inside it.

## 2. Owner-confirmed operating model: two instruction routes

Both routes are required. They are complementary, not competing modes.

### 2.1 CEO-mediated route

The Owner submits a request, idea, objective or instruction to the CEO/Group Orchestrator. The CEO:

1. Interprets the request and clarifies its intended outcome where necessary.
2. Determines whether it is a Group initiative, company initiative or shared-service request.
3. Creates or updates the appropriate project/workspace and execution plan.
4. Assigns work to the relevant central departments, company teams and specialist capabilities.
5. Coordinates dependencies, handoffs, conflicts, deadlines, budgets and risk.
6. Collects deliverables, evidence, costs and exceptions.
7. Reviews completeness and consistency, then presents a consolidated result and any decisions reserved for the Owner.

### 2.2 Direct routing

The Owner may address an existing central department or a specific company workspace directly. The request must not be forced through the CEO as a mandatory bottleneck.

The receiving department/company owns execution within its approved mandate and permissions. The CEO retains Group-level visibility and may coordinate cross-company or cross-department dependencies, conflicts and escalations.

### 2.3 Shared governance for both routes

Both routes use the same identity, authorization, company scope, workflow, audit, artifact, cost and approval controls. Direct routing does not bypass governance. CEO mediation does not grant the CEO or an agent authority that has not otherwise been approved.

## 3. Owner Workspace — Group Headquarters

The Owner Workspace is the primary Group-level interface. It is an operational decision center, not a static KPI page.

It should provide:

- **Decision inbox:** pending approvals, rejected/returned items, decision deadlines, responsible owner, options, recommendation, rationale, impact and supporting evidence.
- **Group overview:** status of companies, departments, portfolios, projects, critical operations and material exceptions.
- **Financial overview:** actual and forecast financial information, revenue, expenditure, cash position, budgets, commitments, profitability and variances, with source, period, company scope and confidence clearly identified.
- **Operational overview:** active, blocked, delayed, completed and at-risk work; service levels; milestones; dependencies and exceptions.
- **Risk and governance:** material risks, control failures, unresolved incidents, compliance actions and escalation items.
- **Performance:** company, department, project and service performance against approved objectives and budgets.
- **Cost transparency:** internal operating cost and provider/model/API usage, quota, latency and cost attribution where measurable.
- **Evidence and reports:** access to the documents, datasets, calculations, generated files and source records behind reported outcomes.
- **Command entry:** a consistent place to issue a CEO-mediated instruction or select a permitted direct destination.

Every important summary should allow the Owner to drill down to the underlying company, project, operation, task, decision, artifact, evidence and event records. A displayed number must not be detached from its scope, time period, source or actual/forecast status.

## 4. CEO / Group Orchestrator

The CEO function is the Group-level orchestration and coordination layer. It translates Owner intent into governed work and consolidates outcomes.

Expected capabilities:

- Intake and interpretation of Owner requests.
- Project and work-package formation.
- Department/company routing and assignment.
- Dependency and handoff coordination.
- Cross-company conflict detection and escalation.
- Progress, deadline, risk and cost monitoring.
- Deliverable and evidence completeness checks.
- Consolidation of departmental findings into decision-ready briefs.
- Presentation of decisions requiring Owner approval.
- Return of final outputs, generated artifacts, unresolved assumptions and next actions.

The CEO is not a single technical choke point. Direct routing is supported, and departments may execute approved work independently while publishing status and material exceptions to the shared Group operating view.

The CEO does not replace department mandates, company management, formal approval rights or the Owner's reserved authority.

## 5. Central departments as executable shared services

The existing nine approved central departments remain the organizational baseline. This vision does not create a tenth department, add central employees, or change reporting lines.

A central department is a real shared functional service, not merely a conversational persona. Depending on its mandate and approved capabilities, it may research, plan, create, analyze, operate tools, execute workflows, validate outputs and report measurable results.

A department may contain multiple functions, sections, professional disciplines, agents and tool adapters. Each capability must have an accountable owner, input/output contract, permissions, evidence requirements, quality criteria, escalation route and cost attribution.

### 5.1 Multi-company service model

A central department may serve several companies through the same reusable service implementation. Each consuming company retains its own:

- Business records and data scope.
- Objectives, plans and work queues.
- Budgets and spending limits.
- Provider account/credential references where applicable.
- Approval thresholds and authorized actors.
- Deliverables, history and audit trail.

Shared service logic must not imply unrestricted sharing of company data. Reusable commercial knowledge and source/evidence references are shared Group resources by default under DEC-GROUP-004, without uploader-company exclusivity or routine per-record approval. Cross-company analytical access to underlying company records is performed only through the dedicated, authenticated, purpose-bound Group Intelligence Authority and only after its W1 authorization, audit and evidence controls are implemented and accepted. Ordinary Company Agents remain within their own Company/Business scope. Specific source portions remain restricted where a documented confidentiality, privacy, legal privilege, government/security classification, contractual or other legal restriction applies; source ownership, transactions, budgets and obligations are not merged.

### 5.2 Example: Marketing as an executable department

Marketing should be capable, when its mandate, integrations and permissions are implemented, of delivering an end-to-end governed workflow such as:

1. Receive a company brief, objective, audience and budget.
2. Research market, audience, competitors and campaign context.
3. Prepare strategy, campaign plan, content calendar and measurable objectives.
4. Generate or coordinate text, graphics, images, audio and video assets.
5. Validate brand, claims, format, rights and quality requirements.
6. Prepare platform-specific content and publication schedules.
7. Submit paid campaigns, external publication or other approval-gated actions for authorization.
8. Publish only through an approved integration and authorized execution path.
9. Collect reach, engagement, conversion, spend and other platform results.
10. Analyze performance and return evidence-backed recommendations.

The example illustrates the required level of operational completeness; it does not claim these integrations or permissions are currently implemented or authorize any paid campaign or external publication.

## 6. Company Workspaces

Every company has a distinct operational workspace within the same Group application. A company workspace is not a separate disconnected product.

A company workspace may include, as relevant to that company's approved business model:

- Company overview, objectives and operating status.
- Projects, operations, tasks, milestones and exceptions.
- Customers, suppliers, partners and counterparties.
- Company-specific processes and specialist modules.
- Documents, contracts, correspondence and evidence.
- Revenue, expenditure, budgets, commitments and financial reports.
- Departmental service requests and delivery status.
- Decisions, approvals, risks, audit history and performance.
- Outputs generated by internal capabilities or external providers.

Company-specific workflows remain company-scoped by default. For example, TIA trade, RFQ, supplier, freight, shipment and cargo-handling workflows belong to TIA unless a later approved design generalizes a reusable capability or exposes a governed service to another company.

A Group user can navigate from the Group overview into a company workspace without leaving the unified platform. Company isolation remains enforced in data access, search, files, tools, analytics, agent context and audit.

## 7. Capability, department, provider and tool model

The architecture must distinguish four concepts:

1. **Department:** the organizational owner of a business function.
2. **Capability:** a defined ability to perform a task or produce an outcome.
3. **Provider/tool:** an internal or external application, model, API, dataset or service that helps implement a capability.
4. **Workflow:** the governed sequence that combines people/agents, capabilities, tools, approvals and evidence to complete work.

A provider's product catalogue must not dictate the organization chart. First identify the business capability and its owner; then select an appropriate implementation and provider.

### 7.1 Capability placement

Use the established L0–L4 placement model:

- **L0 — Shared Group Core:** identity and authorization, company scoping, workflow/task contracts, approvals, evidence/artifact records, audit, knowledge interfaces, provider/tool registries, adapter contracts, cost controls, observability and shared reporting primitives.
- **L1 — Central Department Function/Section:** capabilities that belong to one of the existing nine departments.
- **L2 — Reusable Specialist Capability Pack:** substantial specialist disciplines with independent domain models, workflows, tools and acceptance criteria that may serve multiple companies when activated.
- **L3 — Company-Specific Module/Service:** capabilities tied to one company's business model, counterparties, data or operational process.
- **L4 — External Provider/Tool:** external or internal software, API, model, platform, dataset or service used behind a governed interface.

**Terminology boundary:** The L0–L4 labels above are the *capability-placement model* defined by `SPECIALIST_DOMAIN_COVERAGE_REVIEW.md`. They are separate from the L0–L4 *authority levels* used in the Organizational & Leadership Manual and Architecture Master Register (Owner, CEO, Directors, Employees and functional Reviewer/Approver). These are two orthogonal models and must not be mapped onto each other or used interchangeably. Implementation specifications should name the model explicitly whenever an L-level is referenced; neither model changes the other.

The Core provides generic contracts and controls. It must not absorb every professional discipline or company-specific process.

### 7.2 Provider-neutral integration lifecycle

For each capability, the platform should support a governed lifecycle:

1. Capability requirement and owner are defined.
2. Candidate providers/tools are evaluated against quality, functionality, data sensitivity, security, availability, cost and portability.
3. A provider-neutral interface/adapter is specified.
4. Authentication, scopes, quotas, rate limits, webhooks/events, idempotency, retries, timeouts and failure modes are assessed.
5. Conformance and regression tests verify the adapter contract.
6. Provider activation requires the applicable approval, credentials and environment controls.
7. Usage, quality, latency, errors, quota and cost are monitored and attributed.
8. Providers can be paused, replaced or retired without rewriting the business workflow wherever the contract permits.

The architecture should allow multiple providers for one capability and controlled selection/fallback. It must never silently fall back to a paid provider, create paid commitments, transfer confidential data or activate a production integration without the required authorization.

### 7.3 Illustrative integration families

These are capability examples, not vendor selections or commitments:

| Department/domain | Example capabilities | Example provider/tool families |
|---|---|---|
| Marketing & Communications | Research, content, image/video/audio creation, scheduling, publishing, campaign analytics | Content and media generation APIs; social-platform APIs; analytics and advertising platforms |
| Engineering & Product Realization | Drafting, 2D/3D CAD, CAE, simulation, CAM, PLM and manufacturing preparation | CAD/CAE/CAM/PLM applications, geometry/simulation engines, file-conversion and manufacturing APIs |
| Finance & Administration | Accounting, reconciliation, budgeting, payments and reporting | Accounting/ERP systems, banking/payment APIs and financial-data services |
| Operations & Organizational Management | Process orchestration, project/service operations, workflow and monitoring | BPM/workflow tools, project/service management APIs and observability platforms |
| Human Resources & Talent Management | Recruitment workflows, talent records, learning and performance processes | HRIS/ATS/LMS and assessment integrations |
| Learning, Development & Knowledge Management | Document processing, knowledge search, learning content and controlled knowledge | Document/knowledge platforms, search/vector services and learning systems |
| AI Research, Innovation & Technology Intelligence | Research, source discovery, technical evaluation and benchmarking | Search/research APIs, technical databases, patent/standards sources and model evaluation tools |
| Technology & AI Systems | Software delivery, infrastructure, data, security and AI operations | Git hosting, CI/CD, cloud/platform APIs, databases, monitoring and model gateways |
| Legal & Governance | Contract workflows, policy/obligation tracking and compliance research | Document/contract systems, regulatory information services and compliance platforms |

The table is an initial integration-discovery map. It does not certify that any listed provider is suitable, available, free, approved or connected.

## 8. Unified work, records and artifact model

The Group Workspace should expose a consistent relationship between core business records. The conceptual model includes:

- **Group**
- **Company**
- **Project**
- **Operation**
- **Task**
- **Artifact**
- **Evidence**
- **Decision**
- **Approval**
- **Event**
- **Provider/Tool**
- **Capability**
- **Department/Service**

Each record should have a stable identifier, owner, company/group scope, permissions, lifecycle state, timestamps, provenance and audit history as appropriate. Relationships must be explicit rather than inferred from filenames or conversational context.

### 8.1 Artifact and evidence center

Files and generated outputs are first-class business artifacts. An artifact may be linked to a project, operation, task, decision, company, department or provider execution.

The intended user experience is to upload, organize, inspect, preview where supported, download where authorized, version and reuse relevant files within the Enterprise Workspace rather than routinely switching to unrelated file-storage products.

The file experience should be designed for heterogeneous inputs, including (subject to format support and security validation):

- PDF and common office documents.
- Spreadsheets and structured data.
- Images, audio and video.
- Source code, repositories and technical documentation.
- Web links and captured web evidence.
- CAD/3D engineering files and simulation outputs.
- Generated reports, diagrams, datasets and deliverables.

The system must distinguish file metadata from stored file bytes, and both from extracted/indexed content. Production storage, backup/restore, encryption, malware scanning, content-type validation, retention, access/download APIs, preview/rendering and search/retrieval each require explicit implementation and acceptance evidence. A metadata registry or local development adapter alone is not proof of a complete production file service.

### 8.2 Tool execution and output return

Where a specialist application cannot run natively inside the web dashboard, the platform should integrate with it through an approved API, worker, remote execution service or controlled connector. The Workspace should still present the job status, inputs, logs or relevant execution evidence, generated outputs and next actions in one place where the integration contract supports them.

Do not promise that every desktop application can be embedded or fully operated inside a browser. The product requirement is a unified governed workflow and result experience, with execution location chosen according to the tool's technical and licensing constraints.

## 9. Financial and operational truthfulness

Financial and performance information is a central Owner need, but the interface must preserve the distinction between:

- Actual posted/verified results.
- Imported but unreconciled data.
- Estimates and forecasts.
- Agent-generated analysis or recommendations.
- Approved budgets and commitments.
- Pending transactions or proposed spend.

Every metric should identify company/group scope, reporting period, currency/unit, source, freshness and status. Consolidated Group reporting must respect company permissions and must not double-count shared-service costs or intercompany transactions. Financial outputs should be traceable to their underlying records and calculation method.

Agents may prepare analysis and recommend decisions. They must not create payments, commit budgets, purchase services, sign contracts or execute other reserved financial/legal actions without the required authority and approval.

## 10. Decision and approval experience

A decision presented to the Owner should normally include:

- The question and why a decision is required.
- Requesting company, department and accountable owner.
- Available options, including defer/reject where appropriate.
- Recommendation and rationale.
- Expected benefits, costs and financial implications.
- Risks, assumptions, dependencies and uncertainty.
- Supporting artifacts, sources and calculations.
- Consequences of approval, rejection or deferral.
- Exact action that will occur after approval, and whether it is reversible.

Approval must be a recorded event tied to the exact proposal/version and scope. Material changes after approval require renewed authorization. Agents must not infer approval from silence, prior unrelated approvals or a conversational suggestion.

## 11. Non-functional requirements and control principles

The target Workspace must preserve:

- **One Group experience, explicit company boundaries.**
- Least-privilege access and role/mandate-based authorization.
- Company-scoped operational/source records, files, agent context, credentials and provider accounts, with the dedicated DEC-GROUP-004 Group Intelligence exception for permitted shared commercial knowledge and purpose-bound analytical reads.
- Traceable instructions, assignments, tool calls, approvals and outcomes.
- Idempotent execution and safe handling of ambiguous external outcomes.
- Human approval for Owner-reserved, high-impact, paid, legal or externally visible actions.
- Provider-neutral interfaces and replaceable adapters.
- Clear distinction between recommendation, authorization, execution and acceptance.
- Cost, quota, latency, quality and failure observability.
- Resilience, recovery and evidence-backed operational acceptance.
- Accessibility and usable Owner-level summaries with drill-down to detail.
- No false claim that an integration, storage service, financial ledger or workflow is production-ready until its evidence and gate are accepted.

## 12. Delivery and sequencing principles

This vision is a product target to be implemented progressively. It must not cause a restart of the project or block the active TIA/Group execution path.

1. Preserve the approved W0–W7 order, current blockers and phase acceptance gates.
2. Continue the active dependency-safe implementation work; this document is not a new phase gate or a reason to pause TIA work.
3. Treat the Owner Workspace, CEO routing, direct routing, company workspaces, artifacts and provider-backed department execution as product requirements to map onto existing work packages and their dependencies.
4. Reuse existing Group Foundation, departmental capabilities, company isolation, workflow, evidence, audit, provider and integration designs where they satisfy the requirement.
5. Identify genuine gaps from current repository evidence before proposing implementation.
6. Prioritize requirements that directly affect a component currently under implementation, security, authorization, company isolation or operational correctness. Put other requirements into the appropriate later-stage backlog.
7. Keep specialist-domain coverage as the approved parallel non-blocking workstream.
8. Keep TIA-specific business processes in TIA's company scope unless a separately justified reusable capability is approved.
9. Separate design, reference implementation, tested integration, operational acceptance, production activation and launch authorization.

### 12.1 Suggested progressive work packages (planning candidates)

These packages are a mapping aid, not an approved reordering of W0–W7:

- **WP-A — Workspace information architecture:** Owner/Group navigation, CEO command center, direct department/company entry points, company switch/navigation and executive drill-down.
- **WP-B — Unified work model:** consistent Group/Company/Project/Operation/Task/Decision/Approval/Artifact/Event relationships and lifecycle visibility.
- **WP-C — Owner decision center:** decision inbox, proposal versioning, approval records, impact/risk/cost presentation and post-decision tracking.
- **WP-D — Company workspaces:** isolated company dashboards, company-specific workflows, records, reporting and shared-service consumption.
- **WP-E — Artifact center:** secure upload, durable storage, preview/rendering, extraction, indexing, download, versioning and generated-output handling.
- **WP-F — Executable department capabilities:** decompose each existing department into owned capabilities, workflows, tool requirements, acceptance criteria and controlled execution permissions.
- **WP-G — Provider integration operations:** provider registry, adapters, conformance, activation approvals, routing, monitoring, cost attribution, pause/replacement and retirement.
- **WP-H — Executive intelligence:** reliable financial/operational aggregation, forecast/actual separation, exception management and evidence-linked reporting.

Actual sequencing must follow the canonical Master Execution Plan, accepted phase gates and verified dependencies. These packages must not be treated as new phases or independent permission to begin production work.

## 13. Decisions and assumptions register

### 13.1 Owner-confirmed in this product direction

- AI Group is intended to be a unified operating and management platform for a group of companies.
- The Owner's primary experience is one advanced Group dashboard/Owner Workspace.
- Both CEO-mediated routing and direct routing to an existing department or company are required.
- Existing central departments are shared services that may serve multiple companies.
- Departments must ultimately be able to perform real work through governed capabilities and connected tools/APIs, not only generate text.
- Companies require distinct workspaces and data boundaries inside the unified platform.
- The Owner needs decision approvals, operational outcomes, financial results, risks, reports and evidence in the same environment.

### 13.2 Architecture recommendations to validate against existing specifications

- Treat the Workspace as the unified product shell over existing Group services, not a new parallel platform.
- Use a single governed work/artifact/decision model across CEO and direct routes.
- Model departments as owners of capabilities and workflows; model providers as replaceable implementations behind adapters.
- Make company scope explicit in every relevant record, tool execution, search and report.
- Attribute provider and shared-service costs to the consuming company/work item wherever reliable.
- Provide drill-down from every executive metric or recommendation to evidence and source records.

### 13.3 Items requiring later evidence or explicit approval

- Exact dashboard navigation, widgets and visual design.
- Detailed mapping of the current nine department mandates to executable capabilities.
- Selection, procurement, activation or paid use of external providers.
- Production database, object storage, hosting, KMS and other infrastructure choices.
- Production file retention, legal hold, backup/restore and deletion policy.
- Financial source-of-truth systems, accounting rules, consolidation and intercompany treatment.
- Permission thresholds for publication, spend, external outreach, contracts and other consequential actions.
- Any change to the approved organization, formal authority, production security or launch gate.

## 14. Acceptance criteria for the eventual product

The Workspace should not be described as complete until evidence demonstrates, at minimum:

1. An Owner can view the Group and navigate to each authorized company workspace from one application.
2. The Owner can issue a CEO-mediated instruction and a direct department/company instruction, with both routes producing traceable governed work.
3. The CEO can coordinate and consolidate work without blocking authorized direct execution.
4. A central department can serve multiple companies while company records, files, credentials, budgets and agent context remain isolated.
5. A department capability can execute through an approved adapter and return status, evidence, costs and outputs.
6. Provider failures, retries, duplicate requests, quota exhaustion and ambiguous outcomes are handled safely and observably.
7. The Owner can review a decision with options, rationale, evidence, cost/risk impact and approve/reject/defer it with an auditable record.
8. Group and company financial/operational reporting distinguishes actuals, estimates, forecasts and unreconciled data and drills down to sources.
9. Supported files can be uploaded, stored, previewed or rendered, retrieved, versioned and linked to work items under tested access controls.
10. High-impact, paid and externally visible actions respect explicit authority, approval and cost controls.
11. The product's operational, security, recovery and acceptance evidence meets the relevant approved phase gates.

Passing a UI demonstration alone is insufficient; acceptance requires end-to-end evidence for the underlying records, permissions, workflows, integrations and failure behavior.

## 15. Relationship to existing repository documents

This document is a product-level vision and requirements baseline. It complements, and does not replace:

- `AGENTS.md` and `docs/implementation/PROJECT_CONTINUATION_PROTOCOL.md` for agent workflow and repository governance.
- `docs/implementation/MASTER_EXECUTION_PLAN.md` and `docs/implementation/PHASE_TRACKER.md` for canonical execution order and phase status.
- `docs/product/PERSONAL_FIRST_COMMERCIAL_READY_STRATEGY.md` for the governing personal-first deployment direction and conditional commercialization boundary; this does not create a new phase or customer-facing delivery prerequisite.
- `docs/governance/OWNER_DECISIONS_AND_CONTINUITY_RECORD.md` and the Decision Register for Owner-confirmed authority and provider-neutral direction.
- `docs/organization/SPECIALIST_DOMAIN_COVERAGE_REVIEW.md` for progressive specialist-domain discovery and L0–L4 placement.
- The External Provider Integration Catalog and adapter lifecycle specification (when merged/available on the governing branch) for detailed provider integration lifecycle.
- Existing evidence, security, company isolation, finance, workflow and departmental specifications for implementation contracts and acceptance.

Where this vision appears to conflict with an approved source specification, do not silently override the source. Record the exact conflict and obtain the required review/Owner decision.

---

**Implementation boundary:** This document defines the target product experience and requirements. It does not certify current implementation coverage, authorize a new phase, relax any blocker, alter TIA's existing sequence, or approve runtime, provider, security, financial, production or launch changes.


## 16. Group Intelligence and cross-company opportunity discovery

The Group Workspace must expose a governed Group Intelligence capability under DEC-GROUP-004. It is not a new department, a duplicate master database or unrestricted cross-company access. It connects reusable commercial knowledge, evidence, market signals, capabilities, capacity, relationships, costs and outcomes from the Group's existing systems of record.

The default is that reusable commercial knowledge and source/evidence references are Group resources. The originating Company/Agent remains credited in provenance, and source ownership, transactions, contracts, budgets, legal obligations and execution authority remain with their accountable owners. Restrictions apply to the specific information or source portions justified by documented legal, contractual, privacy, privilege or security obligations. Where raw content is restricted, the system should expose the maximum permitted facts, provenance and redacted/derived evidence.

The dedicated Group Intelligence Authority is the only intended cross-company analytical principal for full-detail source reads. Its identity, purpose, scope, authorization, audit, read completeness and evidence controls must be implemented and accepted through W1 before runtime access is claimed. Ordinary Company Agents remain Company/Business-scoped.

The opportunity lifecycle combines:
- **Demand-led discovery:** expressed/observed buyer need, tender, request, shortage or service requirement.
- **Capability-led discovery:** discovered supplier/provider capability, resource, underused capacity, regional advantage or market gap.
- **Hybrid construction:** combining multiple demands, capabilities or Company services into an evidence-backed offer.

Group Intelligence identifies and explains candidate opportunities; D07 coordinates qualification and Group portfolio routing; relevant departments and Company owners validate evidence, economics, legal constraints and execution capacity. Qualified opportunities go to the appropriate existing Company or TIA. If no current business is a fit, the opportunity may enter Company Factory for idea/project/business evaluation. Analytical access does not authorize outreach, RFQs, offers, contracts, payments or launch.

## 17. AI Group Company Factory and complete digital business preparation

AI Group is the parent enterprise and business-building platform. Through the existing Company Factory under AD-066, it can take an Owner-submitted idea through evidence-led evaluation and, where approved, prepare the complete operating design of a new business rather than merely creating a Company record.

The Company Factory determines whether the idea should remain an idea, become a bounded Group project, operate within an existing Company, or justify a separately scoped platform Company. It then composes a tailored Blueprint using the existing nine central departments, reusable Group services, specialist capability packs and Company-specific modules.

The target business-preparation scope includes:
- Business model, products/services, market, customers, pricing and commercial journey.
- Operating processes, workflows, service levels, responsibilities, controls and KPIs.
- Company identity, brand, website, landing pages, product/service pages and appropriate digital channels.
- Lead sourcing under permitted rules, lead capture, qualification, CRM and follow-up.
- Marketing/content planning, approval, publication preparation and analytics.
- Customer, supplier and partner inquiry handling, sales support, bookings/orders and service workflows where relevant.
- Company-specific systems, data ownership, access controls, integration needs, reporting, monitoring, incident handling and continuity.
- Workforce/agent capability packages, assignments, review responsibilities and required human expertise.
- Financial model, resource proposal, risk, legal/regulatory review, readiness evidence and staged activation plan.

The Group supplies shared engines and departments; the Company retains its own identity, customer-facing channels, operational records, budgets, approvals and accountability. The Blueprint and prepared digital assets are not proof of legal incorporation, domain/account ownership, live integrations or launch. Domain/account purchases, provider activation, paid marketing, public publication, hiring, legal formation, external commitments, production cutover and launch retain their separate approval gates.
