# TIA Counterparty Capability Network — Design Proposal

**Date:** 2026-12-09  
**Related work:** Issue #1053; PR #1194 source-to-code review; PR #1196 TIA–D07 linkage proposal; PR #1197 Product/Service reference proposal  
**Status:** DESIGN PROPOSAL — NOT AN APPROVED RUNTIME CONTRACT  
**Baseline:** `main` at `70ce079f7bedebc569bf030469502741a5a24cf9`

## 1. Purpose

Define how TIA may describe and assess what an external counterparty is capable of providing or performing, without confusing a party's role, a marketing statement, a verified operational capability, a quotation, physical stock, or legal authority.

This proposal extends the current TIA Counterparty Registry conceptually. It does not create a second counterparty master, a logistics/stock system, a provider integration, a global partner registry or permission to transact.

## 2. Current source-to-code baseline

### 2.1 Existing counterparty identity

`src/tia/companies/models.py` currently defines:
- `CounterpartyProfile`: exact Group/Business scope, legal name, country, roles, source references, optional website URL, status and normalized name;
- `CounterpartyRole`: BUYER, SUPPLIER, MANUFACTURER, EXPORTER, IMPORTER, DISTRIBUTOR and LOGISTICS_PROVIDER;
- `CounterpartyStatus`: DISCOVERED, UNDER_REVIEW, VERIFIED, REJECTED and ARCHIVED.

The model docstring explicitly distinguishes external commercial counterparties from AI Group Company/Business registry records and does not assume legal-entity verification.

### 2.2 Existing related records

- `EvidenceItem` and `ClaimAssessment` preserve scoped source, observation, polarity, evidence classification, rationale and assessor information.
- `VerificationCheck` records a scoped criterion/outcome/evidence assessment; its model explicitly makes no automatic legal/eligibility conclusion.
- `Offer` records a supplier quotation and its commercial terms. A quote is not proof of capacity or stock.
- The TIA Third-Party Inventory domain proposal separately describes third-party stock observations, ownership, custody, location and stock authority. A capability record must not duplicate those facts or turn a service provider into a stock owner.
- The Product/Service reference proposal defines reusable, scope-aware service/product identities. Capability assertions should reference those identities when resolved, while preserving source wording where unresolved.

### 2.3 Gap

The inspected `CounterpartyProfile` has roles, but no typed capability record for service/product capability, geography/coverage, operating sites/ports, cargo/product categories, fleet/equipment, experience, service terms/prices, response/performance or partner relationships. A role such as LOGISTICS_PROVIDER is not evidence of a particular route, fleet, capacity, port coverage or current availability.

## 3. Domain boundary and terminology

| Concept | Meaning | Must not be interpreted as |
|---|---|---|
| Counterparty identity | Who the external commercial/legal party is in TIA's scoped registry | A Group Company or verified legal entity |
| Counterparty role | The relationship/role in which the party may participate (buyer, supplier, manufacturer, exporter, importer, distributor, logistics provider) | Proof of a specific service or authority |
| Capability assertion | A sourced claim that a party can provide a product/service or perform an operational activity under stated conditions | Verified current capacity, availability, quality or legal permission |
| Capability assessment | A human/reviewed evidence-based assessment of a specific capability claim | A blanket VERIFIED status for the whole company |
| Offer/quotation | A source-originated commercial proposal with price/quantity/terms | A stock record, capacity guarantee or acceptance |
| Third-party stock observation | A time-bounded statement about external stock, owner, custodian, location and quantities | A general capability or sale/allocation authority |
| Contractual right/authority | An evidenced legal/contractual right within a defined scope and period | A platform permission or inferred right from a role |

Capability is a claim attached to a counterparty and bounded by scope, subject, geography, operating conditions, evidence and time. One counterparty may have multiple, conflicting, expired or conditional capability claims.

## 4. Proposed conceptual record families

These are semantic contracts, not approved Python classes or database tables.

### 4.1 CounterpartyCapability

One scoped, versioned capability assertion:
- stable capability ID and version;
- exact Group/Company/Business scope;
- counterparty ID;
- capability category and activity (controlled vocabulary remains open);
- optional ProductServiceIdentity / service identity / specification reference;
- source's exact capability wording;
- normalized structured attributes only where the source supports them;
- coverage/operating geography and location precision;
- effective/observed/recorded times, expiry if explicitly stated, and review time;
- source and evidence references;
- claim status (unassessed, under review, corroborated, verified for stated scope/time, conflicting, stale, rejected, superseded);
- assessor, rationale and supersession history.

A capability record describes a bounded assertion, not a permanent characteristic of the company. A new version or new assertion is required when material scope/terms change.

### 4.2 CapabilityDimension

A typed dimension associated with a capability assertion. Candidate dimensions include:
- product/service categories supported;
- operating countries/regions, routes, ports, sites or service areas;
- cargo/material types and handling restrictions;
- fleet, equipment, facilities or other resources explicitly claimed;
- nominal/maximum/minimum capacity and unit/time basis, when explicitly supplied;
- operating schedule, lead time, response time and service constraints;
- experience, project references and performance history;
- service price/rate basis, currency, validity and commercial terms;
- subcontractors, agents or operational partners and their declared role.

Each dimension must carry its own source/evidence, unit/basis where relevant, effective time and assessment state. Missing is UNKNOWN, not zero, none, unlimited or available. Do not flatten dimensions from different sources or periods into one unsupported company-wide claim.

### 4.3 CapabilityEvidenceAssessment

Use existing `EvidenceItem`, `ClaimAssessment` and `VerificationCheck` records wherever their subject/claim semantics fit. If a capability-specific assessment is needed, it must reference those evidence IDs and the exact capability claim. Do not create a duplicate evidence repository or treat a generic company-level verification status as validation of every capability.

Assessment should answer a specific question, for example:
- Is the source attributable to this counterparty?
- Does evidence support the stated service category?
- Does evidence support the stated geographic coverage?
- Is the stated capacity tied to a period, unit and operating basis?
- Is a named facility/resource controlled by the counterparty or merely accessed through a partner?
- Is the claim current for the intended decision?

No universal capability score or confidence threshold is defined here.

### 4.4 CapabilityRelationship

Optional explicit links between counterparties and other capability participants:
- principal / subcontractor;
- carrier / freight forwarder;
- warehouse operator / stock custodian;
- agent / disclosed representative;
- inspection provider / laboratory;
- insurer / broker;
- other partner roles approved in a controlled vocabulary.

The link is a sourced relationship claim with scope, effective period, evidence and assessment. It does not establish agency authority, legal representation, beneficial ownership, exclusivity or right to bind another party.

## 5. Relationship to existing TIA and Group records

| Existing record/domain | Relationship | Boundary |
|---|---|---|
| `CounterpartyProfile` | Parent identity reference for capability assertions | Do not duplicate identity/legal-name/country/role master data |
| Product/Service reference capability | Optional typed product/service/category reference | Preserve unresolved source text; no forced classification |
| `EvidenceItem` / `ClaimAssessment` | Reuse provenance and claim assessment | Do not duplicate source/evidence storage |
| `VerificationCheck` | Reuse criteria checks where appropriate | Do not make a company-level status imply all capabilities are verified |
| `Offer` | Link a capability assertion relevant to a quotation where evidenced | Price/quantity/Incoterm remain offer facts; offer does not prove capability |
| Third-party stock observation proposal | Link relevant counterparty as owner or custodian when evidence supports it | Stock ownership/custody/availability/authority remain separate records |
| TIA–D07 opportunity linkage | Capability-led signal may be considered for D07 through its approved intake contract | No new opportunity master and no fabricated buyer demand |
| Group Company/Business registry | Reference only if a governed Group relationship exists | External counterparties are not internal Company records |

All links must preserve exact scope and source record identity. No cross-Business sharing is inferred from matching names, websites, group affiliation claims or a relationship edge.

## 6. Capability lifecycle and temporal rules

Suggested states:
- **UNASSESSED** — source claim captured, not reviewed.
- **UNDER_REVIEW** — identity, scope and evidence review underway.
- **CORROBORATED** — supported by additional evidence, but limitations remain.
- **VERIFIED_FOR_SCOPE** — defined review procedure supports the claim for its stated scope and as-of/effective period only.
- **CONFLICTING** — material sources disagree.
- **STALE** — applicable freshness/review policy says it is no longer current for decision use.
- **REJECTED** — evidence does not support the claim or source is unreliable for this purpose.
- **SUPERSEDED** — replaced by a newer assertion; history retained.

Rules:
1. Verification applies to a specific claim, dimension, scope and period, not the entire counterparty.
2. Preserve source publication, observation, collection, assessment and effective times separately.
3. A later web page crawl does not prove that equipment, capacity, staff, contracts or routes remain operational.
4. No universal freshness TTL is set. If the applicable policy is missing, freshness is UNKNOWN.
5. Expired or stale assertions remain historical but must not be displayed as current capability.
6. Conflicting claims remain visible as conflicts; do not select the most favorable value automatically.
7. Changes to capacity, geography, fleet, facilities, partners or terms create a new version/claim with an audit trail.
8. A counterparty's `VERIFIED` identity status does not imply that any capability is verified.

## 7. Quantity, capacity and performance semantics

- Every capacity figure must identify unit, period, basis, location, product/service category, source and as-of/effective time.
- Distinguish nominal capacity, maximum stated capacity, available capacity, committed capacity and actual historical throughput. They are not interchangeable.
- Missing capacity is UNKNOWN, not zero or unlimited.
- Do not aggregate across different units, periods, sites, cargo categories, subcontractors or overlapping claims without an approved aggregation method.
- A declared fleet/equipment list is not proof of ownership, operational control, condition, availability or regulatory fitness.
- Historical experience is not proof of present capacity or future performance.
- Performance indicators require a defined denominator, measurement period, data source and methodology; do not create an unsupported score from testimonials.
- Service price/rate must retain currency, basis, included/excluded services, validity, surcharge and source terms when known. A website price is not automatically a binding offer.
- Any physical inspection, certification, insurance, licensing or regulatory conclusion remains a separately governed verification/legal process.

## 8. Ownership, stewardship and access

Per approved DEC-TIA-DATA-002:
- **Data Owner:** EMP-001 — temporary TIA Operating Business Owner / commercial Data Owner.
- **Data Steward:** D03 for source appraisal and evidence quality; TIA business owner remains accountable for commercial use.
- **Specialist contributors:** D05 for legal/regulatory interpretation and legal/contract authority; D06 for price/cost/financial interpretation; D01 for operational workflow and handoffs.
- **Data Custodian:** D02 for schema, storage, access enforcement, integrity and technical lifecycle under W1 contracts.
- **SoR:** TIA Counterparty Registry for internal party profile; TIA capability assertion records for internal claim/assessment; external issuers remain authoritative for their own statements, licenses, facility records, fleet registers and performance data.

This proposal grants no permission. Exact Group/Company/Business scope is mandatory. Application services remain the authorization boundary; raw repositories are not permission boundaries. Cross-company Group Intelligence reads, full-detail evidence access and any external transfer remain blocked by their W1 contracts until accepted. No Agent may bypass the trusted ToolBroker/Foundation authorization and audit path.

## 9. Acceptance scenarios required before implementation

| ID | Scenario | Required behavior |
|---|---|---|
| CAP-001 | Add capability to an existing CounterpartyProfile | Link by exact scope and counterparty ID; do not duplicate party identity |
| CAP-002 | Counterparty has LOGISTICS_PROVIDER role but no route evidence | Do not infer route, fleet, port coverage or capacity |
| CAP-003 | Capability claim comes from the counterparty website | Preserve source wording, URL, collection time and unverified status |
| CAP-004 | Two sources conflict on capacity | Retain both claims; mark conflict; no silent overwrite |
| CAP-005 | Capacity claim omits unit or time basis | Preserve as unquantified/unknown; do not use in capacity matching |
| CAP-006 | Capacity is stated for one port/site only | Do not generalize to all locations or company-wide coverage |
| CAP-007 | Fleet/equipment is listed by a subcontractor | Attribute claim to source/partner; do not imply counterparty ownership/control |
| CAP-008 | Counterparty has a verified identity | Do not mark capability verified without claim-specific evidence |
| CAP-009 | A capability assertion is reviewed | Verification limited to stated claim, scope, dimensions and time |
| CAP-010 | Capability evidence becomes stale | Retain history and exclude from current decision use per approved policy |
| CAP-011 | A service price is published online | Treat as source claim; preserve currency/basis/validity; not a binding offer |
| CAP-012 | An Offer quotes a quantity | Keep quotation quantity separate from capability/capacity and stock |
| CAP-013 | Third-party stock is observed | Link to separate stock observation; do not fold stock quantity into capability |
| CAP-014 | Stock owner differs from custodian | Keep owner and custodian references distinct |
| CAP-015 | Relationship to an agent/subcontractor is claimed | Preserve relationship evidence; do not infer legal authority or representation rights |
| CAP-016 | Capability spans multiple Businesses | Enforce exact scope; no cross-Business reuse absent approved authorization |
| CAP-017 | Capability is superseded | Preserve prior versions, evidence and effective periods |
| CAP-018 | A capability-only market signal is considered for D07 | Do not fabricate buyer/problem/quantity; use only an approved D07 capability-led intake representation |
| CAP-019 | Evidence is missing, rejected or contradictory | Keep capability unverified/conflicting and create review work where policy requires |
| CAP-020 | Repository is accessed without trusted application service | No authorized application operation; repository is not an exposed Agent tool |
| CAP-021 | Audit append fails during state transition | Apply governing fail-closed behavior; do not report un-audited success |
| CAP-022 | Duplicate assertion submission/retry | Idempotent creation; reject conflicting reuse of an identifier |
| CAP-023 | Capacity figures from different periods/sites are aggregated | Reject unsupported aggregation or retain separate claims |
| CAP-024 | A license/certificate is listed on a profile | Preserve the claim and evidence; D05/legal review governs applicability and validity |

Acceptance must include model/repository behavior, exact-scope authorization, audit failure handling, versioning, evidence lineage, migration/rollback, idempotency and end-to-end tests. Unit tests alone do not establish production readiness.

## 10. Decisions deliberately left open

1. Controlled capability category/activity vocabulary and whether categories are aligned with the approved Product/Service taxonomy.
2. Minimum dimensions by capability category (e.g. logistics vs inspection vs manufacturing vs insurance).
3. Geographic hierarchy, port/site identifiers and location precision rules.
4. Capacity units, period bases and approved aggregation methods.
5. Acceptable source hierarchy and independent verification requirements by claim type.
6. Freshness/review policy by source, capability category and commercial decision.
7. Performance metrics and methodology; no universal score is proposed.
8. Relationship types and legal evidence for agents, subcontractors and representatives.
9. Classification, permitted purpose, retention, legal hold and external transfer rules for capability and contact data.
10. Exact W1 authorization/audit/read-projection contract and any future provider/tool access.
11. Whether capability-led signals are represented in D07 directly or through a mediated intake workflow; PR #1196 deliberately leaves this open.

## 11. Non-goals and phase controls

- No new Counterparty master, Product/Service master, stock ledger, warehouse system, CRM, ERP or partner portal.
- No automatic conclusion about manufacturer status, legal entity, beneficial ownership, agency, licensing, certification, insurance, customs, market eligibility or physical operations.
- No inferred capacity, stock availability, title, control, performance or authority.
- No automatic aggregation, ranking or recommendation based on unverified claims.
- No external provider activation, credentials, paid usage, scraping expansion, outreach, RFQ dispatch or data transfer.
- No schema, migration, API, runtime, permission, deployment or production change.
- No new Agent, department, architecture ID or phase.
- W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; W2–W7 remain unaccepted. TIA production integration remains sequenced after W7.

## 12. Disposition

This is a design proposal for the capability-claim layer over the existing TIA Counterparty Registry. Reconcile it with the approved ownership register, Product/Service reference proposal, TIA Third-Party Inventory proposal and W1 trusted-service contracts before implementation. The first implementation slice, if later approved, should be read-only claim capture and review; it must not expose external actions or claim live availability.
