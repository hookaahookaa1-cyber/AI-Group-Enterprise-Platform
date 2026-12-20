# TIA Capability-Led Manufacturer Pilot — Egyptian GRP Pipes

**Date:** 20 December 2026  
**Status:** Synthetic test fixture / planning-only validation  
**Related:** Issue #1053; PR #1788; `src/tia/intake/buyer_research.py`; `tests/test_tia_intake_buyer_research.py`

## Purpose

Add a fourth, parallel commercial validation scenario to the three existing TIA pilot cases. This case tests whether a supplier/manufacturer-originated capability signal can enter the shared TIA commercial domain and produce a bounded buyer-research plan without inventing a buyer request.

It is **not** a new work package, a new opportunity master, a tender-management system, a production acceptance gate, or a prerequisite for accepting the existing three cases.

## Synthetic pilot fixture

- **Supplier/manufacturer:** Egyptian plastics manufacturer (synthetic identity; no real factory identity or contact data).
- **Initial product family:** GRP pipes only.
- **Other reported product families:** plastic products and lighting boxes/components are deliberately deferred; they are not silently folded into the initial fixture.
- **Supplier geography:** Egypt, as an explicit manufacturer-side location assertion only.
- **Initial buyer market selector:** Egypt, explicitly supplied for this fixture. It is a research selector, not evidence that Egyptian demand exists.
- **Potential buyer segments:** water and wastewater utilities, infrastructure contractors, engineering/procurement contractors and project developers. These remain hypotheses until supported by source evidence.
- **Technical specification:** not populated in this first fixture. Diameter, pressure class, stiffness, length, joint type, resin/reinforcement, standards, test reports and intended application must be source-stated before technical compatibility can be assessed.
- **Capacity:** unknown. No production volume, available capacity, lead time, MOQ or delivery promise is inferred.
- **Certificates and approvals:** unknown. No ISO, product conformity, project approval, test certificate or market-access claim is inferred.
- **Tenders/projects:** may be captured later as source evidence only. No structured Tender/ProcurementNotice lifecycle or bid submission is included.
- **Commercial action:** no outreach, RFQ, quotation, bid, purchase commitment or external communication.

## Existing model path exercised

1. Register an exact-scope WP-1 `ProductServiceIdentity` for one product family (GRP pipes).
2. Register a WP-3 `TIAIntakeSignal` of kind `CAPABILITY`, explicitly referencing that product identity.
3. Preserve buyer-segment, customer-problem and demand statements as hypotheses, not verified demand.
4. Use the existing `IntakeBuyerResearchPlanBuilder` to create the four ordered draft layers for the explicitly supplied buyer-market country:
   - buyer-segment discovery;
   - buyer-organization discovery;
   - buyer-need evidence review;
   - buyer qualification review.
5. Keep the plan blocked, every task DRAFT/non-executable, and source selection disabled until D03 source coverage and the applicable execution authorization are resolved.

The new test fixture proves only this planning/domain composition. It does not claim that factory registration is persistent, that buyer research was performed, or that any buyer, tender, demand, technical fit, capacity or certificate has been verified.

## Required evidence before a future operational extension

- Exact product identity and versioned source-backed specification revision.
- Source-backed manufacturer site and production capability assertions, with measurement unit, period, location and evidence.
- Certificate identity, issuer, scope, validity, product/site coverage and source evidence; certificate presence is not automatically proof of product conformity.
- D03-approved source coverage/selection and complete source-page evidence.
- Explicit classification, purpose, retention, transfer and access decisions under the relevant W1/D05 contracts.
- A future technical comparison contract that compares buyer/tender requirements with source-stated product attributes and separately assesses capacity, certificates, geography and delivery constraints.
- Human review of every qualification result. Lead, potential buyer, documented demand, verified request and actual order remain distinct states.

## Scope boundaries and sequencing

- Reuse WP-1 Product/Service, WP-2 capability assertions, WP-3 capability-led intake and D03 evidence references.
- Do not create duplicate product, counterparty, source, evidence or opportunity masters.
- Do not create persistent D07 association, new API, provider, tender subsystem or automated technical matcher in this fixture.
- Keep this scenario parallel and non-blocking for the original fish-oil, Egyptian-coal and Polish-apples pilot acceptance path.
- Any real factory data, live external research, data transfer, outreach, quote or tender submission requires its own applicable authorization and accepted W1/D03/D05 boundaries.

## Acceptance evidence

The focused test `test_egyptian_grp_manufacturer_is_a_bounded_supplier_led_pilot` asserts exact product/signal linkage, one explicit domestic buyer-market selector, the existing four-layer plan, preservation of capability uncertainty, no source selection and no execution enablement.

Passing this test is a synthetic planning-only result—not operational or production acceptance.
