# TIA WP-4 Conflict, Participant Allocation and Workflow Decision

**Decision ID:** DEC-TIA-WP4-CONFLICT-ALLOCATION-001  
**Date:** 2026-12-19  
**Status:** APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — OPERATIONAL CONTROL BASELINE  
**Work:** Issue #1053; WP-4 Opportunity Commercial Structure  
**Perspectives:** D01 Operations; EMP-001 TIA Data Owner; D05/D06 boundary review  
**Authority basis:** DEC-AUTH-004; DEC-TIA-DATA-002; DEC-GROUP-004; W1/#521.

## 1. Conflict and dual-representation boundary

- Conflict/interest disclosure must be recorded against the relevant opportunity/context and participants; it cannot be left solely as unstructured free text.
- The record must identify the parties served/represented (or explicitly no representation), declared interests, conflict description, source, disclosure time, reviewer/decision reference, restrictions and next review trigger/date where known.
- Dual representation of buyer and seller is not assumed or automatically permitted. It remains NOT AUTHORIZED for affected work until the applicable D05 policy/contract review and any Owner-reserved decision establish a permitted scope and controls.
- An unassessed, undisclosed or unresolved material conflict blocks the affected TIA activity and external communication; it does not block unrelated opportunities or analysis.
- A TIA label, model output or remuneration scenario cannot clear a conflict. This is an operational fail-closed control, not a legal finding that a conflict exists or that an activity is unlawful.

## 2. Multi-party participant and allocation boundary

For buyer, seller, supplier, introducer, service provider, subcontractor, carrier, warehouse, inspector and other participants:
- preserve each participant ID and exact Group/Company/Business scope;
- preserve each participant's directional role, represented/served party, activity and authority reference separately;
- preserve each quantity, unit, grade/specification, site/route, period, price/currency, delivery term, allocation, unallocated amount and shortfall separately;
- do not merge participants or flatten separate contractual/commercial relationships;
- aggregate only when unit, period, product/grade, location/site, currency and delivery basis are demonstrably comparable and the calculation method is explicit;
- never infer partnership, joint liability, agency, exclusivity, ownership, custody or authority from a combined view.

Where comparability is missing, show separate values and mark aggregate UNKNOWN/not calculated. A missing quantity is not zero.

## 3. Operational workflow

D01 workflow should distinguish:
- disclosure captured;
- review required / under review;
- restrictions or mitigation recorded;
- scoped clearance reference received from the competent authority;
- escalated / not permitted.

These are workflow descriptors only; D05 must determine any legal policy taxonomy and legal outcome. TIA cannot issue a legal clearance. Every internal transition requires an attributable reason and reference. No transition dispatches external messages or commitments.

## 4. Runtime and acceptance boundary

No conflict policy engine, allocation calculator, persistence, API, permission, notification dispatch or production workflow is implemented by this decision. W1/#521 remains required for trusted identity, exact-scope authorization, durable audit, idempotency, concurrency and recovery. No dual representation, payment, contract, RFQ or procurement is authorized.

## 5. Decision

**DEC-TIA-WP4-CONFLICT-ALLOCATION-001: APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — OPERATIONAL CONTROL BASELINE.**

This closes the routine internal semantics/workflow design only. It does not replace D05 legal policy, D06 financial conventions or Owner-reserved decisions.
