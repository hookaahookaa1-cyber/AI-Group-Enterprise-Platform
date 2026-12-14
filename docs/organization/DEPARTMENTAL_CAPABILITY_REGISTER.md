# AI Group Departmental Capability Register

**Status:** Initial source-aligned audit baseline; not an implementation claim.  
**Companion:** `docs/organization/DEPARTMENTAL_CAPABILITY_AUDIT.md`

This register identifies the professional operating systems and capability families that must be specified for the nine approved central departments. The entries below are an audit worklist, not a declaration that each system already exists or that every candidate capability is approved for immediate implementation.

## 1. Cross-cutting capabilities used by all departments

| Capability family | Shared responsibility | Specialist ownership |
|---|---|---|
| Organization/workforce registry | Stable employee/agent identity, departments, roles, assignments and reporting | HR owns workforce lifecycle; Operations owns process/assignment coordination |
| Identity, authorization and approvals | Authentication, least privilege, business scope, reserved approvals and audit | Technology implements; Legal/Governance defines control policy; Owner approves reserved authority |
| Task/workflow and service catalogue | Task intake, assignment, status, dependencies, SLA, escalation and completion | Operations owns workflow standards; each department owns its task types |
| Knowledge, records and evidence | Documents, source provenance, versions, retention and retrieval | Learning/Knowledge governs knowledge lifecycle; each department owns domain content |
| AI/model/tool governance | Model/tool catalogue, policy, usage, quota, cost, evaluation and change control | Technology operates gateways; AI Research evaluates; Finance reviews cost; Legal reviews terms/risk |
| Reporting and analytics | KPI definitions, lineage, dashboards and audit-ready reports | Operations defines enterprise performance; departments own domain measures |
| Collaboration and communication | Internal messages, announcements, meetings, decisions and notifications | Operations governs workflow; Technology provides adapters; CEO/Owner channels follow authority |
| Security, privacy and continuity | Access, data classification, incident, backup, recovery and safe pause | Technology implements; Legal/Governance defines obligations; service owners maintain runbooks |

## 2. Department capability map

### D01 — Operations & Organizational Management

**Source mandate:** workflow management, operational coordination, process improvement, organizational management and operational performance.

**Required capability families to specify:**
- Enterprise task intake, triage, assignment, dependency and escalation management.
- Process/workflow catalogue and versioned SOP/playbook management.
- Service catalogue, internal service requests, service ownership and service-level tracking.
- Cross-department handoff and acceptance/rejection management.
- Workload, queue, capacity, bottleneck and overdue-work analysis.
- Meeting agenda, minutes, decisions, actions and follow-up.
- Operational KPI, incident/exception and continuous process improvement.
- Change-impact assessment for operational process changes.

**Candidate tool categories:** workflow/BPM, task/portfolio management, process mapping, service desk, calendar/meeting records, dashboard/BI, process analytics. External products remain unevaluated until tool assessment.

**Core outputs:** task/workflow records, SOPs, service reports, handoff receipts, bottleneck analyses, meeting/action records, process-improvement proposals.

**Critical controls:** no reassignment outside role/scope; no silent acceptance of handoffs; immutable decision/audit history; manual fallback and idempotent task execution.

### D02 — Technology & AI Systems

**Source mandate:** design, develop, integrate, secure, maintain and operate the group's technology and AI systems.

**Required capability families to specify:**
- Enterprise architecture and technical standards.
- Software engineering lifecycle: requirements, design, implementation, review, testing, release and rollback.
- AI/model/tool gateway, provider registry, routing, quotas and usage/cost telemetry.
- Integration/API/event/queue and adapter lifecycle.
- Infrastructure/runtime, configuration and secrets management.
- Identity/security engineering, vulnerability/dependency management and secure SDLC.
- Data platform, database, document/object storage and migration management.
- Observability, incident response, backup/restore, continuity and capacity management.
- Technical asset/configuration inventory and environment management.
- Technical documentation, runbooks and support/service operations.

**Candidate tool categories:** source control/CI, issue tracking, API testing, static analysis, dependency scanning, secrets manager, cloud/runtime, observability, database and browser automation. Provider and product decisions require separate evaluation.

**Core outputs:** architecture/ADR, code and reviewed PRs, test evidence, release records, integration contracts, security findings, runbooks, service-health and cost reports.

**Critical controls:** no production secrets or paid services without approval; segregated environments; code review and test gates; least privilege; no deployment or outbound activation without authorization.

### D03 — AI Research, Innovation & Technology Intelligence

**Source mandate:** monitor AI, models, agents, technology, software, infrastructure, commerce, economics, markets, business models and productivity; identify, evaluate and recommend improvements.

**Required capability families to specify:**
- Technology/vendor/product scouting and technology radar.
- Research question design, source discovery and evidence appraisal.
- Model/provider benchmark and task-fit evaluation.
- Tool comparison including terms, privacy, API, portability, cost and limits.
- Experiment portfolio, hypothesis, test plan, result and reproducibility.
- Market/economic/business-model intelligence in coordination with Strategy.
- Innovation intake, scoring, prioritization and benefits tracking.
- Research knowledge base, source freshness and periodic revalidation.
- Responsible AI, model risk and emerging-technology watch.

**Candidate tool categories:** research/search, source monitoring, benchmarking/evaluation harnesses, experiment tracking, technical documentation and analytics.

**Core outputs:** research briefs, technology radar entries, vendor comparisons, benchmark reports, experiment records, adoption recommendations and retirement notices.

**Critical controls:** cite sources and dates; distinguish fact from opinion; do not activate tools/providers or change production configuration; experiment in bounded non-production scope.

### D04 — Learning, Development & Knowledge Management

**Source mandate:** organizational learning, training, documentation, knowledge management and capability development.

**Required capability families to specify:**
- Enterprise knowledge architecture, taxonomy, metadata and ownership.
- SOP/playbook, prompt, template and training-material lifecycle.
- Knowledge ingestion, source validation, versioning and deprecation.
- Role-based learning paths, onboarding and capability assessments.
- Prompt/toolkit training and evaluation feedback loops.
- Lessons learned, incident/post-project reviews and reusable patterns.
- Knowledge search, retrieval quality, access filtering and freshness.
- Training completion and learning-effectiveness reporting.

**Candidate tool categories:** knowledge base/document management, LMS, retrieval/search, authoring, version control and assessment tools.

**Core outputs:** controlled knowledge articles, SOPs, prompt packages, learning paths, assessments, onboarding packs and lessons-learned records.

**Critical controls:** source attribution, owner/reviewer/version, access scope, no ingestion of secrets or restricted HR/commercial data into general knowledge, controlled publication.

### D05 — Legal & Governance

**Source mandate:** legal/governance oversight, policies, approvals, compliance, legal risk and protection of the group's interests.

**Required capability families to specify:**
- Governance policies, authority matrix, decision and exception registers.
- Contract lifecycle: intake, metadata, obligations, renewals, amendments and closure.
- Legal research and regulatory intelligence by jurisdiction, entity, sector and activity.
- Compliance obligations register, calendar, evidence and control mapping.
- Corporate/entity and licensing requirements research (without assuming legal status).
- Privacy/data protection and records-retention review.
- IP, brand, content claims and licensing review.
- Counterparty, sanctions, fraud and legal-risk screening where lawful and relevant.
- Dispute/claim and legal matter tracking.
- Legal review workflows and external counsel handoff.

**Candidate tool categories:** contract/document management, regulatory databases, legal research sources, compliance/GRC, calendar and evidence management.

**Core outputs:** legal issue lists, sourced regulatory briefs, contract metadata/obligation registers, compliance calendars, risk opinions for professional review, policy and approval records.

**Critical controls:** jurisdiction and effective date mandatory; official source preferred; no invented legal advice; no signing, filing, acceptance or binding legal decision by an Agent; qualified professional review where required.

### D06 — Finance & Administration

**Source mandate:** financial planning, budget preparation/monitoring, cost and expense management, financial reporting, administrative records and financial support to businesses.

**Required capability families to specify:**
- Chart of accounts and accounting policy framework.
- General ledger, journals, period close and financial statements, when a legal/accounting entity and source records exist.
- Accounts payable/receivable and invoice/expense processing.
- Cash, bank reconciliation, receivables/payables and cash-flow management.
- Budgeting, forecasting, scenario planning and variance analysis.
- Cost accounting, project/product/unit economics and profitability.
- Fixed assets, subscriptions, procurement and administrative asset register.
- Multi-currency and multi-entity consolidation when relevant.
- Tax intelligence by jurisdiction, entity, transaction, product and tax period.
- Tax calendar, registration thresholds, rates/brackets, filings and evidence tracking.
- Financial controls, fraud indicators, reconciliation and audit support.

**Candidate tool categories:** accounting/ERP, expense/invoice capture, budgeting/FP&A, tax/regulatory sources, spreadsheet/BI and document storage.

**Core outputs:** ledger and reconciliations, budget/forecast, cash-flow view, cost model, financial statements, tax obligation matrix, tax calendar and variance reports.

**Critical controls:** do not invent transactions or tax rates; tax data must include jurisdiction, entity, tax type, effective date and authoritative source; no payment, filing, transfer, accounting certification or tax position approval without delegated authority and qualified review as applicable.

### D07 — Strategy & Business Development

**Source mandate:** strategic planning, market/sector studies, business development, opportunity assessment, business-model evaluation, partnerships and portfolio oversight.

**Required capability families to specify:**
- Group strategy, objectives, initiatives and strategic performance.
- Market/sector intelligence, sizing, segmentation and trend analysis.
- Competitive intelligence and market-entry assessment.
- Business model, value proposition and revenue-model evaluation.
- Opportunity funnel, qualification, scoring and prioritization.
- Business case, feasibility, scenario and sensitivity analysis (with Finance/Legal).
- Partnership and channel opportunity assessment.
- Portfolio/resource allocation recommendations.
- Country/sector/product attractiveness and risk analysis.
- Strategic monitoring, assumptions register and early-warning indicators.

**Candidate tool categories:** market research, company/industry databases, economic/statistical sources, BI, scenario/financial modelling and CRM/opportunity tracking.

**Core outputs:** strategy, market studies, opportunity assessments, business cases, partner assessments, expansion proposals and portfolio reports.

**Critical controls:** state data limitations and assumptions; do not present estimates as facts; financial/legal conclusions require specialist review; Owner approves new businesses, investment and strategic commitments.

### D08 — Marketing & Communications

**Source mandate:** marketing strategy, brand management, content/communications, digital marketing, campaigns, performance and business marketing support.

**Required capability families to specify:**
- Market, audience, customer and competitor research.
- Brand strategy, identity, brand asset and claim governance.
- Product/service positioning, messaging and value proposition.
- Content strategy, editorial calendar and multilingual copywriting.
- Creative production: image, design, product photography briefs, video/storyboards and catalogues.
- Campaign planning, channel selection, budget and approval workflows.
- Social, search, email and marketplace/listing operations.
- Lead capture, qualification, routing and CRM coordination.
- Campaign analytics, attribution, conversion and optimization.
- Reputation, communications, crisis messaging and internal communications support.

**Candidate tool categories:** market analytics, design/image generation, content management, social/campaign management, SEO, email/CRM, marketplace channels and analytics.

**Core outputs:** market research, brand kits, content plans, approved creative assets, campaign briefs, listing packs, lead reports and performance analysis.

**Critical controls:** no false product claims, fabricated reviews, unlicensed imagery, spam or platform-policy circumvention; publication and paid campaigns require approval and channel-specific permission; distinguish organic/free from paid placements and record actual results.

### D09 — Human Resources & Talent Management

**Source mandate:** workforce planning, staffing, role/assignment management, employee performance and development coordination; AI agent identity/role/presentation are governed separately from human talent records.

**Required capability families to specify:**
- Workforce plan, role architecture and position/assignment management.
- AI-agent lifecycle, stable identity, capabilities, prompt/profile version and approved tool bindings.
- Human employee HRIS and lawful employment record.
- Competency/skill taxonomy with proficiency and evidence verification.
- Recruitment and candidate evaluation support with human decision-making.
- Capacity, availability, workload and skills-based task matching.
- Onboarding, offboarding, access provisioning/revocation and equipment coordination.
- Performance objectives, review history and development plans.
- Training needs and succession/continuity planning.
- Workforce analytics, fairness checks and privacy controls.

**Candidate tool categories:** HRIS, skills/learning platform, workforce planning, scheduling, performance management and access lifecycle integrations.

**Core outputs:** workforce plan, role/assignment register, verified competency profiles, capacity reports, onboarding/offboarding checklists, development plans and performance summaries.

**Critical controls:** separate AI identity/presentation from permissions and role assignment; separate human HR data from general task context; minimize personal data; no opaque automated hiring/promotion/discipline/termination decisions.

## 3. TIA dependency mapping — initial hypothesis to validate

| TIA work stage | Central department capabilities required |
|---|---|
| Request intake and qualification | Operations; Strategy; Learning/Knowledge; Technology |
| Market/demand discovery | Strategy; AI Research; Technology; Legal/Governance for source/terms constraints |
| Company and website intelligence | AI Research; Technology; Legal/Governance; Operations |
| Verification and regulatory checks | Legal/Governance; Strategy; AI Research; specialist external sources |
| RFQ and commercial communication | Marketing/Communications; Legal/Governance; Operations |
| Offer normalization and landed-cost analysis | Finance; Strategy; Legal/Governance; Operations |
| Campaign/listing/customer-facing materials, where in scope | Marketing; Legal/Governance; Finance for approved spend |
| Evidence, records and learning | Learning/Knowledge; Operations; Technology |
| Security, integrations and continuity | Technology; Legal/Governance; Operations; Finance |

This dependency map is a starting hypothesis and must be validated against the detailed TIA requirements and approved business model before it is used as an implementation gate.

## 4. Status rules

No department capability in this register is considered implemented or operational solely because it appears here. Each item must be decomposed into a Department Operating Specification and linked to repository implementation, tests, integration evidence and operational acceptance.


## 5. Department Operating Specification progress

The following first-pass DOS documents have been created on the audit branch. They are drafts for source traceability and review, not approval or operational-readiness claims.

| Department | DOS document | Status |
|---|---|---|
| D01 Operations & Organizational Management | `departments/D01_OPERATIONS_ORGANIZATIONAL_MANAGEMENT_DOS.md` | Draft; repository evidence and gap assessment appended |
| D02 Technology & AI Systems | `departments/D02_TECHNOLOGY_AI_SYSTEMS_DOS.md` | Draft; repository evidence review included |
| D03 AI Research, Innovation & Technology Intelligence | `departments/D03_AI_RESEARCH_INNOVATION_TECH_INTELLIGENCE_DOS.md` | Draft; model-research/evaluation evidence reviewed |
| D04 Learning, Development & Knowledge Management | `departments/D04_LEARNING_DEVELOPMENT_KNOWLEDGE_DOS.md` | Draft; knowledge metadata evidence reviewed |
| D05 Legal & Governance | `departments/D05_LEGAL_GOVERNANCE_DOS.md` | Draft; Foundation governance evidence reviewed |
| D06 Finance & Administration | `departments/D06_FINANCE_ADMINISTRATION_DOS.md` | Draft; finance-control evidence reviewed |
| D07 Strategy & Business Development | `departments/D07_STRATEGY_BUSINESS_DEVELOPMENT_DOS.md` | Draft; dedicated department system not evidenced in inspected tree |
| D08 Marketing & Communications | `departments/D08_MARKETING_COMMUNICATIONS_DOS.md` | Draft; bounded `src/group_operating_systems/marketing` reference workflow and focused tests exist; live channel integrations, publishing and complete departmental operation remain unproven |
| D09 Human Resources & Talent Management | `departments/D09_HR_TALENT_MANAGEMENT_DOS.md` | Draft; Foundation workforce reference and approved target talent model reviewed |

A DOS draft is not complete until source traceability, schemas, tool choices, prompt packages, evaluation cases, implementation mapping and the applicable review/acceptance gate are completed.
## 6. Cross-cutting design artifacts

- `DEPARTMENT_ARCHITECTURE_TRACEABILITY.md`: initial department-to-AD-001..AD-073 mapping; architecture association does not imply implementation.
- `DEPARTMENT_TASK_AGENT_TOOL_PACKAGE_STANDARD.md`: common task definition, agent role, prompt, tool manifest and evaluation package requirements.
- `ENTERPRISE_TASK_CONTRACT_RECONCILIATION.md`: reconciles Group Work Item, TIA Agent Execution, Event and Workforce Assignment as separate linked concepts.
- `DEPARTMENT_SERVICE_AND_HANDOFF_CONTRACTS.md`: canonical v1.0.0 internal service interfaces for D01–D09, common request/response envelope, cross-department handoff acceptance, workflow participant map and current implementation boundaries. Contract design is closed under delegation; runtime package approval/activation remains separate.
- `DEPARTMENTAL_CAPABILITY_AUDIT_FINDINGS.md`: initial repository evidence, cross-enterprise gaps and TIA dependency assessment.


## 7. Initial department task and prompt catalogues

Each department now has an initial task-type catalogue with required inputs, output expectations, prompt boundaries, tool categories and acceptance scenarios. These remain draft definitions; they are not yet registered runtime task types, JSON Schemas or enabled prompts.

| Department | Task/prompt catalogue |
|---|---|
| D01 Operations | `departments/D01_OPERATIONS_TASK_PROMPT_CATALOG.md` |
| D02 Technology | `departments/D02_TECHNOLOGY_TASK_PROMPT_CATALOG.md` |
| D03 AI Research | `departments/D03_RESEARCH_TASK_PROMPT_CATALOG.md` |
| D04 Learning/Knowledge | `departments/D04_KNOWLEDGE_TASK_PROMPT_CATALOG.md` |
| D05 Legal/Governance | `departments/D05_LEGAL_TASK_PROMPT_CATALOG.md` |
| D06 Finance | `departments/D06_FINANCE_TASK_PROMPT_CATALOG.md` |
| D07 Strategy | `departments/D07_STRATEGY_TASK_PROMPT_CATALOG.md` |
| D08 Marketing | `departments/D08_MARKETING_TASK_PROMPT_CATALOG.md` |
| D09 HR/Talent | `departments/D09_HR_TASK_PROMPT_CATALOG.md` |

Next required step: reconcile each task's logical inputs/outputs with versioned schemas, current runtime tool IDs, active Foundation permission definitions and integration tests before enabling any task type.


## 8. Proposed machine-readable contracts

Draft JSON Schema contracts are under `docs/schemas/proposed/`:
- `work_item.schema.json` — enterprise Work Item.
- `execution_run.schema.json` — child Agent Execution Run.
- `execution_result.schema.json` — structured execution result.
- `task_definition.schema.json` — registered department task type.
- `prompt_package.schema.json` — versioned role/task prompt package.
- `tool_manifest.schema.json` — composition-registered tool manifest.
- `evaluation_suite.schema.json` — task evaluation and regression suite.

These files passed JSON parsing validation in the authoring environment. They are **proposed contracts only**: no runtime schema registry, Pydantic models, migration or production validation is implemented. A full JSON Schema validator, compatibility review and Owner approval are required before code adoption.


## 9. Cross-department validation and roadmap

- `CROSS_DEPARTMENT_ACCEPTANCE_SCENARIOS.md` defines six representative enterprise scenarios, including tool adoption, country entry, the TIA commercial cycle, marketplace listing with human publication, tax/entity readiness and skills-based assignment/agent presentation changes.
- `ENTERPRISE_CAPABILITY_IMPLEMENTATION_ROADMAP.md` defines dependency-ordered implementation workstreams and the TIA resumption gate.


### 10.1 D08 implementation evidence correction — 2026-12-07

The earlier D08 maturity row is superseded by the current-main source inspection recorded in `DEPARTMENTAL_CAPABILITY_AUDIT_FINDINGS.md` §25 and the Owner-Directed Enterprise Capability Reconciliation Register §7.3. Reuse the existing Marketing models/repository/application service and its evidence, approval, consent, budget and audit boundaries. Do not create a parallel campaign/listing/lead engine. The DOS remains Draft; the bounded reference workflow does not prove live platform publishing or a complete D08 operating system.