# AI Group + TIA — W0 Source-to-Code Baseline Reconciliation

**Document ID:** AG-TIA-W0-BASELINE-001  
**Version:** 1.1 — evidence checkpoint, not W0 closure  
**Review date:** 16 December 2026  
**Exact repository main baseline before this W0 traceability batch:** `0f67adafc59de51366c268598ee55d2353cc191f`  
**Owner-approved execution weight:** AI Group 60% / TIA 40%  
**Status:** ACTIVE WORKING BASELINE — W0 remains NOT CLOSED.

> This register is the evidence index for the integrated roadmap. Current execution authority is carried by maintained repository successor records, including accepted Owner decisions, governance and architecture records, requirements traceability, departmental DOS/service contracts and implementation plans. Historical inception seed documents remain lineage; their absence does not block W0. Do not infer an unmapped requirement: record it as an explicit traceability gap for resolution against preserved history and accepted decisions.

## 1. Executive result

- [x] Confirmed AI Group remains the full multi-company enterprise platform; TIA is an AI Group-created and managed operating business, not the entire purpose of the Group.
- [x] Confirmed 73 architecture IDs (AD-001–AD-073) are represented in the Owner-Directed Enterprise Capability Reconciliation Register.
- [x] Confirmed the Department-to-Architecture Traceability document contains 73 unique AD identifiers across its nine department rows and supplemental cross-functional rows.
- [x] Confirmed the original matrix contained 74 rows / 68 unique keys because TR-BASE-051..056 were each duplicated as byte-identical rows; duplicate integrity review found no intentional split. One canonical row per key is retained.
- [x] Added five source-grounded internal trace keys (TR-BASE-069..073): four from Owner-approved AD-037/042/043/044 specifications and one from the Owner-approved AD-059 risk-indicator scope; the corrected matrix now has 73 rows / 73 unique keys.
- [x] Direct architecture mapping increased from 60/73 to 66/73. Seven AD IDs remain without a direct TR-BASE row and are explicitly dispositioned in §5.1; their detailed requirement wording is not inferred. AD-049 is mapped by TR-BASE-071 for energy/resource-efficiency scope and AD-059 by TR-BASE-073 for its approved risk-indicator scope; neither mapping proves operating implementation.
- [x] Confirmed W0 remains ACTIVE / NOT CLOSED; W1 #521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; DB2-L #1358 remains OPEN; TIA production #455 remains OPEN / GATED.
- [ ] Complete exact successor-record/requirement → AD → owner/SoR → code → tests → exact-head CI → integration → operational acceptance traceability for all 73 ADs.
- [ ] Recalculate programme progress from that evidence; the 25% / 42% / 32% figures remain provisional management estimates only.

## 2. Current authority, source lineage and supersession

### 2.1 Historical seed documents — retained as lineage, not current delivery prerequisites

The five early documents listed in the original README and the historical source-reconciliation log were the seed set used to start the project. They established initial intent and were reviewed at project inception. Per the Owner's clarification on 16 December 2026, they have since been elaborated, decomposed, reconciled and superseded for current execution by the maintained repository governance, architecture, requirements, departmental operating, decision, implementation and acceptance records.

They are **not required to be reattached** to continue or close W0. Their historical references remain useful for lineage and conflict interpretation, but current implementation decisions and acceptance must be grounded in the successor records below. Do not treat missing copies of the seed files as a blocker.

### 2.2 Current repository successor set

| Seed-document responsibility | Current maintained successor records (non-exhaustive; use latest accepted revision) |
|---|---|
| Original TIA functional/technical specification and workflow | `docs/requirements/TRACEABILITY_MATRIX.md`; `docs/implementation/TIA_CAPABILITY_GAP_ASSESSMENT_2026-12-10.md`; WP1–WP5 source-to-code reconciliations and integrated acceptance readiness; TIA commercial domain owner decision packet; TIA integrated MVP execution package |
| Expanded TIA commercial vision, network, business models and future capability | TIA product/service, counterparty capability, opportunity intake, commercial structure, D03 research and WP1–WP5 reconciliation records; `docs/governance/TIA_DATA_DOMAIN_OWNERSHIP_REGISTER.md` |
| Group identity, legal boundaries, executive authority, departments and workforce governance | `docs/governance/ORGANIZATION_AND_AUTHORITY_BASELINE.md`; `OWNER_DECISIONS_AND_CONTINUITY_RECORD.md`; `DECISION_REGISTER.md`; nine department DOS files; `docs/organization/DEPARTMENTAL_CAPABILITY_REGISTER.md`, `DEPARTMENTAL_CAPABILITY_AUDIT.md`, `DEPARTMENT_SERVICE_AND_HANDOFF_CONTRACTS.md` and `CROSS_DEPARTMENT_ACCEPTANCE_SCENARIOS.md` |
| AD-001–AD-073 architecture catalogue and boundaries | `docs/implementation/OWNER_DIRECTED_ENTERPRISE_CAPABILITY_RECONCILIATION_AND_REWORK_PREVENTION.md`; `docs/organization/DEPARTMENT_ARCHITECTURE_TRACEABILITY.md`; `docs/architecture/ARCHITECTURE_BASELINE.md`; individual AD/ADR/architecture contracts; governance and implementation decision registers |
| Original implementation sequence, requirements method and phase gates | `docs/implementation/AI_GROUP_ENGINE_COMPLETION_PROGRAM.md`; `MASTER_EXECUTION_PLAN.md`; `PHASE_TRACKER.md`; `IMPLEMENTATION_DEPENDENCY_MAP.md`; W0/W1/W2 and DB2-L current-main reconciliations; current gate/acceptance matrices |

This table identifies successor responsibility, not automatic one-to-one equivalence. The source-reconciliation/conflict log preserves historical conflicts and explicit overrides. Where a specific requirement has not yet been carried into a successor record, it remains a traceability gap to resolve from the historical register and accepted decisions—not a reason to resurrect a superseded seed file.

### 2.3 Authority and evidence hierarchy

1. Latest explicit Owner decisions and amendments, within their approved scope.
2. Current accepted architecture and governance decisions/contracts, including the AD-001–AD-073 boundaries.
3. Current canonical requirements, departmental DOS/service contracts, capability registers and source-to-code reconciliations.
4. Master Execution Plan, Phase Tracker, Dependency Map and living W0 evidence register for execution status.
5. Code, tests and CI evidence at exact commits for implementation claims.
6. Historical seed documents, old phase plans, drafts, PR descriptions and generated summaries provide lineage only where superseded; they do not override current accepted records.

An approved design, document or repository commit is not evidence that a component has been implemented, tested, deployed or accepted.

## 3. Exact baseline and evidence freshness

| Artifact | Current main SHA / reference | Evidence status |
|---|---|---|
| Main repository | `0f67adafc59de51366c268598ee55d2353cc191f` | Exact base main before this W0 traceability batch |
| Owner capability reconciliation | `eb4ea39fd4569881a0ad2381d86aee9f2c217bb2` | 73 AD rows; reference classifications, not acceptance |
| W0 source register | `078dad1a793d34f1b2a1fc2ad4c9c09b65560a44` | 5,401 lines; latest AD-specific source/test addendum is §6.150 (AD-015, 10 Dec 2026) |
| W0 exit checklist | `docs/implementation/W0_EXIT_READINESS_CHECKLIST_2026-12-07.md` | Older 7 Dec checklist; must be reconciled to source register §§6.139–6.150 and later main work |
| Department architecture traceability | `2359d5c08a5292aa233189fe627fe2857b573e0b` | 73 unique AD IDs represented |
| Base traceability matrix | `db9ebca9670211d2a245b4aabb92a0a90e4c19e8` | 73 entries / 73 unique TR IDs after duplicate audit and five source-grounded mappings |
| Living execution roadmap | `docs/implementation/AI_GROUP_TIA_MASTER_REVIEW_AND_EXECUTION_ROADMAP.md` | Controlling checklist, must be updated after this review |
| Master Execution Plan | `docs/implementation/MASTER_EXECUTION_PLAN.md` | Historical detail plus owner-approved addendum; exact main checkpoint now advanced |

The Owner-Directed capability table is an initial source/repository evidence classification. It explicitly states that a code path, reference adapter, document, UI or representative test does not prove a complete operating department, integrated business or production acceptance.

## 4. AD-001–AD-073 evidence crosswalk

**How to read this table:** “Reference/partial/design” describes the source/repository evidence classification recorded in the Owner-Directed register. It is not a completion percentage. W0 acceptance still requires exact implementation, named tests, exact-head CI, integration and operational evidence for each applicable requirement, or an explicit N/A/deferred disposition.

| AD | Architecture | Functional owner map | Current evidence classification | W0 source/test sections | Observed boundary from the source register |
|---|---|---|---|---|---|
| AD-001 | Unified Group Architecture | D07, D02, D01 | Reference evidence | W0 §§6.23–6.25, latest §6.139 | Group/Company/Business identity and scope models exist; complete production registry/authority integration remains W1/W2. |
| AD-002 | Unified Operating Model | D01 | Reference evidence | W0 §§6.23–6.25, latest §6.139 | Organization, task, department and Company Factory design components exist; complete live operating model and service catalogue remain W2/W3/W4. |
| AD-003 | Unified Data Architecture | D02, D04 | Partial reference evidence | W0 §§6.23–6.25, latest §6.139 | Scoped repositories, schemas and data contracts exist; enterprise ownership/lineage/retention and Group Intelligence read composition remain W1/W2. |
| AD-004 | Unified Agent & Workforce Architecture | D09 | Partial reference evidence | W0 §6.24, latest §6.140 | Agent/employee identity, assignments, task and human talent models exist; complete workforce orchestration and shared human inbox remain W2/W3. |
| AD-005 | Unified Security, Identity & Access Architecture | D02, D05, D09 | Strong reference evidence; W1 open | W0 §6.24, latest §6.140 | Foundation identity/session/authorization contracts and tests exist; production identity/key lifecycle, complete exact-scope policy and operational controls remain W1. |
| AD-006 | Unified System Infrastructure & Deployment Architecture | D02 | Partial reference/design | W0 §6.25, latest §6.141 | Runtime, environment and deployment-related code/workflows exist; hosting/provider decisions and production deployment/segregation evidence remain open. |
| AD-007 | Unified Integration & Communication Architecture | D01, D02 | Partial reference evidence | W0 §6.25, latest §6.142 | API, event, queue, outbox/inbox and adapter contracts exist; provider receipts, complete event bridge and operational delivery remain W1/W2/W6. |
| AD-008 | Unified Business Application & Functional Systems Architecture | D02 | Reference evidence | W0 §6.25, latest §6.143 | Multiple bounded Group/TIA application packages exist; application catalogue, composition and end-to-end integration acceptance remain incomplete. |
| AD-009 | Unified Workflow & Business Process Architecture | D01 | Reference evidence | W0 §6.26, latest §6.144 | Task lifecycle, approvals and handoffs exist; canonical Group/TIA execution reconciliation and shared human claim remain W2. |
| AD-010 | Unified Business Rules & Decision Logic Architecture | D01, D02, D07 | Partial reference evidence | W0 §6.26, latest §6.145 | Eligibility, authorization, approval and commercial calculation rules exist; complete versioned enterprise rule catalogue and domain decision coverage remain incomplete. |
| AD-011 | Unified Monitoring, Observability & Operational Control Architecture | D01, D02 | Partial reference evidence | W0 §6.26, latest §6.146 | Health, incident and usage components exist; production telemetry, alert delivery, SLOs and operator acceptance remain W6. |
| AD-012 | Unified Quality Assurance, Testing & Validation Architecture | D01, D02 | Reference evidence | W0 §6.26, latest §6.147 | Extensive focused and enterprise test suites exist; exact-head evidence must be mapped per capability and operational acceptance remains separate. |
| AD-013 | Unified Enterprise Business Continuity, Disaster Recovery & Resilience Architecture | D01, D02 | Partial reference evidence; W1/W6 gated | W0 §6.26, latest §6.148 | Backup/recovery and signed reference protocols exist; independent durable recovery source, approved retention/restore and exercised recovery remain unproven. |
| AD-014 | Unified Enterprise Configuration, Change & Release Management Architecture | D01, D02 | Partial reference evidence | W0 §6.26, latest §6.149 | CI, migration/versioning and change records exist; production release governance, rollback and configuration operations remain incomplete. |
| AD-015 | Unified Enterprise Resource, Capacity & Cost Management Architecture | D01, D02, D06, D09 | Partial reference evidence | W0 §6.26, latest §6.150 | Usage, budget, cost and capacity models exist; integrated resource/cost control and operational forecasting remain incomplete. |
| AD-016 | Unified Enterprise Risk Management & Internal Control Architecture | D05, D06 | Partial reference evidence | W0 §6.27 | Risk, approval, incident and control concepts exist; enterprise risk register, control testing and remediation lifecycle need full traceability. |
| AD-017 | Unified Enterprise Corporate Governance, Policy & Compliance Management Architecture | D05, D06 | Reference evidence | W0 §6.27 | Decision, policy, authority and approval reference components exist; policy lifecycle integration and operational evidence remain W1/W3/W6. |
| AD-018 | Unified Enterprise Knowledge, Intelligence & Strategic Decision Support Architecture | D03, D04, D07, D08 | Partial reference evidence; single-record purpose/classification/audit read exists | W0 §6.28; §6.112 for Group Intelligence | Knowledge metadata/references are stored without document bytes; raw exact-scope repository listing has no authorized search/pagination contract; Group-wide discovery/reuse and cross-company principal remain W1/W3. |
| AD-019 | Unified Enterprise Planning, Portfolio & Strategic Execution Management Architecture | D03, D07 | Partial reference evidence; exact-scope audited portfolio snapshot exists | W0 §6.28; §6.112 for Group Intelligence | Portfolio read fails closed at the 500-record cap; no cursor/snapshot pagination or typed TIA-to-D07 cross-company feed is established; complete Group execution/portfolio orchestration remains W3/W5. |
| AD-020 | Unified Enterprise Process Optimization, Automation & Operational Excellence Architecture | D01, D03 | Limited reference evidence | W0 §6.28; §6.112 for Group Intelligence | Process/workflow and performance components exist; systematic bottleneck discovery, controlled optimization and measured improvement are not established. |
| AD-021 | Unified Enterprise Relationship, Stakeholder & Ecosystem Management Architecture | D07, D08 | Partial reference evidence | W0 §6.29 | TIA counterparties and partner/relationship records exist; complete Group stakeholder lifecycle and relationship intelligence remain incomplete. |
| AD-022 | Unified Enterprise Customer Experience, Sales & Commercial Operations Architecture | D07, D08 | Partial business reference evidence | W0 §6.29 | TIA buyer/request, RFQ and offer workflows exist; complete customer CRM, sales lifecycle, channel and order-to-cash operations remain incomplete. |
| AD-023 | Unified Enterprise Product, Service & Portfolio Management Architecture | D07, D08 | Partial reference evidence | W0 §6.29 | TIA product/request/specification and specialist-pack contracts exist; complete Group product/service lifecycle and portfolio management remain incomplete. |
| AD-024 | Unified Enterprise Procurement, Sourcing & Supply Chain Management Architecture | D01, D06, D07, D02 | Partial TIA reference evidence | W0 §6.30 | Supplier discovery, sourcing, RFQ and third-party inventory source contracts exist; production supplier integrations and procurement execution remain gated. |
| AD-025 | Unified Enterprise Inventory, Warehouse & Asset Management Architecture | D06, D01, D02, D05 | Partial reference evidence | W0 §6.30 | Third-party inventory and stock provenance contracts exist; no Group physical warehouse is evidenced; Group facility/location capability remains future activation. |
| AD-026 | Unified Enterprise Manufacturing, Production & Quality Operations Architecture | D03, D06, D07, D01, D02 | Not evidenced as an operating system in inspected paths | W0 §6.30 | Preserve as a Company-specific capability; no manufacturing execution, production capacity or plant operation is claimed. Activate only for a relevant Business. |
| AD-027 | Unified Enterprise Logistics, Transportation & Distribution Management Architecture | D01, D06, D07, D05, D02 | Partial reference evidence | W0 §6.31 | Logistics-provider records and third-party inventory/delivery semantics exist; live carrier booking, shipment tracking and delivery execution are not established. |
| AD-028 | Unified Enterprise International Trade, Import, Export & Customs Management Architecture | D05 | Partial TIA/domain reference | W0 §6.31 | Trade terms, product/market and regulatory context exist; end-to-end customs filing, declarations and live trade execution are not established. |
| AD-029 | Unified Enterprise Financial Management, Accounting, Treasury & Tax Management Architecture | D06 | Multiple finance reference systems identified | W0 §6.31 | Budget, invoice/AP-AR, ledger, tax evidence and scenario calculator exist; statutory production accounting, banking, live tax/FX and reconciliation remain open. |
| AD-030 | Unified Enterprise Legal Affairs, Contracts & Corporate Administration Management Architecture | D05 | Partial reference evidence | W0 §6.32 | Legal entity/contract/obligation lifecycle and approval controls exist; jurisdictional legal OS, broad contract read/content retrieval and production counsel workflows remain incomplete. |
| AD-031 | Unified Enterprise Human Capital, Talent & Workforce Management Architecture | D04, D09 | Partial reference evidence | W0 §6.32 | Workforce/role assignment and human talent profile/matching references exist; full HRIS, development, performance and workforce lifecycle remain incomplete. |
| AD-032 | Unified Enterprise Marketing, Brand, Communications & Growth Management Architecture | D08 | Substantial bounded reference workflow; operational integration incomplete | W0 §6.32 | `BrandProfile`, `ProductMarketingBrief`, `CreativeAssetRecord`, `CampaignPlan`, `MarketplaceListing`, `MarketingLeadRecord` and `CampaignPerformanceSnapshot` are represented in `src/group_operating_systems/marketing/models.py`; `MarketingApplicationService` enforces trusted context, scope permissions, evidence/rights checks, Finance review, Owner approvals and audit. `tests/test_marketing_communications_workflows.py` covers brand/product/asset/campaign, cross-border review, manual marketplace publication proof and leads/performance. However creative rendering is an external/manual step, publication is explicitly manual, and no live social/platform adapter or shared Owner/VP human-job dispatch is proven. The example “AI prepares the social presence, human creates initial page, human returns URL, AI resumes” must extend this existing Marketing workflow and Group Task/WorkItem boundary—not replace them. |
| AD-033 | Unified Enterprise Cybersecurity, Privacy & Data Protection Management Architecture | D02, D05, D09 | Partial reference evidence | W0 §6.33 | Identity, secret boundaries, authorization and security tests exist; full enterprise security/privacy operations and production controls remain W1/W6. |
| AD-034 | Unified Enterprise Service Management & IT Service Operations Architecture | D01, D02 | Partial reference evidence | W0 §6.33 | Health, incident, internal notification and service/task components exist; complete ITSM catalogue, external paging and accepted operator service levels remain incomplete. |
| AD-035 | Unified Enterprise AI Governance, Model & Agent Lifecycle Management Architecture | D02, D03, D04, D09 | Partial reference evidence | W0 §6.33 | Model registry/evaluation, usage and agent role components exist; complete prompt/tool release governance and production model lifecycle remain incomplete. |
| AD-036 | Unified Enterprise Data Governance, Master Data & Data Quality Management Architecture | D02, D04, D09 | Partial reference evidence | W0 §6.34; §6.112 | Foundation organization registries, scoped domain records and local provenance exist; no enterprise MDM/golden-record service, Data Owner/Steward/Custodian registry, unified quality/remediation or end-to-end lineage service was identified. |
| AD-037 | Unified Enterprise Collaboration, Communication & Digital Workplace Architecture | D01, D02, D04, D05, D08, D09 | Approved design; bounded mobile dashboard, Telegram ingress and voice/call reference slices have focused tests; complete internal collaboration workplace is not delivered | W0 §§6.34, 6.36–6.37, 6.72 | Reuse existing identity, task, knowledge, records, event, notification and analytics services; source-read authorization remains caller-owned in the dashboard builder; no full Command Center UI, document center, outbound Telegram/media pipeline or production readiness is implied. |
| AD-038 | Unified Enterprise Document, Content & Records Management Architecture | D02, D04, D05, D08, D09 | Partial reference evidence | W0 §6.34; §6.73 | Evidence/document metadata and references exist; content pipeline, permission-aware retrieval, retention and full records lifecycle remain incomplete. |
| AD-039 | Unified Enterprise Ethics, Integrity & Responsible Conduct Management Architecture | D05 | Partial governance reference | W0 §6.35; §6.112 | Professional integrity, conflict-of-interest and conduct controls appear in governance/workforce references; complete ethics case/reporting workflow is not evidenced. |
| AD-040 | Unified Enterprise Internal Audit, Independent Assurance & Control Evaluation Management Architecture | D05 | Design/reference scope only; not accepted | W0 §6.35; §6.112 | Internal owner-led verification is approved; third-party assessor is not a prerequisite. Complete control-evaluation register and evidence lifecycle remain to be proven. |
| AD-041 | Unified Enterprise Business Intelligence, Analytics & Performance Measurement Architecture | D01, D02, D03, D04, D08, D09 | Partial reference evidence | W0 §6.35; §6.112 | Scoped task-performance snapshots and domain-specific reports exist; no Group metric registry, semantic BI layer, reconciled cross-company analytics or live enterprise dashboard was established. |
| AD-042 | Unified Enterprise Quality Management, Assurance & Continuous Quality Improvement Architecture | D01, D02, D04 | Partial reference evidence | W0 §§6.38–6.43; §6.110 | Test/acceptance and quality/incident mechanisms exist; full nonconformance, corrective/preventive action and enterprise quality system remain incomplete. |
| AD-043 | Unified Enterprise Sustainability, ESG & Responsible Impact Management Architecture | D03, D06, D01, D02, D05, D07, D08, D09 | Approved design only; bounded code search did not identify a dedicated ESG/sustainability model, service, repository or focused tests | W0 §§6.38–6.43; §6.110 | Applicability depends on actual Company/Business activity, jurisdiction and evidence; preserve AD-049 energy/resource boundary; do not infer facilities, emissions baseline or disclosure duties. |
| AD-044 | Unified Enterprise Innovation, Research & Experimentation Management Architecture | D03, D07, D02, D01, D06, D05, D04, D08 | Approved design; partial source/evidence/finding/report research lifecycle and focused tests exist; no Experiment/PoC/Prototype lifecycle evidenced | W0 §§6.38–6.43; §6.110 | Reuse D03 research, D07 portfolio, risk, finance, legal/IP, AI governance, quality and records; approval does not authorize experiments, spending or deployment. |
| AD-045 | Unified Enterprise Architecture, Business Capability & Architecture Governance Management Architecture | D01, D02, D05, D07 | Reference/design evidence | W0 §§6.41–6.42 | Architecture baseline, traceability and Company Factory capability governance exist; full architecture repository/change impact governance remains incomplete. |
| AD-046 | Unified Enterprise Facilities, Workplace, Physical Security & Occupational Safety Management Architecture | D06, D01, D05, D02 | Not evidenced as an operating system in inspected paths | W0 §§6.41–6.42 | Future Group/Company facilities and safety capability; no current Group facility/site operation is implied. |
| AD-047 | Unified Enterprise Travel, Mobility, Business Visits & Field Operations Management Architecture | D06, D01, D05 | Owner-approved canonical specification (2026-12-07); operating system not evidenced | W0 §6.44; later refinements §6.107 and §§6.120–6.123 where applicable | Canonical specification is recorded in docs/architecture/AD-047_UNIFIED_ENTERPRISE_TRAVEL_MOBILITY_BUSINESS_VISITS_FIELD_OPERATIONS.md. Existing Owner/VP dual-dashboard atomic-claim boundary is preserved. Human visits/physical checks are task types; travel scheduling, expense and field-safety workflows are not thereby implemented. |
| AD-048 | Unified Enterprise Insurance, Claims, Compensation & Risk Financing Management Architecture | D05, D06 | Approved baseline catalogue entry; separate reviewed adaptation proposal not ratified; no operating system evidenced | W0 §7.44; later refinements §6.107 and §§6.120–6.123 where applicable | The approved catalogue establishes title/concise scope only; added proposal elements require Owner ratification. Preserve boundaries with AD-016 risk, AD-025 assets, AD-029 finance and AD-030 contracts; do not infer policies, coverage, claims or reserves. |
| AD-049 | Unified Enterprise Energy, Utilities, Environmental Sustainability & Resource Efficiency Management Architecture | D06, D03, D01, D02 | Not evidenced in inspected paths | W0 §8.44; later refinements §6.107 and §§6.120–6.123 where applicable | Preserve for applicable companies/assets; no utility/energy monitoring or sustainability operations are claimed. |
| AD-050 | Unified Enterprise Pricing, Costing, Margin & Profitability Management Architecture | D06 | Partial reference evidence | W0 §9.44; later refinements §6.107 and §§6.120–6.123 where applicable | TIA landed-cost/margin and D06 scenario calculations exist; full actual transaction costing/profit reconciliation remains incomplete. |
| AD-051 | Unified Enterprise Physical Security, Site Safety & Protective Operations Management Architecture | D06, D01, D05, D02 | Not evidenced as an operating system in inspected paths | W0 §10.44; later refinements §6.107 and §§6.120–6.123 where applicable | Human visits must still use safe/legal task controls; no security operations or protective service is implied. |
| AD-052 | Unified Enterprise Market Entry, Country Expansion & Internationalization Management Architecture | D03, D07 | Partial research/design evidence | W0 §11.44; later refinements §6.107 and §§6.120–6.123 where applicable | Country/market research and TIA market-entry context exist; full jurisdiction/country-entry operating workflow remains incomplete. |
| AD-053 | Unified Enterprise Demand Planning, Forecasting & Supply-Demand Management Architecture | D07, D03, D06, D01 | Partial TIA/business analysis evidence | W0 §12.44; later refinements §6.107 and §§6.120–6.123 where applicable | Demand/request signals and commercial analysis exist; validated forecast models and supply-demand planning are not established as an operating system. |
| AD-054 | Unified Enterprise Customer Order Management, Fulfillment & Delivery Coordination Management Architecture | D01, D06, D07, D08, D02 | Partial TIA workflow evidence | W0 §13.44; later refinements §6.107 and §§6.120–6.123 where applicable | Request/offer/commercial pipeline exists; confirmed order, fulfillment, delivery proof and order-to-cash lifecycle remain incomplete. |
| AD-055 | Unified Enterprise Returns, Reverse Logistics, Warranty & After-Sales Service Management Architecture | D01, D05, D06, D08 | Not evidenced in inspected paths | W0 §14.44; later refinements §6.107 and §§6.120–6.123 where applicable | Preserve for companies whose seller/customer obligations require it; no returns or warranty operation is claimed. |
| AD-056 | Unified Enterprise Product Regulatory Compliance, Certification & Market Access Management Architecture | D05 | Partial domain reference evidence | W0 §15.44; later refinements §6.107 and §§6.120–6.123 where applicable | Product/market regulatory evidence and specialist-pack direction exist; certificate verification and jurisdiction-specific market-access workflow remain incomplete. |
| AD-057 | Unified Enterprise Product Traceability, Serialization, Provenance & Chain of Custody Management Architecture | D03, D05, D02, D01 | Owner-approved canonical specification (2026-12-07); separate unapproved additions remain excluded; partial evidence/provenance references only | W0 §16.44; later refinements §6.107 and §§6.120–6.123 where applicable | Canonical specification is recorded in docs/architecture/AD-057_UNIFIED_ENTERPRISE_PRODUCT_TRACEABILITY_SERIALIZATION_PROVENANCE_CHAIN_OF_CUSTODY.md; approval is not verbatim recovery of the historical original. No complete serialization, lot genealogy, physical custody or chain-of-custody system is established; keep event time, recorded time, custody, location and ownership distinct. |
| AD-058 | Unified Enterprise External Stakeholder Collaboration, Partner Portals & Business Interaction Management Architecture | D08 | Approved baseline catalogue entry; separate reviewed adaptation proposal not ratified; no dedicated external portal evidenced | W0 §17.44; later refinements §6.107 and §§6.120–6.123 where applicable | The approved catalogue establishes title/concise scope only; added proposal elements require Owner ratification. TIA counterparty/RFQ and AD-037 internal collaboration do not constitute external identity, portal tenancy or partner workspaces. |
| AD-059 | Unified Enterprise Fraud Prevention, Financial Crime, AML & Trade-Based Financial Crime Management Architecture | D05, D06 | Not evidenced as a complete specialist system | W0 §6.56; later refinements §§6.83–6.86 | Preserve risk-screening requirement; no AML/sanctions/financial-crime production screening or clearance is claimed. |
| AD-060 | Unified Enterprise Credit Risk, Trade Credit, Receivables & Trade Finance Management Architecture | D06 | Partial finance references only | W0 §7.56; later refinements §§6.83–6.86 | Invoice/receivable and finance models exist; credit scoring, trade-finance instruments and bank integrations are not established. |
| AD-061 | Unified Enterprise Responsible Business Conduct, Human Rights & Supply Chain Due Diligence Management Architecture | D05 | Partial D05 legal entity/contract/compliance-obligation primitives; no dedicated supplier/value-chain due-diligence lifecycle | W0 §6.85; source/test refresh §6.151; `src/group_operating_systems/legal/service.py`; `tests/test_legal_governance_workflows.py` | Detailed AD-061 specification remains UNKNOWN / NOT VERIFIED; no supplier human-rights risk assessment, remediation or ongoing-monitoring workflow is claimed. |
| AD-062 | Unified Enterprise Intellectual Property, Intangible Assets & Innovation Rights Management Architecture | D05, D08 | Partial D08 creative-asset usage-rights verification; no Group IP asset lifecycle | W0 §6.86; source/test refresh §6.151; `src/group_operating_systems/marketing/models.py`; `src/group_operating_systems/marketing/service.py`; `tests/test_marketing_communications_workflows.py` | Creative-asset rights evidence does not establish IP ownership, assignment, licensing chain, intangible-asset portfolio or enforcement. |
| AD-063 | Unified Enterprise Information Manipulation, Disinformation & Coordinated Influence Risk Management Architecture | D03 | Partial D03 source trust/provenance/verification controls; no specialist disinformation workflow | W0 §6.86; source/test refresh §6.151; `src/group_operating_systems/research/models.py`; `src/group_operating_systems/research/service.py`; `tests/test_research_intelligence_workflows.py` | Research source verification does not establish coordinated-influence detection, disinformation incident response or specialist monitoring. |
| AD-064 | Unified Enterprise Crisis Management, Emergency Response & Strategic Incident Command Architecture | D01 | Partial incident/continuity reference evidence | W0 §11.56; later refinements §§6.83–6.86 | Health/incidents and recovery concepts exist; crisis command, emergency response and exercises remain incomplete. |
| AD-065 | Unified Enterprise Geopolitical, Macroeconomic & Global External Environment Intelligence Management Architecture | D03, D07 | Partial research reference evidence | W0 §6.62; later test mapping §6.137 | Research and external environment context exist; systematic global geopolitical/macro intelligence coverage is not established. |
| AD-066 | Unified Enterprise New Business Venture Development, Incubation & Commercialization Management Architecture | D03, D07 | Design and reference implementation evidence | W0 §6.63; later Company Factory crosswalk §6.138 | Company Factory/venture intake, blueprint and workforce-fit references exist; end-to-end company creation and operational readiness remain W4-gated. |
| AD-067 | Unified Enterprise Strategic Partnerships, Alliances, Joint Ventures & Collaboration Management Architecture | D07 | Partial strategic reference evidence | W0 §8.62 | Opportunity/partner concepts exist; full partner diligence, alliance/JV lifecycle and monitoring are not established. |
| AD-068 | Unified Enterprise Mergers, Acquisitions, Strategic Investments & Corporate Development Management Architecture | D07 | Partial D07 opportunity/market-sizing/business-case lifecycle with Owner approval | W0 §6.65; source/test refresh §6.151; `src/group_operating_systems/strategy/models.py`; `src/group_operating_systems/strategy/service.py`; `tests/test_strategy_business_development_workflows.py`; `tests/test_strategy_venture_evaluation.py` | Business-case evaluation is not acquisition due diligence, M&A deal execution, equity investment execution or portfolio ownership. |
| AD-069 | Unified Enterprise Digital Platforms, Marketplaces & Platform Business Management Architecture | D07, D08 | Not evidenced as an operating platform in inspected paths | W0 §10.62 | Marketplace/social listing and page creation are future workflow requirements; publishing automation is not live. |
| AD-070 | Unified Enterprise Franchise, Business Licensing & Network Operations Management Architecture | D07, D05, D01, D08, D02 | No dedicated franchise service/test path identified in bounded repository inspection | W0 §6.67; source/test refresh §6.151 | Preserve as an optional company-specific model; no franchise agreement lifecycle, franchisee onboarding, network compliance/royalty or franchise operation is implied. |
| AD-071 | Unified Enterprise Government, Public Sector & Institutional Relations Management Architecture | D05 | No dedicated institutional-relations service/test path identified in bounded repository inspection | W0 §6.68; source/test refresh §6.151 | General public-sector opportunity research is not a government stakeholder register or institutional engagement/commitment lifecycle. |
| AD-072 | Unified Enterprise Tender, Bid, Proposal & Competitive Opportunity Management Architecture | D07 | Partial TIA RFQ draft/approval handoff and structured offer intake; no tender-specific lifecycle | W0 §6.69; source/test refresh §6.151; `src/ai_group_api/tia_outreach.py`; `tests/test_tia_rfq_drafting.py`; `tests/test_tia_offer_intake.py`; `tests/test_tia_rfq_conformance.py` | RFQ/offer is not tender/bid: tender discovery/eligibility, compliance matrix, submission/deadline and award tracking remain incomplete. |
| AD-073 | Unified Enterprise Shared Services & Internal Service Delivery Management Architecture | D01, D09 | Partial reference evidence | W0 §14.62 | Shared Group services, tasks, internal notifications and Company scopes exist; complete service catalogue, SLA, service request and chargeback/measurement remain incomplete. |

## 5. Requirement traceability integrity audit

| Measure | Observed | Interpretation / action |
|---|---:|---|
| Corrected base matrix rows | 73 | One row per unique internal trace key |
| Unique TR-BASE identifiers | 73 | Sequential coverage TR-BASE-001–073 |
| Exact duplicate rows removed | 6 | TR-BASE-051..056 were byte-identical duplicates; one canonical row retained for each |
| Unique AD IDs directly referenced | 66 | Four newly traceable approved architectures: AD-037, AD-042, AD-043 and AD-044; TR-BASE-071 maps AD-049 energy/resource-efficiency scope and TR-BASE-073 maps AD-059 approved risk-indicator scope |
| AD IDs without direct TR-BASE mapping | 7 | AD-061, AD-062, AD-063, AD-068, AD-070, AD-071, AD-072 |
| AD IDs in department architecture map | 73 | Full architecture-to-department relevance map; relevance is not implementation |
| AD IDs in Owner capability register | 73 | Complete catalogue-level inventory |

### 5.1 Explicit disposition of the seven remaining direct-AD gaps

The following seven are not silently treated as N/A. Each remains an architecture-level requirement-elaboration gap until an approved detailed source/decision is available and a source-grounded TR row can be written. AD-049 is mapped by TR-BASE-071 and AD-059 by TR-BASE-073 for their bounded approved scopes, but neither mapping establishes operating implementation. Existing functional mappings are preserved; mapping is not an implementation or data-owner appointment.

| AD | Functional owner mapping | Current evidence / successor record | W0 disposition |
|---|---|---|---|
| AD-061 Responsible Business Conduct, Human Rights & Supply Chain Due Diligence | D05 | Not evidenced in inspected paths; related human-rights/supply-chain scope appears in AD-043 but does not replace this distinct architecture | Requirement-elaboration gap; preserve AD-061 as separate scope; no complete supplier human-rights due-diligence workflow is claimed. |
| AD-062 Intellectual Property, Intangible Assets & Innovation Rights | D05, D08 | Not evidenced as a dedicated operating system; brand/IP references are not ownership/licensing/assignment records | Requirement-elaboration gap; no IP ownership, licensing, assignment or intangible-asset system is claimed. |
| AD-063 Information Manipulation, Disinformation & Coordinated Influence Risk | D03 | Partial research/source-verification references; specialist monitoring and incident workflow remain incomplete | Requirement-elaboration gap; do not infer a dedicated disinformation monitoring capability from general research. |
| AD-068 Mergers, Acquisitions, Strategic Investments & Corporate Development | D07 | Partial D07 business-case references only; acquisition, equity-investment execution and portfolio ownership workflows are not established | Requirement-elaboration gap; business-case evaluation is not M&A or investment execution authority. |
| AD-070 Franchise, Business Licensing & Network Operations | D07, D05, D01, D08, D02 | Not evidenced in inspected paths; optional company-specific model in department map §2.1 | Conditional/unknown company capability; no franchise/licensing network activity is implied or activated. |
| AD-071 Government, Public Sector & Institutional Relations | D05 | Not evidenced as a dedicated operating system; general opportunity research is not an institutional relationship lifecycle | Requirement-elaboration gap; no government/public-sector relationship operation is claimed. |
| AD-072 Tender, Bid, Proposal & Competitive Opportunity | D07 | Partial reference/design evidence; TIA commercial workflows exist, but full tender discovery, compliance matrix, submission and result tracking remain incomplete | Requirement-elaboration gap; no complete tender/bid operating system or submission capability is claimed. |

### Required correction path

- [x] Compare both copies of TR-BASE-051..056; all six pairs were byte-identical, so duplicate copies were removed and one canonical row retained.
- [x] Add source-grounded TR-BASE-069..072 for the four recovered Owner-approved canonical specifications AD-037/042/043/044 and TR-BASE-073 for the Owner-approved AD-059 risk-indicator scope.
- [x] Give all seven remaining unmapped AD IDs an explicit evidence-backed disposition without inventing requirement wording or treating them as N/A.
- [ ] Reopen the detailed source/decision scope for the seven remaining AD IDs and add direct TR rows only when source wording and acceptance criteria are supported.
- [ ] Add stable links from each requirement to its accountable department, canonical data owner/system, code modules, tests, exact CI and acceptance gate.
- [ ] Complete source → requirement → AD → owner/SoR → code → tests → exact-head CI → integration → operational acceptance for all applicable architectures.
- [ ] Do not create AD-074 or new duplicate requirement IDs to patch a crosswalk gap.

## 6. Gate and issue baseline

| Gate / issue | Current state | Consequence |
|---|---|---|
| W0 | ACTIVE / NOT CLOSED | Source-to-code and operational acceptance crosswalk incomplete |
| W1 #521 | OPEN / BLOCKING W2 | Foundation identity, scope authorization, audit, persistence, workload identity, recovery and operational controls incomplete |
| W2 | NOT ACCEPTED | Canonical execution/workforce/service lifecycle cannot be treated as accepted |
| W3 | NOT ACCEPTED | Nine departmental P0 operating packages not accepted |
| W4 | NOT ACCEPTED | Company Factory end-to-end governed provisioning not accepted |
| W5 | NOT ACCEPTED | Cross-department integrated scenarios not accepted |
| W6 | NOT ACCEPTED | Production operations, security, continuity and restore evidence not accepted |
| W7 | NOT ACCEPTED | Formal AI Group engine acceptance not achieved |
| DB2-L #1358 | OPEN | Agent/runtime persistence and cross-store audit/transaction semantics incomplete |
| TIA Production #455 | OPEN / GATED | No accepted production Foundation/TIA composition, provider receipt trust or production operations |
| TIA commercial domain #1053 | OPEN | Owner and specialist decisions remain open; WP runtime semantics must not be inferred |

### W1 implementation facts that must stay visible

- The D02 decision D02-W1-EC02-004 permits STAGED audit receipts only for the exact same-connection caller-owned Foundation Workforce UoW when the protected operation itself remains in that UoW.
- Standalone authorization must use a durable COMMITTED audit receipt.
- A PostgreSQL test failure on the old PR #1623 was traced to _trusted_employee_id() reading the session/identity stores outside a repository transaction, leaving psycopg's implicit transaction active. The subsequent audit append correctly returned UNKNOWN.
- PR #1625 merged as `3f7b13344ad4e51128137176c5ce5f26b5a744f8`; exact-head PostgreSQL, Final Enterprise Batch, Project Activity Ledger, DB2-L AST, W1 D05 AST, W1 workload-auth and W1 EC-06 checks all passed. Post-merge Activity Ledger run `49877850760` and W1 D05 census run `49877850889` also passed. Superseded PR #1623 is closed unmerged.

## 7. Implemented assets to preserve — do not rebuild

### AI Group

- Foundation Group/Company/Business models, identity/session, scoped authorization, permission catalog, approval, audit and evidence reference components.
- Shared task lifecycle, execution/handoff, outbox/inbox, scheduler/worker, usage, incident and local backup/restore reference modules.
- D01–D09 department capability register and approved service/handoff contract set.
- Company Factory/AD-066 venture classification, Blueprint, preflight, workforce-fit and Owner-decision reference flows.
- Group/department capability catalogue and approval workflow references; approval-to-catalog promotion remains an integration gap.
- Group Command Center/DEC-GROUP-015 direction, Telegram ingress, mobile dashboard and voice/call reference slices; do not confuse those with a complete deployed Command Center.

### TIA

- Request & Configuration (#1317), Operational Analysis (#1318), Orchestration & Commercial Reporting (#1319), Integration/Operational Acceptance (#1320/#1321).
- Layered research planner (#1598) and D03 coverage API/UI (#1414/#1465/#1475/#1476/#1480).
- Synthetic end-to-end request-to-report scenario and one-command runner (#1618).
- Internal trade workspace (#1619) and expanded evidence/verification/RFQ-approval/offer-analysis/report workflow (#1620).
- Existing PostgreSQL task/Discovery adapters and exact-scope source/evidence read contracts.

### Hard boundaries

- D03 owns canonical research records; no parallel TIA research-source/evidence master.
- D05 owns legal/rights/contracts; D06 owns finance/remuneration; D07 owns opportunity identity/lifecycle.
- Product identity, product classification, aliases and specification revisions are separate concerns.
- Supplier, Origin, Buyer, Target Market, Destination and Transit are distinct roles.
- Capability-only signals must not become fabricated buyer demand.
- Missing commercial costs, source authenticity, product specifications and jurisdictional facts remain UNKNOWN/INCOMPLETE, not guessed.
- Synthetic tests, browser fixtures, SQLite reference adapters and CI green do not prove production operation.

## 8. Open PR inventory and rework disposition — refreshed after PR #1629

### Closed/merged dispositions

| PR | Current state | Canonical disposition |
|---|---|---|
| #1623 | CLOSED unmerged | Superseded by #1625; do not merge |
| #1625 | MERGED | Fixed PostgreSQL trusted identity read transaction leak; narrow W1 defect fix only |
| #1629 | MERGED | Restored COMMITTED-only standalone authorization per D02; protected-operation UoW remains unproven |
| #1626 | MERGED | Published W0 baseline and synchronized planning documents |
| #1627 | MERGED | Ported D05/D06 read completeness, source freshness/offer validity and third-party inventory design records |
| #1258 | CLOSED unmerged | Full decision ported to `W0_D05_D06_READ_COMPLETENESS_DECISION_2026-12-09.md` |
| #1260 | CLOSED unmerged | Full design review ported to `W0_THIRD_PARTY_INVENTORY_DESIGN_REVIEW_2026-12-09.md` |
| #1261 | CLOSED unmerged | Full policy baseline ported to `TIA_SOURCE_FRESHNESS_AND_OFFER_VALIDITY_DECISION_2026-12-09.md` |
| #1259 | CLOSED unmerged | Useful 9 Dec W0 status and D02 conditional reviews ported into the current W0 checklist/addendum |

### Remaining 10 open draft PRs

| PR | Scope | Disposition / next action |
|---|---|---|
| #1218 | Progressive research and country-specific source verification | Draft explicitly requires Owner review; retain as proposed design, no runtime/provider authorization |
| #1254 | Telegram CEO conversation integration contract | Interface handoff only, not Architecture/Security acceptance; retain pending integration scope review |
| #1067 | W1 D02/D05 audit ports and GAP-06/GAP-07 reconciliation | 55 files / 124 commits / 7,300 additions, stale base; do not merge wholesale. Reconcile unique findings against current W1 source and decision records, then port only missing evidence |
| #1068 | Unconventional Creative Intelligence Lab | Owner-approved DEC-GROUP-016 concept, deferred Shadow Mode only; retain as deferred/non-production, no spend/provider/runtime |
| #1246 | Telegram implementation reconciliation and UI blueprint | Related to #1254; compare overlap and preserve one canonical implementation blueprint before any future merge |
| #958 | W1 F-01–F-07 targeted verification plan | Stale design-only test plan; reconcile against #1067 and current W1 code/tests, then port missing cases or close |
| #950 | W1 Copilot findings verification register | Stale verification register; reconcile with #958/#1067/current W1 evidence before any merge |
| #910 | TIA EC-12 ToolBroker→Secret gateway test plan | Draft test design; revalidate against current W1 audit/secret contracts and current source before implementation |
| #904 | EC-05 exact-scope evidence authorization probe | Intentionally red acceptance probe; do not merge while red. Use as a tracked failing acceptance case until protected evidence registration is fixed |
| #169 | AIMO shared-domain proposal | Proposed architecture requiring Owner review; no implementation or provider activation |

**PR inventory control:** these 10 PRs are all stale draft branches with old base SHAs and GitHub currently reports them non-mergeable. Their presence does not mean they are approved or part of the active execution path. Do not bulk-rebase or merge. First compare changed files and decisions against current main; port only unique, still-valid findings into canonical documents; close superseded drafts after preservation.

### Rework-prevention checklist

- [x] Ported and closed #1258/#1260/#1261/#1259 after preserving their useful content.
- [x] Closed superseded #1623 after #1625 merged.
- [ ] Reconcile #1067, #958 and #950 as one W1 evidence family; avoid duplicate audits.
- [ ] Resolve #1246/#1254 overlap into one Telegram contract/blueprint before implementation.
- [ ] Keep #1218 and #169 in proposal status until their required Owner decisions are explicit.
- [ ] Keep #904 red until the runtime authorization gap is actually fixed; do not mask the failure.
- [ ] Defer #1068 Shadow Lab implementation until the Group MVP gates and Owner priority permit it.

## 9. Progress percentages — provisional and confidence-limited

| Scope | Current management estimate | Calculation / limitation |
|---|---:|---|
| AI Group engine | **25%** | Provisional work-package maturity estimate; W0–W7 not accepted |
| TIA non-production product | **55%** | Existing internal request-to-report journey and UI slices; no live research/provider or production operation |
| TIA operational readiness | **10%** | Synthetic runner and portable packaging exist; production composition, DB2-L and controls remain open |
| TIA composite | **~42%** | 70% product + 30% operational readiness = 41.5%, rounded |
| Whole programme | **~32%** | 60% × 25% + 40% × 41.5% = 31.6%, rounded |

**Confidence: LOW–MEDIUM.** These are not audited percentages and must not be represented as AD completion or gate acceptance. The 73-AD inventory has heterogeneous scope and weight; counting AD rows equally would be misleading. Batch 0.2 must define weights by approved business outcome/work package, then score each from 0–5 using evidence maturity:
0 not started; 1 designed; 2 partially implemented; 3 implemented and tested on exact head; 4 integrated and operationally exercised; 5 formally accepted.

## 10. Batch 0 execution checklist

### Batch 0.1 — evidence source and document reconciliation
- [x] Freeze exact main baseline SHA.
- [x] Verify 73 AD rows in Owner reconciliation.
- [x] Verify 73 AD IDs in department traceability map.
- [x] Audit TR-BASE row count, unique IDs, repeated IDs and AD reference coverage.
- [x] Inventory current open blocker issues and key PR stack.
- [x] Owner clarification: the five inception seed documents are superseded by maintained successor records; no primary seed-file restoration is required.
- [ ] Reconcile the five source documents against current repository decision/architecture registers.
- [ ] Refresh W0 exit checklist and W0 source register to current main.
- [ ] Create the source → requirement → AD → owner/SoR → code → tests → CI → operational acceptance crosswalk.

### Batch 0.2 — evidence-grade implementation matrix
- [ ] For each AD, record exact current code paths and their production/reference classification.
- [ ] Record exact named tests, latest exact-head run IDs and post-merge runs separately.
- [ ] Record integration callers/composition roots and whether they are production reachable.
- [ ] Record operational evidence or explicitly mark NOT PRESENT / NOT APPLICABLE / DEFERRED.
- [ ] Identify duplicated/overlapping modules and canonical owners; assign one system of record per domain.
- [ ] Assign business-outcome weights and recalculate progress percentages.
- [ ] Obtain Owner confirmation of the audited baseline.

### Batch 0.3 — active PR/issue reconciliation
- [ ] Resolve #1625 before closing/superseding #1623.
- [ ] Triage every old open draft PR; do not merge wholesale.
- [ ] Preserve valuable work from stale branches in canonical source docs.
- [ ] Synchronize issues #510, #521, #1358, #455 and #1053 with actual current evidence.
- [ ] Publish a single next-work queue with blockers and dependencies.

## 11. Dependency-ordered execution after Batch 0

1. **W1 (#521):** production-reachable Foundation identity/authorization, exact-scope, session, secrets, protected-operation UoW, committed/staged audit boundary, durable witness/recovery and Owner authority.
2. **DB2-L (#1358):** TIA runtime stores, cross-store outbox/reconciliation, transaction ownership, unknown commit acknowledgement, idempotency and backup/restore.
3. **W2:** canonical enterprise execution, tasks, agents/humans, workforce capacity, handoff, review, escalation and resumption.
4. **W3:** nine departmental P0 service packages using the approved service/handoff contracts; no department duplication.
5. **W4:** Company Factory full classification → D07 evaluation → Blueprint → preflight → gated digital provisioning, with legal entity distinct.
6. **W5:** cross-department scenarios and company-isolation evidence.
7. **W6:** operational controls, observability, security, incident response, continuity and measured restore.
8. **W7:** formal Group engine acceptance.
9. **TIA production:** complete commercial domain decisions, approved research/provider/data boundaries, trusted production factory, persistence/identity/audit/outbox, approved pilot and operational acceptance.

## 12. Pilot acceptance invariants

- [ ] Crude Fish Oil cross-trade: China buyer/target market; supplier/origin candidates only from supplied evidence; Shenzhen/Shanghai destinations; never infer Egypt transit.
- [ ] Egyptian Coal export: Egypt supplier/origin; buyer/market and product specs remain open until evidence is collected.
- [ ] Polish Apples import: Egypt importer/destination; Poland suppliers/origin; progressively collect variety, grade, packaging, season and quantity.
- [ ] Keep Supplier, Origin, Buyer, Target Market, Destination and Transit separate even when countries repeat.
- [ ] Do not infer HS code, origin, transit, customs, tax, legal or compliance conclusions from names.
- [ ] Incomplete source evidence and cost inputs remain explicitly incomplete.

## 13. Review limitations and next update

This baseline is a repository review of current maintained successor records, not a claim that every historical seed specification has been re-read. The seed documents are lineage only and do not need restoration. W0 can close only after successor-record requirements and their implementation/evidence crosswalk are complete.

The next revision must:
- state exact main SHA and date;
- update PR/issue statuses;
- attach exact source, test, CI, integration and operational evidence;
- update only genuinely changed work packages;
- preserve historical snapshots and supersession links;
- recalculate the weighted progress using the same scoring rules.

**No W0–W7 gate is closed by this document.**

---
## Delegated W0 domain decision records preserved — 16 December 2026

Three stale 9 December documentation PRs have been ported to canonical files in PR #1627:
- #1258 → `W0_D05_D06_READ_COMPLETENESS_DECISION_2026-12-09.md`
- #1261 → `TIA_SOURCE_FRESHNESS_AND_OFFER_VALIDITY_DECISION_2026-12-09.md`
- #1260 → `W0_THIRD_PARTY_INVENTORY_DESIGN_REVIEW_2026-12-09.md`

The W0 exit checklist PR #1259 contained the 9 December status refresh and D02 conditional reviews of #1258/#1261. Its unique information is preserved in the current checklist and the source-register addendum. These PRs are to be closed as superseded only after PR #1627 merges.

**Decision boundary:** all three records are limited to delegated internal design/policy and implementation planning. No runtime, schema, API, provider, external transfer, permission, supplier contact, inventory allocation or production behavior is authorized. All corresponding W0 evidence remains open.

---
## AD-001–AD-015 historical evidence freshness audit — 16 December 2026

The 12 existing per-AD evidence records for AD-001..AD-015 contain 91 distinct source/test path-and-blob references. A current-main recursive Git tree comparison found:

- **81/91** recorded source/test references still match their recorded blob SHA in the current main tree.
- **10/91** references point to changed blobs since the 9–10 December evidence baseline.
- **0/91** referenced paths are missing from current main.
- The historical exact-head CI results in the per-AD documents are tied to PR #1264–#1269 heads, not current main. They remain historical test evidence and must not be described as current-head acceptance.

The **9 unique changed paths** requiring refreshed source/test evidence are:
1. `src/group_foundation/repository.py`
2. `src/group_foundation/sqlite_repository.py`
3. `src/group_foundation/scoped_access.py`
4. `src/group_foundation/workforce_identity.py`
5. `tests/test_trusted_identity.py`
6. `src/ai_group_platform/unit_of_work.py`
7. `tests/test_platform_backup.py`
8. `tests/test_platform_unit_of_work.py`
9. `tests/test_approval_workflow.py`

**Count clarification:** 91 is the number of evidence-table path references across the 12 records, not necessarily 91 unique repository files. Ten references changed because `tests/test_platform_backup.py` is referenced by both AD-006 and AD-013; after deduplication there are nine unique changed paths. No referenced path is missing.

The PR #1627 exact-head Final Enterprise Batch run `49879655575` completed **1,055 passed, 0 failures, 0 errors, 0 skipped** across the D01–D09/shared enterprise acceptance suite; the final one-shot D01–D09 acceptance sub-suite excludes TIA; selected TIA API/schema/contract modules are included in the overall batch. Project Activity Ledger run `49879655661` passed. These are exact PR-head documentation-batch checks; they do not establish all 91 path references were individually executed, nor TIA acceptance or W0 closure.

**Next evidence step:** [ ] Reconcile the 8 unique changed paths to the commits/PRs that changed them; [ ] identify exact current-head test modules actually executed; [ ] run missing focused modules where the canonical enterprise runner does not include them; [ ] keep TIA-specific tests separate from D01–D09 batch evidence.

---
### Current-main pointer after W0 decision consolidation

The repository main branch now points to `b5b718fa776c8091578d7d5e7154f9f3f40d1353` after documentation-only PR #1627. The source/code comparison in this register was performed against `3f7b13344ad4e51128137176c5ce5f26b5a744f8`; PR #1627 changed documentation only, so the application source tree used for the AD-001..AD-015 blob comparison is unchanged. Use `b5b718fa776c8091578d7d5e7154f9f3f40d1353` as the current repository checkpoint for subsequent work.

---
## W1 D02 standalone authorization correction status — 16 December 2026

**Important clarification:** PR #1625 fixed the implicit PostgreSQL transaction leak in `_trusted_employee_id()`; it did not by itself restore the full standalone authorization contract. Current-main `FoundationApplication.check_scope_access_as()` still opens its own repository transaction and passes `allow_staged=True`, although it does not execute the protected business write. This is broader than D02-W1-EC02-004.

PR #1629 is open to remove that facade-owned transaction, retain the idle-connection guard, and call `require_scope()` with default `allow_staged=False`, requiring durable COMMITTED audit for standalone authorization. Its exact-head checks are pending. Until #1629 passes and merges, the standalone COMMITTED-only boundary is **not yet implemented**. STAGED remains reserved for a separate caller-owned UoW that contains the protected operation itself.

---
## Final W1 D02 standalone authorization status — 16 December 2026

**Latest application-source baseline:** `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`. **Latest repository main checkpoint:** `f0b1330080401e2b9c6e71620bc3bd96f98f43a4`.

PR #1625 fixed the PostgreSQL implicit transaction leak in `_trusted_employee_id()`. PR #1629 then restored the D02 boundary in `check_scope_access_as()`: standalone authorization rejects caller-owned transactions, does not open a facade-owned transaction, and calls `require_scope()` with default `allow_staged=False`, requiring a durable COMMITTED audit receipt. The PostgreSQL regression test makes the staged append method unavailable during standalone authorization and confirms exactly one persisted allowed event.

Exact-head PR #1629 checks on `b0b7b22318d7232630cfe7f748b73cc273a466dc`:
- PostgreSQL Conformance: 519 passed — `49881699151`
- Final Enterprise Batch: 1,055 passed, 0 failures/errors/skips — `49881699559` (D01–D09/shared; TIA tests excluded)
- Project Activity Ledger — `49881699185`
- DB2-L AST Census — `49881699339`
- W1 D05 AST Census — `49881699182`
- W1 Workload Authentication Audit — `49881699278`
- W1 EC-06 Owner Registry — `49881699198`

Post-merge:
- W1 D05 AST Census `49882275792`: SUCCESS
- Project Activity Ledger `49882275641`: SUCCESS

PR #1623 is closed unmerged; #1625 and #1629 are merged. **W1 remains OPEN / BLOCKING W2.** This corrects standalone authorization only; no production protected-operation UoW, production-reachable composition, all 38 injected bindings, 11 D05 UNKNOWN/NOT_PROVABLE rows, durable denial visibility or independent audit recovery is claimed.

---
## W1 production composition and protected-operation UoW evidence — 16 December 2026

The current W1 D05 AST/source census v5 provides a more precise explanation for why W1 remains open:

- 43 source-level `require_scope(...)` call expressions across 37 source files; 38 are through injected authorizer Protocols.
- The constructor reachability scan covered 425 source Python files and 353 test/reference Python files with zero parse errors.
- Across the 38 `require_scope`-bearing classes it found 194 direct-name constructor-call candidates; all 38 have test/reference construction candidates.
- Only three classes have direct constructor candidates in `src/`: `FoundationAuditAppendWitnessAuthorizer`, `FoundationGroupToolAuthorizer` and `GroupToolBroker`. All three occur inside `build_foundation_group_tool_broker`, which has zero non-test source callers and one direct test caller.
- 35/38 classes have no direct-name constructor candidate in source. `FoundationApplication` itself has test/reference constructor calls only; no direct source constructor candidate was found.
- Six injected `AccessController.require` callers and all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE.

Post-merge W1 D05 AST Census run `49882275792` succeeded. These are static source/AST findings, not proof that no external loader exists; however, the repository does not currently demonstrate a production-reachable Foundation authorization composition root for these services.

**Protected-operation UoW gap:** after PR #1629, no production source callsite opts into `allow_staged=True`. The STAGED adapter methods and adapter tests exist, but no proven production operation currently executes both the protected business write and its Foundation authorization audit event in the same caller-owned Workforce UoW. Do not invent a generic callback API or mark this complete until a concrete protected operation, canonical repository owner, transaction boundary, audit identity and failure/recovery protocol are selected and tested.

Next W1 batch must therefore be a single integrated outcome:
1. identify the production API/worker composition root for Group services;
2. map all 38 injected authorizer ports and six AccessController callers to concrete Foundation implementations and exact permission IDs;
3. verify active catalogue entries, role mappings, grants, scope and identity at runtime;
4. select one concrete protected Foundation operation whose business write and audit event share the same caller-owned UoW;
5. prove COMMITTED standalone evaluation, STAGED protected-operation atomicity, denial preservation, lost-ack/rollback/restart behavior and independent recovery;
6. only then expand the same proven composition pattern to the remaining services.


---
## Historical repository checkpoint after PR #1629 documentation synchronization — superseded by PR #1634/#1635 and the current W0 traceability audit

The latest repository main is `f0b1330080401e2b9c6e71620bc3bd96f98f43a4`. The latest application-source baseline is `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`; the subsequent `f0b1330` commit synchronizes documentation and does not change application code.

PR #1623 is CLOSED unmerged / SUPERSEDED. PR #1625 fixed the implicit PostgreSQL transaction leak in trusted identity reads. PR #1629 restored the D02 COMMITTED-only standalone authorization boundary and passed its exact-head checks; post-merge W1 D05 census and Activity Ledger also passed. These changes do not establish a production protected-operation UoW, production-reachable composition, all 38 injected bindings, the 11 D05 UNKNOWN/NOT_PROVABLE rows, durable denial visibility or independent audit recovery.

At this historical PR #1629 checkpoint, W0 remained ACTIVE / NOT CLOSED; six repeated TR-BASE keys and 13 AD IDs lacked disposition. This historical count is superseded by the later PR #1636 traceability audit; per-AD code/test/CI/operational evidence still requires refresh. No percentage increase is justified.


---
## Post-PR #1634 exact-main checkpoint — 16 December 2026

Repository `main` is `ffd75714caa809c690f76771c40aba3763b37d18`; the latest application-source baseline remains `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`. PR #1634 was documentation-only. Its exact-head Enterprise Batch and Project Activity Ledger checks passed; no post-merge `push` workflow runs were returned for the merge SHA.

The five original project documents are historical inception seed lineage and are not required to be reattached. W0 is now explicitly bounded to successor-record completeness/conflict checks and the traceability gaps listed above. Gate status is unchanged: W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED; DB2-L #1358 OPEN; TIA production #455 OPEN / GATED.


---
## W0 traceability integrity checkpoint — 16 December 2026

Base main before this documentation batch: `0f67adafc59de51366c268598ee55d2353cc191f`. The corrected TRACEABILITY_MATRIX has 73 rows / 73 unique keys. Six duplicate copies of TR-BASE-051..056 were removed after byte-identical comparison; five source-grounded rows TR-BASE-069..073 were added from Owner-approved AD-037/042/043/044 specifications and the Owner-approved AD-059 scope. Direct AD mapping is 66/73; seven remaining IDs are explicitly dispositioned in §5.1 as architecture-level requirement-elaboration gaps, not N/A. AD-049 and AD-059 are mapped by TR-BASE-071 and TR-BASE-073 respectively, but neither has proven operating implementation. No implementation or gate acceptance is claimed.


---
## Post-PR #1636 exact-main checkpoint — 16 December 2026

Current repository `main`: `0c997ec2d0dedf072cafd9abe89c3150f69bdccb` (PR #1636 squash merge). PR #1636 exact-head Enterprise Batch and Project Activity Ledger checks passed; no post-merge `push` workflow runs were returned for the merge SHA, so no post-merge CI pass is claimed.

The current TRACEABILITY_MATRIX has 73 rows / 73 unique keys, no duplicate IDs, and 66/73 direct AD mappings. TR-BASE-069..072 map the Owner-approved AD-037/042/043/044 specifications; TR-BASE-073 maps the Owner-approved AD-059 bounded scope. Seven direct-AD requirement-elaboration gaps remain: AD-061, AD-062, AD-063, AD-068, AD-070, AD-071 and AD-072. AD-049 and AD-059 mappings do not establish operating implementation. W0 remains ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED; DB2-L #1358 OPEN; TIA production #455 OPEN / GATED.


---
## AD-061–072 bounded source/test evidence refresh — post-PR #1637 main

Current main before this batch: `922571cee68457f29c30a75c0e8de55cb8ca2c95`. The W0 source register §6.151 now records exact code and test paths for AD-061/062/063/068/072 and bounded negative-search results for AD-070/071. The evidence confirms partial D05/D08/D03/D07/TIA primitives only; it does not close any of the seven direct requirement-elaboration gaps. Test-file inspection is not a claim of local test execution. PR #1637 exact-head Enterprise Batch and Activity Ledger checks passed; no post-merge push run was returned. W0 remains ACTIVE / NOT CLOSED.


---
## W0 Owner decision gap register — post-PR #1638 main

Current main before this batch: `fa63f6def654f442325e26879084fde331215b19`. The seven direct-AD requirement-elaboration gaps are consolidated in [W0 Owner Decision Gap Register](W0_OWNER_DECISION_GAP_REGISTER_2026-12-16.md). It is a decision brief only; it makes no Owner decisions and does not create requirement rows. W0 remains ACTIVE / NOT CLOSED pending explicit Owner dispositions and the full implementation/evidence crosswalk. PR #1638 exact-head Enterprise Batch and Activity Ledger checks passed; no post-merge push run was returned.


---
## Post-PR #1639 governance checkpoint — 16 December 2026

Current main before this batch: `8d8b962e9186efac065f252f43c7f619c7731d3f`. The [W0 Owner Decision Gap Register](W0_OWNER_DECISION_GAP_REGISTER_2026-12-16.md) now records a bounded check of DECISION_REGISTER and OWNER_DECISIONS_AND_CONTINUITY_RECORD: no explicit AD-061/062/063/068/070/071/072 decision reference was found. This does not exclude a broader decision; Owner confirmation is required before requirements are written. PR #1639 exact-head Enterprise Batch and Activity Ledger checks passed; no post-merge push run was returned. W0 remains ACTIVE / NOT CLOSED.


---
## Post-PR #1640 exact-main checkpoint — 16 December 2026

Current repository `main`: `276e1954825ce88e833a9257157b9e76d36b58df`. PR #1640 exact-head Enterprise Batch (`49894653828`) and Project Activity Ledger (`49894652772`) checks passed. Post-merge Project Activity Ledger (`49894846710`) also passed; no post-merge Enterprise Batch run was returned.

The seven direct-AD requirement-elaboration gaps remain AD-061/062/063/068/070/071/072 and are consolidated in the Owner Decision Gap Register. The current DECISION_REGISTER and OWNER_DECISIONS_AND_CONTINUITY_RECORD contain no explicit decision reference for these seven; broader decisions may still apply and require Owner confirmation. No requirements or N/A dispositions are inferred. W0 remains ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED; DB2-L #1358 OPEN; TIA production #455 OPEN / GATED.
