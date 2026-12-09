# TIA Capability-Led Intake & Opportunity Commercial Structure — Design Proposal

**Date:** 2026-12-09  
**Related work:** Issue #1053; PRs #1194, #1196, #1197, #1198  
**Status:** DESIGN PROPOSAL — NOT AN APPROVED RUNTIME CONTRACT  
**Baseline:** `main` at `acb925a2de5f0270c9c67f533ec4487d2f32d0a5`

## 1. Purpose and scope

Complete the next two design packages in Issue #1053:
1. a capability-led intake path that does not require a fabricated buyer request; and
2. a separated opportunity commercial structure for transaction type, relationship type, TIA role, contractual rights and remuneration.

This proposal reuses the current TIA discovery/evidence workflow and canonical D07 Group opportunity pipeline. It does not create a parallel opportunity master, activate principal trading, grant legal/agency rights, or authorize external commercial action.

## 2. Source-to-code baseline

### 2.1 TIA discovery is demand-bound today

`src/tia/discovery/ingestion.py`:
- `DiscoveryIngestionService.run` requires a `TradeRequest` in `IN_DISCOVERY`.
- `run_with_provider` additionally requires a Foundation-authorized `AgentExecutionContext`, TIA discovery role, exact task/request scope and identity, public-only classification, explicit external-transfer task constraints, a registered provider and ToolBroker invocation.
- The service ingests sourced candidate seeds and suppresses duplicates; it does not search by itself.

Therefore this is not yet a capability-led discovery workflow. Do not weaken its existing guards or fabricate a `TradeRequest` to reuse it.

### 2.2 D07 is the canonical Group opportunity register, but its current model is demand-shaped

`src/group_operating_systems/strategy/models.py` defines `OpportunityRecord` with required `customer_problem`, `target_buyer_segment`, `proposed_solution`, source/evidence references, forecast and currency. Its stage rules require Owner approval evidence for APPROVED/ACTIVE/WON and actor/time for advanced stages.

The current required buyer/problem fields cannot honestly represent a capability-only signal with no known buyer or demand. PR #1196 leaves the future origin representation and linkage cardinality open.

### 2.3 Existing commercial case and traceability boundaries

The inspected D07 model contains market sizing, business case and revenue evidence records. The source-to-code crosswalk and Traceability Matrix identify:
- TR-BASE-041: separately distinguish transaction type, relationship type, TIA role and contractual rights for each opportunity/agreement; AD-021/022/030.
- TR-BASE-042: model commission, referral fee, fixed/variable service fee and profit/revenue share with explicit calculation basis and assumptions; AD-029/050/060.
- TR-BASE-043: support purchase/offer aggregation and multi-party arrangements while preserving each party's role, quantity, terms and approvals; AD-022/024/050/053.

No evidence in the inspected source establishes these as a complete, unified TIA opportunity-level commercial structure. This proposal defines the missing semantic separation only.

## 3. Capability-led intake — conceptual record

### 3.1 TIAOpportunitySignal

A TIA-side sourced intake record, distinct from `TradeRequest` and D07 `OpportunityRecord`, should carry:
- stable signal ID, version and exact Group/Company/Business scope;
- origin mode: DEMAND_LED, CAPABILITY_LED or HYBRID;
- signal title/summary in source wording;
- signal kind: product/service capability, resource/asset, geography/coverage, market gap, partnership possibility or other approved class;
- referenced counterparty capability/product/service assertions where resolved;
- geography and relevant operating context;
- source, evidence, collection/observation time and source owner;
- known facts, explicit hypotheses, unknowns and conflicts as separate fields;
- potential buyer/customer/partner hypotheses clearly marked as hypotheses, never actual counterparties or demand;
- proposed next research/verification task, accountable owner and review status;
- optional D07 opportunity link only after approved promotion.

The record is a lead/signal for assessment, not proof of demand, a qualified opportunity, a buyer request, or permission to contact anyone.

### 3.2 Origin modes

| Mode | Minimum meaning | Prohibited inference |
|---|---|---|
| DEMAND_LED | Actual buyer-originated request/need with source and scope | A discovered supplier alone does not prove demand |
| CAPABILITY_LED | Sourced capability/resource/service/market signal; buyer and demand may be unknown | Do not invent customer, problem, volume, price or forecast |
| HYBRID | Both independently sourced demand and capability claims exist | Do not collapse the two provenance chains or hide which arrived first |

Origin is immutable historical provenance for the signal. If new demand evidence is obtained later, append it and record the signal's progression to hybrid; do not rewrite the original origin.

### 3.3 Shared processing pipeline

Both demand-led and capability-led signals should reuse shared services where semantics fit:
1. intake and source capture;
2. scope and source validation;
3. deterministic deduplication / candidate linking;
4. evidence capture and claim assessment;
5. counterparty identity resolution within TIA scope;
6. product/service and capability reference linking;
7. risk and conflict review;
8. owner/steward task assignment;
9. qualification decision and report;
10. explicit D07 promotion when eligible.

Reuse common services; do not duplicate AI engines, search providers, evidence stores, verification engines or D07 opportunity lifecycle.

The current `DiscoveryIngestionService` remains request-bound. A future capability-led intake adapter/service must have its own explicit input contract and must not bypass Foundation identity, exact-scope authorization, ToolBroker, audit, provider classification or external-transfer approval. No external provider is activated by this proposal.

### 3.4 Promotion states and handoff

Proposed TIA signal states:
- CAPTURED
- TRIAGED
- RESEARCHING
- EVIDENCE_REVIEW
- QUALIFICATION_REVIEW
- READY_FOR_D07_REVIEW
- LINKED_TO_D07
- REJECTED
- ARCHIVED

These states are TIA intake states, not D07 opportunity stages.

Promotion to D07 requires:
- evidence-backed opportunity rationale and source lineage;
- clear origin mode and known/unknown/hypothesis separation;
- exact scope and accountable TIA owner;
- deduplication against existing D07 opportunity identity;
- approved D07 representation for capability-led origin (no fabricated customer problem/target buyer segment);
- D07 owner/steward acceptance and the existing D07 stage/evidence rules;
- approved TIA–D07 link cardinality, link type and authorization contract.

Until those prerequisites exist, keep the signal in TIA-side intake/research. Do not create a D07 record by filling mandatory buyer-shaped fields with placeholders.

## 4. Commercial structure — separate dimensions

Commercial structure must be recorded per opportunity, participant and agreement context. These dimensions are independent; one cannot be inferred from another.

### 4.1 TransactionType

Describes the underlying economic/operational transaction, such as:
- purchase/resale of goods;
- sourcing/procurement service;
- distribution/resale arrangement;
- logistics/transport/warehousing service;
- inspection/testing/certification service;
- agency/brokerage/intermediation;
- referral/introduction;
- strategic partnership or other approved transaction class.

The controlled vocabulary and taxonomy owner remain OPEN. Examples do not constitute authorization for any model.

### 4.2 RelationshipType

Describes how two parties relate in this specific opportunity/agreement, for example:
- buyer–seller;
- principal–agent;
- principal–distributor;
- client–service provider;
- referrer–recipient;
- consortium/partner;
- subcontractor–prime contractor;
- introducer–introduced party.

Relationship is directional where appropriate and must reference both parties and the source/approval supporting it. A relationship label alone does not create agency, exclusivity, representation or authority.

### 4.3 TIARole

Describes the role TIA is actually performing in the specific opportunity:
- information/discovery support;
- buyer-side sourcing support;
- supplier-side market access support;
- introduction/referral intermediary;
- contracted service provider;
- authorized agent/broker;
- principal trader only if separately and explicitly approved.

A TIA role must identify the represented/served party, permitted activity and scope. No role is inferred from a request, offer, relationship label or potential revenue model. Principal Trading / TIA Strategic Trading Hub remains out of scope and inactive.

### 4.4 ContractualRight

A claimed or granted right must be a separately evidenced record:
- right holder and granting party;
- exact opportunity, counterparty and scope;
- permitted activity and territory;
- exclusivity/non-exclusivity;
- effective start/end and termination/renewal terms;
- source agreement/document and version;
- legal review status and reviewer;
- approval/authority reference;
- conditions, restrictions and status.

Distinguish CLAIMED, UNDER_REVIEW, APPROVED_FOR_SCOPE, EXPIRED, TERMINATED, DISPUTED and REJECTED. Only an authorized legal/contract workflow may establish that a right is enforceable or permit action. A TIA role or commission scenario does not establish a contractual right.

## 5. Remuneration scenario model

A remuneration scenario is a non-binding financial analysis until explicitly agreed and approved. Candidate bases:
- commission;
- referral/introduction fee;
- fixed service fee;
- variable service fee;
- revenue share;
- profit share;
- other approved basis.

Each scenario must identify:
- payer and payee (exact counterparty references);
- opportunity and agreement scope;
- remuneration basis and formula;
- calculation base (e.g. gross/net revenue, collected amount, units, milestones or hours);
- rate/amount and currency, if sourced or explicitly proposed;
- trigger and earning condition;
- due date/timing and payment milestones;
- expenses, pass-throughs, taxes and exclusions where known;
- assumptions, scenarios, sensitivity and unknown inputs;
- source/contract reference, version and validity;
- conflict-of-interest and disclosure review;
- Finance review and Legal review where applicable;
- status: HYPOTHETICAL, PROPOSED, UNDER_REVIEW, AGREED, APPROVED, EARNED, INVOICED, COLLECTED, DISPUTED, VOID or EXPIRED.

No default fee, percentage, payer, payee, right to collect or payment obligation may be inferred. The model must show who pays, why, on what basis, when, under what conditions and which assumptions remain unresolved. No scenario is auto-approved or posted as actual revenue.

Actual revenue continues to be recorded through the authoritative finance/revenue process and linked by reference; a TIA scenario is not a ledger or invoice.

## 6. Multi-party and aggregation semantics

For multi-buyer, multi-supplier, aggregation or hybrid service arrangements:
- preserve each participant's identity, exact scope, role, quantity, unit, price, terms and approval separately;
- distinguish demand quantity, offered quantity, capability capacity, observed stock and committed quantity;
- show allocations, shortfalls and unallocated balances explicitly;
- retain the provenance of each contribution and each aggregation assumption;
- do not sum incomparable units, periods, grades, sites or Incoterms;
- do not treat combined indicative quantities as a purchase commitment;
- do not infer joint liability, agency, consortium, exclusivity or authority from a shared opportunity;
- require explicit legal/finance/operations review and Owner approval before any binding arrangement.

## 7. Ownership and system boundaries

| Concern | Proposed authority / contributor | Boundary |
|---|---|---|
| TIA signal and commercial intake | EMP-001 temporary TIA commercial Data Owner; D01 workflow stewardship | TIA-side lead/signal, not D07 master |
| Source/evidence appraisal | D03 and existing TIA evidence/verification services | Source claim is not verified fact |
| Counterparty capability assertions | TIA commercial Data Owner; D03 appraisal; D02 custody | Reuse PR #1198 contract; no duplicate party master |
| D07 opportunity identity/lifecycle | D07 canonical Group owner/steward | No parallel opportunity pipeline |
| Contractual rights and legal interpretation | D05 | No legal status/authority inferred |
| Remuneration, revenue and financial basis | D06 | No default fees or accounting ledger duplication |
| Schema/storage/access/audit | D02 under accepted W1 contracts | No direct repository or Agent bypass |
| TIA–D07 link | As unresolved in PR #1196 | Cardinality/projection/synchronization still requires decision |

All records require exact Group/Company/Business scope, classification and purpose-bound authorization. This proposal grants no cross-Business read, external transfer, API permission, provider activation or production role.

## 8. Acceptance scenarios

### Capability-led intake
1. Capability-only source is captured without buyer, customer problem, volume or forecast fabrication.
2. Demand-led TradeRequest continues through the existing request-bound discovery path unchanged.
3. Hybrid signal preserves independent source/evidence lineage for capability and demand.
4. A later buyer request enriches an earlier capability signal without erasing its original origin.
5. Duplicate signals link to a canonical TIA intake identity according to an approved deterministic rule.
6. Unknown geography, capacity, service limits or buyer identity remain explicitly unknown.
7. Conflicting sources remain visible and create review work.
8. No provider invocation occurs without exact Foundation task scope, role, classification, transfer constraint and ToolBroker authorization.
9. D07 promotion is blocked while capability-led origin cannot be represented without fabricated demand.
10. D07 promotion links to existing canonical identity when a duplicate/matching opportunity exists.
11. D07 stage transitions remain independent from TIA signal states.
12. A rejected/archived signal retains evidence and audit history.

### Commercial structure
13. Transaction type, relationship type, TIA role, contractual rights and remuneration are independently stored and reviewed.
14. A supplier–buyer relationship does not imply TIA agency or commission entitlement.
15. A proposed commission without an agreement remains HYPOTHETICAL/PROPOSED, not earned or payable.
16. An approved contractual right is limited to the specified parties, activity, territory and term.
17. An expired/terminated right cannot authorize a new action.
18. A multi-party opportunity preserves participant-level quantities, terms, roles and approvals.
19. Aggregation of unlike units/periods/grades is rejected or shown as separate lines.
20. Conflicted payer/payee or undisclosed intermediary interest is routed for review.
21. Finance and Legal reviews are attributable and version-bound.
22. Actual revenue is linked to the authoritative finance record, not created by the scenario.
23. No external message, RFQ, offer, signature, purchase, spend or commitment occurs without specific approval.
24. Cross-Business access remains denied absent the exact accepted W1 purpose/scope authorization.

## 9. Decisions required before implementation

1. TIA intake record ownership, classification, retention and System of Record fields.
2. Whether the TIA signal is a new bounded aggregate or an extension of an existing TIA-owned record; no decision is made here.
3. Deterministic deduplication and merge/split rules for capability-led signals.
4. D07 representation for capability-led origin and required fields; D07 owner decision.
5. TIA–D07 link cardinality, link vocabulary, projection and promotion command; PR #1196 remains OPEN.
6. Transaction type and relationship type vocabularies and their owners.
7. TIA role taxonomy and explicit exclusions/approval path for agency, brokerage and principal trading.
8. Contractual-right SoR, legal evidence standard and authority approval workflow under D05.
9. Remuneration taxonomy, calculation conventions, payer/payee treatment, conflicts and Finance approval under D06.
10. Multi-party aggregation and allocation rules.
11. Exact W1 access, audit, cross-company projection and external-transfer contract.
12. Field/source-specific freshness, confidence and verification policies; no universal TTL or threshold is assumed.

## 10. Non-goals and phase controls

- No runtime, schema, migration, API, permission, provider, deployment or production change.
- No parallel D07 opportunity master, duplicate TIA discovery engine, duplicate evidence store or standalone Contract & Entity Intelligence Agent.
- No fabricated buyer, customer problem, quantity, forecast, demand, capacity or availability.
- No inferred agency, brokerage, exclusivity, representation, commission, fee entitlement, ownership, legal eligibility or binding obligation.
- No Principal Trading / TIA Strategic Trading Hub activation.
- No external provider activation, data transfer, outreach, RFQ, offer dispatch, procurement, payment or commitment.
- No new architecture ID, department or phase.
- W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; W2–W7 remain unaccepted. TIA production integration remains sequenced after W7.

## 11. Disposition

This proposal completes the semantic design for capability-led intake and the opportunity commercial structure requested by Issue #1053. It is not implementation authorization. Resolve the decisions in §9 with the named owners, then implement only bounded slices after W7 using the existing TIA, D07, Foundation, evidence, audit, Legal and Finance services.
