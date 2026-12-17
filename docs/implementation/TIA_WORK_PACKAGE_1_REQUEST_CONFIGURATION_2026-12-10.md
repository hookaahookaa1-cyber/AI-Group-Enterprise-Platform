# TIA Work Package 1 — Request & Configuration

**Date:** 10 December 2026  
**Status:** Implemented as a non-production reference package; progressive assessment is read-only and request-specification writes remain Owner-gated  
**Decision basis:** TIA-DEC-2026-12-10-01

## Scope delivered

This package makes the commercial request usable for initial discovery before every downstream commercial or operational detail is known.

- Explicit trade archetypes: `import`, `export`, `cross_trade`, and `unspecified` for legacy records.
- Distinct geography fields: supplier countries, origin countries, buyer country, destination country, and transit countries.
- The existing `target_countries` field remains unchanged for backward compatibility. New requests should use the explicit geography fields for party and goods-flow meaning; do not infer that a legacy target is a destination country.
- Product name remains mandatory. Grade/intended use and detailed specifications may be supplied later.
- Seven independently selectable operational modules:
  - `shipping_feasibility`
  - `landed_cost`
  - `profitability`
  - `licensing_compliance`
  - `customs_trade`
  - `freight_insurance`
  - `tax`

## Progressive completeness

`TradeRequestLifecycle.assess` accepts a `RequestStage`:

| Stage | Blocking information in this package |
|---|---|
| `initial_discovery` | Product name only (already required by the product model). Unknown target market and annual volume do not block discovery. |
| `product_matching` | Grade or intended use. |
| `commercial_qualification` | Annual quantity and at least one meaningful commercial geography field. |
| `operational_analysis` | No global gate; the selected module owns its specific input requirements in Work Package 2. |

The lifecycle transition into discovery uses `initial_discovery`. This prevents missing information for later work from blocking initial market or supplier discovery.

## Pilot acceptance mapping

- **Egyptian coal / Export:** create an export request with product name only, no target market, no grade, and no annual quantity; the request can enter discovery.
- **Polish apples / Import:** create an import request with Poland as supplier country and Egypt as buyer/destination country while variety, grade, packing, season, and quantity remain unknown.
- **Crude fish oil / Cross Trade:** persist supplier search countries separately from origin, buyer, destination, and transit geography; preserve the selected operational-module set.

## Persistence and compatibility

The SQLite reference repository serializes the new fields in the existing request record. Older serialized records load with `trade_type=unspecified` and empty optional geography/module fields. No parallel request store is introduced.

## Explicitly out of scope

- Operational module calculations and their per-module input contracts (Work Package 2).
- Orchestration and unified operational report (Work Package 3).
- D03 source/evidence integration, live provider activation, paid data services, external outreach, production composition, or changes to jurisdiction policy.


## Current-main follow-up — progressive assessment UI (17 December 2026)

The authenticated read-only product-requirements endpoint added in PR #1573 is now surfaced in the TIA workspace. A reviewer can select Initial Discovery, Product Matching or Commercial Qualification and see the product-family assessment, missing fields and clarification questions for the selected request version. Operational module readiness remains a separate Work Package 2 assessment.

This is an assessment only. It does not edit a request, infer missing values or create product classifications. The separate write workflow remains unimplemented pending the explicit Owner decision in Issue #1575 (permission, audit action, editable-field and provenance contract) and the W1/#521 durable authorization/audit boundary. The UI does not add a permission or mutation route.
