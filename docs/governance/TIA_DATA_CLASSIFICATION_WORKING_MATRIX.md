# TIA Data Classification Working Matrix

**Status:** WORKING DRAFT — SOURCE-MAPPED; NO CLASSIFICATIONS APPROVED  
**Date:** 7 December 2026  
**Governance basis:** DEC-TIA-DATA-001, DEC-TIA-DATA-002, and W0 §§6.128–6.129  
**Accountable temporary TIA commercial Data Owner:** EMP-001 — AI Group CEO  
**Classification/privacy/retention policy owner:** D05 Legal & Governance  
**Knowledge-artifact steward:** D04 Learning, Development & Knowledge Management  
**Technical Data Custodian:** D02 Technology & AI Systems  
**Scope:** Record-family discovery and policy decision preparation only. This is not an approved classification policy, field-level classification, access matrix, transfer approval, retention schedule, legal hold, runtime contract or production authorization.

## 1. Decision status and interpretation

No TIA-wide classification levels or field-level assignments are approved by this working matrix. Every classification cell therefore remains **UNASSESSED — D05 POLICY REVIEW REQUIRED**. Do not infer that D04's Public/Internal/Confidential/Restricted taxonomy is the universal TIA classification scheme; its source specification scopes that taxonomy to the D04 knowledge capability.

DEC-TIA-DATA-002 temporarily assigns EMP-001 as TIA Operating Business Owner / commercial Data Owner. D05 owns classification/privacy/retention policy; the relevant Data Owner is accountable for applying approved rules to its domain; D04 stewards published knowledge artifacts; D02 provides technical custody and later enforcement. These responsibilities do not create permissions.

## 2. Record-family review matrix

The field groups below are **review prompts**, not claims that every field already exists in a deployed schema. Confirm the actual schema and source records before assigning a class.

| Record family (approved ownership register) | Data Owner / specialist steward | Field groups to assess (discovery prompts) | Classification status | Audience, permitted use and transfer | Retention / legal hold | Required policy review |
|---|---|---|---|---|---|---|
| Trade Requests, Opportunity and Commercial Pipeline | EMP-001 temporary / D01 workflow | Buyer requirements; opportunity/deal context; product, quality, quantity and timing; internal qualification and decision notes; linked evidence | UNASSESSED | Define internal roles and business scope; separate internal analysis from buyer/supplier disclosure; external disclosure requires applicable action authority | OPEN — D05 and record-owner decision | Commercial confidentiality, customer/buyer information, commercially sensitive strategy, disclosure purpose |
| Counterparty identity, roles and supplier/buyer capability | EMP-001 temporary / D03 source quality | Legal/business identity; role and capability claims; website/contact references where present; verification evidence; linked official-source identifiers | UNASSESSED | Determine which identity/profile facts are internally reusable and which personal/contact or restricted-source details need narrower handling; no cross-company sharing assumed | OPEN | Privacy/person-related data review, source terms, verification records, jurisdiction |
| Product identity, taxonomy and commercial specifications | EMP-001 temporary / D03 technical-source appraisal; D05 regulatory fields | Product identifiers; technical/specification attributes; quality requirements; manufacturer/buyer references; certificate and regulatory evidence | UNASSESSED | Separate generally shareable product facts from proprietary specifications, customer-specific requirements and restricted certificates; transfer rights require source/legal review | OPEN | IP/confidential specification, regulated product data, certificate/source restrictions |
| Source Evidence and Claim Assessments | Originating domain owner; EMP-001 for TIA commercial claims / D03 provenance; D05/D06 specialist interpretations; D04 published derivatives | Source documents/URLs; extracted claims; provenance and timestamps; assessment rationale; reviewer notes; attached content or references | UNASSESSED | Assess source licence/terms, confidentiality, personal data, privileged content and derivative sharing independently; a source being public does not automatically make every stored annotation unrestricted | OPEN | Source terms, privacy, privilege, evidence integrity, derivative/republication rights |
| Counterparty Verification and Regulatory/Certification Findings | D05 for legal/regulatory applicability; EMP-001 for commercial eligibility / D05 legal evidence and D03 corroboration | Registration/licensing facts; regulatory status; certificate identifiers and validity; findings, caveats and reviewer rationale | UNASSESSED | Restrict sensitive due-diligence and legal assessments to approved roles; external reliance/disclosure needs D05 review and source-specific terms | OPEN | Jurisdiction, personal data, regulated-sector data, legal privilege and reliance limits |
| Supplier Offers, Quotes and Commercial Terms | EMP-001 temporary / D06 price, currency and financial interpretation | Quoted prices/currency; quantity basis; Incoterms; delivery/payment terms; validity; supplier communications; negotiation and comparison notes | UNASSESSED | Treat quote/negotiation details as commercially sensitive pending D05 decision; define deal-team and cross-company access explicitly; no external forwarding by default | OPEN | Trade secrets/commercial confidentiality, supplier terms, contract formation and negotiation |
| Landed Cost, Margin, Budget and Financial Analysis | D06 Finance & Administration / D06 | Cost components; FX assumptions and sources; margin/pricing analysis; budgets; forecasts; scenarios; actuals vs estimates/commitments | UNASSESSED | Finance-controlled audience to be defined; separate derived analysis from source financial records; sharing with counterparties requires explicit decision | OPEN | Financial confidentiality, material commercial information, accounting/tax jurisdiction, retention |
| Outreach Messages, RFQs and Response Workflow | EMP-001 temporary / D01 workflow; D05 compliance review | Draft/sent message content; recipients/contact details; RFQ specifications; approvals; provider receipts; response and handoff status | UNASSESSED | Distinguish internal drafts, approved external messages and received replies; recipients and disclosure scope must be explicit; classification never grants sending authority | OPEN | Personal/contact data, marketing/solicitation rules, confidentiality, communication evidence |
| Legal Entities, Contracts, Rights and Obligations | D05 Legal & Governance / D05; D04 records-lifecycle consultation | Entity/legal identifiers; contract text and versions; parties; rights/obligations; signatures/approvals; legal advice or privileged annotations | UNASSESSED | Apply D05's restricted legal-document handling and counsel/privilege review as applicable; do not expose privileged material through general knowledge or research access | OPEN | Privilege, confidentiality, jurisdiction, statutory retention, litigation hold |
| Knowledge Articles, Curated Research and Lessons Learned | Originating domain owner / D04 knowledge stewardship | Published article content; source links; summaries; lessons; owner/reviewer/version; audience and lifecycle metadata | UNASSESSED for TIA-wide matrix; D04 has its own scoped knowledge taxonomy | D04's Public/Internal/Confidential/Restricted categories may be applied only within the approved D04 knowledge capability; any TIA source-derived content must retain source rights and originating-domain constraints | OPEN | D04 knowledge policy, source rights, privacy, records lifecycle and publication approval |
| Task, Assignment, Handoff and Operational Status | D01 Operations & Organizational Management / D01 | Task descriptions; assignee/assignment references; status and timestamps; handoff notes; operational outcomes | UNASSESSED | Define operational visibility by task/business scope; assess personal data and sensitive commercial payload embedded in descriptions or attachments | OPEN | Workforce/person data, business confidentiality, operational records retention |
| Third-Party-Held Inventory Observations | EMP-001 temporary / D01 observation workflow and D03 source verification | Product/lot description; quantity/UOM; stock owner and custodian; location; observation/as-of time; evidence; authority assessment and conflicts | UNASSESSED | Distinguish supplier-owned/custodian-held facts from Group-owned records; location/security-sensitive details and provider-supplied data require explicit sharing terms; no allocation or reservation authority | OPEN | Supplier confidentiality, location sensitivity, third-party terms, ownership/custody distinction, legal jurisdiction |

## 3. Cross-cutting field-level review dimensions

For each actual field or field group, D05 and the relevant Data Owner must record:

1. **Business purpose and owner:** record-family ID, exact Group/Company/Business scope, Data Owner and Data Steward.
2. **Classification decision:** selected approved class or explicit not-applicable rationale; decision authority, date, policy/version and rationale. Until decided, retain UNASSESSED.
3. **Data subject / source sensitivity:** whether the field concerns a natural person, legal entity, confidential counterparty information, source-restricted content, privileged/legal material, financial information, trade secret, location/security detail or regulated product.
4. **Audience and permitted use:** roles, tasks, business scope, internal/external recipients, purpose limitation and prohibited reuse.
5. **Transfer/disclosure:** permitted destinations, jurisdiction/region, provider/subprocessor, source licence/terms, onward disclosure, encryption/transport requirements and approval path. Unknown remains NOT APPROVED.
6. **Lifecycle:** retention trigger and duration, record authority, archival, legal hold, supersession, deletion/destruction authority and evidence. Do not invent a period.
7. **Freshness and review:** source/as-of/collected/reviewed timestamps, volatility, recheck trigger and the separate offer-validity rule where applicable.
8. **Technical controls:** D02 mapping to exact-scope read/write/export controls, redaction/minimization, audit events, backup/restore and failure-closed behavior, only after policy approval.
9. **Test evidence:** positive and negative access cases, cross-Business isolation, recipient/transfer restrictions, audit completeness, retention/hold behavior and regression evidence.

## 4. Decision workflow

1. D02 exports the actual TIA record-family/schema inventory and identifies fields without changing runtime behavior.
2. The relevant Data Steward validates field meaning, source and business use with the Data Owner.
3. D05 proposes the applicable classification/handling/retention policy and identifies jurisdiction-specific legal/privacy review.
4. EMP-001, as temporary TIA commercial Data Owner, decides business-purpose, audience and commercial-use questions within the Owner's reserved-authority boundary. D05 retains policy ownership; this does not authorize contracts, external disclosure or other reserved actions.
5. D04 reviews only published knowledge derivatives and their lifecycle; D06 reviews financial-record needs; D03 reviews source/provenance and source terms.
6. D02 maps approved decisions to technical controls and tests. Implementation remains blocked until applicable policies and W1 identity/audit contracts are accepted.
7. Record unresolved items as OPEN/UNKNOWN with an owner and evidence requirement. Do not fill gaps by inference.

## 5. Open decisions / evidence

- D05-approved universal TIA classification taxonomy and handling policy: **OPEN**.
- Actual field-level schema inventory for all record families: **OPEN**.
- Record-family audience/recipient matrix and cross-company exception rules: **OPEN**.
- External-provider/subprocessor transfer rules by jurisdiction and data class: **OPEN**.
- Retention schedule, legal-hold triggers and destruction authority: **OPEN**.
- D02 control mapping and production enforcement tests: **OPEN**.
- Classification override, exception, review and appeal workflow: **OPEN**.

**Disposition:** This working matrix is a structured review instrument only. It assigns no classification level, access grant, disclosure permission, retention period, legal hold or production behavior. Approval requires the relevant D05 policy decision and domain-owner decisions, followed by D02 implementation and test evidence under the existing W0–W7 gates.
