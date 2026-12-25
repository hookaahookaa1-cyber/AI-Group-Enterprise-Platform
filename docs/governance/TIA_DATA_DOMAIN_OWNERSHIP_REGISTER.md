# TIA Data Domain Ownership Register

**Status:** APPROVED — TEMPORARY ACCOUNTABILITY ASSIGNMENT  
**Approval date:** 2026-12-07  
**Decision:** DEC-TIA-DATA-002  
**Accountable temporary role holder:** EMP-001 — AI Group CEO  
**Scope:** TIA data domains; reusable Group role model  
**Source basis:** Implementation Master Blueprint §§3.1, 6.1–6.3; PHASE0_BASELINE §3; DEC-TIA-DATA-001; D01/D02/D03/D04/D05/D06 Department Operating Specifications.

## 1. Purpose and governing rules

The Implementation Master Blueprint §6.3 and PHASE0_BASELINE §3 require each data domain to have a Data Owner, Data Steward and Data Custodian as applicable, plus a declared System of Record. D02's Department Operating Specification places data ownership/stewardship with the originating department and Technology as technical custodian. D04's Knowledge specification assigns a Knowledge Steward role to knowledge lifecycle and curation.

This approved register applies those rules to TIA. The Owner has temporarily designated EMP-001 (AI Group CEO) as TIA Operating Business Owner / commercial Data Owner until superseded by a later Owner decision. The functional stewardship and technical custody assignments below are approved at department-role level. This does not create a new employee, central TIA Business Lead, department, reporting line, runtime permission, production assignment or architecture.

### Role definitions

- **Data Owner:** accountable business/domain authority for purpose, quality expectations, permitted use, classification, lifecycle and material domain decisions.
- **Data Steward:** responsible for day-to-day meaning, metadata, source/provenance quality, completeness, review and issue coordination within the domain.
- **Data Custodian:** responsible for technical schema, storage, access enforcement, integrity, backup and technical lifecycle controls under approved policy.
- **System of Record (SoR):** the canonical record authority for the data class; external source systems remain authoritative for facts they originate, while TIA records observations and evidence about those facts.

## 2. Approved TIA domain assignments

| Data domain | Data Owner | Data Steward | Data Custodian | System of Record / boundary | Status |
|---|---|---|---|---|---|
| Trade Requests, TIA Intake Signals and Commercial Pipeline | EMP-001 — AI Group CEO (temporary TIA Operating Business Owner / commercial Data Owner) | D01 Operations for workflow completeness and lifecycle; commercial meaning remains with TIA business owner | D02 Technology & AI Systems | TIA TradeRequest, TIAIntakeSignal, RFQ, Offer and commercial workflow records. Canonical Group OpportunityRecord identity/lifecycle remains D07 SoR; any TIA↔D07 association follows DEC-TIA-D07-LINKAGE-001. | Approved — temporary assignment; D07 association runtime remains gated |
| Counterparty identity, roles and supplier/buyer capability | EMP-001 — AI Group CEO (temporary TIA Operating Business Owner / commercial Data Owner) | D03 Research for source appraisal and evidence quality; TIA business owner remains accountable for commercial use | D02 | TIA counterparty registry for internal profile; official registries/company sources remain authoritative for external facts | Approved — temporary assignment |
| Product identity, taxonomy and commercial specifications | EMP-001 — AI Group CEO (temporary TIA Operating Business Owner / commercial Data Owner) | D03 Research for source provenance and technical-source appraisal; D05 stewards only regulatory/legal interpretation fields | D02 | Current WP-1 reference is TIA-scoped and non-persistent; source/specification records remain linked to manufacturer, buyer and certificate sources. Group AD-023 shared product/service identity and cross-Business reuse boundary remains to be reconciled before persistence; no claim of physical verification from a digital record. | Approved — temporary TIA assignment; Group reuse boundary open |
| Source Evidence and Claim Assessments | Originating domain owner for the subject claim; for TIA commercial claims, EMP-001 — AI Group CEO (temporary TIA Operating Business Owner / commercial Data Owner) | D03 Research for external-source quality; D05/D06 own their respective legal/financial interpretations; D04 curates only published knowledge derivatives | D02 | TIA evidence registry; external source remains source of the underlying statement | Approved — temporary assignment |
| Counterparty Verification and Regulatory/Certification Findings | D05 for legal/regulatory applicability; EMP-001 as temporary TIA Operating Business Owner for commercial eligibility decisions | D05 for legal/regulatory evidence; D03 for source research and corroboration | D02 | TIA verification records linked to official regulator/certification evidence; no automatic legal conclusion | Approved — functional split |
| Supplier Offers, Quotes and Commercial Terms | EMP-001 — AI Group CEO (temporary TIA Operating Business Owner / commercial Data Owner) | D06 for price/currency/cost/financial interpretation; TIA business owner for commercial completeness and status | D02 | TIA offer records linked to original supplier communication and evidence; supplier remains originator of quoted terms | Approved — temporary assignment |
| Landed Cost, Margin, Budget and Financial Analysis | D06 Finance & Administration | D06 Finance & Administration | D02 | Finance records and TIA analysis outputs; estimates remain distinct from actuals/commitments | Approved — functional assignment |
| Outreach Messages, RFQs and Response Workflow | EMP-001 — AI Group CEO (temporary TIA Operating Business Owner / commercial Data Owner) | D01 for workflow/hand-off lifecycle; TIA business owner for commercial content; D05 consulted on legal/compliance restrictions | D02 | TIA outreach records linked to source request, counterparty and approval; sent communications remain evidenced by provider/source receipt | Approved — temporary assignment |
| Legal Entities, Contracts, Rights and Obligations | D05 Legal & Governance | D05 Legal & Governance; D04 consulted for records lifecycle | D02 | Controlled contract/legal records with preserved source versions and approval evidence | Approved — functional assignment |
| Knowledge Articles, Curated Research and Lessons Learned | Originating domain owner for subject correctness | D04 Learning, Development & Knowledge Management | D02 | Group Knowledge records; source evidence and originating business records remain separately linked | Approved — functional assignment |
| Task, Assignment, Handoff and Operational Status | D01 Operations & Organizational Management | D01 Operations & Organizational Management | D02 | Canonical Group Task/Workflow records; messages are notifications, not the system of record | Approved — functional assignment |
| Third-Party-Held Inventory Observations | EMP-001 — AI Group CEO (temporary TIA Operating Business Owner / commercial Data Owner) | D01 for observation workflow; D03 for source verification where needed | D02 | TIA read-only observation record linked to supplier/manufacturer evidence; external holder remains authoritative for its own stock records; no Group ownership or reservation implied | Approved — temporary assignment |

## 3. Cross-domain stewardship rules

1. One accountable Data Owner must be recorded for each dataset/record family. Shared contribution does not create multiple accountable owners.
2. A domain may use more than one specialist reviewer, but the Data Steward must be explicit for each governed dataset or field group.
3. D02 is the approved technical Data Custodian; this does not transfer business ownership to Technology or authorize technical access beyond policy.
4. D03 owns research methodology/source appraisal for research outputs, not the underlying commercial decision or legal interpretation.
5. D04 owns knowledge curation and records lifecycle practices for published knowledge artifacts, not every source/business record.
6. D05 owns legal/governance interpretation and legal obligation records; D06 owns financial interpretation and finance records; D01 owns operational workflow records.
7. EMP-001 (AI Group CEO) is temporarily designated by the Owner as TIA Operating Business Owner / commercial Data Owner. This is an accountable operating assignment, not creation of a separate central TIA Business Lead or a new employee. D01/D03/D04/D05/D06 retain their approved specialist stewardship/functional responsibilities; D02 remains technical custodian.
8. The external source/issuer/supplier remains the originator of its own statements, certificates, stock records and offers. TIA is accountable for the internal evidence/observation record and its verification status, not for making an external claim true.
9. Access, reuse, versioning, replacement, retirement and audit must follow DEC-TIA-DATA-001 and the accepted D02/W1 contracts. This register creates no runtime permission.
10. Every dataset must also identify classification, retention/legal-hold basis, freshness/recheck rule, quality controls and exact System of Record before production use.

## 4. Owner-approved temporary assignment

The Owner approved the following on 2026-12-07 under DEC-TIA-DATA-002:

- **EMP-001 — AI Group CEO:** temporary TIA Operating Business Owner / commercial Data Owner, accountable for TIA's commercial data domains and operating business accountability.
- **D01 — Operations & Organizational Management:** workflow coordination, task/assignment lifecycle and operational hand-offs.
- **D03 — AI Research, Innovation & Technology Intelligence:** research quality, source appraisal, corroboration and evidence-source stewardship.
- **D04 — Learning, Development & Knowledge Management:** knowledge curation and lifecycle for published knowledge artifacts; not ownership of underlying commercial source records.
- **D05 — Legal & Governance:** legal/regulatory interpretation, legal-entity/contract records and compliance review within its mandate.
- **D06 — Finance & Administration:** financial interpretation, pricing/currency/cost/margin and finance records within its mandate.
- **D02 — Technology & AI Systems:** technical Data Custodian for schema, storage, access enforcement, integrity and technical lifecycle controls, subject to W1 identity/audit contracts.

This temporary assignment remains in force until the Owner changes or replaces it. It does not transfer the Owner's reserved authority, authorize binding commitments, grant system access, change the workforce plan, or establish production readiness. The department assignments are functional accountability/stewardship boundaries, not individual employee appointments or automatic permissions.

## 5. Acceptance evidence after approval

Before production use, the register must be converted into an operational data catalogue with:
- stable dataset/record-family ID and System of Record;
- named Data Owner, Data Steward and Data Custodian (or documented not-applicable rationale);
- scope, classification and permitted purposes;
- field-level source/provenance and freshness rules where relevant;
- versioning, replacement, retention and destruction controls;
- service/API enforcement and audit requirements;
- review frequency/trigger and escalation path;
- linked tests and evidence of access, scope, change history and failure behavior.

Approval of this register alone does not close W0, accept W1, authorize W2, grant runtime permissions, or establish production readiness.
