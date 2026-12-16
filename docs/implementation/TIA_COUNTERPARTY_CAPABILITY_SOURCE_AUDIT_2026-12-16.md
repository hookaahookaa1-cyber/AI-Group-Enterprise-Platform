# TIA Counterparty Capability — Current Source Audit and Contract Boundaries

**Date:** 2026-12-16  
**Work item:** Issue #1053, WP-2  
**Status:** SOURCE-TO-CODE AUDIT / DESIGN RECONCILIATION — NOT AN APPROVED RUNTIME CONTRACT  
**Reviewed baseline:** `main` at `9a86239f96f2ba337dc5f4feef9fcaa7317df35c`  
**Inputs:** Counterparty Capability Network proposal (2026-12-09); Commercial Domain Source-to-Code Review; Implementation Package Map; DEC-TIA-DATA-002; current TIA company, evidence, verification and website-intelligence models/tests.

## 1. Disposition

The current TIA repository provides a counterparty identity/role profile, source-linked evidence and criterion-level verification records. It does **not** provide a typed, versioned counterparty capability assertion model in the inspected TIA source.

The bounded path is to extend the existing `CounterpartyProfile` relationship with separate scoped capability assertions, reusing existing evidence and verification services. Do not add a second counterparty master, evidence store, stock ledger, or provider/CRM capability system.

This audit is documentation-only. It does not approve runtime models, tables, migrations, API permissions, provider use, capability matching or production operation.

## 2. Current-main implementation evidence

| Current source | What it actually provides | WP-2 limitation |
|---|---|---|
| `src/tia/companies/models.py` — `CounterpartyProfile` | External party ID, exact Foundation scope, legal name, country, `CounterpartyRole` tuple, source references, optional website URL, profile status and normalized name. | No typed capability, service category, product/service reference, operating geography, capacity, resource, limitation, validity period or claim-level review state. |
| `CounterpartyRole` | BUYER, SUPPLIER, MANUFACTURER, EXPORTER, IMPORTER, DISTRIBUTOR, LOGISTICS_PROVIDER. | Role is a participation label, not proof of a specific activity, route, service, facility, equipment, capacity, availability or legal authority. |
| `src/tia/companies/repository.py` and `sqlite_repository.py` | Create/get/list profile operations; SQLite uniqueness by Business + normalized name + country; caller owns transaction and authorization boundary. | No capability collection or capability lifecycle. The profile repository is not an authorization boundary by itself. |
| `src/tia/evidence/models.py` — `EvidenceItem` | Scoped subject/claim association, source URL/name, collected time, observation, polarity, optional publication time/context. | No capability-specific dimensions or field-level validity/freshness policy. |
| `ClaimAssessment` | Scoped claim assessment with evidence IDs, classification, rationale, assessor and assessment time. | Can support a claim review where subject/claim semantics fit; it does not by itself define capability lifecycle, capacity comparability or claim supersession. |
| `src/tia/verification/models.py` — `VerificationCheck` | Counterparty criterion/outcome with evidence IDs, rationale, reviewer and review time. | It is a criterion-level review record, not a capability assertion or company-wide/capability-wide VERIFIED flag. |
| `CounterpartyVerificationService` | Requires linked evidence for evidence-backed outcomes; evidence must identify the same counterparty and criterion; CONFIRMED / NOT_CONFIRMED / CONFLICTING require matching supporting/contradicting evidence. | It records a reviewed outcome; it does not query official registries or prove legal eligibility, live operations, current capacity or physical control. |
| `WebsiteInspectionService` | Safe bounded public website inspection path; extracted website facts are persisted as ordinary `EvidenceItem` records against the counterparty. Provider path requires Foundation-authorized context and ToolBroker constraints. | Website text remains a sourced claim. Crawling a page does not verify current equipment, staff, routes, stock, operating capacity or contractual rights. |

A targeted current-main search for `CounterpartyCapability` and `CapabilityAssertion` found the conceptual proposal but did not surface a corresponding TIA runtime model. This is a bounded repository finding, not a claim about external systems.

## 3. Existing tests and what they establish

- `tests/test_tia_counterparties.py` covers profile validation, source/role requirements, exact Business scope, deterministic name normalization, same-name separation across Businesses, cross-Business read denial, and the fact that discovery does not promote profile status.
- `tests/test_tia_verification.py` covers supporting/contradicting evidence requirements, exact counterparty and criterion linkage, same-Business evidence, UNVERIFIED behavior and the fact that a verification check does not automatically promote counterparty status.

These tests are useful foundations for WP-2, but they do not establish capability-specific assertions, dimensions, versioning, conflict handling, freshness, capacity basis, partner relationships or capability matching. This audit did not execute the test suite; no new test pass is claimed.

## 4. Capability contract boundaries from the proposal

The 2026-12-09 proposal defines the following as conceptual record responsibilities, not approved Python classes or database tables.

### 4.1 CounterpartyCapability — one bounded assertion

A capability claim should be attached to an existing `CounterpartyProfile` and carry:
- stable capability identity and version;
- exact Group/Company/Business scope and counterparty ID;
- capability category/activity (controlled vocabulary remains OPEN);
- optional ProductServiceIdentity / service / specification reference where resolved;
- source's exact wording and structured attributes only where supported;
- geography/coverage and location precision;
- effective/observed/recorded/review times and expiry only where explicitly stated;
- source/evidence references;
- claim-specific assessment state, rationale and supersession history.

The record describes a claim under stated conditions and time. It is not a permanent company property.

### 4.2 CapabilityDimension — keep dimensions independent

Candidate dimensions from the proposal include product/service categories, operating countries/routes/ports/sites, cargo/material restrictions, fleet/equipment/facilities, capacity, schedules/lead times, experience/performance, service prices/terms and subcontractor/partner relationships.

Each material dimension must retain its own source/evidence, unit/basis where relevant, effective time and assessment state. Do not combine unrelated sources, sites, time periods, units or partner claims into a single company-wide statement.

### 4.3 Capability assessment — reuse evidence and verification

Reuse `EvidenceItem`, `ClaimAssessment` and `VerificationCheck` when their subject and claim semantics fit. Any capability-specific review must identify the exact capability assertion and dimension being reviewed, and reference the existing evidence IDs. Do not create a second evidence repository.

A counterparty's `CounterpartyStatus.VERIFIED` must not imply that any capability is verified. A verified capability, if that state is later approved, must be bounded to the exact claim, dimensions, scope and time period.

### 4.4 Capability relationships

A principal/subcontractor, carrier/forwarder, warehouse operator/custodian, agent/representative, inspection provider/laboratory or insurer/broker relationship is a sourced relationship claim with scope, period and evidence. It does not establish legal agency, authority to bind another party, beneficial ownership, exclusivity or control.

## 5. Critical data semantics

1. **Role ≠ capability.** LOGISTICS_PROVIDER alone does not establish a route, fleet, port, cargo handling capability or capacity.
2. **Capability claim ≠ verified fact.** A website statement or profile description remains source-originated wording until reviewed under the applicable process.
3. **Verified identity ≠ verified capability.** Review is claim- and dimension-specific.
4. **Capacity ≠ availability.** Nominal, maximum stated, available, committed and historical throughput are different measures.
5. **Missing ≠ zero/unlimited.** Missing capacity, unit, time basis, location or expiry remains UNKNOWN/unquantified.
6. **Stock ≠ capability.** Stock owner, custodian, location, observed quantity and availability belong to the separate third-party inventory observation boundary; do not fold them into capability.
7. **Offer ≠ capacity guarantee.** A quoted quantity/price is offer data, not proof of physical stock, production capacity or allocation authority.
8. **Claim times remain distinct.** Source publication, observation, collection, assessment and effective times must not be collapsed. No universal freshness TTL is defined.
9. **Conflicts remain visible.** Conflicting claims are retained, not overwritten by the newest or most favorable source.
10. **Legal status remains specialist-reviewed.** Licenses, certification, insurance, sanctions, customs, market eligibility and authority require their own governed evidence/review; no AI conclusion is inferred.

## 6. Ownership and SoR

DEC-TIA-DATA-002 establishes:
- **Data Owner:** EMP-001 — temporary TIA Operating Business Owner / commercial Data Owner.
- **Data Steward:** D03 for source appraisal and evidence quality; TIA business owner remains accountable for commercial use.
- **Specialist:** D05 for legal/regulatory interpretation; D06 for financial interpretation where price/cost is involved.
- **Data Custodian:** D02 under accepted W1 contracts.
- **Internal identity SoR:** existing TIA Counterparty Registry / `CounterpartyProfile`.
- **Candidate capability SoR:** scoped capability assertions attached to the existing profile; this is a proposal, not an approved runtime SoR designation.
- **External truth:** the issuer/registry/source remains authoritative for the statement it originates.

The TIA Data Classification Working Matrix leaves counterparty identity/capability UNASSESSED and retention OPEN. No audience, permitted purpose, cross-Business sharing, provider transfer or retention period is granted by this audit.

## 7. Acceptance coverage retained from the proposal

The following CAP-001–CAP-024 scenarios remain required acceptance inputs, not passed tests:

| Scenario group | Required behavior |
|---|---|
| CAP-001–CAP-003 | Attach capability to existing exact-scope profile; do not infer capability from role; preserve website claim/source/collection time as unverified. |
| CAP-004–CAP-007 | Preserve conflicting capacity claims; unknown unit/time basis stays unquantified; do not generalize one site/port; do not attribute subcontractor resources as owned/controlled by the counterparty. |
| CAP-008–CAP-010 | Profile verification does not verify capabilities; assessment is limited to claim/scope/dimensions/time; stale claim history is retained and excluded from current decisions according to approved policy. |
| CAP-011–CAP-014 | Published service price is not a binding offer; offer quantity is not capacity; stock remains separate; stock owner and custodian remain distinct. |
| CAP-015–CAP-018 | Relationship evidence does not create agency; exact scope is enforced; supersession retains history; capability-only signals do not fabricate buyer demand in D07. |
| CAP-019–CAP-024 | Missing/rejected/conflicting evidence remains unresolved; repository is not an Agent permission boundary; audit failure follows fail-closed policy; duplicate retry is idempotent; incomparable capacity is not aggregated; license/certificate claims require D05 review. |

Acceptance must include model/service/repository behavior, exact-scope authorization, audit failure handling, versioning, evidence lineage, migration/rollback, idempotency and end-to-end tests. The existing counterparty and verification tests are a starting point, not completion evidence.

## 8. Implementation-ready sequencing and open decisions

A bounded implementation sequence, only after the relevant dependencies are accepted:

1. Reuse `CounterpartyProfile` as the identity parent; do not add a new counterparty master.
2. Define the controlled capability category/activity vocabulary and required dimensions by category.
3. Define assertion identity/version, source wording, exact scope, effective/observed/review times, assessment and supersession semantics.
4. Confirm how ProductServiceIdentity references from WP-1 are optional and how unresolved source text is preserved.
5. Reuse evidence/claim/verification services and define capability-specific claim keys without broad company-level promotion.
6. Define geographic/port/site precision, capacity units/time basis and any allowed aggregation rules.
7. Confirm source hierarchy and field/source/decision-specific freshness policy; no universal TTL or confidence threshold is assumed.
8. Confirm classification, permitted purpose, retention/legal hold, W1 authorization/audit and exact API boundary with D05/D02.
9. Implement one capability category only after those decisions; add CAP scenario tests and migration/recovery evidence before expanding.

Still OPEN:
- capability category/activity vocabulary and alignment to the Product/Service taxonomy;
- minimum dimensions by category;
- geography hierarchy and port/site identifiers/precision;
- capacity units, period bases and aggregation rules;
- acceptable source hierarchy and independent verification by claim type;
- freshness/review policy by source and decision;
- performance metric definitions;
- relationship vocabulary and legal evidence for agents/subcontractors;
- classification, permitted purpose, retention/legal hold and contact-data handling;
- exact W1 authorization/audit/read-projection and any future provider/tool contract.

## 9. Exclusions and phase status

This audit does not implement capability models, repositories, migrations, APIs, matching/ranking, providers, external research, outreach or live availability. It does not create a second counterparty, product, evidence, stock, legal-entity or opportunity master. It does not infer agency, capacity, stock, ownership, legal eligibility, certification or market access.

W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; TIA commercial runtime remains sequenced after accepted W7. No phase gate is closed by this documentation increment.

## 10. Conclusion

WP-2 has a clear reuse path but no current typed capability runtime record was found in the bounded TIA source inspection. The correct extension point is a scoped, versioned capability assertion attached to the existing `CounterpartyProfile`, with dimensions and assessments tied to existing evidence. The next work is vocabulary/ownership/policy decisions and category-specific acceptance design—not a new master or an inferred company-wide capability score.
