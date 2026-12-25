# TIA WP-5 — Supplier Offer, Commercial Analysis and Risk Traceability

> **Current-state decision update (2026-12-25):** OFR-03 is now decided for pure domain semantics by `DEC-TIA-OFR-003_IMMUTABLE_SUPPLIER_OFFER_REVISION_SEMANTICS_2026-12-25.md`: append-only immutable supplier quote snapshots, explicit linear supersession, and counter-offers kept outside supplier Offer revisions. The pure `OfferRevision` / `OfferRevisionChain` contract and deterministic tests are being added in PR #2156. `Offer.version` remains the optimistic record version and is independent of supplier `revision_number`; existing `OfferFactEvidenceLink.offer_version` is a record-version reference, so future revision evidence must bind an immutable `revision_id` separately. This does not authorize a persistent revision table/repository, schema migration, API/write activation, external communications or production use; those remain W1/#521, DB2-L/#1358 and TIA Production/#455 gated. This 18 December source inventory remains historical for its reviewed baseline.

**Date:** 2026-12-18  
**Review basis:** repository `main` at `3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6`  
**Scope:** bounded source, model, codec, service, persistence, application-facade, route-registration, migration and reference-test inspection. Documentation only.

## 1. Executive result

The current TIA code has three separate record layers:

1. **Supplier Offer** — a structured, versioned supplier quotation linked to a TradeRequest, Counterparty and one or more existing EvidenceItems.
2. **Commercial Analysis** — an immutable comparison snapshot of selected offers, FX inputs, required cost components, optional selling-price inputs, assumptions, exclusions and calculated landed-cost/margin outputs.
3. **Manual Risk Review** — a reviewer-authored disposition and severity flags, each linked to evidence for the same offer counterparty, scope and risk criterion.

The layers preserve important distinctions: a supplier quotation is not an accepted transaction; a calculated landed-cost result is not an actual cost or binding price; a structurally complete comparison is not proof that all real-world costs have been identified or sourced; a manual risk disposition is not automated scoring, legal advice or compliance clearance.

The most material traceability gap is at the **analysis input** boundary. `CostComponent` and FX rates carry numeric values and units/currency but no source-evidence IDs, source URL/reference, observation timestamp, provider, or validity metadata. The immutable analysis snapshot preserves the values and free-text assumptions/exclusions, but cannot independently reconstruct where those inputs came from. Offer source evidence is checked for counterparty/scope membership, not matched to each quoted price, quantity, Incoterm, delivery port or quality field.

This inventory does not close W1/#521, DB2-L/#1358, W2–W7, D03 provenance/jurisdiction, D06 financial convention/source decisions, or production gate #455.

## 2. Source inventory and blob SHAs

| Area | Source | Blob SHA |
|---|---|---|
| Offer domain | `src/tia/offers/models.py` | `a46904c87c686500610741a3e1c8bf3328f62ada` |
| Offer JSON codec | `src/tia/offers/codec.py` | `5ae37b8c20d5fd3f3b8becf776cfd2f2f7030c80` |
| Offer repository contract | `src/tia/offers/repository.py` | `544ddfdc599f8a8190b49aa5b465f2b9cd618848` |
| Offer PostgreSQL adapter | `src/tia/offers/postgres_repository.py` | `b37df271410947ee236ed7caf6e95910176fc331` |
| Offer SQLite adapter | `src/tia/offers/sqlite_repository.py` | `4d929e97986456f4fc47df42ecf4d57c712b7574` |
| Offer intake service | `src/tia/offers/intake.py` | `fa4f7f0a3c039c8a152385a84f611c8100c4d55a` |
| Cost/scenario model and calculator | `src/tia/analysis/landed_cost.py` | `6e5b47a4d554f24936a354a66c2e6f88058fc016` |
| Analysis snapshot record | `src/tia/analysis/records.py` | `21e526cea5120f1388d9427bd0d8ae900d084a90` |
| Analysis JSON codec | `src/tia/analysis/commercial_codec.py` | `aa93174c7e294d5ef8c53bbccb832c99d7226df2` |
| Analysis service | `src/tia/analysis/service.py` | `df611a3b46c5881d2cdb8158b2e66700122de879` |
| Analysis repository contract | `src/tia/analysis/repository_port.py` | `8c699f79cd3837fdb8879aa3013128aed45a1320` |
| SQLite analysis adapter | `src/tia/analysis/repository.py` | `00d832ca8faec38b4c7d5307684e06f03c5fe785` |
| Risk review model/service | `src/tia/analysis/risk.py` | `29dd2576605c7b65186c20c9ef270dfc0f1d0034` |
| Risk review JSON codec | `src/tia/analysis/risk_codec.py` | `a880768e5577b985bd570651c23a92ad8a5eb641` |
| Risk review repository contract | `src/tia/analysis/risk_repository_port.py` | `00edd175d3452967fbd5ff4eeeb5e910a487691b` |
| PostgreSQL analysis/risk adapters | `src/tia/analysis/postgres_repository.py` | `19ea7e00b0d3b6a6a73d825131550d53814cd291` |
| Application facade | `src/tia/application.py` | `68d85c471f9ae22fd8ad919a4090c5cef13f9da0` |
| Commercial HTTP route module | `src/ai_group_api/tia_commercial.py` | `7dc5e282fc9fdec6e5faef7b2386b30735e4ad0e` |
| PostgreSQL composition | `src/tia/postgres_runtime.py` | `378550b6be2b34b7dce108f144608afe503ed540` |
| Offer intake tests | `tests/test_tia_offer_intake.py` | `134f7d6f7437efde590a2e9239b57f06cc43a0c2` |
| Analysis/risk application tests | `tests/test_tia_analysis_risk_application.py` | `ba48baaead2609db72850e63e04be9c0f0524256` |
| Commercial analysis record tests | `tests/test_tia_commercial_analysis_records.py` | `a474571b14744949463b3aceff2f1318d4aa32e2` |
| Phase 5 end-to-end tests | `tests/test_tia_phase5_end_to_end.py` | `50cfd831494c4c4270a3c4d0def1ec8aa59a9fa7` |

## 3. Supplier Offer field catalogue

### 3.1 Domain fields

`Offer` is a frozen record with 25 top-level fields:

| Field | Meaning / observed validation |
|---|---|
| `offer_id` | Offer identifier; required non-empty string |
| `request_id` | Existing TradeRequest identifier; required |
| `counterparty_id` | Supplier/counterparty identifier; required |
| `scope` | Exact Group and Business scope required; Company optional |
| `source_reference` | Caller-supplied source reference (e.g. email/message reference); required |
| `quoted_at` | Quotation timestamp string; required, not parsed by model |
| `price_per_tonne` | Positive finite Decimal |
| `currency` | Three-letter uppercase alphabetic code; no ISO registry lookup |
| `quantity_min_tonnes`, `quantity_max_tonnes` | Positive finite Decimals; minimum cannot exceed maximum |
| `incoterm_code` | Required non-empty free-text string; no controlled-code validation in model |
| `incoterm_version` | String, default `Incoterms 2020` |
| `delivery_port` | Required non-empty free-text string |
| `quality_specs` | Tuple of `OfferQualitySpec(key, value, unit)`; each component is non-empty text |
| `source_evidence_ids` | Unique evidence IDs; entries non-empty |
| `created_by`, `created_at` | Required; facade replaces caller creator with authenticated employee ID |
| `original_price_text` | Optional raw price wording, default empty |
| `valid_until` | Optional timestamp/date string; no parsing or expiry evaluation in model |
| `payment_terms` | Optional free text |
| `lead_time_days` | Optional non-negative integer |
| `open_questions` | Tuple of non-empty free-text items |
| `updated_at` | Optional string, default empty |
| `version` | Positive integer, starts at 1 for create |
| `status` | `received`, `incomplete`, `under_review`, `normalized`, `rejected`, `archived` |

The nested `OfferQualitySpec` has only `key`, `value` and `unit`; there is no typed taxonomy ID, normalized UOM, tolerance, method, test standard, spec revision or per-field source link in this record.

### 3.2 Intake invariants

`OfferIntakeService.receive`:
- requires the referenced TradeRequest in the same Business;
- requires exact Group/Company/Business scope equality between offer and request;
- requires the counterparty to exist in the same Business;
- checks every source EvidenceItem exists in the same Business and matches the exact offer scope, `subject_type="counterparty"` and `subject_id=counterparty_id`;
- creates the offer only after those checks.

It does **not** require evidence for every offer, nor prove that the evidence supports the quoted price, quantity range, quality specification, payment terms, lead time, Incoterm, delivery port or validity date. Evidence association is counterparty-level, not a field-by-field quotation attestation.

### 3.3 Persistence and versioning

PostgreSQL `tia_supplier_offers` stores nine relational columns: `offer_id`, `group_id`, `business_id`, `request_id`, `counterparty_id`, `source_reference`, `status`, `version`, and `record_json`. It enforces unique `(business_id, request_id, counterparty_id, source_reference)` and indexes request listing by Business/request/offer ID. Remaining fields are inside JSON.

The repository exposes create/get/list/save. Save uses optimistic `expected_version`, requires the next version to be exactly expected+1, and keeps scope, request, counterparty, source reference and creator immutable. This is versioned mutable-current-record persistence, not an append-only offer revision history. The model does not itself define an allowed status transition graph. The repository adapter is caller-transaction-managed.

## 4. Commercial analysis field and calculation catalogue

### 4.1 Scenario inputs

`LandedCostScenario` contains:
- stored `Offer`;
- `base_currency` and `offer_fx_rate_to_base`;
- required component keys and supplied `CostComponent` tuples;
- optional selling price, currency and FX rate;
- free-text assumptions and excluded-cost descriptions;
- analyst and analysis timestamp (the application facade overrides analyst identity with authenticated employee).

A `CostComponent` contains only `key`, `amount_per_tonne`, `currency` and `fx_rate_to_base`. Amount must be finite and non-negative; FX rate positive finite; currency three-letter uppercase. It has no source/evidence reference, source timestamp, source provider, jurisdiction, quote validity, rate convention or rate direction metadata.

### 4.2 Immutable analysis snapshot

`CommercialAnalysisRecord` stores:
- analysis ID, request ID, exact scope, base currency, trusted analyst ID and analysis timestamp;
- one `AnalysisScenarioSnapshot` per offer, including quoted offer price/currency/FX, required component keys, component amounts/currencies/FX, optional selling price/currency/FX, assumptions and exclusions;
- one `LandedCostResult` per offer;
- ranked offer IDs and `ranking_complete`.

The JSON codec serializes Decimal values as strings and persists the complete input snapshot and output. PostgreSQL table `tia_commercial_analyses` has six relational columns: analysis ID, Group ID, Business ID, request ID, analyzed_at and record_json; request-order index supports Business/request/time listing. The record repository is append-only by ID (add/get/list; no update method in the contract).

### 4.3 Calculation semantics

For each offer:
- base price per tonne = quoted price × supplied offer FX rate;
- additional costs = sum of each supplied component amount × its supplied FX rate;
- required component keys absent from the supplied set are recorded as missing;
- if any required key is missing, result is INCOMPLETE and total landed cost and margin are null;
- otherwise total landed cost = base price + additional costs;
- if a selling price is supplied, gross margin = converted selling price − total landed cost; margin percent = margin / converted selling price × 100.

Comparison ranks offers by total landed cost only when every result is structurally COMPLETE. It rejects mixed base currencies and duplicate offer IDs. The code does not independently determine which cost components are legally/operationally required; the scenario caller supplies `required_component_keys`.

**Important interpretation:** COMPLETE means every key supplied as required by that scenario is present. It does not mean the cost model is comprehensive, the inputs are source-verified, customs/tax/freight/insurance have been correctly determined, the FX rate is authoritative, or the offer remains valid. The calculator does not fetch FX, freight, insurance, tax, customs or regulatory inputs.

### 4.4 Repository and transaction boundary

The PostgreSQL analysis adapter persists immutable snapshots and leaves transaction control to the caller. The PostgreSQL runtime composition wires offer, analysis and risk repositories to the exact same caller-provided connection as Foundation, rejecting a different connection identity. The composition does not migrate schemas, commit, start workers or activate providers.

This source-level composition check is not evidence that a production deployment uses the composition or that W1's full shared-UoW/audit acceptance has passed.

## 5. Manual risk review catalogue

`RiskReview` stores review ID, offer ID, exact scope, reviewer ID, review timestamp, disposition, rationale and a non-empty tuple of flags.

Each `RiskFlag` stores risk key, manually supplied severity (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`, `UNKNOWN`), rationale, one or more evidence IDs and optional mitigation text. Dispositions are `PROCEED_TO_NEXT_REVIEW`, `HOLD_FOR_CLARIFICATION`, and `REJECT_OFFER`.

`RiskReviewService.record`:
- loads the offer within the requested Business;
- requires every evidence item in the same Business and exact offer scope;
- requires evidence to identify the same counterparty and have `claim_key == risk_key`;
- creates a reviewer-attributed record.

Severity and disposition are reviewer-entered. No hidden score, automated risk model, legal determination, compliance determination or regulatory clearance is performed. PostgreSQL table `tia_offer_risk_reviews` has six relational columns and stores the complete record in JSON; list-for-offer is Business-scoped and ordered by review time. The inspected TIA facade exposes risk-review recording; the route module reviewed below does not register an offer-risk HTTP route.

## 6. Application permissions, audit and HTTP boundary

| Operation | Facade method | Permission | Audit action / resource |
|---|---|---|---|
| Receive offer | `receive_offer_as` | `tia.offer.receive` | `tia.offer.receive` / `supplier_offer` / offer ID |
| List offers | `list_offers_as` | `tia.offer.read` | `tia.offer.read` / `trade_request` / request ID |
| Analyze offers | `analyze_offers_as` | `tia.analysis.run` | `tia.analysis.run` / `commercial_analysis` / analysis ID |
| Record risk review | `record_offer_risk_review_as` | `tia.risk.review` | `tia.risk.review` / `offer_risk_review` / review ID |

The offer receive facade derives `created_by` from the authenticated Foundation context. Analysis facade verifies all scenario offers have the same exact scope and derives analyst identity from the trusted context. Risk review similarly derives reviewer identity. Each operation wraps the service and Foundation audit helper call in a Foundation repository transaction.

The inspected `src/ai_group_api/tia_commercial.py` registers request/counterparty/evidence/verification/website-inspection routes; it contains no registered offer intake, offer listing, commercial analysis or risk-review HTTP route. These operations are present in the application facade and PostgreSQL composition, but this route module does not expose them as HTTP endpoints. This is a bounded module finding, not a claim that no other API surface exists anywhere in the repository.

D05 EC-08 lists the relevant commercial action values as bounded policy classifications. That policy classification is not proof of durable audit acceptance: W1/#521 remains open, including shared transaction, append acknowledgement/read-back, recovery and audit completeness requirements.

## 7. Evidence lineage and source limitations

### 7.1 Offer source lineage

Offer stores `source_reference`, `original_price_text` and `source_evidence_ids`. Evidence items are checked for counterparty and scope but not field-specific support. The current model does not preserve a per-field origin map such as:
- quoted unit price and currency → exact email/document/page span;
- quantity range → exact source field;
- Incoterm/version and named place/port → exact source text;
- product quality key/value/unit → specification document, method and revision;
- validity and payment terms → exact source passage.

### 7.2 Analysis source lineage

Analysis snapshots retain numeric inputs but no per-input source IDs. A downstream reader cannot distinguish an FX rate from a user-entered estimate, a bank/feed quote, an approved Finance convention or a copied historical assumption unless that information is manually embedded in free-text assumptions. The same limitation applies to freight, insurance, inland transport, port, customs, tax, handling, inspection, financing and other cost components.

The code does not timestamp the effective observation of each cost or FX input separately from the overall analysis timestamp. It also does not retain a policy/convention version or calculation-rule version in the record.

### 7.3 Offer validity and status

`valid_until`, `quoted_at` and `updated_at` are strings; the inspected model does not parse them or evaluate expiry. `OfferStatus` is a controlled enum, but the bounded model/repository path does not provide an explicit lifecycle transition service. Do not infer that NORMALIZED means independently verified or that a non-expired string guarantees supplier willingness or current availability.

## 8. Owner decisions and implementation prerequisites

| ID | Open point | Required decision boundary |
|---|---|---|
| OFR-01 | Field-level mapping from quotation facts to source evidence, including document/page/URL span and extraction method. | TIA Data Owner / D03 provenance |
| OFR-02 | Required quotation evidence for price, currency, quantity, quality, Incoterm, port, payment and validity. | TIA commercial owner; D05 for legal meaning |
| OFR-03 | Append-only immutable supplier OfferRevision snapshots with explicit linear supersession; counter-offers remain separate negotiation proposals. | DEC-TIA-OFR-003 resolves pure domain semantics under DEC-AUTH-004; persistence/API/write activation remains gated by W1/#521, DB2-L/#1358 and TIA Production/#455. |
| OFR-04 | Controlled Incoterm, place, quality taxonomy and UOM conversion authority. | D05 legal meaning; WP1 taxonomy owner; D06 where financial conventions apply |
| ANL-01 | Source lineage for every FX and cost input: source, quote/effective time, currency pair/direction, units, jurisdiction, method and evidence ID. | D06 Finance; D03 provenance |
| ANL-02 | Approved base currency, FX source hierarchy, rate type/time basis, rounding and precision conventions. | D06 Finance; do not infer |
| ANL-03 | Required cost-component sets by product, route, Incoterm and decision purpose; explicit UNKNOWN/INCOMPLETE when unresolved. | TIA commercial owner with D06/D05 input |
| ANL-04 | Versioned calculation method and reproducibility metadata. | D06 Finance and D02 after policy approval |
| ANL-05 | Distinguish estimate, supplier quote, tariff/tax source, actual cost and contractual amount. | D06 Finance; D05 legal/tax interpretation |
| RSK-01 | Controlled risk taxonomy, evidence hierarchy and reviewer authority for each risk class. | TIA commercial owner; D05/D03 specialist boundaries |
| RSK-02 | Review supersession, challenge/appeal and stale-risk recheck workflow. | Product owner / governance |
| API-01 | Decide whether to expose offer/analysis/risk operations through HTTP, and define request/response and error contracts. | D02/W1 after gate closure |
| AUD-01 | Prove durable audit acknowledgement/read-back and same-UoW behavior for each operation. | W1 #521 / D02; no bypass |

No schema, runtime, API, permission, provider or policy changes are authorized or included in this documentation packet.

## 9. Reference tests inspected / identified

- `tests/test_tia_offer_intake.py`: exact request/scope and counterparty evidence checks, duplicate natural source identity, Decimal/currency validation and Business-scoped listing.
- `tests/test_tia_commercial_analysis_records.py`: analysis record and snapshot behavior (identified by bounded repository search).
- `tests/test_tia_analysis_risk_application.py`: trusted application facade, analysis and evidence-backed manual risk review (identified by bounded repository search).
- `tests/test_tia_phase5_end_to_end.py`: request-to-offer-to-analysis/risk/report workflow (identified by bounded repository search).

Tests are inventoried from source; no test execution or CI pass is claimed.

## 10. Explicit non-claims

This document is not:
- evidence that a supplier accepted an order, reserved inventory, guaranteed quality or committed to ship;
- proof that quoted prices, currencies, quantities, Incoterms, ports or quality values are authentic or current;
- an FX, freight, insurance, customs, tax, landed-cost, margin, accounting or investment opinion;
- a complete list of legal/tax/customs costs or proof of regulatory clearance;
- proof that all cost inputs are sourced, that COMPLETE means commercially complete, or that a ranking is a recommendation to transact;
- proof of production deployment, API exposure, audit durability, W1 acceptance or phase acceptance;
- acceptance of WP5, W1, DB2-L, W2–W7 or production release.
