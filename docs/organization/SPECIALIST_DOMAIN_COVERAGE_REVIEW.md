# Specialist Domain Coverage Review — D01–D09

**Status:** Approved parallel non-blocking workstream; initial hypotheses only  
**Date:** 2026-12-05  
**Authority:** Existing Owner-approved nine-department baseline and departmental audit mandate  
**Companion:** `docs/organization/DEPARTMENTAL_CAPABILITY_AUDIT.md` and `docs/organization/DEPARTMENTAL_CAPABILITY_REGISTER.md`

## 1. Purpose

This review adds a deliberate specialist-domain completeness check to the existing D01–D09 departmental audit. Its purpose is to discover important professional disciplines, sub-functions, tools, data sources and external APIs that may be missing or under-specified, then place each capability in the correct organizational and technical layer.

This is an additive audit method. It does **not** create a tenth department, change the approved nine departments/eight central AI employees, change reporting lines, approve a new company, select vendors, authorize spending, grant permissions, or activate integrations.

The review must distinguish:
- a genuinely missing capability;
- an existing responsibility that has not yet been decomposed into a professional function;
- an existing capability that lacks process, data, tools, API or acceptance detail;
- a specialist capability that should be reusable but activated only when needed;
- a company-specific capability that should remain outside the shared core;
- an intentionally deferred capability with a recorded trigger for reconsideration.

## 2. Governing placement model

Every discovered capability must be assigned to the smallest correct layer:

### L0 — Shared Group Core
Only foundational services that multiple departments/companies need: identity and authorization, approvals, task/workflow contracts, records/evidence, knowledge retrieval, audit, provider/tool registry and adapters, usage/cost controls, observability, reporting primitives and continuity.

The Core owns generic infrastructure and contracts. It must not absorb every industry's professional rules or every company's operating process.

### L1 — Central department function or section
A professional function that belongs to one of the existing nine departments' mandates. It is represented as a section/sub-function/service within that department's DOS and capability register, not as a new central department.

### L2 — Reusable specialist capability pack
A substantial specialist discipline with its own domain model, workflows, tools, data and acceptance tests, but potentially useful to more than one company. It is separately versioned and activated only for companies/workflows that need it.

Examples for evaluation, not approved implementation: Engineering & Product Realization Pack; Supply Chain & Logistics Pack; Quality Management Pack; Customer Service Pack; Cybersecurity Assurance Pack.

### L3 — Company-specific module or service
A capability tied to one operating company's business model, counterparties, data, regulatory context or operational execution. It stays within that company boundary unless a separate reuse decision is justified.

Example: TIA's trade/shipping operations, shipment coordination, cargo handling, freight documentation and shipment exception workflows may begin as TIA-owned modules. A later company may consume an approved TIA service or a generalized Logistics Pack through a stable contract; it should not copy TIA's internal implementation or pull TIA-specific records into its own scope.

### L4 — External provider/tool
A CAD application, ERP, shipping API, market-data source, design platform, laboratory system or other external product is a provider behind an approved capability contract and adapter. It is not itself an organizational department or a domain capability.

**Placement rule:** classify the business capability first, then choose the organizational owner, technical package and provider. Do not let the availability of a vendor API dictate the organization chart.

## 3. Required review dimensions

For each department, reviewers must examine:

1. Mandate coverage: every source-approved responsibility and deliverable is represented.
2. Professional discipline coverage: required specialist disciplines and sub-functions are named.
3. Process coverage: intake, planning, execution, exception, review, closure and learning are defined.
4. Decision coverage: recommendations, execution authority, approvals and escalation are explicit.
5. Data coverage: records, master data, evidence, provenance, ownership, sensitivity and retention dependencies are identified.
6. Tool coverage: desktop/cloud applications, open-source systems, commercial SaaS, APIs, public data and manual fallback are considered.
7. Integration coverage: API capability, authentication/scopes, webhooks/events, rate limits, quotas, export, idempotency and failure behavior are assessed.
8. Quality coverage: domain-specific standards, validation, independent review and measurable acceptance tests exist.
9. Cross-department coverage: one accountable owner is named; supporting departments and handoffs are mapped.
10. Company applicability: Group-wide, selected companies, one company, or future/conditional use is stated.
11. Lifecycle coverage: discovery, assessment, sandbox, conformance, approval, activation, monitoring, replacement and retirement are specified.
12. Value and proportionality: expected value, complexity, operating burden, cost, risk and minimum viable alternative are recorded.

A department is not considered complete merely because its name or a broad capability family appears in the register.

## 4. Initial specialist coverage hypotheses by department

The following list is a structured inspection checklist, **not a finding that these capabilities are absent**. Each item must be checked against the approved Organizational Manual, AD-001–AD-073, current DOS, capability register, source code, tests and existing decisions before it is classified as a gap.

### D01 — Operations & Organizational Management
Review whether the current scope sufficiently decomposes:
- Enterprise service management and service ownership.
- Process architecture, BPMN/process modelling, SOP control and process mining.
- Project, programme and portfolio delivery operations.
- Business continuity, operational resilience, incident/problem/change management.
- Vendor/service performance, SLA/OLA and operational acceptance.
- Facilities/workplace operations only where a real company scope requires them.
- Customer/supplier service operations and case management, with domain ownership retained by the relevant company.

### D02 — Technology & AI Systems
Review whether the current scope sufficiently decomposes:
- Enterprise architecture, platform engineering and software/product engineering.
- API management, integration engineering, event/queue and adapter operations.
- Data engineering, database administration, data quality and lineage.
- Cybersecurity engineering, application/cloud security, vulnerability management and security operations.
- SRE/DevOps, observability, incident response, backup/restore and capacity.
- AI engineering, MLOps/LLMOps, model evaluation, agent/tool runtime and governance implementation.
- Engineering software integration foundations: CAD/CAE/CAM/PLM connectors, simulation pipelines, file exchange and design-data lifecycle **without making D02 the owner of every engineering discipline**.

### D03 — AI Research, Innovation & Technology Intelligence
Review whether the current scope sufficiently decomposes:
- Scientific/technical research methods and evidence appraisal.
- Technology scouting, patent/prior-art and standards intelligence.
- Competitive/product intelligence and technology forecasting.
- Experiment design, benchmarking, reproducibility and R&D portfolio tracking.
- AI/model/provider evaluation and responsible-AI research.
- Research data management and source-freshness monitoring.

### D04 — Learning, Development & Knowledge Management
Review whether the current scope sufficiently decomposes:
- Enterprise knowledge architecture, taxonomy and controlled vocabularies.
- Technical documentation, controlled documents and records knowledge interfaces.
- Learning design, instructional design, competency pathways and assessment.
- Knowledge engineering, semantic search, retrieval quality and knowledge graphs.
- Lessons learned, communities of practice and organizational learning measurement.
- Controlled standards/specification libraries and revision awareness.

### D05 — Legal & Governance
Review whether the current scope sufficiently decomposes:
- Corporate governance, delegated authority and policy lifecycle.
- Contract lifecycle and obligation management.
- Regulatory intelligence, licensing and jurisdiction-specific compliance.
- Privacy, data protection, records/legal-hold coordination and IP/licensing.
- Third-party, sanctions, integrity and counterparty risk screening where lawful.
- Enterprise risk/compliance control mapping and governance reporting.
- Product claims, advertising/consumer protection and sector-specific regulatory review.

### D06 — Finance & Administration
Review whether the current scope sufficiently decomposes:
- Financial accounting, close, consolidation and management reporting.
- FP&A, budgeting, scenario modelling and treasury/cash-flow visibility.
- Cost accounting, project/product/unit economics and pricing support.
- Procurement operations, spend controls, vendor financial master data and AP/AR.
- Tax intelligence and evidence calendars by jurisdiction and entity.
- Insurance/claims and administrative asset/subscription management where applicable.
- Financial risk, fraud indicators, reconciliation and audit evidence.

### D07 — Strategy & Business Development
Review whether the current scope sufficiently decomposes:
- Corporate and portfolio strategy, strategic planning and OKRs.
- Market sizing, industry/sector intelligence and competitor analysis.
- Product strategy, product management and product portfolio governance.
- Venture design, feasibility, business cases and stage-gate evaluation.
- Partnerships, channels, alliances and commercial model design.
- Pricing/revenue-model strategy and customer/value proposition validation.
- Geographic expansion, scenario planning and strategic risk.

### D08 — Marketing & Communications
Review whether the current scope sufficiently decomposes:
- Brand strategy, identity systems and brand asset governance.
- Product marketing, positioning, messaging and go-to-market.
- Content operations, editorial, localization and creative production.
- SEO/SEM, social, email, performance marketing and campaign operations.
- Marketing automation, CRM/lead lifecycle interfaces and attribution.
- Public relations, corporate communications, reputation and crisis communications.
- Customer research, voice-of-customer and conversion optimization.
- Consent, channel policy, advertising claims and platform API governance.

### D09 — Human Resources & Talent Management
Review whether the current scope sufficiently decomposes:
- Organization design, workforce planning and role/competency architecture.
- AI-agent workforce lifecycle and human HR lifecycle as distinct governed records.
- Recruitment/talent acquisition and evidence-based assessment support.
- Learning/career development and succession/continuity.
- Performance, engagement, capacity, scheduling and workload planning.
- Compensation/payroll/benefits only when a human workforce/legal entity requires them.
- Occupational health/safety and employee relations only where applicable and with qualified controls.
- Fairness, privacy and human review for consequential employment decisions.

## 5. Cross-cutting specialist domains requiring explicit ownership

These domains often fall between departments. They must not become ownerless or be duplicated as independent systems:

| Domain | Accountable central owner (proposed mapping) | Supporting departments | Placement guidance |
|---|---|---|---|
| Enterprise risk framework | D05 | D01, D02, D06, D07 | D05 governs method/register; domain teams own and treat their risks |
| Quality management system | D01 for Group process quality; domain quality remains with each business | D02, D06, D07, D08, D09 and company specialists | Shared quality framework; Engineering/Product QA or sector QA as specialist packs |
| Procurement & vendor lifecycle | D06 for commercial/spend control | D01, D02, D05, requesting department | Shared procurement policy/workflow; domain technical evaluation stays with requester/D02 |
| Data governance & data quality | D02 implements platform controls; D04 owns knowledge/records classification practice; source departments own business data | D05, D06, all departments | Avoid one generic data team owning all domain truth |
| Product management | D07 for product/portfolio strategy | D02, D08, Finance, Legal, operating company | Product owner belongs to the relevant product/business; D07 supplies Group method |
| Customer experience/service | D08 for customer insight/brand journey; D01 for service operations | D07, D06, Legal, company operations | Separate marketing experience from service delivery and case resolution |
| Supply chain/logistics | Company-specific by default; D01 coordinates Group standards if reused | D06, D05, D07, D02 | TIA-specific until another approved business need justifies a reusable pack/service |
| Cybersecurity | D02 engineering/operations owner; D05 governance/control-policy reviewer | D01, D04, all departments | One security engineering capability, not a new central department |
| Engineering & product realization | Reusable specialist pack; D02 owns integration/runtime; D07 owns portfolio/business case | D03 research, D04 standards/knowledge, D05 IP/safety/regulatory, D06 costing, company product owner | Do not place CAD/CAE/CAM professional design authority wholly inside central IT |
| Sustainability/EHS | Relevant company/domain owner; D05 tracks legal obligations; D01 coordinates operational controls | D06, D07, D02 and specialist reviewers | Activate only when sector, facility, product or law makes it material |
| Business intelligence/performance | D01 owns Group operational KPI semantics; each department owns domain metrics; D02 supplies data/BI platform | D06, D07, all departments | Shared reporting infrastructure, distributed metric ownership |

These mappings are proposed audit defaults, not final appointment or permission grants. Existing approved mandates and source decisions take precedence; material conflicts must be recorded and escalated.

## 6. Engineering domain — recommended specialist-pack boundary

Engineering is too broad to be treated as one API integration or a generic D02 subfolder. If a Group company enters a design/manufacturing/product-realization activity, evaluate a versioned **Engineering & Product Realization Pack** that can be activated selectively.

Potential subdomains:
- Requirements and systems engineering.
- Concept development and design review.
- 2D/3D CAD and parametric modelling.
- CAE: structural, thermal, fluid, electromagnetic and other relevant simulation.
- CAM/CNC toolpath and manufacturing planning.
- PLM/PDM: parts, BOM, revisions, engineering change and configuration control.
- Materials/process selection and manufacturing feasibility.
- Tolerance, fit, reliability, maintainability and safety analysis.
- Quality inspection, metrology and test/validation.
- Costing, sourcing, production planning and supplier capability.

The pack should define neutral contracts for geometry/design files, metadata, units, coordinate systems, materials, constraints, simulation inputs/results, BOM/revisions, manufacturing outputs and review evidence. Each CAD/CAE/CAM/PLM vendor or open-source application is an adapter/provider candidate behind those contracts.

**Important limitation:** a language model plus CAD API does not by itself certify that a design is manufacturable, safe, compliant or dimensionally correct. Engineering outputs require deterministic geometry/solver checks, versioned assumptions, domain-specific validation and qualified human sign-off where safety, regulation or physical risk is material. AI may draft, transform, compare and explain; it must not fabricate professional certification.

## 7. Discovery-to-decision workflow

For every candidate capability:

1. Capture its source mandate or business rationale and the workflow that needs it.
2. Search current DOS/register, architecture catalogue, code, tests and decision records for existing coverage.
3. Assign one classification: COVERED; COVERED-BUT-UNDERSPECIFIED; MISSING-SPECIFICATION; MISSING-IMPLEMENTATION; SPECIALIST-PACK-CANDIDATE; COMPANY-SPECIFIC; DUPLICATE; DEFERRED; or OWNER-DECISION-REQUIRED.
4. Name one accountable department/function and all supporting functions.
5. Assign placement L0–L4 and explain why a smaller/shared layer is not appropriate.
6. Define users/companies, inputs, outputs, records, process, authority and data class.
7. Identify tool categories and API requirements before naming vendors.
8. Evaluate candidate tools/providers using licensing, security, privacy, API maturity, scopes, reliability, rate limits, cost, portability, export and fallback.
9. Define conformance, sandbox, failure, recovery, security and domain-quality tests.
10. Score business value, reuse potential, complexity, risk, operating burden and dependency; record evidence and uncertainty.
11. Recommend implement now, specify now/implement later, pilot after approval, keep company-specific, or defer.
12. Obtain the required departmental/CEO/Owner approvals; reserved decisions remain reserved.

## 8. Prioritization model

Use explicit gates before any weighted score. A high score cannot override a legal, security, authority or dependency blocker.

- **P0:** required for approved Group operating baseline, safety, authority, evidence, financial/legal control or an accepted critical workflow.
- **P1:** necessary for the first credible commercial workflows of the approved operating businesses.
- **P2:** valuable expansion or specialist depth not required for initial readiness.
- **P3:** speculative, low-evidence or high-burden capability; defer until a concrete use case exists.

For each candidate, record:
- Business criticality and failure impact.
- Number/type of companies and workflows served.
- Reuse potential and degree of domain coupling.
- User/operator benefit and measurable outcome.
- Implementation and ongoing operating complexity.
- Data sensitivity, legal/regulatory exposure and safety risk.
- Provider/API maturity and portability.
- Cost/quota and free/manual alternative.
- Dependency and readiness of upstream shared services.

Do not build a specialist pack solely because it is impressive or technically possible. Require a real workflow, a named consuming business, a measurable outcome and a credible acceptance method.

## 9. Required audit outputs

The completed review must produce:
1. A D01–D09 specialist function tree, with each function mapped to approved source responsibility or clearly labelled proposal.
2. A gap ledger with classification, evidence, owner, placement, priority, dependencies and decision state.
3. A cross-department ownership/handoff matrix for shared specialist domains.
4. A candidate specialist-pack catalogue with company applicability and activation conditions.
5. A company-specific capability register, initially including TIA only where its approved scope requires it.
6. A tools/API requirements matrix, provider-neutral until vendor assessment.
7. Domain knowledge/standards/data-source matrix.
8. Test and acceptance matrix, including professional review and safety requirements.
9. Explicit deferred/unknown items and triggers to revisit.
10. A change-impact report confirming no unapproved department, employee, architecture ID, permission or production capability was created.

## 10. Coverage-record acceptance criteria and non-blocking sequencing

These criteria determine when a department's specialist coverage review may be marked complete. They are not a prerequisite for W0–W7 execution, TIA continuation, W1 exit, W2 start, or any phase gate.

A department's specialist coverage review may be marked complete when:
- All nine departments have been checked against source mandates and their DOS, not just against this hypothesis list.
- Every discovered candidate has an evidence-backed classification and accountable owner.
- Duplicate functions and cross-department overlaps have one accountable owner and documented supporting roles.
- Every specialist pack has a clear activation boundary and does not enlarge Shared Core by default.
- Company-specific modules are isolated by company/business scope and expose stable service contracts if reused.
- Tool/API evaluation is tied to actual task contracts and data classifications.
- P0/P1/P2/P3 and deferred states have rationale, dependencies and review triggers.
- Material organizational/architecture changes are separately approved.
- The Departmental Capability Register, relevant DOS, Enterprise Capability Roadmap and Master Execution Plan are updated consistently.

Sequence:
- Run this review incrementally and in parallel with the approved W0–W7 execution sequence; it does not pause, reorder, or add a prerequisite to any workstream or phase.
- Do not wait for all nine departments, the full gap ledger, or the cross-department ownership matrix before continuing TIA or the current W0/W1 work.
- When a finding directly affects the component currently being built, security, authorization, data isolation, or correctness of operation, raise it immediately into that component's active scope and document its dependency/acceptance impact.
- Record all other findings in the Specialist Domain Coverage Backlog with proposed owner, placement, priority, evidence, dependency and revisit trigger; schedule them in the appropriate existing W3–W7 or later work at their proper time.
- Only approved, directly relevant P0 findings may change the active implementation scope; a new organization, architecture, permission or authority decision still requires Owner approval.
- Preserve W0–W7 order and all existing gates. TIA production integrations remain subject to the existing Group W7 gate.
- Vendor selection, paid usage, credentials, external data transfer, production activation and launch remain subject to existing approvals.

## 11. Initial strategic recommendations for discussion

These are the review author's proposals, not Owner-approved organizational changes:

1. **Adopt capability-first architecture, not department-first software silos.** Departments own professional work; shared engines provide common infrastructure; specialist packs supply deep domain capability; companies consume only what they need.
2. **Treat Engineering as a reusable specialist pack, not a new central department and not merely a D02 responsibility.** D02 integrates and operates its software; the consuming company's engineering owner controls domain decisions.
3. **Treat Quality as a federated discipline.** D01 maintains the Group quality/process framework, but product, engineering, trade, financial and legal quality criteria remain owned by their domain specialists.
4. **Treat Procurement as a shared workflow with split controls.** D06 owns spend and financial control; D05 legal/contract control; D02 technical security/fit where applicable; D01 workflow; requester owns specification and acceptance.
5. **Treat Logistics/Supply Chain as company-owned until proven reusable.** TIA can provide a service to another company through a contract; do not centralize TIA's commercial data or embed freight workflows in the Group Core.
6. **Make data ownership explicit at the source.** D02 supplies platform governance/engineering; the department/company creating a business record owns its meaning and correctness; D04 governs knowledge/records practices; D05 reviews legal/privacy obligations.
7. **Separate system capability from professional authority.** CAD, simulation, AI analysis, accounting or legal APIs can produce artifacts, but they do not confer engineering certification, accounting sign-off or legal authority.

## 12. Change-control boundary

This document is an audit method and initial hypothesis set. It does not amend the approved organization, Architecture Master Register, AD-001–AD-073 catalogue, Owner decisions, permissions, tool/provider choices or deployment status. All new findings must be traced to existing authority or explicitly submitted through the relevant approval process. Preserve the distinction between proposed, specified, implemented, tested, integrated and operational capabilities.


## 13. Non-blocking workstream control

Specialist Domain Coverage is a continuous, parallel review track. It is not a new phase, gate, workstream dependency, W1/W2 prerequisite, TIA restart condition, or reason to re-plan the approved sequence. The backlog is progressively refined as evidence is available. Only a finding with a direct and evidenced impact on the active component, security, authorization, data isolation or operational correctness may be promoted into the current implementation increment. All other findings remain backlog items until their scheduled stage. No organizational structure, reporting line, employee/appointment, architecture decision or reserved authority changes without the Owner's explicit approval.
