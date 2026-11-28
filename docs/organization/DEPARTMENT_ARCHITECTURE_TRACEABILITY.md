# Department-to-Architecture Traceability Matrix

**Status:** Initial source-derived mapping for the Departmental Capability Audit  
**Authority:** Architecture Master Register AD-001 through AD-073.  
**Important:** Mapping indicates relevant approved architecture scope; it does not assert that a department system is implemented or that every architecture must become a separate application.

| Department | Relevant architecture IDs | Why relevant |
|---|---|---|
| D01 Operations & Organizational Management | AD-002, AD-007, AD-009, AD-011, AD-012, AD-013, AD-014, AD-015, AD-020, AD-034, AD-041, AD-064, AD-073 | Operating model, workflow, integration, monitoring, quality, continuity, change, capacity, process optimization, service operations, performance, crisis coordination and shared-service delivery |
| D02 Technology & AI Systems | AD-003, AD-005, AD-006, AD-007, AD-008, AD-011, AD-012, AD-013, AD-014, AD-015, AD-033, AD-034, AD-035, AD-036, AD-038, AD-041, AD-042, AD-045 | Data, identity/security, infrastructure, integration, application systems, observability, QA, resilience, change/release, capacity/cost, cybersecurity, IT service, AI governance, data governance, records, analytics, quality and architecture governance |
| D03 AI Research, Innovation & Technology Intelligence | AD-018, AD-019, AD-020, AD-035, AD-041, AD-052, AD-063, AD-065, AD-066 | Knowledge/intelligence, strategic decision support, portfolio context, process innovation, AI governance, analytics, market entry, disinformation risk, geopolitical/macro intelligence and new-venture research support |
| D04 Learning, Development & Knowledge Management | AD-003, AD-018, AD-031, AD-035, AD-036, AD-038, AD-041, AD-042 | Data lifecycle, knowledge/intelligence, workforce development, agent lifecycle, data quality, documents/records, learning analytics and quality improvement |
| D05 Legal & Governance | AD-005, AD-016, AD-017, AD-028, AD-030, AD-033, AD-038, AD-039, AD-040, AD-048, AD-056, AD-059, AD-061, AD-062, AD-071 | Identity/authority, risk, governance/compliance, trade/customs, legal/contracts, privacy, records, ethics, independent assurance, insurance/claims, product compliance, financial crime, due diligence, IP and government relations |
| D06 Finance & Administration | AD-015, AD-016, AD-017, AD-029, AD-048, AD-050, AD-059, AD-060 | Resource/cost, risk/control, governance, accounting/treasury/tax, insurance/claims, pricing/cost/margin, financial crime and credit/trade finance |
| D07 Strategy & Business Development | AD-018, AD-019, AD-021, AD-022, AD-023, AD-052, AD-065, AD-066, AD-067, AD-068, AD-069, AD-072 | Intelligence, planning/portfolio, stakeholders, customer/commercial operations, product/service portfolio, market entry, macro intelligence, new ventures, partnerships, investment, platform business and tenders |
| D08 Marketing & Communications | AD-018, AD-021, AD-022, AD-023, AD-032, AD-038, AD-041, AD-058, AD-062, AD-069 | Market intelligence, stakeholder relationships, customer experience, product/service, marketing/brand/content, records, analytics, collaboration, IP and digital marketplaces |
| D09 Human Resources & Talent Management | AD-004, AD-005, AD-015, AD-031, AD-033, AD-035, AD-036, AD-038, AD-041, AD-073 | Workforce/agent architecture, identity/access, capacity, human capital/talent, privacy, AI lifecycle, data governance, records, performance analytics and shared services |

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

The Architecture Master Register explicitly preserves AD-037 and AD-044 without reconstructing their full titles/details from the summary, and AD-043 has only a summarized sustainability scope. This matrix does not invent their missing details. If original approved architecture specifications are recovered, update traceability while preserving existing IDs and history.

## 3. Status semantics

An architecture ID linked to a department is not evidence of implementation. For every linked capability, the audit must separately record design, specification, code presence, test execution, integration, production deployment and operational acceptance.
