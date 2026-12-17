# TIA WP-5 Trade Request Field Catalogue — Bounded Slice

**Date:** 2026-12-18  
**Work item:** Issue #1053, WP-5  
**Status:** SOURCE-RECONCILED FIELD SLICE / NOT CLASSIFIED / NOT ACCEPTED  
**Reviewed baseline:** `main` at `3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6`  
**Scope:** `TradeRequest`, nested `ProductRequirements` and `RequestCompleteness`, JSON codec, SQLite/PostgreSQL storage projections, request HTTP schema/response projection and directly observed facade actions.

## 1. Result and boundaries

This slice reconciles the current Trade Request domain model with its JSON serialization, PostgreSQL relational projection, SQLite reference adapter and HTTP request/response surface.

It does **not** assign classification, purpose, audience, retention, transfer, legal-hold, field-level permission or D05 disposition. All field classifications remain **UNASSESSED**. A model field, a JSON key and a relational SQL column are different catalogue locations and are not interchangeable.

The current model has 24 top-level `TradeRequest` dataclass attributes, a seven-attribute nested `ProductRequirements` value and a two-attribute `RequestCompleteness` value. The JSON codec serializes the full snapshot. PostgreSQL relationally projects only seven top-level columns; the remaining domain values reside in `record_json`.

## 2. Source basis and exact blobs

| Source | Blob SHA |
|---|---|
| `src/tia/requests/models.py` | `8358d10e1bbf0d8068ea052e4ae15bd03f2facba` |
| `src/tia/requests/codec.py` | `440dd2bdc1ac8099732e3b675ad462d4e4163e17` |
| `src/tia/requests/repository.py` | `99397cace96c3981886f193a638344ce07180ff1` |
| `src/tia/requests/postgres_repository.py` | `cb4a45e3371183dc8e3e8eb9449acb91abde21be` |
| `src/tia/requests/sqlite_repository.py` | `45179ff2c93a42cf4f54a2758b016125483563a6` |
| `src/ai_group_api/tia_requests.py` | `9cd8122996ac207e2cf98769a3f3ec9992a4b49d` |
| `src/tia/application.py` | `68d85c471f9ae22fd8ad919a4090c5cef13f9da0` |

## 3. Domain field inventory

Classification column is intentionally uniform and unresolved; it is not a proposed classification.

| Domain attribute | Type / observed constraint | JSON path | PostgreSQL relational column | API create input / response |
|---|---|---|---|---|
| `request_id` | string; required | `request_id` | `request_id` (PK) | Generated server-side; returned |
| `scope.group_id` | required Group scope | `scope.group_id` | `group_id` | Caller input; returned |
| `scope.company_id` | optional company scope | `scope.company_id` | `company_id` nullable | Caller input optional; returned |
| `scope.business_id` | exact Business scope required | `scope.business_id` | `business_id` | Caller input; returned |
| `title` | required non-empty string | `title` | `record_json` only | Input max 300; returned |
| `buyer_mode` | `BuyerMode`: buyer_first / seller_first / balanced | `buyer_mode` | `record_json` only | Input default buyer_first; returned |
| `product.product_name` | required non-empty string | `product.product_name` | `record_json` only | Input max 300; returned |
| `product.grade_or_intended_use` | optional non-empty string | `product.grade_or_intended_use` | `record_json` only | Input max 500; returned |
| `product.epa_dha_min_pct` | optional finite Decimal, 0–100 | `product.epa_dha_min_pct` | `record_json` only | Decimal 0–100; returned as decimal string |
| `product.ffa_max_pct` | optional finite Decimal, 0–100 | `product.ffa_max_pct` | `record_json` only | Decimal 0–100; returned as decimal string |
| `product.volatile_moisture_max_pct` | optional finite Decimal, 0–100 | `product.volatile_moisture_max_pct` | `record_json` only | Decimal 0–100; returned as decimal string |
| `product.insoluble_impurities_max_pct` | optional finite Decimal, 0–100 | `product.insoluble_impurities_max_pct` | `record_json` only | Decimal 0–100; returned as decimal string |
| `product.other_requirements` | tuple of non-empty strings | `product.other_requirements[]` | `record_json` only | List max 100; returned as list |
| `target_countries` | tuple of non-empty strings | `target_countries[]` | `record_json` only | List max 100; returned |
| `annual_quantity_tonnes` | optional positive finite Decimal | `annual_quantity_tonnes` | `record_json` only | Optional Decimal >0; returned as decimal string |
| `trial_lot_min_tonnes` | optional positive finite Decimal | `trial_lot_min_tonnes` | `record_json` only | Optional Decimal >0; returned as decimal string |
| `trial_lot_max_tonnes` | optional positive finite Decimal | `trial_lot_max_tonnes` | `record_json` only | Optional Decimal >0; returned as decimal string |
| `destination_ports` | tuple of non-empty strings | `destination_ports[]` | `record_json` only | List max 100; returned |
| `open_questions` | tuple of non-empty strings | `open_questions[]` | `record_json` only | List max 100; returned |
| `status` | `TradeRequestStatus`: draft / incomplete / ready_for_discovery / in_discovery / on_hold / closed | `status` | `status` | Not accepted from create input; returned |
| `version` | positive integer, starts at 1 | `version` | `version` | Not accepted from create input; returned |
| `created_by` | required string; facade replaces HTTP placeholder with trusted actor | `created_by` | `record_json` only | Not accepted from create input; returned |
| `created_at` | string timestamp | `created_at` | `record_json` only | Set by HTTP handler to UTC ISO timestamp; returned |
| `updated_at` | string timestamp; model default empty string | `updated_at` | `record_json` only | Not accepted from create input; returned |
| `completeness.missing_fields` | tuple of strings | `completeness.missing_fields[]` | `record_json` only | Not accepted from create input; returned |
| `completeness.open_questions` | tuple of strings | `completeness.open_questions[]` | `record_json` only | Initialized from input open_questions by the HTTP create handler; returned |
| `trade_type` | `TradeType`: import / export / cross_trade / unspecified | `trade_type` | `record_json` only | Input default unspecified; returned |
| `supplier_countries` | tuple of non-empty strings | `supplier_countries[]` | `record_json` only | List max 100; returned |
| `origin_countries` | tuple of non-empty strings | `origin_countries[]` | `record_json` only | List max 100; returned |
| `buyer_country` | optional non-empty string | `buyer_country` | `record_json` only | Optional, max 120; returned |
| `destination_country` | optional non-empty string | `destination_country` | `record_json` only | Optional, max 120; returned |
| `transit_countries` | tuple of non-empty strings | `transit_countries[]` | `record_json` only | List max 100; returned |
| `selected_operational_modules` | tuple of unique `OperationalModule` enum values | `selected_operational_modules[]` | `record_json` only | List max 7; returned |

**Count note:** The table expands nested `scope`, `product` and `completeness` members into catalogue rows. The 24 top-level dataclass attributes remain the model count; nested member rows do not increase that count.

## 4. Enum and related-model inventory

| Type | Values / fields | Persistence note |
|---|---|---|
| `BuyerMode` | `buyer_first`, `seller_first`, `balanced` | Encoded as string enum at `buyer_mode` |
| `TradeType` | `import`, `export`, `cross_trade`, `unspecified` | Encoded as string enum at `trade_type` |
| `TradeRequestStatus` | `draft`, `incomplete`, `ready_for_discovery`, `in_discovery`, `on_hold`, `closed` | Encoded as string enum at `status`; also relationally projected |
| `OperationalModule` | `shipping_feasibility`, `landed_cost`, `profitability`, `licensing_compliance`, `customs_trade`, `freight_insurance`, `tax` | Array of enum strings |
| `RequestStage` | `initial_discovery`, `product_matching`, `commercial_qualification`, `operational_analysis` | Not a TradeRequest field; used as a product-requirements assessment query parameter |
| `RequestCompleteness` | `missing_fields: tuple[str,...]`, `open_questions: tuple[str,...]` | Nested snapshot object; `is_searchable` is a derived property, not serialized as a field |

## 5. Storage projection and codec semantics

### PostgreSQL migration

The migration `TRADE_REQUEST_POSTGRES_MIGRATIONS` declares `tia_trade_requests` with exactly seven columns:

- `request_id TEXT PRIMARY KEY`
- `group_id TEXT NOT NULL`
- `company_id TEXT NULL`
- `business_id TEXT NOT NULL`
- `status TEXT NOT NULL`
- `version INTEGER NOT NULL CHECK (version >= 1)`
- `record_json TEXT NOT NULL`

It declares `tia_trade_requests_business_request_idx` on `(business_id, request_id)`. The migration verification queries assert seven columns and this index. No foreign key is declared in this migration.

The PostgreSQL adapter uses the relational projection for insert/filter/order/version operations and stores the complete domain snapshot in `record_json`. Its `save` method enforces immutable scope and creator, requires the next version to be exactly `expected_version + 1`, and performs a conditional update on request ID and expected version. The adapter accepts a caller-managed connection and does not commit or roll back.

### JSON codec

- `dump_trade_request` serializes the complete request object as compact, sorted JSON.
- Decimal values are serialized as decimal strings, not floats.
- Enum values are serialized using their string `.value`.
- Tuples become JSON arrays; nested Scope/ProductRequirements/RequestCompleteness become JSON objects.
- `load_trade_request` reconstructs Decimal, enum, tuple and Scope objects. It uses compatibility defaults for some later-added keys (including trade type, geography fields, selected modules and completeness).

### SQLite reference adapter

The SQLite reference adapter creates `tia_trade_requests` with the same seven logical relational fields plus `record_json`; it uses caller-managed SQLite connection and SQLite placeholders. Its presence is reference/test adapter evidence, not proof that a deployed SQLite database is still in production use.

## 6. HTTP and facade trace

### HTTP routes observed in `register_tia_request_routes`

| Method | Path | Handler | Facade method / behavior |
|---|---|---|---|
| POST | `/api/v1/tia/requests` | `create_trade_request` | `create_trade_request_as` or `create_trade_request_idempotently_as` |
| GET | `/api/v1/tia/requests` | `list_trade_requests` | `list_trade_requests_as` |
| GET | `/api/v1/tia/requests/{request_id}` | `get_trade_request` | `get_trade_request_as` |
| PATCH | `/api/v1/tia/requests/{request_id}` | `transition_trade_request` | `transition_trade_request_as` |
| GET | `/api/v1/tia/requests/{request_id}/product-requirements` | `get_product_requirements` | Reads request then calls `assess_product_requirements`; this is a derived assessment response, not a persisted RequestStage field |
| GET | `/api/v1/tia/requests/{request_id}/research-coverage` | `get_research_coverage` | `assess_d03_research_coverage_as`; D03 source fields are a read result, not TradeRequest attributes |

The HTTP request and response models are projections, not independent sources of truth. The create input accepts the commercial/geographic requirements but does not accept `request_id`, `status`, `version`, `created_by`, `created_at`, `updated_at` or `completeness`. The handler creates a new request ID and UTC `created_at`, sets a placeholder creator string, and initializes completeness questions. The trusted facade replaces `created_by` with the authenticated actor before persistence.

When an `Idempotency-Key` is supplied, the facade derives the request ID from actor + exact scope + key, fingerprints the request content and reconciles exact retries; a key reused for different content produces a conflict. Without the key, the HTTP handler generates a random request ID. These are distinct creation paths.

### Permission/action observations

- Create uses exact permission `tia.request.create`; the facade records action `tia.request.create`, resource `trade_request`.
- List and read use permission `tia.request.read`; the facade emits actions `tia.request.list` and `tia.request.read`.
- The API transition handler delegates to `transition_trade_request_as`; the exact action/permission details must be read from that method's body and reconciled with the W1/D05 action register before any policy conclusion.
- The facade audit helper writes a Foundation audit event with Business scope and outcome `completed`. This document does not establish read-back acknowledgement, independent sink durability or full W1 acceptance.

## 7. Unresolved catalogue decisions and acceptance needs

1. D05 / Data Owner must assign field-level classification, purpose, audience, transfer and retention/hold treatment; this document intentionally assigns none.
2. D02 must reconcile all fields and nested keys against the rest of the TIA domain families, all serializers and all API projections.
3. Foundation/policy owners must confirm exact permission and audit policy for every route and transition; the table above is source mapping only.
4. D02 must confirm whether `company_id` optionality and exact Business scope rules remain consistent across all consumers; no scope-policy change is proposed here.
5. Add executable drift tests that compare dataclass/nested fields to codec keys and HTTP projections, without changing runtime behavior.
6. Keep model values, JSON payload paths, relational columns and API projections as distinct catalogue coordinates.

## 8. Explicit non-claims

- No field classification, retention, transfer, audience, purpose, legal hold or field-level permission is approved.
- No schema or runtime change is proposed.
- No claim that PostgreSQL migrations are deployed to production or that a live database matches this source DDL.
- No claim that the API module-level default app exposes TIA routes; TIA route registration occurs only when a TIA application is injected.
- No claim that request creation, list/read or transitions satisfy all W1 audit/authorization acceptance criteria.
- W1/#521 remains OPEN / BLOCKING W2; DB2-L/#1358 remains OPEN; W2–W7 remain NOT ACCEPTED; production/#455 remains gated.

## 9. Follow-on

Extend this same four-coordinate reconciliation (domain attribute, codec path, relational column/index, HTTP projection) to CounterpartyProfile and then EvidenceItem/ClaimAssessment. Do not mark the full WP-5 catalogue complete until every field family and transition has source-backed classification/policy decisions and executable acceptance evidence.
