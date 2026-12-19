# TIA WP-4 Opportunity Commercial Structure — Current Source-to-Contract Reconciliation

**Date:** 2026-12-16  
**Work item:** Issue #1053, WP-4  
**Status:** SOURCE-TO-CODE RECONCILIATION / DECISION PREPARATION — NOT AN APPROVED RUNTIME CONTRACT  
**Reviewed baseline:** `main` at `31f1f58f9bfdd84c83f4b7146bafd35f72be2264`  
**Inputs:** TIA Capability-Led Intake & Opportunity Commercial Structure proposal (2026-12-09); TIA Commercial Domain Source-to-Code Review (2026-12-09); TIA Commercial Domain Implementation Package Map (2026-12-09); TIA–D07 Opportunity Linkage proposal (2026-12-09); TIA Foundation Authorization and Transaction-Participant Contract (2026-12-11); WP-1 and WP-2 reconciliations (2026-12-16); current TIA commercial-analysis, D07 Strategy, Group Legal and Finance source.

## 1. Disposition

WP-4 should describe the commercial context of an existing canonical D07 opportunity and its TIA-side commercial work without creating a second Group opportunity, contract, legal-entity, counterparty or finance master.

The current source already provides several adjacent capabilities:

1. TIA Offer and CommercialAnalysis records preserve supplier quotation snapshots, explicit cost inputs, FX assumptions, landed-cost results, gross-margin estimates, analyst and Business scope.
2. D07 Strategy provides canonical Group opportunity identity/lifecycle, market-sizing assessments, BusinessCase forecasts and reviews, and evidence-backed revenue-stage records.
3. Group Legal provides scoped legal-entity, contract and compliance-obligation workflows, including independent review, Owner approval and human execution evidence.
4. Group Finance provides financial projections, invoice, tax, settlement and double-entry ledger records with their own approval and evidence boundaries.

However, the inspected source does not establish a unified, attributable WP-4 structure for opportunity-specific TransactionType, RelationshipType, TIARole, separately evidenced ContractualRight references and non-binding RemunerationScenario records. Existing adjacent fields must not be stretched to imply those semantics.

**Disposition:** prepare a field-level semantic and ownership contract only. Runtime records, persistence, API, migration, automated agreement interpretation, remuneration calculation/approval or finance posting remain blocked on TIA Data Owner, D05, D06, D07 and W1 decisions. This document is not authority to implement them.

## 2. Current-main source facts

| Source | Observed behavior | WP-4 implication |
|---|---|---|
| `src/tia/offers/models.py` — `Offer` / `OfferQualitySpec` | A scoped offer preserves request and counterparty IDs, source reference, quote time, price/currency, quantity range, Incoterm/version, delivery port, quality key/value/unit snapshots, source evidence IDs, validity, payment terms, lead time, open questions, version and status. | An offer is a supplier quotation snapshot. It is not a contract, TIA role, commission right, guaranteed capacity, stock record or payable amount. Preserve it unchanged. |
| `src/tia/analysis/landed_cost.py` | Explicit Decimal inputs calculate offer base price, additional costs, FX conversion, completeness, landed cost and optional gross margin. No FX, freight, duty, insurance, tax or Incoterm inclusion is inferred. Missing required costs produce INCOMPLETE results and no ranking. | Reuse this analysis for offer economics; do not duplicate its calculator or convert an estimate into a binding price/fee or actual margin. |
| `src/tia/analysis/records.py` and `service.py` | Immutable commercial-analysis records retain exact Business/request scope, offer input snapshots, cost components, assumptions/exclusions, analyst/time, results and ranking completeness. Service verifies each offer matches the stored snapshot and same request/Business. | Existing analysis is request/offer economics, not an opportunity-level remuneration entitlement or agreement record. Its source snapshots and exact-scope guard remain intact. |
| `src/group_operating_systems/strategy/models.py` — `OpportunityRecord` | Canonical Group opportunity identity, exact scope, required market/geography/problem/buyer/solution fields, source/evidence refs, forecast/currency, stage, review references, Owner approval and version. | WP-4 context must reference the canonical D07 opportunity, not mint another opportunity identity. |
| D07 `BusinessCase` | Contains opportunity/scope, a generic `revenue_model` string, forecast revenue, startup/operating costs, currency, assumptions/evidence, Finance/Legal/Operations review refs and reviewer identities, status and Owner approval. Reviewed state requires three distinct departmental reviewers; approved state requires Owner approval. | A generic revenue-model label and business-case forecast are not a structured fee payer/payee, calculation basis, trigger, contractual right or earned revenue. Do not reinterpret or overload them. |
| D07 `OpportunityRevenueEvidence` | Records a revenue stage (pipeline, contracted, invoiced, collected), amount/currency, source record and evidence references, actor/time and opportunity scope. | Preserve the distinction between forecast, contracted, invoiced and collected values. These records do not themselves define TIA's entitlement or a commission calculation. |
| `src/group_operating_systems/legal/models.py` — `LegalEntityRecord` / `ContractRecord` | Legal Entity has registry and verification evidence and Owner activation. Contract has legal-entity and counterparty refs, contract type/jurisdiction, source document, clause evidence, effective/expiry dates, value/currency, review/approval, human execution/signatory evidence and version. | D05 is the authoritative legal contract/right boundary. TIA should reference contract and clause evidence; it must not create a parallel contract record or infer enforceability from a draft or extracted clause. |
| Group Legal `LegalGovernanceApplicationService` | Contract creation requires an active legal entity and verified counterparty in exact scope/jurisdiction; review, Owner approval and execution are separate controlled transitions with audit. | A WP-4 relationship label, TIA role or remuneration scenario cannot bypass legal review, approval or authorized signatory controls. |
| Group Finance `InvoiceRecord`, `SettlementRecord`, `JournalEntry` | Invoices require scoped legal entity/counterparty, source document, line items, jurisdiction-specific tax evidence, independent Finance review, Owner approval and ledger journal before posting. Settlements and journals retain evidence and verification/approval references. | TIA must not create invoice, settlement, tax, journal or actual-revenue substitutes. Actual financial records remain in Finance SoR. |
| `src/group_operating_systems/finance/venture_financial_model.py` | Business-case-linked conservative/base/upside scenarios and sensitivities calculate revenue, variable/fixed costs, cash flow, funding need, payback and ROI from explicit assumptions/evidence; missing evidence is represented. | Reuse for financial projection where applicable. It is not a remuneration agreement, legal approval or accounting ledger. |
| `DEC-GROUP-004` | D07 owns Group opportunity pipeline/business-case synthesis; D06 validates costs, landed cost, margin, cash-flow and economic assumptions; D05 identifies legal constraints; relevant operating company owns its commercial execution. | Keep WP-4 roles and handoffs aligned to the approved Group ownership decision; no TIA self-authorization of legal/finance actions. |

These are source observations. They do not establish that every workflow is deployed, connected end-to-end, or accepted for production.

## 3. Required semantic separation

The 2026-12-09 proposal identifies five independent dimensions. They must not be collapsed into one opportunity status, relationship string or revenue-model field.

| Dimension | Meaning and minimum semantic boundary | Must not imply |
|---|---|---|
| `TransactionType` | The economic/operational transaction being contemplated (for example goods purchase/resale, sourcing service, logistics service, inspection service, referral or partnership). | Legal authority, agency, payment entitlement or approval. |
| `RelationshipType` | A directional relationship between two identified participants in this specific opportunity/agreement context, with supporting source/approval and validity. | Agency, exclusivity, authority to bind, ownership, control or joint liability. |
| `TIARole` | The activity TIA is actually permitted to perform, the party represented/served, and exact activity/scope. | Role inferred from a request, supplier-buyer relationship, offer, expected revenue or model suggestion. |
| `ContractualRight` | A claim/reference to a D05-owned agreement/right with holder, grantor, opportunity/participants, activity, territory, term, restrictions, source/version, legal review and approval references/status. | Enforceability or permission to act before the authorized D05 workflow establishes it. |
| `RemunerationScenario` | A non-binding financial scenario with payer/payee references, basis/formula, calculation base, rate/amount/currency where sourced or proposed, trigger, timing, expenses, exclusions, assumptions, validity, conflict review and Finance/Legal review state. | Earned/payable fee, default rate, invoice, accounting actual, collection or contractual entitlement. |

The vocabulary and taxonomy owners for TransactionType, RelationshipType and TIARole remain OPEN. Candidate examples in the proposal are not approved enumerations.

## 4. Contractual-right and legal boundary

A WP-4 right reference should be linked to the authoritative D05 ContractRecord and relevant source/clause evidence; the exact reference type and mapping require D05 approval. The conceptual right states in the proposal — CLAIMED, UNDER_REVIEW, APPROVED_FOR_SCOPE, EXPIRED, TERMINATED, DISPUTED and REJECTED — must not be implemented as a competing legal-contract lifecycle.

The following remain distinct:

- a supplier or buyer profile and a verified legal entity;
- a sourced relationship claim and a legally authorized representative;
- a draft contract, reviewed contract, Owner-approved contract and executed contract;
- a contractual clause reference and a legal interpretation of that clause;
- an asserted TIA role and an approved contractual right;
- a right to introduce or provide information and authority to negotiate, represent, bind or sign.

The D05 contract workflow's exact-scope, jurisdiction, reviewer, approval and human-signature evidence remains authoritative. AI extraction or summarization may support review only under an approved process; it cannot establish legal meaning or enforceability. D05 must decide which right categories are represented by contract references, separate approvals or other existing legal records. No duplicate contract/rights master is proposed.

## 5. Remuneration and finance boundary

A remuneration scenario may compare hypothetical alternatives, but it must retain its non-binding status until D06 and D05 have accepted the relevant financial/legal conditions and the authorized agreement process establishes the right.

Minimum semantic distinctions:

1. **Payer vs payee:** exact participant references; neither is inferred from supplier/buyer roles.
2. **Basis vs calculation base:** commission/referral/fixed/variable service/revenue-share/profit-share basis is distinct from gross/net revenue, collected amount, units, milestones or hours used in a formula.
3. **Proposed rate vs agreed rate:** a modelled percentage or amount is an assumption until sourced and approved.
4. **Trigger vs earning condition vs due date:** introduction, signed agreement, shipment, invoice, receipt or collection are not interchangeable; the approved agreement controls.
5. **Scenario vs actual:** projected or earned estimates do not become invoices, collections or posted revenue.
6. **Expenses/tax/exclusions:** unknowns remain unknown; no tax, withholding, accounting or legal treatment is inferred.
7. **Conflict/disclosure:** participant interests, dual representation and disclosure requirements need attributable review; no silent default.
8. **Multi-party allocation:** retain each payer/payee, participant, basis, share, quantity, unit, period, terms and approval separately.

The current TIA landed-cost/margin calculator and Group venture financial model are reusable analysis tools for their existing purposes. Neither may be silently extended into an entitlement calculator. D06 must approve remuneration vocabulary, formula conventions, rounding, currency/FX, timing, payer/payee treatment, expense/tax treatment, conflict review and the Finance handoff. D05 must approve the legal-right/agreement basis where applicable.

Actual revenue, invoices, settlements, taxes and journals remain in their authoritative Finance workflows. Any WP-4 scenario may hold a stable reference to a Finance record after it exists; it must not create or mutate that record.

## 6. Multi-party and aggregation rules

For multi-buyer, multi-supplier, introducer, agent, service-provider, subcontractor, consortium or hybrid arrangements:

- preserve each participant identity and exact Group/Company/Business scope;
- preserve directional relationship, represented/served party, activity, territory and validity separately;
- retain each participant's demand quantity, offered quantity, capability capacity, observed stock and committed quantity as different measures;
- retain price, currency, unit, grade, period, Incoterm, delivery point, terms, assumptions and approvals per participant;
- show allocated, unallocated and shortfall quantities explicitly;
- do not aggregate incomparable units, periods, sites, grades, specifications, currencies or delivery terms;
- do not infer exclusivity, joint liability, partnership, agency, authority or ownership from aggregation;
- require the applicable D05/D06/Operations reviews and Owner approval before any binding arrangement or action.

The current WP-1/2 reconciliations are dependencies, not approved runtime schemas. WP-4 must reference Product/Service and CounterpartyProfile/capability claims only under their subsequently approved contracts; it must not create duplicate product or participant identities.

## 7. Ownership and system-of-record map

| Concern | Accountable owner | WP-4 boundary |
|---|---|---|
| TIA workflow meaning and deal-context use | EMP-001 temporary TIA commercial Data Owner; D01 workflow stewardship | Define TIA's non-binding commercial context only within approved authority. |
| Canonical Group opportunity identity and lifecycle | D07 | Reference the canonical D07 opportunity; no second Group opportunity. |
| Contractual rights, legal entities, contract interpretation and approval | D05 | Reference authoritative legal records; no TIA contract/rights master or legal determination. |
| Remuneration conventions, financial interpretation and actuals | D06 | Scenario/reference only; actuals remain Finance records. |
| Source and evidence appraisal | D03 and existing TIA evidence/verification services | Preserve provenance and claim/review state; no source claim promoted to legal fact. |
| Product/service and counterparty references | TIA Data Owner under WP-1/WP-2 decisions; D03 appraisal; D02 custody | Consume only approved reference/capability contracts. |
| Access, persistence, audit, migration and recovery | D02 under accepted W1 contracts | No new API, permission, store or cross-scope read by this document. |
| Cross-company Group Intelligence purpose | DEC-GROUP-004 dedicated principal only, after W1 | Analytical read does not grant mutation, external communication, contracting or spend authority. |

## 8. Dependencies and open decisions before runtime

| Decision / dependency | Authority | Status |
|---|---|---|
| TransactionType controlled vocabulary and taxonomy steward | TIA Data Owner with D07/D05/D06 consultation | OPEN |
| RelationshipType directional vocabulary, identity references and evidence standard | TIA Data Owner; D05 for legal effect | OPEN |
| TIARole vocabulary, represented/served party, permitted activity and exclusions | TIA Data Owner; D05; D01 | OPEN |
| Agency/brokerage/intermediation and principal-trading exclusions/approval path | Owner authority and D05; principal trading remains separately gated/out of scope | OPEN / NOT AUTHORIZED |
| ContractualRight reference shape, D05 SoR mapping, clause evidence and legal review state | D05 | OPEN |
| Remuneration basis/formula/calculation conventions, payer/payee, trigger, timing, expenses, tax treatment and conflict review | D06 with D05 where legal terms apply | OPEN |
| Multi-party allocation, incompatible-unit treatment and approval matrix | TIA Data Owner; D05/D06/Operations; Owner for binding arrangements | OPEN |
| TIA commercial case ↔ D07 opportunity cardinality and lifecycle projection | TIA Data Owner and D07; existing linkage proposal | OPEN / BLOCKED |
| WP-1 Product/Service reference contracts | TIA Data Owner and named taxonomy authority | OPEN |
| WP-2 participant capability contracts | TIA Data Owner; D03/D02; D05 for legal applicability | OPEN |
| Classification, permitted purpose, retention, exact-scope authorization, audit and recovery | Relevant Data Owners, D02, D05 | BLOCKED by W1 |
| Runtime sequencing | Existing W0–W7 and TIA-after-W7 sequence | BLOCKED; W0 active, W1 open, W2–W7 not accepted |

This reconciliation does not choose a vocabulary, formula, rate, right, SoR, cardinality or approval authority where the source leaves it open.

## 9. Batch acceptance scenarios for a future authorized implementation

These are grouped acceptance requirements for a future implementation batch, not claims that new code or tests exist:

1. TransactionType, RelationshipType and TIARole are stored/referenced independently; missing or unknown values remain explicit.
2. A supplier-buyer relationship never creates a TIA agency, brokerage, exclusivity or commission right.
3. TIARole requires a represented/served party and permitted activity/scope; no role is inferred from request, offer or revenue scenario.
4. A ContractualRight without a D05-approved authoritative reference remains CLAIMED/UNDER_REVIEW and cannot authorize action.
5. Expired, terminated, disputed, rejected or out-of-scope rights cannot be used as active authority.
6. A draft/reviewed contract is not treated as executed; execution requires the existing D05 human signatory evidence and approval.
7. A hypothetical/proposed remuneration scenario cannot be marked earned, invoiced or collected without the approved agreement and Finance evidence.
8. Payer/payee, basis, calculation base, trigger, due timing, currency, expenses, exclusions and conflicts remain explicit and independently reviewable.
9. TIA landed-cost/margin analysis remains a non-binding estimate with immutable offer snapshots, explicit FX/cost assumptions and incomplete-state behavior.
10. D07 forecast, BusinessCase and pipeline revenue remain distinct from contracted, invoiced and collected Finance records.
11. No TIA WP-4 write can create or mutate invoices, settlements, tax rules, journals or ledger actuals.
12. Multi-party participants retain distinct identities, scopes, roles, quantities, units, terms, allocations and approvals; incomparable quantities are never summed.
13. Cross-Business/Company reads and projections require the exact accepted W1 purpose/scope authorization and attributable audit.
14. D07/TIA link state does not mutate either system's canonical lifecycle or Owner approval.
15. No external message, RFQ, offer dispatch, signature, purchase, spend, payment, contracting or commitment occurs from an analysis or scenario.
16. Migration, audit failure, idempotency, concurrency, retry, restart, correction, expiry and recovery meet the subsequently approved W1 contracts.

## 10. Validation and scope statement

This reconciliation is documentation-only. It adds no runtime model, repository, service, API, migration, UI, permission, contract/right record, remuneration calculator, Finance posting, D05/D06 workflow, external provider, outreach or production behavior.

Existing tests inspected as future acceptance foundations include:
- `tests/test_tia_commercial_analysis_records.py` — immutable offer snapshots, explicit landed-cost inputs, incomplete ranking and exact Business scope.
- `tests/test_strategy_business_development_workflows.py` — D07 opportunity lifecycle, market sizing, three distinct department reviews, Owner approval and revenue-stage evidence.
- `tests/test_venture_financial_model.py` — explicit scenario inputs, sensitivity, evidence gaps and financial projections.
- Group Legal and Finance workflow tests for contract approval/execution, invoices, tax, settlements and ledger posting.

**No new WP-4 test suite was executed for this documentation change.** The above tests were inspected, not claimed as newly run. Any future runtime change must be delivered as a coherent batch with cross-domain contract, exact-scope, audit, migration/recovery and negative-authorization acceptance, not as isolated field additions.

W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; TIA commercial runtime remains sequenced after accepted W7. CI success for this documentation-only batch does not change those statuses.

## 11. Recommended next step

Obtain the named D05/D06/TIA Data Owner/D07 decisions and resolve the WP-3-to-D07 linkage dependency before runtime design. Once those decisions and W1 contracts are accepted, implement WP-3/WP-4 integrations as one coherent commercial-context batch with one consolidated acceptance suite. Do not infer agency, brokerage, contractual rights, commission entitlement, tax treatment, payable fees or actual revenue.


## 12. Delegated WP-4 decision outcomes — 2026-12-19

The routine conceptual decisions prepared by this reconciliation are now recorded under the Owner's DEC-AUTH-004 interim role-substitution direction:
- `DEC-TIA-WP4-SEMANTICS-001`: D07 canonical opportunity boundary; two-axis TransactionType; directional RelationshipType; operational, non-authorizing TIARole.
- `DEC-TIA-WP4-RIGHTS-001`: D05 ContractRecord remains authoritative; TIA may only reference it through a future approved integration; no inferred agency/brokerage/exclusivity/authority or duplicate rights lifecycle.
- `DEC-TIA-WP4-REMUNERATION-001`: non-binding scenario only; no default rates, fee entitlement, tax treatment, payable, invoice or Finance actual.
- `DEC-TIA-WP4-CONFLICT-ALLOCATION-001`: explicit conflict disclosure/review, no assumed dual representation, participant-level allocation and comparability-only aggregation.

These are assistant interim decision-surrogate records, not independent departmental approvals or professional legal/accounting opinions. No runtime schema, repository, API, calculator, D05/D06 write, external action or production behavior is authorized. W1/#521 and TIA-after-W7 sequencing remain unchanged.


## 13. WP-4 pure domain implementation and validation — 2026-12-19

The conceptual decisions are now represented by a pure non-persistent domain slice under `DEC-TIA-WP4-DOMAIN-IMPLEMENTATION-001`. It preserves independent TransactionStructure and SupplyCommitmentPattern, participant-scoped directional relationships, operational/non-authorizing TIARole assertions, opaque D05 contract references, non-binding remuneration scenarios, factual conflict disclosures and source-level participant allocations.

The model does not calculate fees, infer rights, establish legal clearance, create D05/D06/D07 records or aggregate participant quantities. TIA Operational Acceptance run 50402698274 passed (82 passed, 1 warning) at code head `c05cf14f5830c6a033d7968448ac1cd64020a70d`. This is not integrated WP-4 package acceptance; W1 and the W0–W7/TIA-after-W7 sequence remain unchanged.


## 14. Activity-ledger result — 2026-12-19

Project Activity Ledger run `50402698269` initially encountered a transient GitHub HTTP 500 after a branch-conflict retry; the failed job was rerun and completed SUCCESS. This is repository event logging only and does not alter WP-4 acceptance or W1/production gates.
