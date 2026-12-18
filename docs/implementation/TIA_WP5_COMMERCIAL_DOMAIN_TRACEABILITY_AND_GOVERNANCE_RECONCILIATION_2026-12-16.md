# TIA WP-5 Commercial Domain Traceability & Governance — Current Reconciliation

**Date:** 2026-12-16  
**Work item:** Issue #1053, WP-5  
**Status:** TRACEABILITY / GOVERNANCE RECONCILIATION — DOCUMENTATION ONLY; NOT A FIELD-LEVEL POLICY OR RUNTIME ACCEPTANCE  
**Reviewed baseline:** `main` at `50a30b2b4ae7faf1ea04d6c4516fa7025eb6879b`  
**Inputs:** TIA Commercial Domain Implementation Package Map (2026-12-09); TIA Commercial Domain Source-to-Code Review (2026-12-09); TIA Data Domain Ownership Register / DEC-TIA-DATA-002 (2026-12-07); TIA Data Classification Working Matrix (2026-12-07); Requirements Traceability Matrix; WP-1 Product/Service reconciliation; WP-2 Counterparty Capability audit; WP-3 Capability-Led Intake reconciliation; WP-4 Commercial Structure reconciliation; current TIA, D07, D05 and D06 source/tests.

## 1. Purpose and disposition

WP-5 is the cross-package control that makes every future commercial-domain field and state transition traceable to its business requirement, accountable owner, System of Record (SoR), source/evidence, scope, classification/handling decision, authorization, audit event, persistence lifecycle and acceptance test.

The current source and governance artifacts support a traceability baseline, but they do **not** support production field-level classification, retention, access or transfer decisions. The TIA Data Classification Working Matrix explicitly remains a working draft with no approved TIA-wide classifications; every record-family classification cell is UNASSESSED. DEC-TIA-DATA-002 establishes temporary domain accountability, but it does not grant runtime permission or close W1.

**Disposition:** this document consolidates current record-family and requirement traceability, identifies missing field-level controls and assigns their decision owners. It does not create new runtime models, APIs, migrations, permissions, classification labels, retention periods or audit behavior. A complete executable WP-5 acceptance cannot be claimed until the named policy and W1 contracts are accepted and each persisted field/transition is represented in the approved data catalogue and test evidence.

## 2. Governing requirements and authority

Relevant requirements in `docs/requirements/TRACEABILITY_MATRIX.md` include:

| Requirement | Relevance to WP-1–WP-5 |
|---|---|
| TR-BASE-012 | Commercial facts must retain evidence provenance, collection time, verification state and confidence. |
| TR-BASE-014 | Binding financial/commercial/legal actions and outreach require explicit approval; negative tests must block unauthorized actions. |
| TR-BASE-016 | Test evidence must be retained; no phase advancement without acceptance. |
| TR-BASE-022 | Counterparty roles, capabilities, geography and relationships are evidence-backed. |
| TR-BASE-023 | TIA role, transaction type, relationship type, commercial rights and revenue model remain separately represented per opportunity/agreement. |
| TR-BASE-024 | Aggregation, recurring relationships and multi-party arrangements remain extensible without activating Principal Trading. |
| TR-BASE-026 | Legal/contract analysis stays within existing workflows with human/legal review; no standalone contract agent. |
| TR-BASE-033–036 | Intake/discovery lifecycle, layered research, source evidence and uncertainty are traceable. |
| TR-BASE-038–040 | Offer comparison, service-provider capability and geographic intelligence preserve missing values, evidence and assumptions. |
| TR-BASE-041–043 | Independent commercial dimensions, remuneration scenarios and participant-level aggregation are required without automatic entitlement/commitment. |
| TR-BASE-044–045 | Legal entity, legal evidence, representatives, contract analysis and obligations remain D05-governed. |
| TR-BASE-046 | Product/service classification must not collapse materially different grades, forms or intended uses. |

Authority boundaries:
- EMP-001 remains the Owner-approved temporary TIA commercial Data Owner under DEC-TIA-DATA-002.
- D01 stewards workflow completeness and lifecycle; D03 appraises source quality and evidence provenance.
- D05 owns classification/privacy/retention policy, legal interpretation, legal-entity/contract/right records and legal review.
- D06 owns financial interpretation, remuneration conventions and Finance records/actuals.
- D07 owns canonical Group opportunity identity and lifecycle under DEC-GROUP-004.
- D02 is technical Data Custodian and owns technical schema/storage/access/audit/recovery controls under accepted contracts.
- D04 stewards published knowledge derivatives only; its scoped knowledge taxonomy is not a universal TIA data classification scheme.

These are accountability assignments, not automatic access grants or authority to perform reserved actions.

## 3. Record-family traceability baseline

The following table maps current source records and proposed WP semantics to their existing ownership and requirements. It is a bounded source inventory, not a claim that every record is deployed or production-accepted.

| Record family / source | Requirement mapping | Data Owner / Steward | SoR and reuse boundary | Evidence and lifecycle |
|---|---|---|---|---|
| TradeRequest / ProductRequirements | TR-BASE-033, 034, 046, 047 | EMP-001 / D01; D03 source appraisal | TIA request record; preserve original buyer requirement snapshot. Product identity/specification references remain optional until WP-1 decisions. | Buyer-origin source evidence; exact Group/Business scope; request lifecycle and immutable historical snapshot. |
| ProductServiceIdentity / Classification / Alias / SpecificationRevision (WP-1 proposal) | TR-BASE-012, 022, 046 | EMP-001 / D03; D05 for regulatory/legal interpretation | Candidate TIA reference capability vs Group taxonomy remains undecided. These are conceptual WP-1 responsibilities, not confirmed runtime records. | Source-backed attributes, taxonomy issuer/version, evidence and assessment; classification UNKNOWN until authority is approved. |
| CounterpartyProfile / CounterpartyRole | TR-BASE-022, 036, 039, 044 | EMP-001 / D03; D05 for legal applicability | Existing TIA counterparty identity record; do not create another identity master. | Exact scope, external source references and profile status; role is not capability or legal authority. |
| Counterparty capability assertions (WP-2 proposal) | TR-BASE-022, 036, 039 | EMP-001 / D03; D05 for legal applicability | Candidate scoped claims attached to CounterpartyProfile; no approved runtime capability schema yet. | Claim/dimension-specific evidence, assessment, freshness and conflicts; capacity, availability, stock and offer quantity remain distinct. |
| EvidenceItem / ClaimAssessment / VerificationCheck | TR-BASE-012, 036, 044 | Originating domain owner / D03; D05/D06 specialist interpretations | Existing TIA evidence/verification primitives and approved integration boundaries; no parallel evidence store. | Source, collection/observation time, claim, scope, assessment/reviewer and conflict state. |
| DiscoveryCandidate / layered research plan | TR-BASE-033–036 | EMP-001 / D01; D03 source appraisal | DiscoveryCandidate remains request-bound; PR #1598 planner is non-persistent. Neither is a general capability-led signal store. | Candidate retains request/scope/source; planner tasks remain DRAFT, non-executable and source-free. |
| Capability-led intake signal (WP-3 conceptual) | TR-BASE-012, 022, 023, 033, 036, 040 | EMP-001 / D01; D03 evidence appraisal | Aggregate vs extension and TIA SoR remain OPEN; D07 remains canonical Group opportunity identity/lifecycle. | Original origin, source wording, facts/claims/inferences/unknowns, exact scope, review state and optional approved D07 link. No synthetic buyer/demand. |
| Offer / OfferQualitySpec | TR-BASE-014, 038, 043 | EMP-001 / D06 price/currency interpretation | Existing TIA offer snapshot linked to request/counterparty/source; supplier remains originator of quoted terms. | Source quote, time, price/currency, quantity, Incoterm, quality snapshot, validity, evidence and version. Not a contract or capacity guarantee. |
| CommercialAnalysisRecord / LandedCostScenario | TR-BASE-012, 014, 038 | D06 / D06 | Existing TIA analysis output; actual finance records remain in Finance SoR. | Immutable offer/cost/FX snapshots, assumptions/exclusions, analyst/time, incomplete state and exact Business scope. |
| TransactionType / RelationshipType / TIARole (WP-4 conceptual) | TR-BASE-023, 041, 043 | EMP-001 / D01; D05 legal semantics; D06 financial implications | No approved runtime vocabulary or record established; must attach to canonical D07 opportunity and participant/agreement context without new opportunity master. | Directional participant references, exact scope, source/approval, validity and separate role semantics. |
| ContractualRight reference (WP-4 conceptual) | TR-BASE-014, 026, 044, 045 | D05 / D05 | D05 Legal ContractRecord and clause evidence are authoritative; TIA may hold only an approved reference/projection. | Contract/version/clause, parties, activity, territory, term, review/approval and execution state; no AI enforceability conclusion. |
| RemunerationScenario (WP-4 conceptual) | TR-BASE-014, 023, 042, 043 | D06 / D06; D05 for legal terms | Non-binding TIA/D07 scenario/reference only after approved contract; Finance owns actuals. | Payer/payee, basis, formula, trigger, timing, assumptions, expenses, conflict and review state. Never invoice/ledger actual. |
| D07 OpportunityRecord / MarketSizingAssessment / BusinessCase | TR-BASE-023, 025, 033, 040, 041 | D07 / D07; D03/D06/D05 specialist reviews | Canonical Group opportunity and lifecycle; no TIA duplicate. | Sources/evidence, market sizing assumptions, three departmental reviews, Owner approval and version. |
| OpportunityRevenueEvidence / Finance invoice, settlement, tax and ledger | TR-BASE-014, 023, 025, 042 | D06 / D06 | D07 records opportunity revenue stages; Finance records actual invoice/settlement/tax/journal. Do not conflate forecast, contracted, invoiced and collected. | Source/evidence, actor/time, approvals, tax/legal entity/jurisdiction and posted ledger evidence. |
| D05 LegalEntityRecord / ContractRecord / ComplianceObligation | TR-BASE-026, 044, 045 | D05 / D05; D04 records lifecycle consultation | Existing Group Legal SoR; no TIA contract/legal-entity master. | Official registry, clause evidence, reviewer, Owner approval, authorized signatory and execution/version history. |
| Third-party stock/availability observations | TR-BASE-012, 022, 039, 043 | EMP-001 / D01; D03 verification | No dedicated implementation established in the inspected TIA source inventory; external holder remains authoritative for stock. | Owner/custodian, site, quantity/UOM, as-of time, evidence, observation authority and conflict/freshness. No allocation or title inferred. |

## 4. Required field-level traceability contract

For every future persisted field and every state transition, the approved data catalogue must contain at least the following attributes. A field-level row is not complete if any policy/authority field is guessed or copied from a generic default.

| Traceability attribute | Required decision/evidence | Accountable authority |
|---|---|---|
| Stable field/transition ID and version | Immutable identifier; schema/version mapping; supersession history | D02 with relevant Data Owner |
| Business meaning and allowed values | Definition, null/unknown semantics, units, controlled vocabulary and validation | Relevant Data Owner; specialist steward |
| Source requirement and architecture mapping | TR/AD/decision reference and source section | Data Owner / architecture owner |
| Domain ownership and stewardship | Data Owner, Data Steward, Custodian and escalation path | DEC-TIA-DATA-002 roles; relevant owner |
| System of Record and authority | Canonical record authority; external originator vs internal observation; reference/projection semantics | Relevant Data Owner; D07/D05/D06 where applicable |
| Exact scope | Group, Company and Business binding; permitted cross-scope purpose if any | Data Owner; D02 enforcement; W1 authority |
| Classification and purpose | Approved field-level class, rationale, policy version, purpose and prohibited uses | D05 policy owner + relevant Data Owner |
| Audience and transfer | Allowed roles/recipients, jurisdictions, provider/subprocessor and onward disclosure basis | D05 + Data Owner; D02 enforcement |
| Evidence and verification | Source reference, collected/as-of time, method, claim, reviewer, assessment/conflict/freshness | D03/source owner; specialist owner for interpretation |
| Retention and legal hold | Trigger, period, archival, hold, supersession and destruction authority | D05 + record Data Owner |
| Exact permission/action | Named permission, action, resource/scope and negative authorization behavior | D02 under W1; Data Owner approval |
| Audit event | Actor/principal, purpose, target record/scope, action, before/after version, outcome, correlation and append/readback behavior | D02 / authoritative Foundation audit owner |
| Persistence/migration | SoR storage, uniqueness, concurrency, idempotency, transaction owner, backup/restore and backfill rules | D02 + Data Owner |
| Rollback/recovery | Reversible migration or compensating procedure, evidence preservation, unknown outcomes and reconciliation | D02 under accepted recovery contract |
| Acceptance test ID and evidence | Positive/negative, exact-scope, cross-Business, audit failure, lifecycle, migration/recovery and regression tests | D02 + Data Owner + relevant specialist |

## 5. Classification, retention and access status

The current TIA Data Classification Working Matrix explicitly states:
- no TIA-wide classification levels or field-level assignments are approved;
- every classification cell remains UNASSESSED — D05 POLICY REVIEW REQUIRED;
- D04's Public/Internal/Confidential/Restricted taxonomy is scoped to D04 knowledge and is not a universal TIA classification scheme;
- audience, permitted use, transfer, retention/legal hold, freshness and technical enforcement remain OPEN.

Accordingly, WP-1–WP-4 records and conceptual fields must remain **UNASSESSED** for TIA-wide classification until D05 and the relevant Data Owner make a documented field-level decision. Do not substitute a convenient label, inherit a neighbouring record's classification, infer that public source content makes derived notes public, or infer permission from a scope field.

No retention duration, legal-hold trigger, source freshness threshold, external-transfer permission, provider/subprocessor permission, cross-Business read permission or export right is assigned by this document.

## 6. Authorization, audit and persistence dependencies

DEC-GROUP-004 establishes a dedicated, purpose-bound Group Intelligence principal as the only central cross-company analytical exception, and explicitly withholds mutation, external communication, RFQ, offer issuance, spending, contracting and binding commitments. It does not override W1 or authorize production access.

W1 remains the technical prerequisite for:
- dedicated identity and exact-purpose/scope authorization;
- source/evidence retrieval contracts and service-boundary enforcement;
- durable attributable audit append/acknowledgement/readback and failure-safe behavior;
- transaction, persistence, backup/restore, recovery and idempotency semantics.

For future WP-1–WP-4 runtime:
1. TIA ordinary business reads/writes remain confined to their authorized Group/Company/Business scope.
2. A D07 link does not grant access to the linked record or its evidence.
3. A projection must identify source record/version and observation time, remain non-authoritative, and be authorized independently.
4. Every state transition must identify actor, action, reason/evidence, time, previous/new version and exact scope.
5. Audit append failure must not be reported as a successful governed mutation; UNKNOWN outcomes require the accepted readback/reconciliation protocol.
6. TIA commercial analysis must not mutate source Offer, D03 evidence, D07 lifecycle, D05 contract, D06 Finance or source inventory records.
7. No provider invocation, external transfer, outreach, RFQ, offer dispatch, signature, purchase, spend or payment is authorized by read/analysis permissions.

No permission IDs, API contracts, audit event names or production transaction participants are invented here.

## 7. Cross-package batch acceptance plan

The package map requires end-to-end acceptance after WP-1 through WP-4 contracts stabilize. The appropriate future test unit is one integrated commercial-domain batch, not separate field-by-field test cycles.

| Test group | Combined scenarios | Existing test foundations inspected |
|---|---|---|
| Product and request compatibility | Optional Product/Service references; legacy request/offer snapshots unchanged; taxonomy unknown; aliases/spec revisions and multi-product requests | Existing request/offer model tests; WP-1 scenarios PS-001–PS-018 |
| Counterparty and capability evidence | Existing identity reused; role ≠ capability; claim evidence/freshness/conflicts; capacity/availability/stock/offer distinctions | `tests/test_tia_counterparties.py`, `tests/test_tia_evidence.py`, `tests/test_tia_verification.py`; WP-2 scenarios CAP-001–CAP-024 |
| Intake and D07 boundary | Demand/capability/hybrid provenance; no synthetic buyer/request; duplicate and conflict handling; explicit approved D07 handoff; no unauthorized stage mutation | `tests/test_strategy_business_development_workflows.py`, TIA discovery/evidence tests; WP-3 acceptance scenarios |
| Commercial context and rights | Independent transaction/relationship/TIA role; D05 contract reference and execution; hypothetical remuneration vs approved right; no automatic fee/agency | Group Legal workflow tests, D07 Strategy tests and TIA offer/analysis tests; WP-4 acceptance scenarios |
| Multi-party and finance | Participant-specific scopes/quantities/units/terms/allocations; incompatible units not summed; D07 forecast vs Finance invoice/settlement/ledger actual | `tests/test_venture_financial_model.py`, Group Finance invoice/ledger/tax tests, D07 revenue-stage tests |
| Security and governance | Exact-scope allow/deny, cross-Business denial, purpose-bound Group Intelligence access, audit failure, idempotency, retention/hold and export denial | W1 Foundation authorization/audit tests and persistence/recovery tests |
| Migration and operational recovery | Backup/restore, legacy-row preservation, optimistic concurrency, duplicate/retry, crash/restart, rollback and UNKNOWN reconciliation | Existing W1 migration, repository and backup/restore regression suites |

These test foundations were inspected; this WP-5 document did not execute them as a new batch and does not claim their current run status. Before a future runtime PR, the batch must name exact test IDs and prove that the test suite exercises the approved field catalogue and contracts, rather than merely passing broad existing tests.

## 8. Open decisions and required outputs

| Required output | Accountable owner | Status |
|---|---|---|
| Actual current schema/field inventory and mapping to stable dataset IDs | D02 with Data Owners | OPEN |
| Approved field-level TIA classification and handling policy | D05 with each Data Owner | OPEN |
| Audience, permitted purpose, external transfer and provider/subprocessor matrix | D05 + Data Owner; D02 enforcement | OPEN |
| Retention, legal hold, archival and destruction schedule | D05 + record Data Owner | OPEN |
| Product taxonomy, identifier namespaces, UOM and version/alias authority | EMP-001 temporary TIA Data Owner; named taxonomy steward to be confirmed | OPEN |
| Counterparty capability vocabulary, category schemas, freshness and verification rules | EMP-001; D03; D05 where legal applicability | OPEN |
| WP-3 signal aggregate/SoR, classification, retention and D07 capability-led representation/link | EMP-001; D07 owner/steward; D02/W1 | OPEN / BLOCKED |
| WP-4 transaction/relationship/TIA-role vocabularies and multi-party allocation | EMP-001; D01; D05/D06/Owner as applicable | OPEN |
| ContractualRight reference and legal approval mapping | D05 | OPEN |
| Remuneration conventions, conflict review and Finance reference/handoff | D06 with D05 where legal terms apply | OPEN |
| Exact W1 permission, audit, persistence and recovery contracts | D02 and relevant owners | BLOCKED by W1 |
| End-to-end acceptance test catalogue and evidence register | D02 + Data Owners + D01/D03/D05/D06/D07 | OPEN |

## 9. Scope and phase status

This is a documentation-only reconciliation. It does not:
- assign a classification or retention period;
- create or alter runtime fields, models, repositories, services, APIs, permissions or migrations;
- authorize cross-company access, source transfer, provider use or external outreach;
- establish a legal right, financial entitlement, tax treatment or actual revenue;
- change D03/D07/D05/D06 source-of-record authority;
- close any W0–W7 gate or claim production readiness.

Current gate status remains: W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED; TIA commercial runtime remains sequenced after accepted W7. CI success for this documentation batch is not a gate acceptance.

## 10. Recommended next step

Use this reconciliation as the basis for a bounded owner decision packet and D02 field inventory. Once field-level classification, retention, D07 linkage, D05/D06 contracts and W1 access/audit/persistence contracts are accepted, implement WP-1 through WP-4 integration as one coherent runtime batch with the consolidated cross-package acceptance suite described above.


## 11. WP-4 delegated decision reconciliation — 2026-12-19

WP-4's routine conceptual decisions are recorded in:
- `DEC-TIA-WP4-SEMANTICS-001` — transaction structure and supply/commitment pattern remain separate; RelationshipType is directional/contextual; TIARole is operational and non-authorizing.
- `DEC-TIA-WP4-RIGHTS-001` — D05 remains the authoritative legal contract/right SoR; TIA stores references only under future approved integration.
- `DEC-TIA-WP4-REMUNERATION-001` — remuneration remains a non-binding scenario; no rates, fee entitlement, tax treatment or Finance actual is inferred.
- `DEC-TIA-WP4-CONFLICT-ALLOCATION-001` — conflict disclosure/review is explicit, dual representation is not assumed, and participant-level allocation is preserved.

These are interim assistant decision-surrogate records under DEC-AUTH-004, not separate D05/D06/D07 human approvals or independent assurance. They do not approve field-level classification/retention, legal basis, Finance posting, runtime permissions or W1 controls. No WP-4 runtime implementation or production acceptance is claimed.


## 12. WP-4 pure domain implementation evidence — 2026-12-19

The WP-4 non-persistent implementation is recorded in `DEC-TIA-WP4-DOMAIN-IMPLEMENTATION-001` and the commercial-context domain package. It covers independent transaction axes, directional sourced participant relationships, descriptive TIARole, D05 contract references, non-binding remuneration scenarios, factual conflict disclosures and participant-level allocations. It does not create legal/Finance actuals or a second D07 opportunity master.

TIA Operational Acceptance run 50402698274 completed SUCCESS (82 passed, 1 warning) at code head `c05cf14f5830c6a033d7968448ac1cd64020a70d`. The Project Activity Ledger run experienced a transient GitHub HTTP 500 after a branch conflict retry; a failed-job retry was queued. These tests do not accept runtime persistence, field-level policy, legal/tax interpretation, Finance posting, W1 or production.


## 13. Activity-ledger result — 2026-12-19

The Project Activity Ledger run `50402698269` completed SUCCESS after a retry of a transient GitHub HTTP 500/branch-conflict failure. No package acceptance status is changed by this repository event-log result.
