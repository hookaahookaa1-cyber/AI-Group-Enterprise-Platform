# TIA Layered Research Pilot Acceptance — 2026-12-16

**Status:** TEST FIXTURE / PLANNING-ONLY ACCEPTANCE NOTE  
**Related:** Issue #1053; PR #1598; `src/tia/research_integration/planner.py`; `src/tia/research_integration/layered_plan.py`

## Purpose

Record the three agreed pilot shapes as tests of explicit-input decomposition. This note does not approve a Product/Service master, capability model, D03 source selection, live research, or execution.

## Pilot input boundaries

| Pilot | Explicit geography represented | Deliberately not supplied or inferred |
|---|---|---|
| Crude Fish Oil — Cross Trade | China as target market, buyer and destination; Peru, Morocco and Mauritania as supplier and origin countries; destination ports may be named | No transit country unless the request explicitly supplies one; ports do not create a transit-country assertion |
| Egyptian Coal — Export | Egypt as supplier country | No target market, buyer, destination, origin, transit, coal grade, specification or destination port is invented |
| Polish Apples — Import | Poland as supplier; Egypt as buyer and destination | Supplier does not automatically imply origin; no target-market assertion, cultivar, grade, size, packaging, season or quantity is invented |

The pilot test inputs use only these explicit role/country pairs. The tests intentionally do not encode commercial or regulatory conclusions.

## Layer and frontier interpretation

Each explicit `(geography_role, country)` requirement is decomposed into the six existing planning layers:

1. `coverage_gap_assessment`
2. `market_context`
3. `company_discovery`
4. `website_intelligence`
5. `evidence_review`
6. `completeness_review`

A frontier result means only that a placeholder's declared dependencies are satisfied by the caller-supplied simulation set. It is not evidence that research occurred, that D03 accepted a source, that a task completed, or that execution is authorized. Every task remains `DRAFT`, `execution_enabled=False`, and has no selected source IDs.

## Product information boundary

The layered planner currently carries the exact `TradeRequest.product.product_name` string into each task. Product grade/intended use and other technical requirements remain on the request's `ProductRequirements`; the planner does not normalize, classify or fill them. Missing values remain missing.

In particular, the pilot fixtures must not infer HS/customs codes, certification, licensing, market access, physical conformity, stock, capacity or availability.

## Acceptance evidence

The companion tests assert:
- exact role/country separation, including repeated countries across different roles;
- absence of unsupplied transit, target-market and origin assertions;
- preservation of the product name without invented technical detail;
- blocked planning status and draft-only frontier placeholders;
- no source IDs and no execution enablement.

## Scope excluded

This note and its tests do not implement Issue #1053's Product/Service reference, Counterparty Capability, capability-led intake, opportunity commercial structure, or D07 linkage packages. Those remain separate governed work packages requiring their own source-to-code contracts, ownership/SoR decisions and acceptance evidence. No phase gate is closed by this increment.
