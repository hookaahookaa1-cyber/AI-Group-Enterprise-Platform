# TIA WP-2 — Owner Decision Record: Preliminary Domain Reference

**Decision date:** 2026-12-18  
**Work item:** Issue #1053 / WP-2 Counterparty Capability Network  
**Decision source:** Explicit owner approval in the TIA project conversation, recorded in PR #1696  
**Related decision-options note:** `TIA_WP2_COUNTERPARTY_CAPABILITY_DECISION_OPTIONS_2026-12-18.md`  
**Status:** OWNER-APPROVED — PRELIMINARY DOMAIN REFERENCE ONLY

## 1. Decision

The project owner selected **Choice 1** and approved the eleven recommended WP-2 semantic/domain defaults in OD-03.1–OD-03.11 as a preliminary commercial reference.

This approval establishes the direction for subsequent conceptual design and requirements reconciliation. It does not constitute final specialist approval of matters assigned to D03, D05, D06, D02, EMP-001, Foundation, or other accountable authorities.

## 2. Approved preliminary direction

The following defaults are accepted as the starting domain direction:

1. Attach scoped capability assertions to the existing TIA `CounterpartyProfile`; do not create a second counterparty master.
2. Keep capability category/activity separate from `CounterpartyRole`; use a separately governed controlled vocabulary when and only when approved for implementation.
3. Use category-specific dimension profiles with a small common assertion envelope; preserve unresolved source wording and do not infer missing fields.
4. Preserve stable assertion identity, version history and explicit supersession; do not overwrite material history.
5. Assess source suitability and corroboration by claim type; a website or self-declaration is not independent verification of operations, capacity, ownership or authority.
6. Apply source-, dimension- and decision-specific freshness/recheck policy; where no approved policy exists, freshness remains UNKNOWN. No universal TTL is approved.
7. Preserve source-stated geographic precision; do not generalize a site, port or route claim to a wider area without an approved evidence rule.
8. Keep capacity measures independent with original units, time basis, location, category, source and status; do not aggregate incomparable or overlapping measures.
9. Represent partner, agent and subcontractor relationships as sourced claims; do not infer agency, control, ownership or authority to bind.
10. Keep counterparty identity status independent from each capability claim/dimension assessment; no company-wide capability VERIFIED state or score is approved.
11. Keep classification, purpose, audience, retention, legal hold and transfer UNASSESSED until the relevant Data Owner and D05 approvals are recorded.

These are preliminary semantic defaults, not a finalized taxonomy, source hierarchy, numeric policy, legal rule or technical schema.

## 3. Invariants for all follow-on WP-2 design

- A role is not proof of a capability.
- A website statement is evidence of what the source stated, not proof of live operations or current capacity.
- Capability, availability, stock, Offer quantity, legal eligibility and authority remain distinct.
- Missing values remain UNKNOWN/unquantified; they are not zero, none, unlimited, available or implicitly comparable.
- Conflicting claims remain visible; newer or more favorable claims do not silently overwrite earlier claims.
- Claims and assessments remain bounded to exact counterparty, Group/Company/Business scope, subject, dimension, geography and time.
- Evidence and verification primitives are reused where their subject/claim semantics fit; no duplicate evidence repository is introduced.
- A subcontractor's resources are not attributed to the profile owner without supporting evidence.
- Repository access is not an authorization boundary; exact-scope access, audit and persistence remain subject to W1 contracts.

## 4. Explicit non-authorizations

This decision does **not** authorize:

- runtime models/classes, database schema or migrations;
- repositories, service write paths, APIs, Agent tools, matching, ranking or scoring;
- permission changes, access grants, classification, retention or legal-hold policy;
- provider activation, credentials, external data transfer, scraping expansion or paid usage;
- outreach, RFQ dispatch, supplier contact, procurement or external commitments;
- legal, regulatory, licensing, certification, customs or market-eligibility conclusions;
- production deployment, runtime activation, or closure of any project phase gate.

## 5. Required approvals and dependencies still open

| Area | Required authority / dependency | Status |
|---|---|---|
| Commercial semantics and initial category scope | EMP-001 and relevant commercial stewards | Preliminary direction approved; detailed scope open |
| Source appraisal and evidence quality | D03 / source owners | OPEN |
| Legal, regulatory, agency, licensing and jurisdiction interpretation | D05 | OPEN |
| Financial interpretation where capacity/price/cost affects decisions | D06 | OPEN where applicable |
| Classification, purpose, audience, retention, legal hold and transfer | D05 and accountable Data Owner | OPEN |
| Technical custody, authorization, audit and persistence | D02 / Foundation under accepted W1 contracts | OPEN |
| W1 exact-scope persistence/audit/workload identity | #521 | OPEN / BLOCKING WP-2 |
| WP-2 integrated acceptance | CAP-001–CAP-024 and package-level evidence | NOT ACCEPTED |
| W7 / production sequence | Existing owner/programme gates | NOT ACCEPTED |

## 6. Next permitted work

Proceed with documentation-level semantic reconciliation and a category-by-category requirements/acceptance matrix, explicitly marking:
- what the source evidence supports;
- what remains UNKNOWN or unresolved;
- which authority must decide each open item;
- which CAP scenarios validate each requirement.

Do not implement runtime behavior until the required specialist decisions, W1 contracts and owner gates are satisfied. CAP-001–CAP-024 remain acceptance inputs, not passed tests.

**Final disposition:** Choice 1 is recorded as **OWNER-APPROVED — PRELIMINARY DOMAIN REFERENCE ONLY**. WP-2 runtime contract acceptance and package acceptance remain OPEN.
