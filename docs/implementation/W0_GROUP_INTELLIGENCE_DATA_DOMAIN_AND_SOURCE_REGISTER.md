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
| Group Strategy & Business Development | `docs/organization/departments/D07_STRATEGY_BUSINESS_DEVELOPMENT_DOS.md`; `src/group_operating_systems/strategy/`; strategy workflow tests | D07 DOS defines opportunity intake/qualification, evidence-linked OpportunityRecord stages, business cases, portfolio oversight and cross-functional evaluation. | D07 DOS says a Group strategic opportunity register needs specification; the TIA commercial pipeline is specialized and is not automatically the Group-wide cross-company opportunity pipeline. |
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
