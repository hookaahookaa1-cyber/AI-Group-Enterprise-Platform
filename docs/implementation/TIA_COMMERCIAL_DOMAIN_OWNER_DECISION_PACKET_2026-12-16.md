# TIA Commercial Domain — Consolidated Owner & Department Decision Packet

**Date:** 2026-12-16  
**Status:** DECISION PREPARATION — NO NEW APPROVALS OR AUTHORITY GRANTED  
**Baseline:** `main` at `7cdfbabf3500667942129bb7b68314240e51cb47`  
**Related work:** Issue #1053; WP-1–WP-5 reconciliations dated 2026-12-16; DEC-TIA-DATA-002; DEC-GROUP-004; W0–W7.

## 1. Purpose

This packet consolidates the unresolved business, data, legal, financial and technical decisions discovered while reconciling TIA commercial WP-1 through WP-5 against current repository source and approved ownership boundaries.

It is intended to make the next decision cycle bounded and attributable. It does not ask the Owner to approve a generic TIA launch, and it does not convert a design proposal into a runtime contract. Each item must be decided by the authority named below; a decision by one owner does not substitute for another department's specialist authority.

**Current delivery disposition:** semantic source reviews and documentation are complete for WP-1–WP-5. Runtime implementation remains blocked by unresolved domain decisions and W1/W7 gates. No silence, CI success or PR merge constitutes approval.

## 2. Decisions that require Owner direction

### OD-01 — TIA commercial Data Owner continuity

**Current approved state:** DEC-TIA-DATA-002 temporarily assigns EMP-001 as TIA Operating Business Owner / commercial Data Owner until superseded.

**Decision requested:** confirm that the temporary assignment remains in force for WP-1–WP-4 semantic decisions, or replace it through an explicit Owner decision naming the accountable role.

**Why it matters:** all product, capability, intake and commercial-context decisions need one accountable business owner. Departmental stewardship (D01/D03/D05/D06) and D02 custody remain separate.

**Authority:** Group Owner.

**Status:** OPEN for confirmation; existing temporary assignment remains the operative baseline unless changed.

### OD-02 — Product/Service taxonomy and reference authority (WP-1)

**Decisions requested:**
1. Is TIA to own a scoped Product/Service reference capability, or consume an existing Group taxonomy/reference authority?
2. Who is the named taxonomy steward/issuer for each product/service category?
3. Which identifier namespaces are authoritative by category and jurisdiction, and which are merely source-provided aliases?
4. Who approves alias collisions, identity merge/split and specification-revision supersession?
5. Which controlled attribute/method vocabulary and UOM/conversion authority may be used?
6. Who approves classification assertions and what evidence/review is required? Until decided, classification remains UNKNOWN.

**Authority:** EMP-001 temporary TIA Data Owner for TIA commercial meaning; named Group taxonomy authority to be identified; D03 for source appraisal; D05 for regulatory/legal interpretation; D02 for technical custody under W1.

**Status:** OPEN. WP-1 reconciliation is documentation-only; no taxonomy or runtime schema has been approved.

### OD-03 — Counterparty capability vocabulary and evidence standard (WP-2)

**Decisions requested:**
1. Which capability/service categories are in scope initially, and how do they map to Product/Service categories?
2. What category-specific dimensions are mandatory (e.g. site, route, equipment, cargo, service area, capacity unit/period, limitations)?
3. Which attributes are source claims, reviewed assertions, verified observations or independently confirmed facts?
4. What freshness/recheck rules apply to volatile dimensions such as availability, stock, capacity and published service pricing?
5. What evidence is required for relationships such as agent, subcontractor, custodian, carrier or representative, and which meanings require D05 review?
6. How are conflicting, stale, withdrawn and superseded claims retained and displayed?

**Authority:** EMP-001 temporary TIA Data Owner; D03 for source appraisal/evidence; D05 for legal applicability; D02 for W1 custody/access.

**Status:** OPEN. WP-2 source audit does not approve a capability runtime model.

### OD-04 — Capability-led intake aggregate and ownership (WP-3)

**Decisions requested:**
1. Should a capability-led signal be a new TIA-owned aggregate, or an extension of an existing TIA-owned record? The choice must not create a second D07 Group opportunity identity.
2. Confirm the TIA-side SoR, record classification, retention owner and lifecycle steward.
3. Approve immutable origin semantics for DEMAND_LED, CAPABILITY_LED and HYBRID, including how later demand evidence is appended without rewriting original provenance.
4. Approve signal deduplication, identity resolution, merge/split, correction and conflict-handling authority.
5. Approve whether/how D07 may represent capability-led opportunity origin without fabricated buyer/problem/forecast fields.
6. Approve TIA-to-D07 link cardinality, link vocabulary, source projection, lifecycle independence and promotion command/authority.

**Authority:** EMP-001 temporary TIA Data Owner; D01 workflow stewardship; D07 owner/steward and Group Owner authority for canonical opportunity representation; D02 for W1 access/audit.

**Status:** OPEN / BLOCKING runtime. Existing TIA discovery remains request-bound; no synthetic buyer or TradeRequest is permitted.

### OD-05 — Commercial context vocabularies and participant allocation (WP-4)

**Decisions requested:**
1. Approve the independent TransactionType vocabulary and its steward.
2. Approve directional RelationshipType vocabulary and evidence requirements.
3. Approve TIARole vocabulary, represented/served party, permitted activity and scope, with explicit exclusions for agency, brokerage and principal trading.
4. Approve multi-party allocation rules for participant-level quantity, unit, period, price, terms, roles, approvals and unallocated balances.
5. Approve the exact D07 opportunity/participant/agreement context to which these references attach, subject to OD-04.

**Authority:** EMP-001 temporary TIA Data Owner for TIA commercial meaning; D01 workflow; D07 for Group opportunity linkage; D05 for legal effect; D06 for financial implications; Group Owner for reserved/binding matters.

**Status:** OPEN. No controlled runtime vocabulary or participant-commercial record is approved.

## 3. Department decisions and specialist contracts

### DD-05 — Legal and contractual-right boundary

**Decisions requested from D05:**
- Confirm the authoritative D05 ContractRecord/clause reference shape for WP-4.
- Define which right categories are represented by contract references versus other existing legal records.
- Define evidence and review requirements for party, activity, territory, term, exclusivity, restrictions, expiry, termination and dispute.
- Confirm the permitted legal-review states and which actions remain blocked until approved/executed.
- Define contract clause extraction/summary handling and mandatory human review; no automated enforceability conclusion.
- Confirm legal/privacy/retention classification policy for TIA commercial fields and source/contract material.

**Authority:** D05 Legal & Governance.

**Status:** OPEN. TIA must not create a parallel contract/rights/legal-entity master or declare legal enforceability.

### DD-06 — Remuneration and Finance boundary

**Decisions requested from D06:**
- Approve remuneration basis vocabulary: commission, referral/introduction, fixed/variable service fee, revenue share, profit share or other controlled basis.
- Define payer/payee semantics, calculation base, formula/rounding, currency/FX source, trigger, earning condition, due timing and milestone semantics.
- Define expense, pass-through, tax and exclusion handling, with D05 review where legal interpretation is required.
- Define conflict-of-interest/disclosure review and Finance reviewer/approval requirements.
- Define the boundary between HYPOTHETICAL/PROPOSED/UNDER_REVIEW scenarios and AGREED/APPROVED/EARNED/INVOICED/COLLECTED actuals.
- Confirm the authoritative Finance record references for invoices, settlements, tax calculations and posted journals.

**Authority:** D06 Finance & Administration; D05 for legal terms and tax/legal interpretation where applicable; Owner for reserved financial commitments.

**Status:** OPEN. No default rate, fee entitlement, invoice or ledger posting may be inferred.

## 4. W1 data governance and technical acceptance decisions

### DD-02 — Field-level classification, access and lifecycle

**Decisions required:**
1. D05 approves the TIA field-level classification/handling policy; current TIA matrix remains UNASSESSED.
2. Each Data Owner approves business purpose, audience and prohibited use for their fields.
3. D05 and the relevant Data Owner determine retention triggers/periods, legal hold, archival and destruction authority.
4. D05/Data Owner decide source-specific transfer and disclosure permissions, including jurisdictions, providers/subprocessors and onward disclosure.
5. D02 maps only approved decisions to exact-scope controls, service/API enforcement and tests.
6. D03 and source owners define evidence provenance/freshness/recheck requirements; D06 defines financial record review needs; D04 applies only to published knowledge derivatives.

**Authority:** D05 policy owner; EMP-001 and other relevant Data Owners; D02 technical custodian; D03/D06/D04 within their stewardship mandates.

**Status:** OPEN / W1 BLOCKING.

### DD-02A — Identity, authorization, audit and persistence

**Decisions/evidence required from D02 under W1:**
- accepted dedicated Group Intelligence principal and purpose-bound exact-scope authorization;
- accepted source/evidence read contracts and service-boundary enforcement;
- durable audit append/acknowledgement/readback and failure-safe UNKNOWN reconciliation;
- transaction participant/connection boundaries and idempotency semantics;
- schema migration, backup/restore, rollback, retention/hold enforcement and recovery evidence;
- exact permission/action catalogue for each read, write, projection, export and state transition.

**Authority:** D02, with relevant Data Owners and Foundation owners.

**Status:** BLOCKED by W1. DEC-GROUP-004 grants no production runtime access or mutation/communication/contracting/spend authority.

## 5. Decision dependencies and implementation sequence

| Sequence | Required outcome | Cannot be treated as complete by |
|---|---|---|
| 1 | Owner confirms TIA commercial Data Owner continuity (OD-01) | PR merge or CI |
| 2 | Product taxonomy/reference authority and capability vocabulary decisions (OD-02/03) | Existing request/product names or CounterpartyRole enum |
| 3 | WP-3 signal SoR/origin/deduplication and D07 representation/link contract (OD-04) | Creating placeholder buyer fields or automatic D07 link |
| 4 | WP-4 transaction/relationship/TIA-role and multi-party vocabulary (OD-05) | A free-text label or supplier-buyer relationship |
| 5 | D05 legal and D06 remuneration contracts (DD-05/DD-06) | Generic BusinessCase.revenue_model or draft contract |
| 6 | D05 field classification/retention/transfer and D02 W1 access/audit/persistence contracts (DD-02/DD-02A) | Scope field alone or successful CI |
| 7 | One integrated WP-1–WP-5 runtime batch after accepted W1 and W7 sequencing | Small isolated field additions or docs-only acceptance |
| 8 | One consolidated cross-package acceptance suite, then required operational/phase acceptance | Unit tests alone or PR merge |

## 6. Future integrated implementation batch — required acceptance groups

When the above decisions are recorded and gates permit implementation, group the work into a coherent batch with the following combined acceptance groups:

1. **Product/request compatibility:** optional Product/Service references; stable identity/spec revisions; alias collisions; multi-product requests; immutable legacy request/offer snapshots.
2. **Counterparty/capability evidence:** scoped capability assertions on existing CounterpartyProfile; category-specific dimensions; claim-level evidence, freshness, conflict and supersession; role/capability/capacity/availability/stock distinctions.
3. **Capability-led intake/D07 handoff:** demand/capability/hybrid provenance; no synthetic buyer/request; deduplication and conflict handling; approved D07 representation/link; no unauthorized stage or Owner-approval mutation.
4. **Commercial context/legal/finance:** independent transaction/relationship/TIA role; D05 right reference and human execution evidence; D06 non-binding remuneration scenario; no automatic agency, fee, invoice, tax or ledger mutation.
5. **Multi-party aggregation:** participant-specific identity/scope/quantity/unit/period/price/terms/allocations/approval; incompatible measures not summed; no implied joint liability or authority.
6. **Security/governance/persistence:** exact-scope authorization and denial; purpose-bound Group Intelligence reads; classification/retention/transfer enforcement; audit failure/ack/readback; idempotency, concurrency, backup/restore and rollback.
7. **End-to-end pilot acceptance:** cross-company scenarios, source lineage, operational handoffs, missing-data handling, failure recovery and phase-specific acceptance.

All relevant existing and new tests should run as one consolidated acceptance batch on the exact PR head. If a defect is found, repair it within that batch and rerun the affected integrated suite; do not split the work into micro-PRs solely to obtain isolated green checks.

## 7. Explicit non-decisions and non-authorizations

This packet does not:
- select taxonomies, providers, sources, identifiers, UOM conversion authorities or commercial rates;
- appoint a permanent TIA Data Owner or alter DEC-TIA-DATA-002;
- authorize TIA agency, brokerage, representation, exclusivity, principal trading or commission entitlement;
- establish legal rights, contract enforceability, tax treatment or accounting policy;
- create a TIA contract, invoice, settlement, revenue or second Group opportunity master;
- grant cross-company read, export, external transfer, provider activation, outreach, RFQ, offer dispatch, signature, purchase, spend, payment or binding commitment;
- accept W0, W1, W2–W7 or TIA production readiness.

**Gate status remains:** W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED; TIA commercial runtime remains sequenced after accepted W7.

## 8. Decision recording template

For each item, the decision record must capture:
- decision ID and exact scope;
- accountable decision-maker and specialist reviewers;
- selected option or explicit rejection/deferment;
- rationale and source evidence;
- effective date and version;
- affected SoR, vocabulary, field catalogue, permission, audit and test references;
- dependencies and conditions;
- explicit statement of what is not authorized.

An unresolved item remains OPEN with an owner and next action. Silence is not approval.
