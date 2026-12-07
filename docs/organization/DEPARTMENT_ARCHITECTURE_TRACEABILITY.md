# Department-to-Architecture Traceability Matrix

**Status:** Initial source-derived mapping for the Departmental Capability Audit  
**Authority:** Architecture Master Register AD-001 through AD-073.  
**Important:** Mapping indicates relevant approved architecture scope; it does not assert that a department system is implemented or that every architecture must become a separate application.

| Department | Relevant architecture IDs | Why relevant |
|---|---|---|
| D01 Operations & Organizational Management | AD-002, AD-007, AD-009, AD-011, AD-012, AD-013, AD-014, AD-015, AD-020, AD-034, AD-037, AD-041, AD-042, AD-045, AD-064, AD-073 | Operating model, workflow, integration, monitoring, quality, continuity, change, capacity, process optimization, service operations, performance, crisis coordination and shared-service delivery |
| D02 Technology & AI Systems | AD-003, AD-005, AD-006, AD-007, AD-008, AD-011, AD-012, AD-013, AD-014, AD-015, AD-033, AD-034, AD-035, AD-036, AD-037, AD-038, AD-041, AD-042, AD-045 | Data, identity/security, infrastructure, integration, application systems, observability, QA, resilience, change/release, capacity/cost, cybersecurity, IT service, AI governance, data governance, records, analytics, quality and architecture governance |
| D03 AI Research, Innovation & Technology Intelligence | AD-018, AD-019, AD-020, AD-035, AD-041, AD-052, AD-063, AD-065, AD-066 | Knowledge/intelligence, strategic decision support, portfolio context, process innovation, AI governance, analytics, market entry, disinformation risk, geopolitical/macro intelligence and new-venture research support |
| D04 Learning, Development & Knowledge Management | AD-003, AD-018, AD-031, AD-035, AD-036, AD-037, AD-038, AD-041, AD-042 | Data lifecycle, knowledge/intelligence, workforce development, agent lifecycle, data quality, documents/records, learning analytics and quality improvement |
| D05 Legal & Governance | AD-005, AD-016, AD-017, AD-028, AD-030, AD-033, AD-037, AD-038, AD-039, AD-040, AD-045, AD-048, AD-056, AD-059, AD-061, AD-062, AD-071 | Identity/authority, risk, governance/compliance, trade/customs, legal/contracts, privacy, records, ethics, independent assurance, insurance/claims, product compliance, financial crime, due diligence, IP and government relations |
| D06 Finance & Administration | AD-015, AD-016, AD-017, AD-029, AD-048, AD-050, AD-059, AD-060 | Resource/cost, risk/control, governance, accounting/treasury/tax, insurance/claims, pricing/cost/margin, financial crime and credit/trade finance |
| D07 Strategy & Business Development | AD-018, AD-019, AD-021, AD-022, AD-023, AD-045, AD-052, AD-065, AD-066, AD-067, AD-068, AD-069, AD-072 | Intelligence, planning/portfolio, stakeholders, customer/commercial operations, product/service portfolio, architecture/capability alignment, market entry, macro intelligence, new ventures, partnerships, investment, platform business and tenders |
| D08 Marketing & Communications | AD-018, AD-021, AD-022, AD-023, AD-032, AD-037, AD-038, AD-041, AD-058, AD-062, AD-069 | Market intelligence, stakeholder relationships, customer experience, product/service, marketing/brand/content, records, analytics, collaboration, IP and digital marketplaces |
| D09 Human Resources & Talent Management | AD-004, AD-005, AD-015, AD-031, AD-033, AD-035, AD-036, AD-037, AD-038, AD-041, AD-073 | Workforce/agent architecture, identity/access, capacity, human capital/talent, privacy, AI lifecycle, data governance, records, performance analytics and shared services |

## 1. Cross-department architecture ownership principles

- Architecture scope is enterprise-wide and cross-functional. A department may be a business owner, process owner, data owner or technical implementer for different aspects of the same architecture.
- Technology & AI Systems implements technical controls and platform services; it does not become the policy owner for Legal, Finance, HR or Marketing.
- Legal & Governance defines legal/compliance and authority policy requirements; Foundation/Technology implement the technical enforcement.
- Finance owns financial definitions and interpretation; Technology supplies transaction/usage evidence and controlled systems.
- Operations owns enterprise workflow standards; each specialist department owns its professional process semantics and acceptance criteria.
- Learning & Knowledge governs knowledge lifecycle; domain departments remain accountable for factual/domain correctness.
- AI Research discovers/evaluates; Technology implements only after approval.
- Strategy owns strategic interpretation and business-case coordination; Finance/Legal/Operations provide specialist validation.

## 2. Source limitations

AD-037, AD-042, AD-043 and AD-044 detailed specifications have been recovered from Owner-supplied proposals, adapted to the Group architecture and approved under DEC-GROUP-009 through DEC-GROUP-012. Approval establishes design scope only, not implementation. Preserve the separate implementation/evidence classifications in W0.


## 2.1 Supplemental source-derived mapping for previously unlisted architecture IDs

The Architecture Master Register AD-001..AD-073 was re-opened for this reconciliation. The mappings below fill the architecture IDs absent from the initial department table. They are functional relevance mappings, not implementation claims, Data Owner appointments or new department creation.

| Architecture | Functional relevance mapping | Basis / boundary |
|---|---|---|
| AD-001 Unified Group Architecture | D07 Strategy; D02 Technology; D01 Operations; CEO / Group Orchestrator | Group identity, business scopes and operating relationships. Cross-functional architecture; not a standalone department. |
| AD-010 Business Rules & Decision Logic | D01 Operations (process decision points); D02 Technology (policy/rule enforcement); D07 Strategy (commercial qualification) | Business-rule semantics remain with the relevant process owner; D02 implements governed enforcement. |
| AD-024 Procurement, Sourcing & Supply Chain | Operating Business (TIA first consumer); D01 Operations; D06 Finance & Administration; D07 Strategy; D02 Technology | No central Procurement department exists. The operating Business owns supplier/sourcing process; central functions provide workflow, financial and portfolio support. |
| AD-025 Inventory, Warehouse & Asset Management | Operating Business; D06 Finance & Administration (asset/admin records); D01 Operations; D02 Technology; D05 Legal where custody/contract controls apply | Owner confirms no Group physical warehouses exist today. Third-party-held inventory is the active TIA workstream and must preserve stock owner/custodian/location/availability provenance. A Group warehouse/location-management capability remains a future institutional requirement, activated only when needed; no current Group site or stock is implied. |
| AD-026 Manufacturing, Production & Quality Operations | Operating Business / company-specific module; D03 Research; D06 Finance; D07 Strategy; D01 Operations; D02 Technology | Manufacturing process and capacity are business-specific. D03 supports industrial/market research; D06 costing; D07 portfolio/product direction; no central Manufacturing department is created. |
| AD-027 Logistics, Transportation & Distribution | Operating Business / TIA logistics workflow; D01 Operations; D06 Administration; D07 partnerships/portfolio; D05 trade/legal; D02 integration | No central Logistics department or Group physical warehouse exists today. TIA currently works with third-party-held inventory; future Group facility/location and warehouse logistics capability is designed for later activation, not current physical operation. |
| AD-037 Unified Enterprise Collaboration, Communication & Digital Workplace | D01 Operations (cross-department workflow and meeting/action coordination); D02 Technology (platform, integration and enforcement); D04 Learning/Knowledge (knowledge curation); D05 Legal/Governance (privacy, retention and disclosure controls); D08 Marketing (boundary to external communications); D09 HR (workforce identity/assignment context); all departments and CEO/Owner/VP as consumers | Owner-approved DEC-GROUP-009 and canonical specification. Mapping is functional responsibility only; it does not assert implementation or grant permissions. Existing canonical systems remain authoritative.
| AD-043 Unified Enterprise Sustainability, ESG & Responsible Impact Management | D03 Research; D06 Finance & Administration; D01 Operations; D02 Technology; D05 Legal & Governance; D07 Strategy; D08 Marketing; D09 HR; relevant Business Owners | Owner-approved DEC-GROUP-011. D03 research/methods; D06 resource and financial evidence; D01 operating data; D02 data/integration; D05 legal applicability and disclosure; D07 strategy; D08 claims/communications; D09 social/workforce; Business Owners own activity-specific impacts. AD-049 remains the distinct energy/utilities/resource-efficiency architecture. Mapping is functional relevance, not implementation or appointment of a new department. |
| AD-044 Unified Enterprise Innovation, Research & Experimentation Management | D03 AI Research & Innovation; D07 Strategy & Business Development; D02 Technology; D01 Operations; D06 Finance; D05 Legal & Governance; D04 Learning & Knowledge; D08 Marketing; relevant Business Owners | Owner-approved DEC-GROUP-012. D03 owns research/experiment methods; D07 strategic/venture interpretation; D02 approved technical implementation; D01 operating integration; D06 cost/resource validation; D05 legal/IP controls; D04 knowledge/lessons; D08 market adoption; Business Owners define need and accept handoff. Reuses AD-018/019/009/016/017/029/030/035/038/041/042/066; no parallel portfolio or project engine. Mapping is functional relevance, not implementation. |
| AD-046 Facilities, Workplace, Physical Security & Occupational Safety | D06 Finance & Administration; D01 Operations; D05 Legal & Governance; D02 Technology | Facilities/admin records, operational safety/processes, legal compliance and technical support are distinct responsibilities. |
| AD-047 Travel, Mobility, Business Visits & Field Operations | D06 Finance & Administration; D01 Operations; D05 Legal & Governance | Owner-approved canonical specification recorded 2026-12-07. Preserves Owner/VP/external-provider task eligibility and atomic dual-dashboard claim when Owner and VP are both eligible; D06 administers finance, D01 coordinates operations and D05 covers legal/insurance requirements. This mapping does not itself implement travel workflows. |
| AD-049 Energy, Utilities, Sustainability & Resource Efficiency | D06 Finance & Administration; D03 Research; D01 Operations; D02 Technology | Resource/cost records, research and operational consumption evidence; no energy/utilities system is proven in current code. |
| AD-051 Physical Security, Site Safety & Protective Operations | D06 Administration; D01 Operations; D05 Legal & Governance; D02 Technology | Site/facility protection and safety require operational, policy and technical coordination. |
| AD-053 Demand Planning, Forecasting & Supply-Demand | D07 Strategy; D03 Research; D06 Finance; D01 Operations; operating Business | Market demand and portfolio forecasts, source research, financial forecasts and operating capacity must be joined without treating forecast as actual demand. |
| AD-054 Customer Orders, Fulfillment & Delivery Coordination | Operating Business; D01 Operations; D06 Finance; D07 Strategy; D08 Marketing; D02 Technology | Customer order/fulfillment process is company-specific; central services support workflow, finance, commercial direction, communication and systems. |
| AD-055 Returns, Reverse Logistics, Warranty & After-Sales | Operating Business; D01 Operations; D05 Legal; D06 Finance; D08 Marketing | Customer service and returns are business processes with operational, legal, cost and communication support. |
| AD-057 Product Traceability, Serialization, Provenance & Chain of Custody | Operating Business / TIA; D03 Research; D05 Legal; D02 Technology; D01 Operations | Owner-approved canonical specification recorded 2026-12-07. Product/source provenance and custody evidence are business data; D03 verifies sources, D05 governs legal/compliance requirements, D01 coordinates operational event capture and D02 implements traceable controls. Specification approval is not implementation evidence. |
| AD-070 Franchise, Business Licensing & Network Operations | D07 Strategy; D05 Legal & Governance; D01 Operations; D08 Marketing; D02 Technology | Strategy evaluates the business model/network, Legal reviews licensing, Operations defines execution, Marketing handles brand and D02 supports platform systems. No franchise activity is activated by this mapping. |

**Coverage result:** the supplemental rows cover the 18 IDs absent from the original D01–D09 table, bringing the department relevance map to all AD-001..AD-073 IDs. AD-037 and AD-044 have recovered specifications and are mapped under DEC-GROUP-009 and DEC-GROUP-012; AD-043 has its recovered, Owner-approved ESG specification and is mapped under DEC-GROUP-011. AD-057 has an Owner-approved canonical specification (2026-12-07); implementation and operational evidence remain open. AD-012-A remains a principle and does not create AD-074.

**Cross-cutting boundary:** AD-024..AD-027 and AD-053..AD-057 describe operating-business capabilities. They do not create new central departments. The first operating Business (TIA) may consume these through company-specific modules while D01/D02/D03/D05/D06/D07/D08 provide only their approved central functions.

## 3. Status semantics

An architecture ID linked to a department is not evidence of implementation. For every linked capability, the audit must separately record design, specification, code presence, test execution, integration, production deployment and operational acceptance.


### AD-025 / AD-027 clarification — third-party facility with Group-leased or shared storage space

The future operating model must allow the Group to rent only part of a general-purpose warehouse owned/operated by another party, or to use a shared/non-exclusive capacity allocation. Do not model every Group storage location as a Group-owned facility or a whole-warehouse lease.

Keep facility owner, facility/warehouse operator, Group occupancy/space right, allocated area or capacity and term, stock owner, and physical custodian/handler as distinct relationships. Support both physically demarcated areas (section/zone/rack/bin) and shared capacity pools represented by effective-dated allocation/reservation records. Record contractual access, permitted goods, handling, fees, insurance/liability, count rights, service levels, restrictions and exit conditions where applicable. A lease or storage service does not by itself confer ownership of stored goods or authority to allocate/sell them.

This is future design scope only; it does not assert a current Group facility or contract, and it does not change the current TIA third-party inventory boundary.


## AD-037 ownership and boundary note — DEC-GROUP-009
AD-037 is Group-wide. D01 owns collaboration workflow and coordination standards; D02 technical platform/adapters/security enforcement; D04 knowledge curation; D05 legal/privacy/retention policy; D08 external-communications boundary; D09 workforce identity/assignment context. Every department, CEO, Owner, VP, authorized human and AI participant consumes the workplace within its active scope. AD-037 does not own canonical tasks, meetings, documents, identity, notification transport or enterprise metrics where those already belong to other architectures.


## AD-042 functional ownership clarification
AD-042 — Unified Enterprise Quality Management, Assurance & Continuous Quality Improvement is Enterprise-wide. Functional relevance: D01 Operations coordinates cross-department quality processes and continuous improvement; D02 Technology supports quality-system engineering, testing/validation integration and secure enforcement; D04 Learning & Knowledge curates lessons learned and prevention knowledge; D03 supports evaluation methods/evidence analysis where required. Product, supplier, manufacturing, legal, financial and service quality remain with their domain owners. This is a functional mapping, not a new department, implementation claim or independent-audit appointment. AD-040 retains independent assurance boundaries.


## AD-043 / AD-044 recovered specification and implementation boundary
- **AD-043:** The complete Owner-supplied specification has been recovered and adapted under DEC-GROUP-011. Its approved scope is Group-wide sustainability, ESG and responsible impact management. The detailed specification supersedes the earlier source-limited wording in W0 §6.39 and this matrix. Its implementation classification remains Designed Only at the AD-043-specific enterprise-framework boundary; see W0 §6.43. AD-049 remains the distinct energy, utilities and resource-efficiency operating architecture.
- **AD-044:** The complete Owner-supplied specification has been recovered and adapted under DEC-GROUP-012. Its approved title and scope are recorded in the canonical architecture specification and W0 §6.43. Its implementation classification remains Designed Only at the AD-044-specific enterprise innovation/experimentation boundary.
- Architecture approval and functional mapping establish design scope, not implementation, production readiness, legal applicability or operational outcomes.


## AD-045 functional relevance clarification
AD-045 is Group-level and cross-functional. D02 contributes enterprise technical architecture and conformance evidence; D07 aligns business capabilities with Group strategy, portfolio and Company Factory; D01 coordinates operating-model/process alignment and adoption; D05 contributes governance, policy and exception-control boundaries. This mapping does not appoint a single exclusive architecture owner, establish a new department or imply that the reference catalog is operational.


## AD-042 through AD-044 approval and functional ownership — DEC-GROUP-010..012

- **AD-042:** D01 coordinates Group quality processes; D02 supports quality-system engineering and technical validation integration; D04 curates quality lessons; D03 supports research/evaluation methods. Relevant Business, product, supplier and service owners remain accountable for domain quality. AD-012, AD-020 and AD-040 boundaries remain controlling.
- **AD-043:** D03 supports sustainability research/methodology; D06 resource and financial evidence; D01 operating evidence; D02 data/integration; D05 legal applicability/disclosure; D07 strategic integration; D08 claims/communications; D09 workforce/social aspects; Business Owners own activity-specific implementation. AD-049 remains distinct.
- **AD-044:** D03 owns research/experimentation methods; D07 strategy and venture interpretation; D02 technical implementation after approval; D01 operational integration; D06 cost/resource assessment; D05 legal/IP/contract controls; D04 knowledge curation; D08 market/commercial adoption; Business Owners define needs and accept handoffs.
- These mappings do not create a tenth department, appoint named personnel, grant permissions, authorize experiments/spending/providers or establish implementation. Canonical records and workflow services remain owned by their existing architectures.


## DEC-GROUP-013 — Funding & Capital Access Intelligence
Funding & Capital Access Intelligence is a shared Group capability, not a new department or D06-only system. Functional mapping: D07 coordinates opportunity intelligence and portfolio fit; D03 researches and validates sources; D06 assesses financial structure, affordability, co-financing and cash-flow impact; D05 reviews legal eligibility, agreements and obligations; the relevant subsidiary/Business owns applicant facts and execution. It reuses AD-018/019/029/030/050/059/060/066/072. The canonical design is `docs/architecture/FUNDING_AND_CAPITAL_ACCESS_INTELLIGENCE.md`. This mapping does not claim implementation, live sources, application submission, award or disbursement.


## Group-wide commercial knowledge sharing and synergy intelligence — DEC-GROUP-004 clarification

This is a Group-wide capability implemented through existing architecture ownership, not a new department. D07 Strategy & Business Development coordinates opportunity discovery and cross-company synergy synthesis; D03 researches and validates external sources; D04 curates institutional memory, provenance and lessons learned; D02 provides data/search/integration architecture and enforcement; D01 contributes operational capacity and service feasibility; D06 evaluates cost, pricing and financial impact; D05 determines applicable legal, contractual, privacy and classification restrictions; relevant Company/Business owners validate source facts and remain accountable for their own records and transactions. D08 contributes customer/channel and marketing intelligence where relevant; D09 contributes verified workforce competency/capacity where relevant.

The capability reuses AD-003 data architecture, AD-018 knowledge/intelligence, AD-019 strategic planning/portfolio, AD-025 inventory/warehouse/assets, AD-027 logistics/transportation, AD-036 data governance, AD-038 records/evidence, AD-041 analytics and AD-066 Company Factory. Cross-company knowledge sharing does not merge Company records, contracts, budgets or legal responsibilities. Commercial knowledge is shared by default; only justified classified/confidential/protected information is narrowly restricted. No new department, architecture ID, phase or duplicate system of record is created, and this traceability note does not claim implementation or production operation.


## Automatic Group-wide institutional learning — DEC-GROUP-004 clarification

Institutional learning is Group-wide and automatic by default: when a Company/Agent produces a source-grounded finding or records an actual commercial/operational outcome, the resulting reusable lesson is incorporated into shared Group intelligence without a separate meeting or routine administrative approval. All relevant Companies/Agents may benefit according to their task/domain. Capture the evidence, originating Company/Agent, event and observation dates, context, sample size, confidence, contrary evidence and limitations. Distinguish observed/verified facts from inferences, predictions and recommendations. Update future recommendations from actual quote validity, supplier responsiveness, negotiated outcomes, delivery reliability, quality, costs, delays, claims and customer/operational results. Do not generalize beyond the evidence or convert one transaction into an absolute supplier/provider rating. Automated learning must not silently rewrite source records, Company transactions, contracts or financial/legal obligations; it updates derived institutional knowledge and recommendations with provenance and version history. Corrected or disputed outcomes append new evidence and preserve prior history. Learning and knowledge reuse do not themselves authorize external communications, commitments, payments, legal actions or other reserved execution.

D04 curates the institutional learning process; D02 supports data lineage and integration; D03 validates external findings; D01 and relevant Companies provide execution outcomes; D06 evaluates commercial and financial impact; D05 determines applicable legal/classification restrictions; D07 coordinates strategic reuse and opportunity synthesis. This is shared responsibility through existing departments, not a new department.
