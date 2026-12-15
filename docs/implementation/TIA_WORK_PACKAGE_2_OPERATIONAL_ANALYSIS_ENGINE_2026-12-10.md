# TIA Work Package 2 — Unified Operational Analysis Engine

**Date:** 10 December 2026  
**Status:** Merged to main in PR #1318; exact-head integrated operational acceptance passed in PR #1562 (46 tests).  
**Depends on:** Work Package 1 — Request & Configuration (PR #1317)

## Design

The seven optional analyses are assessed independently by one engine. Selecting one module does not implicitly select another, and missing inputs for one module do not block the remaining modules.

The engine emits one result per module with:
- selected/not-selected state;
- required, supplied and missing input keys;
- readiness status;
- qualified-review requirement;
- explicit limitations.

Statuses:
- `not_selected`: user did not request this analysis;
- `incomplete`: one or more required inputs are absent;
- `ready_for_analyst`: minimum input contract is present; this is not a final commercial/legal conclusion;
- `review_required`: minimum inputs are present but qualified specialist review remains mandatory.

## Input contracts

| Optional module | Minimum inputs |
|---|---|
| Shipping feasibility | Origin port, destination port, cargo description, cargo quantity, ready date, transport mode |
| Landed cost to arrival | Offer price/currency/FX, declared required cost components. Detailed component values and FX continue through the existing `LandedCostScenario` / `LandedCostCalculator`. |
| Feasibility and profitability | Landed-cost analysis reference, selling price/currency/FX, saleable quantity |
| Licensing and compliance | Product classification, origin/destination, end use, party-screening status, official rule evidence reference, qualified review reference |
| Customs and import/export | HS code, origin/destination, customs regime, customs value/currency, Incoterm, official tariff evidence reference, qualified review reference |
| Freight and insurance | Origin/destination ports, cargo quantity, weight/volume, cargo value/currency, Incoterm, insurance coverage |
| Tax study | Transaction structure, legal entities, relevant jurisdictions, title transfer, tax base/currency, official tax evidence reference, qualified tax review reference |

## Calculation and decision boundaries

- The existing Decimal-based landed-cost calculator remains the calculation component. The new engine does not duplicate or replace it.
- No FX, freight, insurance, duty, tax, Incoterm inclusion or tariff is inferred.
- Shipping feasibility is not confirmed without current carrier/port/equipment/schedule/capacity evidence.
- Customs classification and rates are not inferred from product names.
- Licensing/compliance and tax outputs are evidence-readiness checks, not legal/tax opinions or clearance decisions.
- Missing tax inputs leave the tax module incomplete; they do not block shipping, freight or other selected modules.
- The engine does not connect a live provider or create external commitments.

## Acceptance suite

`tests/test_tia_operational_analysis_engine.py` covers:
1. all seven modules in one integrated assessment;
2. independent readiness and review-required outcomes;
3. missing tax information without blocking shipping or landed-cost readiness;
4. unselected modules not becoming blockers;
5. duplicate input rejection;
6. mandatory qualified-review flags for legal/customs/tax modules.

## Persistence and orchestration

This package defines the shared assessment contract and deterministic readiness engine. Durable operational assessment history, API exposure and orchestration/report composition are assigned to Work Package 3, using the existing TIA request/application boundaries and D03 evidence references rather than a parallel source/evidence store.
