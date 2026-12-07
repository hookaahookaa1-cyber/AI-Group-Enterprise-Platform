# Proposed TIA Data Domain Ownership Register

**Status:** PROPOSAL — NOT APPROVED; Owner decision required  
**Date:** 2026-12-07  
**Scope:** TIA data domains; reusable Group role model  
**Source basis:** Implementation Master Blueprint §§3.1, 6.1–6.3; PHASE0_BASELINE §3; DEC-TIA-DATA-001; D01/D02/D03/D04/D05/D06 Department Operating Specifications.

## 1. Purpose and governing rules

The Implementation Master Blueprint §6.3 and PHASE0_BASELINE §3 require each data domain to have a Data Owner, Data Steward and Data Custodian as applicable, plus a declared System of Record. D02's Department Operating Specification places data ownership/stewardship with the originating department and Technology as technical custodian. D04's Knowledge specification assigns a Knowledge Steward role to knowledge lifecycle and curation.

This proposal converts those rules into candidate functional assignments for TIA. It does not appoint a person, change reporting lines, grant permissions, or create a new department, system or architecture. No role is treated as accepted until the Owner approves this register or a revised version.

### Role definitions

- **Data Owner:** accountable business/domain authority for purpose, quality expectations, permitted use, classification, lifecycle and material domain decisions.
- **Data Steward:** responsible for day-to-day meaning, metadata, source/provenance quality, completeness, review and issue coordination within the domain.
- **Data Custodian:** responsible for technical schema, storage, access enforcement, integrity, backup and technical lifecycle controls under approved policy.
- **System of Record (SoR):** the canonical record authority for the data class; external source systems remain authoritative for facts they originate, while TIA records observations and evidence about those facts.

## 2. Candidate TIA domain assignments

| Data domain | Candidate Data Owner | Candidate Data Steward | Candidate Data Custodian | Candidate SoR / boundary | Status |
|---|---|---|---|---|---|
| Trade Requests, Opportunity and Commercial Pipeline | TIA Operating Business Owner — **role not currently designated in the approved workforce plan** | D01 Operations for workflow completeness and lifecycle; commercial meaning remains with TIA business owner | D02 Technology & AI Systems | TIA request/opportunity records; source buyer requirements remain linked evidence | Owner decision required |
| Counterparty identity, roles and supplier/buyer capability | TIA Operating Business Owner — **not designated** | D03 Research for source appraisal and evidence quality; TIA business owner remains accountable for commercial use | D02 | TIA counterparty registry for internal profile; official registries/company sources remain authoritative for external facts | Owner decision required |
| Product identity, taxonomy and commercial specifications | TIA Operating Business Owner — **not designated** | D03 Research for source provenance and technical-source appraisal; D05 stewards only regulatory/legal interpretation fields | D02 | TIA product/specification records with linked manufacturer, buyer and certificate sources; no claim of physical verification from a digital record | Owner decision required |
| Source Evidence and Claim Assessments | Originating domain owner for the subject claim; for TIA commercial claims, TIA Operating Business Owner — **not designated** | D03 Research for external-source quality; D05/D06 own their respective legal/financial interpretations; D04 curates only published knowledge derivatives | D02 | TIA evidence registry; external source remains source of the underlying statement | Owner decision required |
| Counterparty Verification and Regulatory/Certification Findings | D05 for legal/regulatory applicability; TIA Operating Business Owner for commercial eligibility decisions | D05 for legal/regulatory evidence; D03 for source research and corroboration | D02 | TIA verification records linked to official regulator/certification evidence; no automatic legal conclusion | Functional split to confirm |
| Supplier Offers, Quotes and Commercial Terms | TIA Operating Business Owner — **not designated** | D06 for price/currency/cost/financial interpretation; TIA business owner for commercial completeness and status | D02 | TIA offer records linked to original supplier communication and evidence; supplier remains originator of quoted terms | Owner decision required |
| Landed Cost, Margin, Budget and Financial Analysis | D06 Finance & Administration | D06 Finance & Administration | D02 | Finance records and TIA analysis outputs; estimates remain distinct from actuals/commitments | Candidate from departmental mandate |
| Outreach Messages, RFQs and Response Workflow | TIA Operating Business Owner — **not designated** | D01 for workflow/hand-off lifecycle; TIA business owner for commercial content; D05 consulted on legal/compliance restrictions | D02 | TIA outreach records linked to source request, counterparty and approval; sent communications remain evidenced by provider/source receipt | Owner decision required |
| Legal Entities, Contracts, Rights and Obligations | D05 Legal & Governance | D05 Legal & Governance; D04 consulted for records lifecycle | D02 | Controlled contract/legal records with preserved source versions and approval evidence | Candidate from departmental mandate |
| Knowledge Articles, Curated Research and Lessons Learned | Originating domain owner for subject correctness | D04 Learning, Development & Knowledge Management | D02 | Group Knowledge records; source evidence and originating business records remain separately linked | Candidate from D04 mandate |
| Task, Assignment, Handoff and Operational Status | D01 Operations & Organizational Management | D01 Operations & Organizational Management | D02 | Canonical Group Task/Workflow records; messages are notifications, not the system of record | Candidate from D01 mandate |
| Third-Party-Held Inventory Observations | TIA Operating Business Owner — **not designated** | D01 for observation workflow; D03 for source verification where needed | D02 | TIA read-only observation record linked to supplier/manufacturer evidence; external holder remains authoritative for its own stock records; no Group ownership or reservation implied | Owner decision required |

## 3. Cross-domain stewardship rules

1. One accountable Data Owner must be recorded for each dataset/record family. Shared contribution does not create multiple accountable owners.
2. A domain may use more than one specialist reviewer, but the Data Steward must be explicit for each governed dataset or field group.
3. D02 is the technical custodian candidate; this does not transfer business ownership to Technology or authorize technical access beyond policy.
4. D03 owns research methodology/source appraisal for research outputs, not the underlying commercial decision or legal interpretation.
5. D04 owns knowledge curation and records lifecycle practices for published knowledge artifacts, not every source/business record.
6. D05 owns legal/governance interpretation and legal obligation records; D06 owns financial interpretation and finance records; D01 owns operational workflow records.
7. The TIA Operating Business Owner is a missing role designation. The current approved Workforce Plan does not identify a separate central TIA Business Lead. Do not silently assign this accountability to D01, D03, the CEO or the Owner by inference.
8. The external source/issuer/supplier remains the originator of its own statements, certificates, stock records and offers. TIA is accountable for the internal evidence/observation record and its verification status, not for making an external claim true.
9. Access, reuse, versioning, replacement, retirement and audit must follow DEC-TIA-DATA-001 and the accepted D02/W1 contracts. This register creates no runtime permission.
10. Every dataset must also identify classification, retention/legal-hold basis, freshness/recheck rule, quality controls and exact System of Record before production use.

## 4. Owner decision required

Please decide the following before this proposal can become an approved register:

**A. TIA commercial-domain accountability:** designate the accountable Data Owner role for Trade Requests, Opportunities, Counterparties, Product/Specifications, Commercial Evidence, Offers and Outreach. The current workforce plan has no separate TIA Business Lead. The options below are alternatives for a role designation, not assumed appointments:
- a delegated TIA Operating Business Owner role (with person/position to be named separately);
- D01 Operations as accountable Data Owner for the current TIA commercial records; or
- another role explicitly designated by the Owner.

**B. Confirm functional domain ownership:** accept or amend the D01/D03/D04/D05/D06 candidate assignments in §2.

**C. Confirm technical custody:** accept D02 as the technical Data Custodian for TIA data domains, subject to W1 identity/audit controls.

Until approval, all rows remain PROPOSED. Existing department mandates and DEC-TIA-DATA-001 remain in force, but this document must not be used as an approved assignment, permission grant or production data-governance record.

## 5. Acceptance evidence after approval

Once approved, the register must be converted into an operational data catalogue with:
- stable dataset/record-family ID and System of Record;
- named Data Owner, Data Steward and Data Custodian (or documented not-applicable rationale);
- scope, classification and permitted purposes;
- field-level source/provenance and freshness rules where relevant;
- versioning, replacement, retention and destruction controls;
- service/API enforcement and audit requirements;
- review frequency/trigger and escalation path;
- linked tests and evidence of access, scope, change history and failure behavior.

Approval of this register alone does not close W0, accept W1, authorize W2, or establish production readiness.
