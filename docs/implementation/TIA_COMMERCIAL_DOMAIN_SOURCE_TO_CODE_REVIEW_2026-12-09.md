# TIA Commercial Domain — Source-to-Code and Ownership Review

**Date:** 2026-12-09  
**Work item:** Issue #1053 — TIA commercial domain completion  
**Review status:** SOURCE-TO-CODE REVIEW — DESIGN FINDINGS ONLY / NOT A RUNTIME ACCEPTANCE  
**Baseline:** `main` at `b6f91b8dceae03701b81ae4fe4545d24b8d6e43c`  
**Scope:** Product/Service reference data, counterparty capabilities, capability-led intake, opportunity ownership, commercial relationship/transaction/remuneration structure.

## 1. Purpose and authority

This review performs the first sequencing step required by Issue #1053: reconcile the approved business vision, current reference implementation, source-of-record ownership, traceability requirements and test evidence before proposing schema or runtime changes.

It is based on:
- `01_MASTER_PROJECT_SPEC.md` and Appendix A — Expanded Business Vision & Functional Scope, especially §§2–9.
- `Implementation_Master_Blueprint.md` §§3, 6 and 9.
- `AI Group – Organizational & Leadership Manual.md` §§18–20.
- `Architecture_Master_Register.md`, especially AD-021–024, AD-027–030, AD-050, AD-053, AD-056–058 and AD-067.
- `docs/governance/TIA_DATA_DOMAIN_OWNERSHIP_REGISTER.md` (DEC-TIA-DATA-002).
- `docs/governance/DEC-TIA-DATA-001_PRODUCTION_FIRST_RESOURCE_DATA_GOVERNANCE.md`.
- `docs/governance/TIA_DATA_CLASSIFICATION_WORKING_MATRIX.md`.
- `docs/implementation/APPENDIX_B_IMPLEMENTATION_IMPACT_CROSSWALK_2026-12-08.md`.
- Repository model, service, repository and test files listed below.

This is a source reconciliation artifact, not a new architecture decision, data classification, permission grant, production approval or phase acceptance. Where sources do not settle a semantic question, this review records it as OPEN rather than silently resolving it.

## 2. Governing constraints

1. No parallel Product, Counterparty, Legal Entity, Contract or Group Opportunity master.
2. Reuse existing TIA and Group services; do not create a standalone Contract & Entity Intelligence Agent or a second opportunity engine.
3. Keep TIA's specialist commercial workflows distinct from shared Group services and D07's Group opportunity coordination.
4. Exact Group/Company/Business scope and source/evidence lineage remain mandatory.
5. A role is not a capability; a capability claim is not verified capacity, availability, certification or legal eligibility.
6. Transaction type, relationship type, TIA role, contractual rights and remuneration are separate dimensions.
7. No inferred agency, brokerage, commission, fee entitlement, principal trading, stock ownership, capacity availability or binding commitment.
8. No external provider activation, external data transfer, outreach, RFQ dispatch, paid usage, procurement, deployment or production enablement in this workstream.
9. W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; W2–W7 are not accepted. TIA commercial runtime completion remains sequenced after W7. This review does not change that order.

## 3. Approved ownership and source-of-record baseline

The approved temporary TIA domain assignments are already present in DEC-TIA-DATA-002 and `TIA_DATA_DOMAIN_OWNERSHIP_REGISTER.md`:

| Domain | Data Owner | Data Steward / specialist | Data Custodian | Declared SoR / boundary |
|---|---|---|---|---|
| Product identity, taxonomy, commercial specifications | EMP-001 — AI Group CEO (temporary TIA Operating Business Owner / commercial Data Owner) | D03 for source provenance and technical-source appraisal; D05 only for regulatory/legal interpretation fields | D02 | TIA product/specification records linked to manufacturer, buyer and certificate sources; digital record does not prove physical verification |
| Counterparty identity, roles and supplier/buyer capability | EMP-001 — temporary TIA commercial Data Owner | D03 for source appraisal/evidence quality; TIA business owner for commercial use | D02 | TIA counterparty registry for internal profile; official registries/company sources remain authoritative for external facts |
| Source evidence and claim assessments | Originating domain owner; EMP-001 for TIA commercial claims | D03 source quality; D05/D06 specialist interpretation; D04 only for published knowledge derivatives | D02 | TIA evidence registry for internal evidence/assessment; external issuer remains originator of the underlying statement |
| Trade Requests, Opportunity and Commercial Pipeline | EMP-001 — temporary TIA commercial Data Owner | D01 workflow completeness/lifecycle; commercial meaning with TIA business owner | D02 | TIA request/opportunity records; original buyer requirements remain linked evidence |
| Legal entities, contracts, rights and obligations | D05 | D05; D04 consulted on records lifecycle | D02 | Controlled Group legal records with preserved source versions and approval evidence |
| Financial analysis and finance records | D06 | D06 | D02 | Finance records and TIA analysis outputs; estimates remain distinct from actuals/commitments |

Important limits:
- These are approved department/function-level accountability assignments, not individual appointments or automatic permissions.
- The TIA classification working matrix remains a draft; all TIA record-family classification cells are UNASSESSED. D04's knowledge taxonomy is not a universal TIA classification scheme.
- Retention/legal-hold periods, source-specific freshness thresholds, audiences, transfer permissions and production enforcement remain open until the relevant policy and W1 contracts are accepted.
- DEC-TIA-DATA-001 requires versioned, attributable changes and preserves company boundaries; it does not grant cross-company access or external-action authority.

## 4. Source-to-code inventory

### 4.1 Product and service reference data

**Observed code**
- `src/tia/requests/models.py`: `ProductRequirements` is embedded in `TradeRequest.product`. It stores product name, grade/intended use, EPA/DHA, FFA, volatile moisture, insoluble impurities and free-text other requirements.
- `src/tia/offers/models.py`: `OfferQualitySpec(key, value, unit)` stores offer-specific quality attributes; `Offer` links to `request_id`, counterparty, evidence, quote, currency, quantity, Incoterm, delivery port, payment terms, lead time, validity and version.
- `src/tia/requests/sqlite_repository.py` and `src/tia/offers/sqlite_repository.py` persist request/offer records.

**Finding**
- No standalone canonical Product/Service identity, taxonomy/version, alias, product form, reusable specification revision or product-master repository was found in the inspected TIA model paths.
- The request requirements and offer quality specs are transaction/request snapshots, not proof of a canonical product master.
- No verified customs/regulatory classification may be inferred from product text. Classification, HS code, certification and market access remain source- and jurisdiction-evidence-backed under AD-028/056/057.

**Design implication (not yet approved schema)**
- A future reference capability must separate stable Product/Service identity from versioned technical/commercial specification and request/offer snapshots.
- Request and offer records should link to stable references where known while retaining their historical snapshot and source lineage.
- Taxonomy ownership, taxonomy issuer/version, alias resolution, UOM normalization, classification policy and migration semantics need explicit contracts before implementation.

### 4.2 Counterparty capabilities and service coverage

**Observed code**
- `src/tia/companies/models.py`: `CounterpartyProfile` stores scoped counterparty ID, legal name, country, roles, source references, optional website and status.
- `CounterpartyRole` currently includes buyer, supplier, manufacturer, exporter, importer, distributor and one broad logistics-provider role.
- `src/tia/companies/sqlite_repository.py` persists the profile and enforces a business/name/country uniqueness key.
- `src/tia/evidence/models.py` represents evidence with subject type/ID, claim key, source, collection time, observation and polarity; `ClaimAssessment` records an evidence-based assessment.
- `src/tia/verification/models.py` records criterion-specific verification outcomes and evidence references.

**Finding**
- No typed capability/service-coverage record was found for product/service capability, geography, ports/sites, cargo types, operating limits, fleet/equipment, capacity observations, service conditions or field-specific freshness.
- A counterparty role cannot substitute for a capability. A capability assertion cannot establish availability or legal eligibility.
- Evidence and verification primitives exist, but no inspected model establishes a complete capability-to-evidence/freshness lifecycle.

**Design implication (not yet approved schema)**
- Capability records should reference the existing counterparty ID and represent typed goods/services separately from roles.
- Capability attributes should be conditional by capability type; do not require fleet/equipment for non-logistics capabilities.
- Coverage, operating limits and dated capacity observations must be distinct. Physical availability requires current, source-owned operational evidence and must never be inferred from location or historical presence.
- Evidence, assessment, conflict and freshness should link to individual capability claims/fields, not merely to a whole-company label.

### 4.3 Demand-led discovery and capability-led intake

**Observed code**
- `src/tia/discovery/models.py`: `CandidateSeed` and `DiscoveryCandidate` carry legal name, country, roles, source URL/name, discovery timestamp and optional website.
- `DiscoveryCandidate` requires `request_id` and derives scope/request identity from a `TradeRequest`.
- `src/tia/discovery/ingestion.py`: `DiscoveryIngestionService.run` accepts only a `TradeRequest` in `IN_DISCOVERY`; provider execution also binds the provider task to that request.
- `src/tia/discovery/sqlite_repository.py`: candidate persistence/deduplication is keyed by business, request, normalized name and country.
- `src/group_operating_systems/strategy/models.py`: D07 `OpportunityRecord` is the existing Group opportunity record, with required market, geography, customer problem, target buyer segment, proposed solution, source/evidence references, forecast value and currency; stage transitions carry evidence and Owner approval constraints.
- D07's existing Strategy service/repository and `tests/test_strategy_business_development_workflows.py` cover opportunity, market sizing, business case, reviews, Owner approval and revenue stages.

**Finding**
- Current TIA discovery is demand/request-led. The current candidate identity and persistence model cannot represent a capability/market signal that has no TradeRequest.
- D07 is the existing Group opportunity lifecycle and should remain the shared opportunity pipeline. However, its present record has required buyer/problem-shaped fields, so a capability-only signal cannot be inserted honestly by fabricating a buyer or customer need.
- The approved TIA ownership register assigns TIA request/opportunity records as the SoR for TIA's commercial pipeline. Appendix B separately and explicitly identifies D07 as the canonical Group opportunity register/lifecycle and directs capability-led opportunity intake to D07. These statements define different scopes, not two competing Group opportunity masters: D07 owns the canonical Group opportunity identity and lifecycle; TIA owns its commercial request/deal workflow records and must link them to the D07 opportunity where the Group-level opportunity process applies. The precise linkage cardinality and whether a TIA commercial case is a linked subrecord, scoped reference or projection remain to be specified. Do not create a second canonical Group opportunity identity.

**Required clarification before runtime design**
- Preserve D07 as the canonical Group opportunity identity/lifecycle (per Appendix B); define the TIA request/deal-to-D07 reference contract, cardinality, lifecycle synchronization and projection boundaries without duplicating the Group opportunity master.
- Define explicit origin mode (demand/capability/hybrid), optional buyer/need references, hypotheses vs verified facts, and promotion criteria into D07 without weakening existing stage evidence/approval rules.
- Capability-led intake must start from a sourced capability/resource/market-gap signal and may record buyer/partner hypotheses as hypotheses. It must not create a fake TradeRequest or buyer.
- A later conversion to demand-led must occur only when actual buyer need evidence is obtained.

### 4.4 Transaction, relationship, TIA role, rights and remuneration

**Observed code**
- D07 `OpportunityRecord` and `BusinessCase` model opportunity stages, market sizing, forecast revenue/costs, reviews and approvals.
- Group legal models hold legal entity, contract, review, approval, execution and version references.
- Group finance owns financial records and financial interpretation.
- TIA offer and analysis records capture supplier quotes, terms, scenarios, assumptions and calculated outputs.

**Finding**
- The inspected TIA/D07 models do not establish distinct evidence-backed fields/records for transaction type, relationship type, TIA role, contractual rights/territory/term, fee payer, remuneration basis, trigger, timing, expenses and conflicts of interest.
- A generic `BusinessCase.revenue_model` string is not evidence of a granted commission/agency right or an enforceable fee entitlement.
- Legal contract existence or a draft RFQ/offer does not itself establish TIA's rights in a transaction.

**Design implication (not yet approved schema)**
- Keep transaction type, relationship type, TIA role, rights and remuneration as separate linked concepts, each with its own source/evidence, validity period, status and approval history.
- Legal terms/rights remain D05-owned source records; TIA may hold scoped references and deal-specific commercial interpretation but must not duplicate the contract master.
- Financial scenarios may calculate proposed remuneration only as an explicitly unapproved scenario. No rate/right is auto-approved; payer, basis, trigger, timing, expenses and conflicts must be explicit.
- Principal Trading / Strategic Trading Hub remains future capability only and is not activated.

## 5. Requirement and architecture traceability

| Requirement / traceability | Source architecture / requirement | Current source-to-code disposition |
|---|---|---|
| TR-BASE-022 | Counterparty role and capability coverage | Partial: roles/profile exist; typed capability/coverage absent |
| TR-BASE-033 | Product/service taxonomy and specification | Partial: request/offer snapshots exist; canonical identity/taxonomy/revisions absent |
| TR-BASE-039 | Service-provider operational capability | Partial: broad logistics role only; operational capability profile absent |
| TR-BASE-041 | Transaction type, relationship type, TIA role and contractual rights | Not evidenced in inspected commercial models; legal/contract records are adjacent but not a substitute |
| TR-BASE-042 | Commission/referral/fixed-variable fee/profit-share scenarios | Not evidenced as structured TIA remuneration records; scenario and legal rights must remain distinct |
| TR-BASE-043 | Aggregated multi-buyer/multi-supplier arrangements | Not evidenced as an integrated opportunity-level multi-party arrangement |
| TR-BASE-044 | Entity identity, legal evidence, representatives, eligibility and agreement links | Partial: counterparty and Group legal reference models exist; linkage and full legal verification require further review |
| TR-BASE-045 | Contract analysis, obligations, term extraction and renewal | Group legal records exist; TIA integration and clause-analysis workflow not established by this review |
| AD-021/022 | Relationship, stakeholder and commercial operations | Reuse counterparty and commercial workflow boundaries; no duplicate stakeholder master |
| AD-023 | Product, service and portfolio management | Canonical Product/Service reference capability is absent in inspected TIA paths |
| AD-024/027/028 | Sourcing, logistics, trade and supply chain | Capability/service and logistics facts require typed evidence and source-owned operational observations |
| AD-030 | Legal affairs and contracts | D05 remains SoR/owner for legal entities, contracts, rights and obligations |
| AD-050 | Pricing, costing, margin and profitability | Reuse TIA analysis and D06 finance; estimates remain distinct from actuals/commitments |
| AD-053 | Demand planning and supply-demand | Capability-led intake and demand matching must link into existing Group opportunity process |
| AD-056/057 | Regulatory compliance, traceability and provenance | No guessed HS/regulatory conclusion; preserve source, version and chain of custody |
| AD-058/067 | External collaboration and strategic partnerships | Relationship/partner structures remain evidence-backed and agreement-governed |

## 6. Existing tests and coverage limits

| Test module | Existing coverage indicated by source inspection | Not proven by this review |
|---|---|---|
| `tests/test_tia_counterparties.py` | Counterparty profile validation, role and scope behavior, uniqueness/normalization | Typed capability model, capability evidence/freshness, multiple capabilities and capacity semantics |
| `tests/test_tia_discovery.py` | Request-led discovery, candidate source validation, deduplication, business scoping and migration behavior | Capability-only intake, no-request identity, market-gap hypotheses and D07 handoff |
| `tests/test_tia_counterparty_repository_migrations.py` | Counterparty repository schema/migration behavior | Future capability-profile schema and recovery |
| `tests/test_strategy_business_development_workflows.py` | D07 opportunity lifecycle, stage evidence, market sizing, three department reviews, Owner approval and revenue stages | TIA-to-D07 capability-led handoff and demand/capability/hybrid origin semantics |
| `tests/test_tia_evidence.py`, `tests/test_tia_verification.py` | Existing evidence and verification primitives | Field-level capability assessment/freshness and commercial-rights proof |
| `tests/test_tia_reporting.py`, `tests/test_tia_end_to_end.py` | Existing TIA report/end-to-end slices | Complete multi-product, multi-party capability-led commercial lifecycle |

No test execution is claimed in this review. It is a code/test inventory only; CI evidence must always be tied to the exact PR head SHA.

## 7. Open decisions and evidence gaps

1. **TIA-to-D07 linkage contract:** preserve D07 as canonical Group opportunity identity/lifecycle; specify how TIA-owned commercial requests/deal records reference it, including cardinality, lifecycle synchronization and projections. Do not implement a second Group opportunity identity.
2. **Product taxonomy governance:** taxonomy source/owner, version authority, alias approval and UOM reference authority are not specified by this review.
3. **Capability vocabulary:** capability/service categories and conditional attribute schemas require a bounded domain contract; do not treat the role enum as the taxonomy.
4. **Freshness:** field/source/decision-specific recheck rules are required. No universal TTL or numerical threshold is proposed.
5. **Classification and retention:** D05 policy review and domain-owner decisions remain open; the working matrix assigns no class, audience, transfer permission or retention duration.
6. **Legal and remuneration semantics:** D05-owned contract/right references and D06 financial scenario ownership need explicit field mapping; no rights or fee model is inferred.
7. **D07 schema compatibility:** capability-only origin must coexist with existing opportunity stage evidence, market sizing, department review and Owner approval semantics. Required fields cannot be populated with invented demand.
8. **Test and persistence design:** any later schema slice needs additive migrations, legacy-row preservation, rollback/recovery, exact-scope tests and cross-business isolation.
9. **W1/W7 sequencing:** no Group Intelligence cross-company runtime access before W1 contracts; no TIA commercial runtime integration before accepted W7.

## 8. Recommended execution order (design recommendation only)

1. Obtain/record the Owner/Business Data Owner resolution of the TIA-vs-D07 opportunity identity and SoR boundary.
2. Define a Product/Service reference contract using the already approved ownership assignments and AD-023/056/057; preserve request/offer snapshots.
3. Define typed Counterparty Capability and capability-claim/evidence contract under the existing Counterparty SoR; keep physical availability as dated source-owned observations.
4. Define capability-led signal intake and D07 handoff contract using one opportunity identity, explicit origin mode and hypotheses/unknowns.
5. Define separate transaction/relationship/TIA-role/rights/remuneration references and approval semantics with D05/D06.
6. Only after the existing W0–W7 gates allow implementation, deliver additive, independently testable slices with migrations, authorization, audit, recovery and full CI evidence.

## 9. Disposition

- This review is ready to serve as the source-to-code baseline for Issue #1053.
- It creates no new architecture ID, system, department, Agent, master register or phase.
- It does not amend Appendix A, the master specification, DEC-TIA-DATA-001/002, the classification matrix or Appendix B.
- It does not close W0, accept W1, authorize W2–W7, or move TIA runtime work ahead of W7.
- It changes no code, schema, API, permissions, providers, credentials, deployment, external communication, spending or commercial authority.
