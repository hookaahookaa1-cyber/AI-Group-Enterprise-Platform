# TIA WP-5 Storage, API and Audit Boundary Inventory — Current Main

**Date:** 2026-12-18  
**Work item:** Issue #1053, WP-5  
**Status:** BOUNDED SOURCE INVENTORY / GAP REGISTER — NOT COMPLETE AST CENSUS, SECURITY ACCEPTANCE OR PRODUCTION COMPOSITION  
**Reviewed baseline:** `main` at `3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6`  
**Primary source hashes:** `src/tia/application.py` 68d85c471f9ae22fd8ad919a4090c5cef13f9da0; `src/ai_group_api/app.py` 87a9c4745f31a88dee76e5039c49e6423226cc4c; `src/tia/requests/models.py` 8358d10e1bbf0d8068ea052e4ae15bd03f2facba.

## 1. Executive findings

1. The TIA business domain has provider-neutral repository ports and SQLite/PostgreSQL adapters for the currently inventoried request, counterparty, evidence-association, discovery, offer, RFQ, commercial-analysis, risk-review, report, verification, operational-assessment and D03 project-link stores. The repository rollout is not the same as an accepted production runtime composition.
2. The PostgreSQL adapters generally store a small set of relational identity/scope/filter/version columns plus a `record_json TEXT NOT NULL` payload. Model fields encoded inside JSON are not independently addressable catalogued columns in the reviewed DDL. The catalogue must therefore distinguish **model attribute**, **JSON payload path**, **relational index/constraint column**, and **API projection**.
3. TIAApplication is an injected application facade. It contains 25 `self._audit(...)` callsites (26 textual occurrences including the helper definition), nine direct `self._authorize(...)` occurrences and four `_require_shared_uow(...)` occurrences (including its definition). These counts are a static snapshot, not proof every possible write path is covered.
4. The facade's `_require_shared_uow` rejects split connections only when the Foundation repository exposes a connection. If it exposes no connection, the method returns without proving a shared transaction. This is an important unresolved composition case, not a reason to infer atomicity.
5. `create_app` supports optional TIA injection and verifies that the TIA facade and API share the same FoundationApplication. The module-level default `app = create_app()` is created without TIA injection. A non-test **business/API composition factory does exist** in `src/tia/postgres_runtime.py::build_postgres_tia_composition`; however, the bounded review does not identify an in-repository production deployment invocation or a complete PostgreSQL Agent/Runtime composition. External deployment wiring remains UNKNOWN.
6. The eight documented read/list audit actions occur after the data read/filter. They use Foundation audit append, outcome `completed`, a generated TIA event ID and Business scope. The read and append are not shown as one atomic transaction. The exact action policy disposition is FOUNDATION_ONLY in the referenced W1 decision record, but W1's overall contract remains open.
7. The current evidence is sufficient to define a concrete next inventory and acceptance plan. It is not sufficient to mark WP5-ACC-001/003/004/007 passed, approve any field classification, or close W1.

## 2. Repository-family and physical storage inventory

The following family inventory is grounded in the repository rollout record and inspected PostgreSQL adapters. All PostgreSQL repository constructors accept a caller-managed connection; they do not own commit/rollback. Table and payload observations below describe migration DDL, not a deployed database.

| Family | PostgreSQL table(s) | Relational columns observed in migration DDL | JSON payload / source-of-truth note |
|---|---|---|---|
| Trade Requests | `tia_trade_requests` | `request_id`, `group_id`, nullable `company_id`, `business_id`, `status`, `version` | `record_json`; exact request model includes nested ProductRequirements, trade/geography/quantity fields and lifecycle metadata |
| Counterparties | `tia_counterparties` | `counterparty_id`, `group_id`, nullable `company_id`, `business_id`, `normalized_name`, `country` | `record_json`; uniqueness on Business + normalized name + country; no FK is declared in this table's inspected migration |
| Evidence associations | `tia_source_evidence`, `tia_claim_assessments` | Evidence: ID, Group/Business, subject type/ID, claim key, collected time. Assessment: ID, Group/Business, subject type/ID, claim key, assessed time | Each has `record_json`; TIA associations/references, not D03 evidence master |
| Discovery candidates | `tia_discovery_candidates` | candidate ID, Group/Business, request ID, normalized name, country, normalized country | `record_json`; unique Business + request + normalized name + normalized country |
| Supplier offers | `tia_supplier_offers` | offer ID, Group/Business, request ID, counterparty ID, source reference, status, version | `record_json`; unique Business + request + counterparty + source reference |
| RFQ drafts | `tia_rfq_drafts` | RFQ ID, Group/Business, request ID, counterparty ID, status, version | `record_json`; RFQ draft only; no dispatch table/behavior in this repository |
| Commercial analysis | `tia_commercial_analyses` | analysis ID, Group/Business, request ID, analyzed time | `record_json`; immutable analysis snapshot |
| Risk reviews | `tia_offer_risk_reviews` | review ID, Group/Business, offer ID, reviewed time | `record_json`; manual/evidence-backed review, no scoring/legal determination |
| Verification checks | `tia_verification_checks` | check ID, Group/Business, counterparty ID, criterion key, reviewed time | `record_json`; criterion-level human-reviewed evidence record |
| Operational assessments | `tia_operational_assessments` | family exists in rollout inventory; inspect exact adapter DDL in follow-on AST/DDL census | Model/codec-backed assessment; no customs/tax/legal clearance inference |
| Reports | `report_id`, `group_id`, `business_id`, `request_id`, `generated_at` | `record_json`; index `ix_tia_reports_request_order` on `(business_id, request_id, generated_at DESC, report_id)` |
| D03 project-version links | `link_id`, `request_id`, `request_version`, `project_id`, `project_version`, `group_id`, `company_id`, `business_id`, `created_by`, `created_at` | No JSON payload column; unique `(group_id, company_id, business_id, request_id, request_version)` and unique `(group_id, company_id, business_id, project_id, project_version)`; two matching request/project lookup indexes. TIA stores immutable references; D03 remains canonical for research masters |

**Interpretation:** this remains a bounded column catalogue, not the complete schema/field catalogue. The exact migration descriptors for operational assessments, reports and D03 links have now been inspected and added above. Agent/Runtime stores and any remaining adapters still require their own DDL-to-model/codec reconciliation. Model attributes encoded in JSON remain distinct from these relational columns.

### 2.1 Implication for the field catalogue

Each future catalogue row must identify at least four distinct locations:

- **Domain attribute:** e.g. `TradeRequest.product.epa_dha_min_pct`.
- **Serialization path:** corresponding JSON key/path in the codec payload.
- **Physical relational column:** if separately projected/indexed (e.g. `business_id`, `status`, `version`).
- **Read/write surface:** exact service/facade/API route and caller authorization.

Do not label a JSON field as a first-class SQL column unless the migration actually declares it. Do not assume the payload JSON path is independently indexed, constrained or protected by column-level database policy.

## 3. Application facade and authorization boundary

The inspected `src/tia/application.py` defines TIAApplication with injected repositories/services for requests, counterparties, evidence, discovery, verification, website inspection, RFQ, offers, commercial analysis, risk reviews, reporting, operational assessment and D03 research integration.

Observed static counts in the exact reviewed file:

| Source pattern | Count | Interpretation |
|---|---:|---|
| `self._audit(` | 26 occurrences | 25 callsites plus helper definition |
| `self._authorize(` | 9 occurrences | Direct helper use only; protected-operation authorization is also called directly in code and must be separately enumerated |
| `_require_shared_uow(` | 4 occurrences | 3 invocations plus helper definition |
| `.transaction()` | 30 occurrences | Includes nested transaction/savepoint calls; not a count of distinct operations or proof of all-store atomicity |

The facade docstring says repositories are not authorization boundaries and protected operations require Foundation-issued trusted context, exact Business scope and active Owner-governed permission grant. Repository adapters must remain internal to this trusted boundary.

### 3.1 Shared connection guard — important limitation

The helper checks the Foundation repository's `connection` attribute. If it is absent, the helper returns without comparing the injected TIA repositories. If present, each supplied repository must expose the identical connection object (or a `db` fallback). This is a useful guard for a proven same-connection topology, but it is not a general transaction protocol for independent stores.

The persistence inventory already states that TIA and Foundation may be independent stores and that cross-store atomicity is not established for all runtime compositions. Where one physical transaction is not proven, use only an accepted durable source-outbox plus append-or-confirm/acknowledgement/reconciliation protocol. Do not improvise an outbox or mark an operation successful on an UNKNOWN commit/audit result.

### 3.2 Request creation protected-operation slice

The current request-create path uses `tia.request.create`, an actor/scope/key-bound deterministic request ID, a canonical request fingerprint and replay reconciliation. The facade branches on the Foundation repository's `audit_append_staged_is_atomic` capability. This is a narrow operation-specific implementation; it must not be generalized to every mutation without verifying each repository, audit and transaction contract.

## 4. API composition and read-audit observations

`src/ai_group_api/app.py`:
- accepts optional `tia_application`;
- requires a Foundation application if TIA is injected;
- checks identity equality between `tia_application.foundation` and the API's Foundation application;
- installs correlation middleware;
- the module-level default ASGI app is created with `create_app()` and no TIA argument.

The earlier broad statement that no non-test in-repository TIAApplication composition root exists is corrected by the additional source inspection: `src/tia/postgres_runtime.py` defines `build_postgres_tia_composition`. The factory constructs the 11 listed PostgreSQL business repositories (TradeRequest, Counterparty, Evidence, Discovery, Verification, Offer, RFQ, CommercialAnalysis, RiskReview, OperationalAssessment and Report), composes their services into `TIAApplication`, and calls `create_app(..., tia_application=tia_application)`. It rejects a non-psycopg-like connection, requires `foundation_application.repository.connection is connection`, and checks each business repository retains that exact connection. It does not apply migrations, close/commit the connection, start workers, activate providers or perform outbound commercial actions. Its docstring leaves connection lifecycle, schema preparation and authentication configuration to the caller. The bounded call-site review still does not identify a production deployment invocation. The factory does not compose the Agent/Runtime participants listed in the DB2-L inventory (task store, tool/model invocation ledgers, model usage guard/audit relay, reconciliation/overrun, Discovery tool adapter and worker/ToolRegistry). Therefore: business/API composition factory = PRESENT; production deployment wiring = UNKNOWN; full governed PostgreSQL Agent/Runtime composition = NOT IDENTIFIED / BLOCKED. TIA route exposure and production activation remain UNKNOWN.

The current W1 D02 revalidation documents eight read/list operations whose audit append follows the data read:

| Action | Operation | Read/filter before append | Event resource |
|---|---|---|---|
| `tia.request.list` | list requests | Business-scoped request list | `trade_request_collection` |
| `tia.request.read` | read request | Business-scoped request read | `trade_request` |
| `tia.discovery.candidates.list` | list candidates | request read, candidate list and exact-scope filter | `discovery_candidate_collection` |
| `tia.counterparty.read` | read counterparty | counterparty get | `counterparty` |
| `tia.evidence.list` | list evidence | counterparty read, evidence list and exact-scope filter | `evidence_collection` |
| `tia.verification.list` | list verification | counterparty read and verification list | `verification_check_collection` |
| `tia.rfq.read` | read RFQ | RFQ get | `rfq_draft` |
| `tia.offer.read` | list offers | offer list for request | `trade_request` |

The referenced revalidation records: authenticated employee actor; `scope_key=business:{business_id}`; `outcome=completed`; generated `tia-audit:{uuid4().hex}`; no explicit correlation argument; action policy FOUNDATION_ONLY under the cited FND-062 disposition. Read/list data retrieval and Foundation audit append are not enclosed in a single explicit UoW in the inspected sequence.

**Not established by this table:** append acknowledgement/readback semantics, durable producer identity, correlation provenance, failure behavior for every route, or production route activation. W1 remains the controlling acceptance gate.

## 5. D02 follow-on inventory required

This document is not the complete static/call-site census. The remaining work must be executed in bounded, reviewable slices:

1. **DDL census:** enumerate all `*_postgres_repository.py`, `*_postgres_link_repository.py`, migration tuples and SQLite constructor DDL; emit exact table/column/index/constraint inventory.
2. **Model/codec reconciliation:** parse dataclass fields, enums, nested value objects and codec dump/load keys; report fields missing from serialization and serialized keys not in models.
3. **Repository consumer census:** find every repository constructor, direct `sqlite3.connect`, direct SQL/DDL and repository Protocol consumer across src/tests/scripts; classify production, test, migration and tooling callsites.
4. **Facade/action census:** enumerate every public `*_as` operation, required permission string, scope derivation, repository calls, transaction owner, audit action, event resource, idempotency and failure/UNKNOWN behavior.
5. **API surface census:** enumerate each registered TIA route, HTTP method, input/output schema, facade method and dependency; distinguish injected test app from default app and deployment entrypoints.
6. **Audit/correlation census:** trace event creation through Foundation append, outbox, relay, acknowledgement/readback and correlation propagation for every operation.
7. **Acceptance linkage:** map every actual field and transition to TR/AD/DEC, exact permission, approved D05 classification/handling, evidence, audit event and executable positive/negative test.

No schema change or runtime rewrite should be used to compensate for missing inventory evidence.

## 6. Acceptance blockers and owner boundaries

| Gap | Owner | Required evidence before closure |
|---|---|---|
| Complete actual field/DDL/codec inventory | D02 + relevant Data Owners | Machine-generated reconciled catalogue with source hashes and drift report |
| Exact public operation-to-permission mapping | D02 / Foundation; policy owner as applicable | Permission catalogue IDs, trusted scope derivation and positive/negative tests |
| Cross-store TIA write + Foundation audit protocol | D02 / Foundation | Same physical UoW proof per path or accepted outbox delivery/ack/reconciliation contract |
| Read-after-access audit semantics | D02 / Foundation | Accepted read audit ordering, failure, append/readback and correlation tests |
| Field classification, audience, purpose, transfer, retention, legal hold | D05 + relevant Data Owner | Explicit policy and field-level decisions; currently UNASSESSED/OPEN |
| Production TIA API/runtime composition | D02 + Foundation + operational owner | Concrete composition root, workload identity/grants, deployment/service graph and runtime acceptance; currently UNKNOWN |
| Agent/Runtime stores and direct SQLite consumers | D02 | Complete static/constructor/call-site census; #1358 remains open |

## 7. Current disposition

- Documentation/source inventory only.
- No schema, API, permission, provider, runtime, migration, production or external-data change.
- PostgreSQL business adapters and their conformance history do not establish production composition or cross-store audit atomicity.
- TIA field classifications remain UNASSESSED; no transfer, retention, audience or field permission is approved.
- W1 / #521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.
- This document does not close #1358, #1329, #1053 or any acceptance gate.

## 8. Source basis

- `docs/implementation/TIA_PERSISTENCE_INVENTORY_AND_TRANSACTION_BOUNDARIES_2026-12-11.md` — repository-family rollout and cross-store boundaries.
- `docs/implementation/W1_D02_TIA_API_COMPOSITION_READ_AUDIT_CORRELATION_REVALIDATION_2026-12-10.md` — API composition, eight read/list audit paths and correlation limitations.
- `docs/governance/TIA_DATA_CLASSIFICATION_WORKING_MATRIX.md` — field classification and model-family limits.
- `src/tia/application.py` — current facade, trusted context, authorization, shared-UoW helper and audit callsites.
- `src/ai_group_api/app.py` — optional TIA injection and Foundation identity check.
- PostgreSQL repository adapters listed in §2 — table/column/index migration descriptors and record_json codecs.

This is a bounded source review at the stated main SHA. It is not a complete AST/static-analysis run, live database inspection, deployed API test, external environment audit or production readiness assessment.


## 9. Composition-factory correction — 18 December 2026

A focused re-fetch of `src/tia/postgres_runtime.py` (blob SHA `378550b6be2b34b7dce108f144608afe503ed540`) establishes a concrete non-test business/API composition factory. This section supersedes any earlier sentence in this document that could be read as saying no TIA composition factory exists.

| Question | Evidence-backed disposition |
|---|---|
| Is there a PostgreSQL TIA business/API composition factory in source? | **PRESENT** — `build_postgres_tia_composition(connection, foundation_application=...)`. |
| Which business repositories does it compose? | 11: trade requests, counterparties, evidence, discovery, verifications, offers, RFQs, commercial analyses, risk reviews, operational assessments and reports. |
| Does it compose services and the TIA facade? | Yes — constructs discovery, verification, website inspection, offer intake, commercial analysis, risk review, operational assessment and reporting services, then injects them into `TIAApplication`. |
| Does it expose the TIA API routes? | Yes — passes the composed facade to `create_app(..., tia_application=tia_application)`; `create_app` registers request, commercial, outreach, analysis and reporting routers. |
| What connection guard is present? | Requires `foundation_application.repository.connection is connection`; each of the 11 repositories must retain the identical connection object. An optional research-project-link repository is also checked for exact connection identity. |
| Does it manage schema or connection lifecycle? | No — schemas must already be prepared; connection lifecycle remains caller-owned; the factory does not migrate, commit, close, start workers or activate providers. |
| Is it invoked by a production deployment in this repository? | **NOT IDENTIFIED** in the bounded source/call-site evidence reviewed here. This is not proof external deployment wiring is absent. |
| Does it compose the complete PostgreSQL Agent/Runtime? | **NO** — the factory's repository map is the business/API set above; it does not construct the Agent/Runtime task, tool/model invocation, model-usage, audit-relay, reconciliation/overrun and worker/ToolRegistry participants. The separate DB2-L census still finds no accepted full PostgreSQL Agent/Runtime production composition. |

This correction narrows the conclusion; it does not change any gate. Business/API factory presence does not establish production invocation, workload identity/grants, read/write audit acknowledgement, cross-store atomicity for every path, Agent/Runtime migration, worker activation or production acceptance. W1/#521, DB2-L/#1358 and production/#455 remain open/gated.


## 10. Additional exact DDL extraction — 18 December 2026

The following migration descriptors were re-fetched from current `main` and inspected directly:

| Source | Blob SHA | Migration/table |
|---|---|---|
| `src/tia/analysis/operational_postgres_repository.py` | `4eb0deaa774c41e648d10455712ca0d7eb994388` | `OPERATIONAL_ASSESSMENT_POSTGRES_MIGRATIONS` / `tia_operational_assessments` |
| `src/tia/reporting/postgres_repository.py` | `c6deed58679493862f4cc86ed479d99eb46e9ae0` | `TIA_REPORT_POSTGRES_MIGRATIONS` / `tia_reports` |
| `src/tia/research_integration/postgres_link_repository.py` | `7ae170a1caddf069830533bcf3d20154e2107c03` | `TIA_D03_LINK_POSTGRES_MIGRATIONS` / `tia_d03_research_project_links` |

Observed details:
- Operational assessments declare seven relational columns, one primary key, one unique constraint on Business/request/version and a descending request-version index. The payload remains `record_json`.
- Reports declare six relational columns, one primary key and a request-order index. The payload remains `record_json`.
- D03 links declare ten relational columns, a primary key, two scope-qualified unique constraints and two scope-qualified lookup indexes. The link table has no `record_json`; its stored row is the immutable TIA-owned request-version ↔ D03 project-version reference.
- The corresponding migration verification queries assert expected column/index presence. These are source-level migration definitions, not live-schema inspection or proof a particular deployment has applied them.

This extraction closes only the three previously uninspected business-table DDL rows in §2. It does not complete the Agent/Runtime DDL inventory, model/codec reconciliation, field classification, authorization mapping or production verification.


## 2026-12-27 — Research Lead persistence boundary review (proposal only)

- `CountryDeskSearchLead` / `CountryDeskSearchResult` are currently ephemeral projections from Group Search. `TIAApplication.run_research_desk_as` and `_run_group_search_request_as` return the execution and audit the business action; they do not persist the lead projection or run coverage.
- `DiscoveryCandidate` is a structured pre-counterparty identity record requiring legal name, country, roles, source URL and source name. It is not an appropriate sink for raw SearchLead title/snippet results.
- The current ownership register assigns Counterparty identity/roles/capability to the TIA Counterparty Registry and Source Evidence/Claim Assessments to the TIA Evidence Registry. Raw Research Leads are a distinct observation and must not be misrepresented as either verified identity or source evidence.
- The WP5 inventory currently has `tia_discovery_candidates`, but no Research Desk Lead/Run persistent record family. The AD-023 full decision artifact was not found in this repository; the ownership register still marks Product/Service identity and cross-Business reuse boundary unresolved. No Product/Service master persistence is proposed.
- The data-classification working matrix still has no approved classifications; retention/legal hold remains open; source freshness requires source/field-specific policy and no universal TTL is authorized. A lead linked to a TradeRequest can reveal commercial sourcing intent even when its URL is public.
- Proposal only: create a separate TIA Research Lead observation store, LEAD_ONLY / identity UNRESOLVED / source policy UNKNOWN / no Counterparty link. Default persistence would omit raw query text, provider response bodies and snippet text (retain snippet digest/length only). No persistence without approved classification, retention and freshness policy references.
- Discovery must remain productive: absent persistence policy, return leads and coverage normally as ephemeral results; persistence failure must not suppress successful leads. D03 source-policy unknown/denied only blocks the protected retrieval operation.
- Design packet: `docs/implementation/TIA_RESEARCH_LEAD_PERSISTENCE_AND_DATA_OWNERSHIP_REVIEW_2026-12-27.md`. No schema, API, permission, runtime or production change is included in this review.
