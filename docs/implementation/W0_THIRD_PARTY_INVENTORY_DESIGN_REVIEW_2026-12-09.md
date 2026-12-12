# TIA Third-Party Inventory — delegated cross-functional design review

**Date:** 2026-12-09  
**Baseline:** `main` at `0043846c1bb23e1a18e224abe69f4065e238d4d2`  
**Reviewed artifact:** `docs/architecture/TIA_THIRD_PARTY_INVENTORY_DOMAIN_CONTRACT.md` (proposal; current blob `6749aa8ef705a8b6efd3b498c57ed4488dc53a66`)  
**Authority:** delegated internal operating review across EMP-001 / D01 / D03 / D05 / D06; D02 consulted on technical boundary  
**Disposition:** **ACCEPT-WITH-CONDITIONS FOR DESIGN SCOPE ONLY**  
**Runtime/implementation:** NOT APPROVED.

## 1. Review outcome

The existing proposal is accepted as the bounded conceptual contract for **read-only, evidence-backed observations of stock owned by an external party and held by an external custodian/provider**.

The acceptance is limited to design scope and the proposal's acceptance scenarios. It does not approve a runtime contract, schema, API, migration, permissions, provider, credentials, external data transfer, production use or operational acceptance. It does not establish that any stock exists, is available, is owned by the Group, or may be sold, reserved, allocated, released or dispatched.

This review does not create a new inventory system. It retains the existing TIA commercial workflow and AD-024/AD-025/AD-027 boundaries and reuses CounterpartyProfile, Offer, TradeRequest and EvidenceItem/ClaimAssessment as specified in the proposal.

## 2. Cross-functional dispositions

### EMP-001 — TIA Operating Business Owner / commercial Data Owner

**ACCEPT-WITH-CONDITIONS:** the business need is limited to recording external-party stock observations as evidence for commercial feasibility assessment. The supplier's quote, external stock statement and internal observation remain distinct facts. The proposal does not authorize TIA to act as stock owner, seller-of-record, warehouse operator or allocation agent.

No new product master, counterparty master, stock ledger or warehouse system is approved. The external source/holder remains authoritative for its own stock records; TIA is accountable only for its own captured observation, provenance and assessment state.

### D01 — Operations & Organizational Management

**ACCEPT-WITH-CONDITIONS:** the RECEIVED → UNDER_REVIEW → CORROBORATED / VERIFIED / CONFLICTING / STALE / REJECTED lifecycle is acceptable as a design vocabulary for observation workflow. State changes must preserve prior versions and evidence. A source outage, ambiguous provider response or interrupted observation must remain unresolved/UNKNOWN rather than being represented as confirmed stock.

No physical handling, warehouse instruction, reservation, dispatch or delivery obligation is created. Those require a separately approved operating model and exact workflow.

### D03 — Research, Innovation & Technology Intelligence

**ACCEPT-WITH-CONDITIONS:** source identity, publication time, observed/as-of time, collected/recorded time, assessment time, corroboration and source limitations must remain distinct. A newer publication timestamp does not establish a newer physical observation. If the applicable source/product/decision freshness rule is absent or cannot be evaluated, freshness remains UNKNOWN; no universal TTL or freshness threshold is selected.

D03's disposition does not certify a source or claim. Verification must remain limited to the stated observation, subject, location, quantity and as-of time.

### D05 — Legal & Governance

**ACCEPT-WITH-CONDITIONS:** StockAuthorityAssessment must remain separate from stock observation and supplier offer. Title, authority to market, authority to sell, authority to reserve/allocate, authority to instruct a custodian and authority to release/deliver are distinct assertions, each tied to source evidence, principal, scope, subject, conditions and effective period.

A counterparty role, quotation, custody statement or observation is not proof of title or sale/allocation authority. No legal conclusion or legal opinion is created; jurisdiction-specific interpretation and binding legal action remain subject to qualified legal review where required.

### D06 — Finance & Administration

**ACCEPT-WITH-CONDITIONS:** quoted quantity, observed quantity, source-reported available/reserved/committed quantity and any financial value remain separate. Missing values are UNKNOWN, not zero. D06 may use evidenced cost/price/commitment facts for analysis within its mandate, but this design does not recognize third-party stock as a Group asset, infer ownership, create a financial commitment, value stock or authorize a payment.

Any future financial interpretation must preserve source, UOM, currency, as-of time and estimate-versus-actual distinctions.

### D02 — Technology & AI Systems

**TECHNICAL BOUNDARY CONFIRMED, IMPLEMENTATION DEFERRED:** the proposal's exact-scope service boundary, no-direct-repository-access rule, versioned observations, provenance and fail-closed semantics are consistent with the inspected architecture direction. No runtime work may begin until the W1 identity, authorization, audit acknowledgement and recovery gates permit it. No schema/API or provider selection is approved by this review.

## 3. Conditions retained as OPEN

The following items remain deliberately unresolved and must be decided for a concrete use case before implementation:

1. Product/specification identity and matching strategy; no global Product/Service master is assumed.
2. Permitted UOM catalogue and conversion authority.
3. Lot/batch/serial requirements by product category.
4. Location taxonomy and precision required by the use case.
5. Source/product/decision-specific freshness thresholds and recheck rules.
6. Verification methods and when independent confirmation from the owner/custodian is mandatory.
7. Legal/contract evidence needed for each authority type and qualified reviewer.
8. Classification, audience/recipient, jurisdiction, retention and legal-hold basis.
9. Whether any allocation tracking is needed at all; allocation remains future/disabled by default.
10. Any provider protocol, credential, live integration or external action approval.

No values are inferred to close these items. The proposal's acceptance matrix INV-001–INV-036 is accepted as a **design-level scenario catalogue**, not as passed tests or implementation acceptance.

## 4. Required evidence before implementation acceptance

A later implementation proposal must demonstrate, at minimum:
- exact Group/Company/Business isolation on create/read/list/search and all state transitions;
- owner and custodian remain independently represented, including unknown cases;
- quote quantities never become stock observations automatically;
- missing quantity remains UNKNOWN and explicit zero remains distinguishable;
- no unsupported UOM conversion, quantity arithmetic or aggregation;
- conflicting, stale, rejected and superseded observations cannot appear as current available stock;
- source/evidence/timestamps and immutable history survive persistence/restart;
- authorization denial occurs before protected reads/writes and audit failure follows the accepted W1 contract;
- direct repository access is not exposed as an authorized application path;
- all external allocation/reservation/sale/release/dispatch paths remain absent unless separately designed, approved and tested.

Tests must run on the exact PR head. No test execution is claimed by this review.

## 5. W0/W1 disposition

This review resolves the cross-functional **design review** of the read-only third-party inventory observation proposal. It does not resolve implementation, policy, operational or Owner-reserved questions listed above.

W0 remains ACTIVE / NOT CLOSED pending all other exit evidence, including per-AD acceptance, D05/D06 read completeness implementation, freshness policy, Group Intelligence, TIA-wide data governance, audit census and formal Owner exit review. W1 / Issue #521 remains OPEN / BLOCKING W2. W2–W7 remain NOT ACCEPTED.

No runtime, schema, API, permission, retention, provider, credential, external communication, spending, deployment, legal commitment or production behavior is authorized.
