# W0 — Group Intelligence Data Domain & Source Register

**Status:** Initial bounded source inventory; W0 remains active  
**Date:** 6 December 2026  
**Decision:** DEC-GROUP-004  
**Scope:** AI Group and TIA source domains relevant to Group-wide opportunity intelligence  
**Purpose:** Identify where underlying commercial data currently lives, what can be reused, and what remains unproven before W1 authorization work.

> This is a bounded source/code inspection, not a claim that every repository, external provider, runtime composition or production data store has been enumerated. Source presence and reference tests do not establish production integration or operational acceptance.

## 1. Current verified source domains

| Domain | Current source evidence | What the source supports | Current boundary / gap |
|---|---|---|---|
| TIA counterparties (buyers, suppliers, manufacturers, importers, exporters, distributors, logistics providers) | `src/tia/companies/models.py`; `src/tia/companies/sqlite_repository.py` | Counterparty profiles carry Group/Company/Business scope, role, status, website and source references. The role taxonomy already includes logistics providers. The SQLite reference schema stores group_id, company_id, business_id and record_json. | Business-scoped TIA reference repository; no proof of Group Intelligence cross-company read access or production data integration. A logistics-provider counterparty is not a warehouse/capacity inventory. |
| TIA supplier offers and quotes | `src/tia/offers/models.py`; `src/tia/offers/sqlite_repository.py` | Offer record includes quoted price/currency, min/max quantity, Incoterm/version, delivery port, quality specifications, source evidence IDs, quote time, validity, payment terms, lead time, open questions, version and status. | Reference repository is scope-bound. Cross-company read contract, complete source lineage, and production persistence are not established by this inventory. |
| TIA trade requests / product requirements | `src/tia/requests/` and TIA request-to-report acceptance paths | TIA request processing is the business-specific intake and product requirement path; the Master Project Spec defines the REQ-0001 product/quality/quantity workflow. | Product-to-industry matching and cross-company catalog access need exact model/service mapping; no separate Group-wide product master is assumed. |
| Group Finance | `src/group_operating_systems/finance/sqlite_repository.py`; `docs/organization/departments/D06_FINANCE_ADMINISTRATION_DOS.md` | Finance control records include Group/Company/Business scope, record type, status, version and JSON payload. D06 DOS defines budgeting, cost accounting, unit economics, landed-cost and financial support responsibilities. | Current source is a local/reference SQLite finance-control store. D06 DOS explicitly records production accounting/ERP/banking and several full finance capabilities as gaps; do not treat planned services as implemented. |
| Group Strategy & Business Development | `src/group_operating_systems/strategy/models.py`; `repository.py`; `service.py`; `docs/organization/departments/D07_STRATEGY_BUSINESS_DEVELOPMENT_DOS.md`; `tests/test_strategy_business_development_workflows.py` | A typed `OpportunityRecord` lifecycle exists (Discovered → Research → Qualified → Business Case → Owner Review → Approved/Active/Won/Lost/Rejected), with market sizing, business case, revenue evidence, versioning, source/evidence refs and an authorized service requiring trusted context, scope permission, evidence and approval. `SQLiteStrategyRepository` stores objectives/opportunities/market-sizing/business-case/revenue records in `group_strategy_records` and exposes `list_for_scope`. | This is a real Group Operating System reference capability, so the earlier wording that no Group opportunity record exists is too broad. However, no verified end-to-end Group Intelligence feed links cross-company source records into this pipeline, and no production persistence/composition or central analytical read principal is proven. D07 remains functional owner; no separate new opportunity database is assumed. |
| Group AI Research | `docs/organization/departments/D03_AI_RESEARCH_INNOVATION_TECH_INTELLIGENCE_DOS.md`; `src/group_operating_systems/research/` | D03 provides market/business trend research, evidence appraisal, source freshness, research briefs and opportunity-signal support to Strategy. | Research discovery and evidence methods are not themselves the owner of the Group opportunity pipeline or the cross-company data authorization authority. |
| Warehouse / storage / logistics capacity | Bounded search found TIA counterparty role `logistics_provider`; no dedicated warehouse/inventory/capacity repository was confirmed in the inspected paths. | The Group Intelligence use case requires location, capacity, availability, handling capability, price and service constraints when such records exist. | **UNKNOWN / NOT PROVEN** as an implemented Group source domain. Do not invent a warehouse system. W0 must continue the repository-wide search and, if absent, record it as a capability gap for its proper existing W3/W5 work package. |

## 2. Existing functional ownership

- **D07 Strategy & Business Development:** accountable owner of the Group opportunity pipeline, strategic fit, qualification and proposal synthesis. The Organizational & Leadership Manual §8 explicitly assigns Group-wide portfolio oversight and discovery of integration opportunities between activities.
- **CEO / Group Orchestrator:** coordinates cross-company work and consolidates results.
- **D03 AI Research:** market/sector research, evidence quality and research methods.
- **D06 Finance & Administration:** cost, landed-cost, margin, sensitivity and realized benefit validation.
- **D05 Legal & Governance:** legal/regulatory constraints and required review.
- **D02 Technology & AI Systems:** authenticated identity, backend data access, integration, audit and security controls.
- **Operating company (e.g. TIA):** owns its source records and its own commercial execution.

## 3. Authorization baseline

The existing source model is company/business-scoped. The Group Intelligence Authority introduced by DEC-GROUP-004 is a new, dedicated central analytical principal; it is not implemented by simply reusing an ordinary company Agent identity.

W0 has not found evidence of an existing cross-company full-detail read authorization path. Existing scoped access controls and data isolation remain controlling until W1 designs and verifies the narrow Group Intelligence exception.

The target is not metadata-only or aggregate-only access. When a valid opportunity depends on the identity and real activity of a buyer, the actual product/quality record, the supplier's quote and terms, or another company's warehouse capacity and price, the authorized intelligence workflow must be able to inspect those underlying records and evidence.

Encryption at rest/in transit remains. Any required decryption must occur inside the authorized service boundary; secrets, keys and tokens are not business-intelligence inputs and must not be disclosed to the analytical Agent.

## 4. Required next W0 actions

1. Complete a repository-wide data-domain inventory across TIA, Group Finance, Strategy, Research, Knowledge, Company Factory and shared Foundation records.
2. For every domain, identify source-of-record, schema/model, repository/service, owning Company/Business, Data Owner, Steward, Custodian, classification, evidence references and version/freshness behavior.
3. Trace all read/list/search methods and their current Group/Company/Business filters; distinguish source-level filtering from authenticated authorization.
4. Identify existing APIs/composition roots and whether any production adapter or only reference SQLite/test doubles are present.
5. Enumerate audit events for reads, searches, bulk retrieval and derived opportunity creation; preserve UNKNOWN where event coverage/completeness is not proven.
6. Map the buyer → industry/use case → product/specification → supplier/quote → landed cost → Group asset/logistics synergy → proposal → approved TIA handoff workflow to current source paths and tests.
7. Identify data domains with no current implementation (including warehouse/storage capacity if confirmed absent) and place them in the correct existing W3/W5 work packages without creating a new phase.
8. Reconcile DEC-TIA-DATA-001 / PR #997 with DEC-GROUP-004 and the EC-05/D02 contracts before any runtime authorization changes.

## 5. Acceptance evidence for this W0 register

W0 exit for this workstream requires:
- Every relevant source domain classified as present, partial, absent or unknown with exact source paths and inspected methods.
- A source-of-record and accountable owner for each present domain.
- Exact read-path and authorization-path mapping, including negative/cross-company cases.
- Explicit data classification and permitted use for the central intelligence principal.
- Audit and completeness evidence for every cross-company retrieval path.
- A dependency-safe implementation plan assigned to W1/W3/W5/W6/W7 as appropriate.

**Current disposition:** Initial inventory started; W0 is not closed. W1 remains OPEN / BLOCKING W2. No runtime permission, schema, API, provider, production or external-business behavior was changed.

## 6. W0 source inspection increment — repository-level domain and read-path mapping (6 December 2026)

This increment extends the initial bounded inventory by inspecting the current-main domain models, repository methods and service boundaries. It does not grant access or claim production integration.

### 6.1 Additional verified source domains

| Domain | Exact source paths / repository shape | Data actually represented | Read / authorization boundary and current gap |
|---|---|---|---|
| TIA trade requests and product requirements | `src/tia/requests/models.py`; `src/tia/requests/sqlite_repository.py`; `tests/test_tia_trade_requests.py` | `TradeRequest` stores exact Group/Company/Business scope, buyer mode, product name and intended use, quality thresholds, target countries, annual/trial quantities, destination ports, open questions, lifecycle status and version. | SQLite repository provides `get_for_business`, `get`, and `list_for_business`. The business-specific list is keyed by Business ID; no cross-company Group Intelligence read path is established. |
| TIA discovery candidates | `src/tia/discovery/models.py`; `src/tia/discovery/ingestion.py`; discovery repositories/adapters and tests | Candidate records are produced from source-backed discovery seeds and tied to a TradeRequest scope; a candidate is not automatically a verified buyer, customer or manufacturer. | Candidate ingestion is a TIA discovery workflow. Source verification, legal identity confirmation and conversion to a verified CounterpartyProfile remain separate; no Group-wide customer-activity master is established. |
| Group Strategy / opportunity portfolio | `src/group_operating_systems/strategy/models.py`; `repository.py`; `service.py`; D07 DOS; strategy workflow tests | Existing records include `OpportunityRecord`, `MarketSizingAssessment`, `BusinessCase`, `StrategicObjective` and revenue evidence. Opportunity records carry market, geography, customer problem, buyer segment, proposed solution, source/evidence refs and forecast value. | `SQLiteStrategyRepository.list_for_scope` filters exact Group/Company/Business scope; `StrategyApplicationService` verifies trusted context, permission, evidence and approval. This corrects the earlier assumption that no Group opportunity record exists. What remains unproven is the integrated Group Intelligence ingestion/matching workflow across companies, production composition and the dedicated central principal. Reuse this repository; do not create a competing pipeline. |
| Group Research & Intelligence | `src/group_operating_systems/research/models.py`; `repository.py`; `service.py`; D03 DOS; research workflow tests | Typed records cover approved sources, research projects, captured/verified evidence, findings and reports. Sources carry trust tier, permitted use, terms/license/access/robots references and retrieval mode; evidence carries source URL, publisher, publication/retrieval times, document ref, content hash and source version. | `SQLiteResearchRepository` has exact-scope `list_for_scope` and `list_for_project`; the service is permission/context governed. It supports evidence-led research but does not itself grant cross-company reads or establish an approved live search/source provider. |
| Group Finance controls | `src/group_operating_systems/finance/models.py`; `sqlite_repository.py`; `budgeting.py`; D06 DOS; finance tests | Reference records cover budget requests, commitment requests and cost records with scope, amount/currency, category/vendor/cost-centre refs, evidence refs, approval, status, version and transition history. Budget plans have typed lines and variance calculations. | `SQLiteFinanceRepository` exposes `get` and exact-scope `list_for_scope`; class documentation says it never moves money. It is not a full accounting/ERP, bank, payment or invoice system. D06 DOS describes broader capabilities as target scope, not proof of implementation. |
| Group Knowledge metadata | `src/group_operating_systems/knowledge/models.py`; `sqlite_repository.py`; `service.py`; D04 DOS; knowledge tests | Metadata includes title/category/owner, summary, source/evidence refs, tags, classification (Public/Internal/Confidential/Restricted), audience refs, document refs, retention date, approval, status, version and history. | Repository documentation explicitly says metadata only; document bytes are stored through a separate adapter and are not in this SQLite repository. `list_for_scope` is exact-scope; the service additionally verifies trusted context, permission and classification/audience. No universal cross-company knowledge/document retrieval path is proven. |
| Foundation registry and evidence | `src/group_foundation/application.py`; `evidence.py`; `repository.py`; `sqlite_repository.py`; EC-05 source maps and tests | Foundation is the source for Group/Company/Business and identity/permission/governance records. Evidence metadata binds resource scope, source/uploader, content hash/size, status and evidence references; content is behind a separate `EvidenceContentStore` port. | EC-05 remains a blocker: registration exact-target authorization and cross-store content/metadata ambiguity are not closed; metadata/content access currently has bounded uploader/Owner behavior rather than the new Group Intelligence contract. Existing read methods are not complete-history proofs. W1 must define and verify the central principal's exact scope, audit and document-content access before runtime changes. |
| Group operating work records | `src/group_operating_systems/tasks/sqlite_repository.py`; D01 task/meeting/report modules and tests | Task records carry Group/Company/Business scope, assignee, status, due date, approval ref, version and transition history; meetings/reports provide operational context and source references. | These are operational records, not a substitute for commercial customer/product/inventory systems. Task repository has exact-scope listing; authenticated authorization is a service/caller responsibility. |

### 6.2 Product, buyer-activity and physical-capacity gaps

- The TIA `ProductRequirements` model describes what a buyer/request needs; supplier `OfferQualitySpec` describes offered product attributes. The inspected sources do not establish a canonical Group product master/catalogue with verified product-to-industry applicability across all companies.
- `CounterpartyProfile` stores legal name, country, roles, website, source references and verification status. It does not itself establish the counterparty's detailed manufacturing activity, product consumption, plant profile or current procurement volumes. Those facts must be built from permitted primary/official research evidence and kept distinct as verified fact, counterparty claim, inference or unknown.
- The bounded repository search for warehouse, storage, inventory and capacity terms found no dedicated warehouse/inventory/capacity source model or repository. The logistics-provider role is only a counterparty classification. **Warehouse/storage/capacity remains NOT PROVEN**, not an implemented capability.
- No source inspected proves that the current reference SQLite stores contain production business records, or that cross-company source data is already connected to the Group Intelligence principal.

### 6.3 Reusable workflow now visible in source

The existing pieces support a coherent target flow without a duplicate system of record:

1. TIA TradeRequest captures the buyer's required product/use, quality, quantity, destination and unresolved questions.
2. TIA discovery candidates and CounterpartyProfile capture leads/counterparty identity with source provenance and verification state.
3. D03 Research stores approved source definitions, captured/verified evidence, findings and reports to establish what the counterparty actually manufactures/consumes and the relevant industry.
4. TIA Offer stores supplier product specifications, price, quantity, Incoterm, delivery, validity, payment and lead-time conditions.
5. D06 Finance controls support evidenced budget/cost/commitment and economic analysis; broader landed-cost and complete cost allocation remain bounded by the implemented modules.
6. D07 Strategy's existing OpportunityRecord/BusinessCase is the proposal and qualification destination, with D05 legal and D01/D02 operational/technical inputs as applicable.
7. A future W1-authorized Group Intelligence read service must correlate these existing records and their source evidence across Company scopes. It must not bypass source services, invent a product master, or gain write/external-action authority by implication.

### 6.4 W0 disposition and next actions

**Completed in this increment:** repository-level source paths, principal record shapes, bounded read/list methods and current service authorization boundaries were inspected for TIA requests/counterparties/offers/discovery, D03 Research, D04 Knowledge, D06 Finance, D07 Strategy and Foundation evidence. The Strategy inventory was corrected to acknowledge the existing typed OpportunityRecord and repository.

**Still open for W0:**
1. Finish the source-owner/steward/custodian and data-classification mapping for every relevant domain using the approved AD-003/AD-036 governance model; where the repository does not name an individual, record the functional owner and leave named Data Steward/Custodian **UNASSIGNED / UNKNOWN** rather than inventing appointments.
2. Inspect the complete TIA offer/discovery evidence paths, source documents/content adapters, TIA product/request-to-report matching and relevant service composition roots.
3. The bounded D06/D02 code and DOS review found no implemented physical-asset/warehouse-capacity repository. Confirm whether any existing external/manual source is already used; if not, specify the minimum D06-owned asset/warehouse register with D01 operational inputs and TIA consumption, then place it in the existing W3/W5 work package.
4. Carry the approved DEC-TIA-DATA-001 document and Decision Register entry into the fresh-main W0 documentation increment, explicitly reconciling its ordinary company-agent boundary with the dedicated Group Intelligence exception in DEC-GROUP-004. The original stale PR #997 is not merged.
5. Map the actual read authorization and audit call paths for each source, including search/bulk reads, exact Company scope and negative cross-company tests.
6. Produce the final buyer → industry → product-fit → supplier quote → landed-cost/logistics synergy → D07 opportunity/business case → approved TIA handoff traceability matrix.

**Gate:** W0 remains ACTIVE / NOT CLOSED. W1 remains OPEN / BLOCKING W2. No runtime permission, schema, API, provider, credential, data-transfer, production or external-business behavior changed.

### 6.5 Additional TIA commercial evidence, analysis and Group legal/finance records

| Domain | Exact source paths | Data / function verified | Boundary / gap |
|---|---|---|---|
| TIA counterparty verification | `src/tia/verification/models.py`; `sqlite_repository.py`; `service.py`; verification tests | Criterion-level `VerificationCheck` records link a counterparty to a named criterion, outcome (confirmed/not confirmed/inconclusive/conflicting/outdated/rejected), evidence IDs, rationale, reviewer and review time. The service requires evidence in the same Business scope. | This is criterion-level evidence-backed review, not legal certification. It is Business-scoped; it does not prove cross-company Group Intelligence reads or independently verify facts without source evidence. |
| TIA source evidence and claim assessments | `src/tia/evidence/sqlite_repository.py`; TIA evidence models/tests | `SQLiteTIAEvidenceRepository` stores source metadata and claim assessments with Group/Business scope, subject, claim key and record JSON. | Repository docstring says it does not fetch or validate websites. Source metadata/claim assessments are not the source document bytes; those remain a separate evidence/content concern. |
| TIA commercial analysis | `src/tia/analysis/landed_cost.py`; `records.py`; `repository.py`; `service.py`; analysis tests | Commercial analysis records preserve immutable scenario snapshots linked to offers and request; calculator supports landed-cost scenarios and the service requires all offers in one exact Business/request scope. | No cross-company analysis path is present. Results are only as complete as the recorded offer, freight, cost and other scenario inputs; unknown components cannot be treated as zero or verified. |
| TIA request-to-report aggregation | `src/tia/reporting/service.py`; report repository/models/tests | Report service composes stored requests, discovery candidates, counterparties, source evidence, offers, RFQs, verification checks, commercial analyses and risk reviews for a single Business. It explicitly disclaims legal/regulatory certification and binding commercial authority. | This is a TIA Business report, not the Group-wide opportunity engine. It does not join source records across Company scopes. |
| Group Legal entities, contracts and obligations | `src/group_operating_systems/legal/models.py`; `repository.py`; `service.py`; D05 DOS; legal tests | Scoped records cover legal entities, contracts and compliance obligations. Contract metadata links the counterparty, source document and clause evidence; repository supports exact-scope listing. | The repository is a SQLite reference. Contract/document content is represented by evidence/document references, not exposed as a Group Intelligence read path. Legal review/approval/execution are separate controls; analytical read authority does not grant signature or legal execution. |
| Group Finance invoices and settlements | `src/group_operating_systems/finance/invoicing.py`; `invoice_repository.py`; `invoice_service.py`; finance invoice tests | Typed AP/AR invoices and settlement-evidence records exist, scoped to legal entity and counterparty, with line items, tax, journal, evidence, status and version. The application service verifies trusted context, scope permission, counterparty/legal-entity/tax/ledger/settlement evidence; it records settlements but never executes payments. | Local/reference SQLite; no bank/payment execution. These are useful historical/transactional evidence when populated, but they do not prove a production accounting/ERP or cross-company analytical read service. |
| Evidence content storage adapters | `src/group_foundation/evidence.py`; `filesystem_evidence_store.py`; evidence design and tests | Provider-neutral `EvidenceContentStore` separates scoped bytes from Foundation evidence metadata. A filesystem reference adapter exists and declares durable local writes. | The filesystem adapter explicitly is not a production object-storage decision; it lacks at-rest encryption and enforced retention. No approved production object store, malware scanning, backup/restore or retention integration is established. |

### 6.6 Physical asset and warehouse inventory finding

- D06 DOS lists an **Asset and Administration Register** as a required service, but the bounded code search did not identify an implemented Group physical-asset, warehouse, stock, bin-location, storage-capacity or utilization repository.
- D02 Technology Operations Design separately says technical asset inventory remains unconnected. That is not evidence of a physical warehouse or logistics inventory.
- The only directly confirmed logistics-related TIA model is the external counterparty role `logistics_provider`; it contains no warehouse location, usable capacity, current occupancy, handling capability, availability window or storage tariff.
- Therefore, physical asset/warehouse capacity is now classified **NOT FOUND IN THE INSPECTED IMPLEMENTATION / CAPABILITY GAP CANDIDATE**, rather than an existing system. This is a bounded repository finding, not proof that no external spreadsheet, manual record or uninspected source exists. It should be assigned to the existing D06 asset/administration function with D01 operational inputs and TIA logistics consumption, then placed in the applicable W3/W5 work package after scope and source ownership are confirmed. No new department or phase is created.


