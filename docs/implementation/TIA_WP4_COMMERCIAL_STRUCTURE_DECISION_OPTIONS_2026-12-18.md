# TIA WP-4 Opportunity Commercial Structure — Decision Options and Recommended Defaults

**Date:** 2026-12-18  
**Work item:** Issue #1053, WP-4  
**Status:** DELEGATED CONCEPTUAL DECISIONS RECORDED — NOT AN APPROVED RUNTIME CONTRACT  
**Baseline:** `main` at branch creation  
**Inputs:** `TIA_WP4_OPPORTUNITY_COMMERCIAL_STRUCTURE_SOURCE_RECONCILIATION_2026-12-16.md`; `TIA_COMMERCIAL_DOMAIN_IMPLEMENTATION_PACKAGE_MAP_2026-12-09.md`; `TIA_COMMERCIAL_DOMAIN_SOURCE_TO_CODE_REVIEW_2026-12-09.md`; `TIA_CAPABILITY_LED_INTAKE_AND_COMMERCIAL_STRUCTURE_PROPOSAL_2026-12-09.md`; `TIA_D07_OPPORTUNITY_LINKAGE_CONTRACT_PROPOSAL_2026-12-09.md`; `TIA_WP5_COMMERCIAL_DOMAIN_TRACEABILITY_AND_GOVERNANCE_RECONCILIATION_2026-12-16.md`; `TRACEABILITY_MATRIX.md`; DEC-GROUP-004; DEC-VIS-001; D05/D06/D07 source reconciliations; W1/#521.

## 1. Purpose and decision boundary

WP-4 defines how TIA describes the commercial context of a canonical D07 opportunity and TIA-side commercial work without creating duplicate Group opportunity, counterparty, legal-entity, contract, rights or Finance masters.

The current source review identifies adjacent capabilities, but not a unified attributable WP-4 structure:
- TIA Offer and CommercialAnalysis records preserve supplier quotation snapshots, explicit costs, FX assumptions, landed-cost results and gross-margin estimates.
- D07 owns canonical Group opportunity identity/lifecycle, BusinessCase forecasts/reviews and evidence-backed revenue-stage records.
- D05 Group Legal owns legal-entity, contract, clause/evidence, review, approval and human execution/signatory workflows.
- D06 Group Finance owns financial conventions and actual financial records, including invoices, tax evidence, settlements and journals.

The source review explicitly finds no established opportunity-specific structure for TransactionType, RelationshipType, TIARole, ContractualRight references and non-binding RemunerationScenario records. Existing `Offer`, `CommercialAnalysis`, `BusinessCase.revenue_model`, `OpportunityRevenueEvidence`, contract clauses or financial projections must not be overloaded to simulate those meanings.

This packet proposes bounded decisions and defaults only. All recommendations remain OPEN until attributable authority decisions. It does not authorize schema, API, runtime, legal interpretation, fee calculation/approval, Finance posting, external communication or production changes.

## 2. Non-negotiable invariants

1. D07 remains the canonical Group opportunity identity/lifecycle; TIA does not create a second Group opportunity master.
2. TIA Offer and CommercialAnalysis remain supplier quotation and request/offer economics snapshots; do not mutate or reinterpret them as agreements, entitlements or actuals.
3. TransactionType, RelationshipType, TIARole, ContractualRight and RemunerationScenario are independent semantic dimensions.
4. A supplier-buyer relationship, profile role, introduction, offer, expected revenue or model output does not create agency, brokerage, exclusivity, authority to bind, commission or any other right.
5. Contractual rights are grounded in D05 authoritative legal records and approvals; no parallel TIA contract/right master or AI legal conclusion.
6. Remuneration scenarios are non-binding hypotheses; they are not earned, payable, invoiced, collected or posted revenue.
7. D06 owns remuneration/financial conventions and actual Finance records; TIA must not create or mutate invoices, tax records, settlements, journals or ledger actuals.
8. Each participant, represented/served party, activity, scope, quantity, term and approval remains individually attributable; incompatible quantities and terms are not aggregated.
9. TIA Day-One is not Principal Trading. Principal Trading remains deferred and separately gated by business case, funding, legal entities, licenses, operational capability and explicit Owner approval.
10. No external message, RFQ, offer, negotiation, contract, signature, purchase, sale, spend or commitment follows from an analytical record without its own applicable approval.
11. WP-1/WP-2/WP-3 and TIA–D07 linkage are dependencies, not approved runtime contracts. Consume their references only after the relevant decisions.
12. W1/#521 exact-scope authorization, durable audit, persistence, idempotency and recovery acceptance remain prerequisites; W0–W7 and TIA-after-W7 sequencing are unchanged.

## 3. Recommended decision options

### OD-05.1 — Commercial context record and system-of-record boundary

**Options**
- A. Add all commercial dimensions to D07 `OpportunityRecord` and make D07 own TIA deal execution.
- B. Keep D07 canonical opportunity identity/lifecycle; TIA commercial context is associated with the canonical D07 opportunity through the separately approved linkage contract.
- C. Create a new TIA opportunity master that later synchronizes to D07.

**Recommended default: B.**

D07 owns Group opportunity identity and lifecycle. TIA owns its commercial workflow and records within its approved business scope. The association cardinality, mediation record, link types and projection remain OPEN under the TIA–D07 linkage decision. A link does not grant read or write permission. Do not create a parallel Group opportunity or copy authoritative D07 lifecycle fields into mutable TIA fields.

**Authority:** EMP-001 temporary TIA commercial Data Owner; D07 owner/steward; Group Owner authority as applicable; D02 for technical custody under W1.

### OD-05.2 — TransactionType meaning and taxonomy

**Options**
- A. Treat TransactionType only as frequency/tenor (e.g. spot, recurring, annual).
- B. Treat TransactionType only as economic/operational structure (e.g. goods purchase/resale, sourcing service, logistics service, inspection service, referral, partnership).
- C. Use a governed two-axis taxonomy: transaction structure and supply/commitment pattern or tenor, independently represented.

**Recommended default: C, subject to taxonomy-owner approval.**

The source materials use examples from both dimensions: the vision/proposal names spot, recurring and annual supply, while the WP-4 reconciliation describes economic/operational transaction structures. They should not be collapsed into one ambiguous enum. The taxonomy owner must decide whether a two-axis vocabulary is appropriate, define versioning and unknown/other handling, and specify which dimensions are mandatory for each case. Examples are not an approved exhaustive list.

TransactionType describes the contemplated transaction, not legal authority, agency, payment entitlement, approval or actual execution.

**Authority:** EMP-001/TIA Data Owner; D07, D05 and D06 consulted for downstream meaning; named taxonomy steward remains to be appointed.

### OD-05.3 — RelationshipType semantics and direction

**Options**
- A. Store one undirected relationship label between companies.
- B. Store a directional, opportunity/agreement-specific relationship assertion between identified participants, including source, validity and review.
- C. Reuse CounterpartyRole or WP-2 capability category as the relationship type.

**Recommended default: B.**

RelationshipType is a sourced, contextual relationship between two identified participants in a specific opportunity/agreement context. Preserve direction, participants, exact scope, evidence, effective/observed validity and review state. Do not infer legal partnership, ownership, control, agency, exclusivity, joint liability or authority to bind. A supplier-buyer relationship is not TIA's own legal role.

**Authority:** EMP-001/TIA Data Owner; D03 for source appraisal; D05 for legal effect; D01 for workflow stewardship.

### OD-05.4 — TIARole, represented/served party and permitted activity

**Options**
- A. Infer TIA's role from the transaction type, buyer/supplier roles, request, offer or expected remuneration.
- B. Record a scoped role assertion only when the represented/served party, permitted activity, territory/product/service scope, term and supporting authority are explicit.
- C. Use a single generic TIA role across all opportunities.

**Recommended default: B.**

A TIARole must identify:
- the party TIA represents or serves (or explicitly state that no representation is claimed);
- the exact permitted activity (e.g. information provision, introduction, sourcing coordination or another approved service);
- relevant participants, products/services, territory and opportunity/agreement context;
- term, restrictions, source and approval reference;
- conflict/dual-representation disclosure and review state where applicable.

The vocabulary must distinguish informational facilitation from introduction, brokerage/intermediation, commercial representation and agency. Candidate role names in vision documents are not grants of authority. No right to negotiate, accept, bind, sign, collect money or act for another party is inferred.

**Authority:** EMP-001/TIA Data Owner; D01; D05; Owner authority for reserved/regulated/agency/brokerage matters.

### OD-05.5 — Agency, brokerage, intermediation and Principal Trading boundaries

**Options**
- A. Treat brokerage/agency/intermediation as default interpretations of TIA's trade-facilitation purpose.
- B. Keep each as an explicitly approved activity/right with its own legal, scope, conflict and authority evidence; default unknown/unapproved to not authorized.
- C. Enable principal trading as an ordinary transaction type.

**Recommended default: B; C is rejected for Day-One.**

TIA's strategic role as Trade Facilitator & Commercial Intelligence System does not itself grant agency, brokerage, representation or intermediation rights. The system must distinguish brokerage/facilitation from principal trading, product ownership, inventory ownership, custody, warehouse operation, transport contracting, seller-of-record and delivery obligations. TIA Day-One is not Principal Trading. Principal Trading is deferred and requires a separate business case, funding, legal entities, licenses, operational capability and explicit Owner approval.

No role or right may be activated by a label, model recommendation or revenue scenario.

**Authority:** Owner for reserved matters; D05 for legal interpretation and contract workflow; EMP-001 for TIA business use. No runtime authorization is created here.

### OD-05.6 — ContractualRight representation and D05 system of record

**Options**
- A. Create a TIA-owned ContractualRight master and duplicate contract lifecycle.
- B. Store a TIA-side reference/claim to D05 authoritative ContractRecord and clause/evidence references, with status derived only through approved D05 integration.
- C. Treat extracted contract text or a draft as an approved right.

**Recommended default: B.**

The reference should identify the authoritative D05 contract, relevant clause/source evidence, holder, grantor, opportunity and participant context, activity, territory, term, restrictions and D05 review/approval/execution evidence. The precise mapping and reference shape are D05 decisions. TIA must not independently decide enforceability or create a competing right lifecycle.

Conceptual states in the proposal (CLAIMED, UNDER_REVIEW, APPROVED_FOR_SCOPE, EXPIRED, TERMINATED, DISPUTED, REJECTED) are not approved TIA states and must not be implemented as a duplicate legal lifecycle. If surfaced later, they must be projections of D05-controlled facts with source version and observation time.

A draft, reviewed contract, Owner-approved contract and executed contract remain distinct. AI extraction/summarization may support review only under an approved process; it cannot establish legal meaning or enforceability.

**Authority:** D05; EMP-001 for TIA reference/use; D02 for approved integration under W1.

### OD-05.7 — RemunerationScenario purpose and lifecycle

**Options**
- A. Use a remuneration scenario as the fee/commission record and mark it payable when calculated.
- B. Treat it as a non-binding comparison of explicit commercial assumptions, separately linked to later D05 rights and D06 actual Finance records.
- C. Put all proposed fees into D07 `BusinessCase.revenue_model`.

**Recommended default: B.**

A scenario is for analysis only. It must remain clearly proposed/illustrative until a valid agreement and applicable approvals establish the right. It is not an entitlement, earned fee, payable, invoice, collection, ledger entry or accounting policy. Do not overload D07's generic revenue_model or opportunity revenue stages to represent a fee agreement or commission calculation.

**Authority:** D06 for financial conventions and actuals; D05 for legal basis/contract terms; EMP-001 for TIA workflow meaning; D07 for Group business-case relationship.

### OD-05.8 — Remuneration formula, payer/payee and calculation basis

**Options**
- A. Store a single percentage/amount with an informal note.
- B. Require explicit structured scenario inputs and assumptions, with every unknown preserved and no final rate auto-approved.
- C. Reuse landed-cost/margin outputs as remuneration values.

**Recommended default: B.**

At minimum, the scenario contract must distinguish:
- payer and payee as exact participant references;
- remuneration type/basis (e.g. referral fee, fixed/variable service fee, success fee, brokerage fee, retainer, logistics commission, revenue share or profit share);
- calculation base (e.g. gross/net/collected revenue, units, milestones, hours or another sourced basis);
- proposed rate/amount, currency, formula, rounding and FX source/time where relevant;
- trigger, earning condition, due timing and payment event as separate concepts;
- expenses, exclusions, tax/withholding unknowns, assumptions, validity and scenario version;
- conflict/dual-representation disclosure, review state and source references.

These examples are candidates for D06 approval, not a selected vocabulary or fee schedule. Proposed rates are assumptions until sourced and approved. Introduction, contract signature, shipment, invoice, receipt and collection are not interchangeable triggers. No tax, withholding, legal or accounting treatment is inferred.

The existing TIA landed-cost/margin calculator remains for offer economics and must not be repurposed as a remuneration entitlement calculator.

**Authority:** D06; D05 for legal terms/tax-related legal interpretation; EMP-001; D02 under W1 for any future storage.

### OD-05.9 — Revenue stages and Finance handoff

**Options**
- A. Let TIA update D07 contracted/invoiced/collected values from a remuneration scenario.
- B. Keep projections/scenarios separate; link to authoritative D05/D06 records only after those records exist.
- C. Treat D07 pipeline forecast as actual revenue.

**Recommended default: B.**

Preserve D07's distinction between forecast/pipeline and contracted, invoiced and collected revenue evidence. Actual invoices, tax, settlements and journals remain in D06 Finance SoR with their own evidence, review, approval and posting. A TIA scenario may hold a stable reference to an existing Finance record only through an approved contract; it must not create or mutate financial actuals.

D07 BusinessCase forecast and generic revenue_model are not remuneration entitlements. Group venture financial projections are not contracts or accounting ledgers.

**Authority:** D06; D07; D05 where agreement evidence is required; EMP-001 for TIA reference behavior.

### OD-05.10 — Conflict of interest and dual representation

**Options**
- A. Treat conflicts as free-text disclosures with no workflow effect.
- B. Capture participants/parties served, declared interests, potential conflict type, source, disclosure, reviewer, decision, restrictions and review date; require review under an approved policy before affected activity.
- C. Assume TIA may serve both buyer and seller unless a complaint occurs.

**Recommended default: B.**

Conflict and dual-representation controls must be explicit, attributable and tied to the relevant opportunity, participants, role and remuneration scenario. No blanket permission to serve both sides is inferred. The precise conflict taxonomy, disclosure duties, reviewer independence, mitigation and escalation/Owner decision thresholds remain open for D05 and the TIA Data Owner.

**Authority:** D05; EMP-001; Owner for reserved conflict decisions; D01 for operational workflow.

### OD-05.11 — Multi-party allocation and aggregation

**Options**
- A. Aggregate all quantities, fees and roles at opportunity level.
- B. Preserve participant-level records and calculate aggregate views only where units, periods, grades, currencies, delivery terms and scopes are comparable.
- C. Disallow all multi-party arrangements.

**Recommended default: B.**

For multi-buyer, multi-supplier, introducer, service-provider, subcontractor, consortium or hybrid arrangements, retain each participant's identity, exact scope, role, direction, quantity, unit, period, grade/specification, price/currency, Incoterm/delivery point, terms, allocated/unallocated/shortfall quantity and approvals. Capacity, availability, stock, offer quantity, demand quantity and committed quantity remain distinct. Incomparable values are never summed. Aggregation does not imply partnership, agency, exclusivity, joint liability, ownership or authority.

**Authority:** EMP-001; D01 for operations; D05/D06 for legal/financial allocation; D07 for Group opportunity context; Owner for binding arrangements.

### OD-05.12 — Contract and right evidence states

**Options**
- A. Promote extracted clauses or AI summaries directly to approved rights.
- B. Preserve source document/version and clause evidence, extraction provenance, reviewer assessment and D05 approval/execution state as distinct layers.
- C. Store only a final status label.

**Recommended default: B.**

The source document remains the evidence; extracted text is a derived representation with version and provenance; interpretation/review is a separate human/D05-controlled assessment; approval and execution are separate controlled events. Preserve conflicts, missing pages, ambiguous terms, superseded versions and expiry/termination. No automatic legal conclusion or signature.

**Authority:** D05; D03 for source appraisal where relevant; EMP-001 for workflow use.

### OD-05.13 — Vocabulary stewardship, versioning and unknowns

**Options**
- A. Hard-code candidate strings from the design proposal.
- B. Assign accountable taxonomy owners, version controlled vocabularies, effective dates, deprecation/mapping rules and explicit UNKNOWN/OTHER semantics.
- C. Use unrestricted free text for all dimensions.

**Recommended default: B.**

Separate controlled vocabularies are required for TransactionType, RelationshipType, TIARole and RemunerationType/Basis. D05 owns legal-right meanings; D06 owns financial/remuneration conventions; EMP-001 governs TIA commercial meaning with D07 consultation. Unknown or not-yet-approved values must remain explicit and cannot authorize action. Taxonomy versions and historical assertions must remain interpretable.

**Authority:** EMP-001; D05; D06; D07; named taxonomy stewards to be confirmed.

### OD-05.14 — Classification, retention, access and technical sequencing

**Options**
- A. Treat commercial metadata as low-risk and available to all TIA agents.
- B. Keep classification, permitted purpose, audience, retention, exact-scope authorization and audit as explicit field/transition decisions under D05/Data Owner and W1.
- C. Reuse existing role access without action-specific review.

**Recommended default: B.**

Public or commercial metadata may still reveal confidential negotiation, counterparties, legal terms, remuneration, conflicts or cross-company interests. Classification and purpose cannot be inferred from the record type alone. Exact-scope access, action-specific permission, durable audit, persistence, idempotency, history, recovery and failure semantics must follow accepted W1 contracts. No Agent bypass or cross-scope projection is authorized.

**Authority:** EMP-001 and relevant Data Owners; D05 for legal/privacy/retention; D02 under W1; Owner for reserved transfer/spend decisions.

## 4. Proposed semantic model — conceptual only

The independent concepts are:

1. **D07 Opportunity:** canonical Group identity and lifecycle.
2. **TIA commercial context:** TIA-owned workflow context associated through an approved D07 link; not a second opportunity identity.
3. **TransactionType:** what economic/operational transaction is contemplated, with any separate tenor/commitment dimension if approved.
4. **RelationshipType:** directional relationship between identified participants in the specific opportunity/agreement context.
5. **TIARole:** what TIA is permitted to do, for whom, within which activity, territory, product/service, opportunity and term.
6. **ContractualRight:** reference/claim to D05 authoritative contract/clause and its legal review/approval/execution evidence.
7. **RemunerationScenario:** non-binding scenario with explicit payer/payee, basis, calculation base, trigger, timing, assumptions, expenses and conflict review.
8. **Finance actual:** authoritative invoice, tax, settlement, journal and collected/posted values in D06.
9. **Participant allocation:** participant-specific quantities, terms, scopes, roles and approvals, not a single flattened aggregate.
10. **Conflict review:** separately attributable disclosure, assessment, mitigation and decision.

No schema, table, class, API or state machine is selected by this conceptual model.

## 5. Future acceptance scenarios (not implemented or passed)

- WP4-001: TransactionType, RelationshipType and TIARole remain independently represented; UNKNOWN remains explicit.
- WP4-002: a supplier-buyer relationship cannot create TIA agency, brokerage, exclusivity or commission entitlement.
- WP4-003: TIARole requires a represented/served party (or explicit no-representation), permitted activity and exact scope/term evidence.
- WP4-004: a role label or remuneration scenario cannot authorize negotiation, binding, signing, collection or external dispatch.
- WP4-005: ContractualRight without a D05-approved authoritative reference remains claimed/under review and cannot authorize action.
- WP4-006: draft, reviewed, Owner-approved and executed contracts remain distinct; execution requires D05 human signatory evidence.
- WP4-007: expired, terminated, disputed, rejected or out-of-scope rights cannot be used as active authority.
- WP4-008: extracted clauses and AI summaries retain source/version/provenance and cannot auto-establish legal meaning.
- WP4-009: remuneration scenarios remain non-binding; proposed rate/basis/trigger cannot be treated as earned/payable/invoiced/collected.
- WP4-010: payer/payee, calculation base, trigger, earning condition, due timing, currency, expenses, exclusions and conflicts remain explicit.
- WP4-011: TIA landed-cost/margin results remain non-binding offer economics with immutable snapshots and incomplete-state behavior.
- WP4-012: D07 forecast/pipeline, contracted/invoiced/collected evidence and D06 Finance actuals remain distinct.
- WP4-013: TIA cannot create or mutate invoices, tax, settlements, journals or ledger actuals.
- WP4-014: multi-party participant identities, quantities, units, terms, scopes, allocations and approvals remain distinct; incompatible measures are never aggregated.
- WP4-015: conflict/dual-representation disclosures trigger the approved review and restrictions before affected activity.
- WP4-016: no principal trading path is available under TIA Day-One.
- WP4-017: D07/TIA links do not mutate either canonical lifecycle and require approved cardinality/type and exact-scope authorization.
- WP4-018: all reads/writes, right references, review transitions and finance references meet accepted W1 action-specific authorization and audit requirements.
- WP4-019: audit/persistence failure, retry, concurrency, correction, expiry, termination and recovery meet the subsequently accepted W1 contract.
- WP4-020: no external message, RFQ, offer, contract, signature, purchase, sale, spend or commitment occurs without its separate approval.

These scenarios are acceptance inputs for later authorized implementation; they are not claims that tests currently exist or have passed.

## 6. Decision and dependency register

| Decision | Recommended disposition | Required authority | Status |
|---|---|---|---|
| TIA context vs D07 opportunity SoR | Keep D07 canonical; TIA context linked under approved contract | EMP-001; D07; Group Owner | OPEN |
| TransactionType axes and vocabulary | Govern structure and tenor separately if approved | EMP-001; D07/D05/D06 consulted | OPEN |
| RelationshipType direction/evidence | Opportunity/agreement-specific directional assertion | EMP-001; D03; D05 | OPEN |
| TIARole and represented/served party | Activity- and scope-bound role assertion | EMP-001; D01; D05 | OPEN |
| Agency/brokerage/intermediation approval | No implied rights; explicit Owner/D05 gate | Owner; D05 | OPEN / NOT AUTHORIZED |
| Principal Trading | Deferred, separate business case and explicit Owner approval | Owner; D05; relevant operating/finance owners | DEFERRED / NOT AUTHORIZED |
| ContractualRight mapping | Reference D05 SoR; no duplicate lifecycle | D05; EMP-001; D02 | OPEN |
| RemunerationScenario | Non-binding only | D06; D05; EMP-001 | OPEN |
| Fee formula, basis, payer/payee, trigger and timing | D06-controlled conventions; no final rates assumed | D06; D05 where legal terms apply | OPEN |
| Conflict/dual representation | Explicit disclosure and review | D05; EMP-001; Owner for reserved matters | OPEN |
| Multi-party allocation | Participant-level; aggregate only when comparable | EMP-001; D01; D05/D06; D07 | OPEN |
| Tax/accounting treatment | Remain unknown until competent D06/D05 decisions | D06; D05 | OPEN |
| Classification/retention/transfer | Field-level decision; W1 access/audit gate | Data Owner; D05; D02 | OPEN / BLOCKED by W1 |
| WP-1/2/3 and D07 linkage dependencies | Consume only after their contracts accepted | EMP-001; relevant stewards | OPEN |
| Runtime sequencing | W0–W7; TIA integration after accepted W7 | Owner/programme authorities | BLOCKED / NOT ACCEPTED |

## 7. Explicit non-authorizations

This packet does not:

- approve any vocabulary, taxonomy, rate, formula, contractual right, TIARole, relationship, payer/payee, trigger or conflict policy;
- appoint permanent TIA Data Owner or taxonomy stewards;
- create a WP-4 runtime model, table, repository, API, UI, Agent tool, migration, event or integration;
- create a TIA contract/right master, counterparty master, Group opportunity master or Finance ledger;
- alter Offer, CommercialAnalysis, D07 OpportunityRecord/BusinessCase/OpportunityRevenueEvidence, D05 ContractRecord or D06 Finance records;
- infer agency, brokerage, representation, exclusivity, authority to bind, legal enforceability, commission, referral fee, payable amount or tax/accounting treatment;
- authorize principal trading, inventory/product ownership, custody, warehouse operation, transport contracting or seller-of-record obligations;
- authorize outreach, RFQ, offer, negotiation, contract execution, purchase, sale, spend, payment, provider use or external data transfer;
- close W0/W1/W7, accept W2–W7 or authorize TIA production.

**Disposition:** WP-4 now has a decision-ready option set for independent commercial dimensions, D05 rights references, D06 remuneration conventions, conflict review and multi-party allocation. The next valid step is attributable decisions by EMP-001, D05, D06 and D07/Group authority. Runtime work remains blocked by W1 and the existing TIA-after-W7 sequence.


## 8. Delegated decision resolution — 2026-12-19

Under the Owner's clarification of DEC-AUTH-004, routine WP-4 commercial and specialist-perspective design decisions have been resolved by the assistant as interim decision surrogate for the unstaffed functions. This is not a separate D05/D06/D07 human or Agent approval, legal opinion, accounting opinion or independent assurance.

| Decision | Resolution |
|---|---|
| OD-05.1 Commercial context / D07 SoR | D07 remains canonical Group opportunity; TIA keeps only its own scoped commercial context and approved references. |
| OD-05.2 TransactionType | Two independent axes: transaction structure and supply/commitment pattern; UNKNOWN/OTHER remain explicit. |
| OD-05.3 RelationshipType | Directional, participant-specific, opportunity/agreement-context assertion; no legal authority inference. |
| OD-05.4 TIARole | Operational activity and party-served assertion; explicit no-representation default; no legal or binding authority. |
| OD-05.5 Agency/brokerage/intermediation/principal trading | Not inferred or authorized; principal trading deferred and requires separate Owner approval. |
| OD-05.6 ContractualRight | Reference only to D05 authoritative ContractRecord/clause evidence; no TIA contract/right master or independent legal interpretation. |
| OD-05.7/08 Remuneration | Non-binding scenario only, explicit payer/payee/basis/formula/trigger/timing/expenses/assumptions; no default rates or fee entitlement. |
| OD-05.9 Finance handoff | D06 remains authoritative for invoices, tax, settlements, journals and actuals; TIA cannot create or mutate them. |
| OD-05.10 Conflict/dual representation | Disclosure and review are explicit; dual representation is not assumed; unresolved material conflict blocks affected activity. |
| OD-05.11 Multi-party allocation | Preserve participant-level identities/scopes/quantities/terms; aggregate only demonstrably comparable measures. |
| OD-05.12 Contract evidence | Source document, extracted text, review, approval and execution remain distinct D05-controlled layers. |
| OD-05.13 Taxonomy stewardship | EMP-001 temporary TIA Data Owner; D05 legal-right vocabulary and D06 financial conventions remain within their respective functional boundaries. |
| OD-05.14 Classification/W1 | Existing approved classification direction and W1 controls remain; no new access, retention or transfer permission is created. |

Decision records:
- `DEC-TIA-WP4-SEMANTICS-001`
- `DEC-TIA-WP4-RIGHTS-001`
- `DEC-TIA-WP4-REMUNERATION-001`
- `DEC-TIA-WP4-CONFLICT-ALLOCATION-001`

All decisions are conceptual/operational boundaries only. No WP-4 runtime model, schema, repository, API, permission, calculation engine, D05/D06 write, external action or production behavior is authorized. W1/#521 and the existing W0–W7/TIA-after-W7 sequence remain in force.


## 9. Non-persistent WP-4 domain implementation follow-through — 2026-12-19

Under `DEC-TIA-WP4-DOMAIN-IMPLEMENTATION-001`, the pure commercial-context types are implemented in `src/tia/commercial_context/models.py`. The model preserves independent transaction-structure and commitment-pattern axes, scoped participant references, directional sourced relationships, descriptive/non-authorizing TIARole assertions, opaque D05 contract references, non-binding remuneration assumptions, factual conflict disclosures and participant-level allocation source values. No D07 identity or stage is copied; only an opaque D07 link reference may be held.

The test suite enforces evidence for known transaction axes, participant role sources, operational TIARole source/served party, contract clause references, remuneration assumptions/currency/base, conflict scope and participant allocations. Allocation comparability requires all dimensions to match and does not perform aggregation.

TIA Operational Acceptance run 50402698274 passed at code head `c05cf14f5830c6a033d7968448ac1cd64020a70d` with 82 passed and 1 warning. No persistence, API, permission, legal interpretation, remuneration calculation, Finance posting, D05/D06 write, D07 association, external action or production behavior was implemented.
