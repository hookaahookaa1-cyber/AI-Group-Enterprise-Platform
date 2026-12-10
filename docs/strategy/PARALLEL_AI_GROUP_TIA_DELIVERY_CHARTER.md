# Parallel Delivery Charter — AI Group Enterprise Platform & TIA

**Document ID:** DEC-PROGRAM-001  
**Version:** 1.0  
**Date:** 2026-12-10  
**Status:** OWNER-APPROVED DELIVERY DIRECTION — CAPABILITY GAP ASSESSMENT IN PROGRESS  
**Scope:** Delivery sequencing and capability baseline only. This document does not authorize production activation, external communications, paid services, legal commitments, or changes to protected security/governance controls.

---

## 1. Purpose

This decision record establishes that the **AI Group Enterprise Platform** and **Trade Intelligence Agent (TIA)** will be developed through **two coordinated, parallel workstreams**.

The intent is to avoid two failure modes:
1. Delaying all TIA product development until every Group platform capability is complete.
2. Building TIA as an isolated system that duplicates, bypasses, or conflicts with Group identity, authorization, audit, orchestration, data governance, and shared services.

Parallel delivery means concurrent discovery, specification, implementation in bounded environments, and testing where dependencies permit. It does **not** mean that TIA may bypass platform controls or activate blocked production integrations.

## 2. Program structure

### Workstream A — AI Group Enterprise Platform

Build and validate the reusable enterprise foundation, including:
- Group and Company scopes, organizational model, and ownership boundaries.
- Identity, authentication, authorization, role and scope enforcement.
- Audit/event contracts, durable acknowledgement, traceability, and read completeness.
- Shared orchestration, workflow, task/event handling, retries, idempotency, and recovery.
- Governed shared services, provider/API management, secrets/configuration, monitoring, and cost controls.
- Group intelligence and cross-company analytical access, subject to approved identity, authorization, audit, and data-governance controls.
- Company onboarding and reusable enterprise operating capabilities.

This workstream remains subject to the existing W0/W1 gates and their formal acceptance criteria. This charter does not close W0 or W1, waive blockers, or authorize W2.

### Workstream B — TIA Commercial Intelligence & Deal Operations

Build TIA as the first specialized operating business and as a real internal commercial operating system. TIA must progress beyond a search-and-list tool and support the commercial lifecycle from a buyer request or opportunity through sourcing, qualification, supplier engagement, genuine offer collection, comparison, negotiation support, and outcome tracking.

TIA remains a distinct business capability within AI Group. It consumes shared platform capabilities through governed contracts rather than creating an independent parallel enterprise foundation.

## 3. Parallel execution and dependency policy

The two workstreams may progress concurrently:
- TIA requirements, domain model, user workflows, source registry design, research adapters, extraction logic, offer normalization, comparison logic, and test fixtures may be specified and developed in bounded development/test environments.
- AI Group may concurrently implement and validate shared platform contracts and controls.
- TIA may use local mocks, test identities, synthetic fixtures, and explicitly approved development adapters while production-grade shared services are not ready.
- Every dependency on identity, authorization, audit, durable events, data access, secrets, provider management, or production orchestration must be explicit and tracked.
- A mock, prototype, or local test must never be represented as a production-ready shared service or as evidence that a platform gate has passed.

**Production integration rule:** TIA must not use a production path that bypasses Group authorization, audit, scope isolation, data governance, or required operational controls. Runtime activation and migrations remain gated by the relevant platform acceptance decisions.

## 4. TIA required end-to-end capability

The following is the target capability baseline to be translated into traceable requirements, architecture, implementation tasks, and acceptance tests. Listing a capability here does not assert that it is already implemented.

### 4.1 Request intake and qualification
- Accept a buyer request or user-entered commercial opportunity.
- Normalize product, grade, specification, quantity, lot size, destination, delivery terms, target timing, documentation, regulatory constraints, and missing information.
- Preserve buyer requirements and distinguish confirmed facts from assumptions and open questions.
- Support demand-led, capability-led, and hybrid opportunity flows through the same core lifecycle.
- Assign a durable request/opportunity ID and maintain resumable status.

### 4.2 Layered research — not quick-search-only

Research must be systematic, multi-source, iterative, and evidence-led:
1. **Discovery search:** search engines, trade portals, B2B sources, public directories, export-promotion bodies, chambers, industry associations, official registers, statistical sources, and relevant government portals.
2. **Direct source inspection:** navigate company websites and pages such as products, factory, facilities, certifications, exports, quality, contact, and company profile; extract facts and supporting page references.
3. **Deep verification and browser-assisted research:** use browser automation where appropriate to inspect multi-page sites, documents, public registries, source workflows, and permitted public information not exposed in search snippets.
4. **Cross-source corroboration:** compare claims across independent sources, identify contradictions, record evidence gaps, and determine what still requires direct confirmation.
5. **Direct supplier engagement:** contact candidates through permitted published business channels after required human approval, request missing evidence, and obtain supplier-specific answers and offers.

Research depth must be selected according to product risk, transaction value, source reliability, and unresolved evidence gaps. A search result or AI-generated summary is a lead, not verification.

### 4.3 Country & Industry Source Coverage — reuse the Group Research Registry

TIA must use the existing **Group Research & Intelligence source registry owned by D03** as the governed source of record. TIA must not create a second source master or keep an ungoverned private list embedded in prompts or agent code.

The existing Group Research capability already provides:
- `ResearchSource` records with source type, trust tier, source locator, permitted use, terms/license/access/robots policy references, retrieval mode, rate limit, independent review, Owner approval, and version.
- `ResearchProject` records with market, geography, methodology, source allowlist, activity-jurisdiction context, and approval lifecycle.
- `ResearchEvidence` records with source/project linkage, source version, publication/retrieval times, document reference, content hash, extraction method, and independent verification state.
- Governed finding/report workflows with review and approval.

TIA's required increment is to connect commercial requests and research plans to these existing records and ensure that approved sources can be selected by country, region, industry, product, and (where established) HS-code relevance.

The source-coverage view used by TIA should expose, where available:
- Country and relevant region.
- Industry, product, and HS-code relevance, including whether a code is confirmed, provisional, or unresolved.
- Source name, canonical locator, source type, operator/authority, and permitted retrieval method.
- Coverage: companies, factories, exporters, export statistics, licenses, certificates, trade flows, or contacts.
- Geographic and product coverage limitations.
- Trust tier and what the source can actually prove.
- Last reviewed, last successfully accessed, freshness expectations, and known access constraints.
- Terms of use, robots/access restrictions, authentication needs, rate limits, and cost status.
- Evidence fields extractable and known completeness limitations.

If the existing D03 source/project contract lacks country/product coverage metadata or a TIA-to-ResearchProject link, propose an additive, owner-reviewed extension to the existing Group Research model and its acceptance tests. Do not introduce a parallel TIA SourceRegistry, ResearchSource master, or duplicate evidence store.

Source classes should include official export and investment agencies, customs/trade/statistical portals, company and factory registries, chambers, industry associations, sector directories, certification/standards bodies, port/logistics sources, and company-owned sources. A directory listing must not be mistaken for official authorization or independent verification.

The initial pilot source-coverage plan must cover **Peru, Morocco, and Mauritania** for the product/sector in REQ-0001. Source records must be reviewed under the existing D03 source-policy and approval lifecycle; inclusion does not imply that a source has been validated, approved, or is accessible.

### 4.4 Company discovery, identity resolution, and qualification

For each candidate, TIA must:
- Resolve legal/trading names, aliases, domains, locations, and duplicate records.
- Classify the entity as manufacturer/factory, exporter, trader, broker, distributor, agent, or service provider, with evidence and confidence.
- Establish product relevance, production or sourcing capability, capacity, export history where evidenced, and geographic fit.
- Capture public business contacts and their source pages.
- Distinguish confirmed facts, company claims, third-party claims, inferred indicators, and unverified information.
- Preserve evidence provenance, timestamps, source freshness, confidence, contradictions, and reviewer decisions.
- Apply explicit qualification states such as discovered, screened, evidence-backed, independently verified, supplier-qualified, rejected, or pending evidence.

A supplier's own website or self-issued document is evidence of a claim, not automatically independent proof.

### 4.5 Verification and compliance

Verification must be product-, country-, and transaction-specific. It should cover as applicable:
- Legal existence and identity.
- Factory/site existence and manufacturer status.
- Export eligibility and relevant licenses/registrations.
- Product and facility certifications, issuer, scope, validity, and verification method.
- Product specifications, test methods, batch/lot traceability, and independent laboratory evidence.
- Sanctions, adverse information, fraud indicators, and material contradictions, using lawful and proportionate sources.
- Destination-country import requirements and relevant customs/regulatory evidence.

Record what was checked, by whom/which process, against which source, on what date, with what result and limitations. Do not claim regulatory clearance or legal certainty without sufficient authoritative evidence and qualified review.

### 4.6 Outreach, correspondence, and supplier response management

TIA must manage correspondence between the buyer-side requirement and multiple supplier candidates:
- Generate consistent RFQs and tailored supplier questions from the approved request.
- Track each recipient, channel, message version, approval, send state, timestamp, delivery/response state, and follow-up.
- Require explicit human approval before external RFQs or commercial messages are sent, unless a later separately approved policy defines bounded automation.
- Prevent duplicate sends and unsafe retries; uncertain send outcomes must be reconciled before retry.
- Ingest and link replies and attachments to the correct supplier, request, and RFQ.
- Extract quoted values while retaining the original message/document and provenance.
- Identify unanswered questions and prepare follow-ups or negotiation drafts for review.

Do not fabricate supplier responses, imply a message was sent when it was only drafted, or treat an unconfirmed contact as a completed commercial interaction.

### 4.7 Genuine offer collection and normalization

A supplier offer is genuine only when supported by a supplier-originated response or document whose source and relationship to the supplier can be assessed. A web-listed price, indicative marketplace value, generated estimate, or internal calculation is not a supplier quotation.

Each offer must be recorded independently and linked to:
- Supplier identity and qualification state.
- Original email/message/document and receipt evidence.
- Product description, grade, specification, quantity, lot size, and tolerances.
- Price, currency, unit, Incoterm and named place/port, validity, payment terms, and quotation date.
- Available quantity, production capacity, stock status, lead time, shipment window, and delivery schedule.
- Packaging, loading, origin, destination, and logistics assumptions.
- COA/lab report, certificate of origin, export and product documents, and other requested evidence.
- Open deviations, exclusions, conditions, and unverified statements.

Normalize offers without erasing original wording or conditions. Missing values remain missing; do not fill them with invented estimates.

### 4.8 Comparison, landed-cost analysis, and commercial decision support

Compare multiple supplier offers on a like-for-like basis while showing differences and uncertainty:
- Specification and regulatory fit.
- Supplier verification and evidence strength.
- Available quantity and ability to fulfill required lot and annual volume.
- Price and Incoterm comparability.
- Freight, insurance, handling, duties, taxes, inspection, finance, and other costs when reliable inputs are available.
- Estimated landed cost and margin scenarios, with assumptions clearly separated from sourced facts.
- Delivery, payment, validity, documentation, quality, and counterparty risks.
- Sensitivity analysis and unresolved information.

Distinguish a supplier's quoted price from calculated landed cost and internal target/market reference. Do not rank suppliers solely by the lowest nominal price.

### 4.9 Deal lifecycle management

TIA must maintain a durable deal record and state machine covering:
1. Request received / opportunity created.
2. Requirements clarified and approved for sourcing.
3. Research plan and source coverage established.
4. Candidate suppliers discovered and deduplicated.
5. Supplier screening and verification in progress/completed.
6. RFQ prepared, reviewed, approved, and sent.
7. Supplier responses and offers received.
8. Offers normalized, checked, and compared.
9. Shortlist and recommendation prepared.
10. Negotiation and clarification in progress.
11. Commercial terms and counterparties reviewed.
12. Human decision / approval recorded.
13. Handoff to agreed contracting, logistics, payment, and execution parties.
14. Shipment/delivery and post-deal follow-up where in scope.
15. Won, lost, cancelled, on hold, or closed, with reason and outcome.

Support multiple suppliers per request, multiple offers per supplier, revisions, partial quantities, split awards, parallel negotiations, and multiple buyer/supplier relationships where justified. Every transition must be auditable and resumable.

TIA's role must be explicit per deal (for example, trade facilitator, broker/agent, service provider, or another approved role). Do not assume TIA is principal trader, buyer/seller of record, contracting party, or owner of goods. Contractual rights, commissions, fees, and legal entities must be separately documented and approved.

### 4.10 Human control and communications boundary

Human approval remains mandatory for external commercial correspondence and binding commercial decisions under the current baseline. Additional approval gates apply to contracts, commitments, supplier selection, purchase/sale commitments, payments, legal or regulatory declarations, and any action with financial or legal effect.

Drafting, research, extraction, and analysis may be automated within approved limits. Sending, committing, purchasing, signing, paying, or representing a legal status must not be inferred from an analytical recommendation.

## 5. Shared data and platform contracts

- The D03 Group Research & Intelligence registry, source-policy review, ResearchProject, ResearchEvidence, findings and reports are the shared governed research capabilities to reuse; TIA consumes them through approved contracts rather than duplicating source/evidence masters.
- Group-level reusable source intelligence, research methods, and non-restricted commercial knowledge may be shared under approved Group governance.
- Source records, customer/supplier relationships, contracts, transactions, budgets, legal obligations, and execution authority remain attributable to the originating business/entity.
- Cross-company analytical access must use a dedicated, purpose-bound authority and enforce identity, authorization, audit, completeness, and data-governance controls.
- Ordinary Company Agents remain scoped to their Company/Business unless documented authorization grants specific purpose-bound access.
- TIA's production use of shared Group capabilities depends on the corresponding platform contracts being implemented and accepted.

## 6. Delivery sequence

The following sequence replaces any interpretation that all Group platform work must finish before TIA product work can begin. It does not remove platform release gates.

| Stage | AI Group workstream | TIA workstream | Exit evidence |
|---|---|---|---|
| A — Baseline and decomposition | Confirm platform scope, W0/W1 blockers, shared contracts, owners, and acceptance evidence | Convert this baseline into traceable requirements; assess current repository/code; map present/missing/design-only/runnable | Approved dependency map and capability gap assessment |
| B — Parallel foundations | Implement/test bounded identity, audit, workflow, data, and provider contracts | Build domain model, request/deal state machine, D03 Research & Intelligence integration, country/industry coverage metadata, research plan engine, evidence linkage, and test fixtures | Contract tests; TIA component tests in non-production |
| C — Research and verification | Progress authorization, audit completeness, and shared-service readiness | Implement layered discovery, direct website intelligence, source adapters, deduplication, verification workflows, and evidence provenance | Repeatable research runs with source-level evidence and limitations |
| D — Outreach and offers | Validate secure messaging/event/audit paths and approval controls | Implement RFQ drafting/approval, controlled dispatch adapter, response intake, document extraction, and offer normalization | Demonstrated approval-to-send and source-backed offer intake in a controlled test |
| E — Deal analysis and lifecycle | Validate durable orchestration, recovery, monitoring, and access controls | Implement offer comparison, landed-cost scenarios, negotiation tracking, deal state machine, and reporting | End-to-end test across multiple suppliers/offers, with auditable state |
| F — Integration and pilot | Complete required platform acceptance for each production dependency | Integrate TIA only through accepted contracts; execute a bounded shadow/pilot with human approvals | Formal platform and TIA operational acceptance; no unresolved critical blockers |
| G — Expansion | Improve reusable Group services and company onboarding | Expand country/sector source registries and improve commercial learning from outcomes | Measured quality, reliability, cost, and commercial outcomes |

Stages may overlap where there is no unmet dependency. An exit criterion for one workstream must not be treated as satisfied by progress in the other.

## 7. Capability Gap Assessment — mandatory first execution artifact

Before creating or multiplying agents, the next TIA engineering activity is a repository-backed capability gap assessment. It must inspect current code, tests, schemas, workflows, integrations, and deployment/composition paths and classify every required capability as:
- Implemented and tested.
- Implemented but not adequately tested.
- Partially implemented.
- Design/documentation only.
- Missing.
- Blocked by a Group platform dependency.
- Blocked by external provider, legal, access, or cost constraints.

For each gap, record evidence (file, symbol, test, or reproducible behavior), business impact, dependency, priority, acceptance test, and recommended bounded next step. Do not infer implementation from a document or planned architecture.

The assessment must specifically cover country/industry source registry; layered research; browser-assisted website inspection; source provenance/freshness; entity resolution; supplier verification; RFQ approval and delivery-state safety; inbound response/document ingestion; genuine offer provenance; multi-offer normalization/comparison; deal state and audit; recovery/idempotency; and end-to-end orchestration.

## 8. Initial pilot

REQ-0001 remains the first pilot request. Its current recorded buyer status and commercial specifications must be preserved as supplied by the Owner. Do not re-verify a buyer that the Owner has explicitly confirmed as verified unless a later risk-based instruction requires it.

The initial country coverage is Peru, Morocco, and Mauritania. The pilot must test the full chain across multiple supplier candidates and multiple supplier-originated offers. Search results and unconfirmed supplier names do not count as offers. Product-specific technical, laboratory, export, and destination-import requirements must be explicit checks with evidence and unresolved items.

## 9. Governance, safety, and non-authorizations

This charter authorizes documentation, planning, repository inspection, bounded implementation proposals, and non-production development/testing consistent with existing permissions. It does **not** authorize:
- Closing W0 or W1, starting W2, or waiving architecture/security/data-governance acceptance.
- Production deployment, activation, or migration.
- Sending external RFQs, emails, messages, or negotiation communications.
- Paid APIs, subscriptions, infrastructure, purchases, or other spend.
- Creating external accounts or enabling third-party services.
- Legal entity formation, contracts, signatures, binding offers, purchases, sales, payments, or commitments.
- Expanding access to sensitive data or changing security/permission boundaries.
- Publishing public websites, social posts, or external claims.

These actions require their respective explicit approvals and governance gates. Existing W0/W1 status remains unchanged unless separately accepted through the established process.

## 10. Acceptance criteria for this charter

Owner acceptance note — 2026-12-10: The Owner confirmed the two-workstream model and instructed execution. This accepts the program direction and boundaries; it does not constitute production approval or waive any platform gate.

The remaining operationalization criteria are:
- The Owner-approved direction is recorded in the project baseline.
- The TIA capability baseline is mapped to existing project requirements and architecture records.
- The repository-backed capability gap assessment is completed with evidence.
- Every Group dependency has an owner, contract, status, and acceptance criterion.
- TIA's first implementation increments are selected from verified gaps, not assumed gaps.
- No report represents planned, mocked, or partially tested capability as production-ready.

## 11. Relationship to existing project documents

This charter supplements, and where sequencing language conflicts, is intended to supersede the earlier strict sequencing statement in Implementation_Master_Blueprint.md that says “Build Holding Foundation first then activate TIA.” The revised rule is: **develop the Group foundation and TIA capabilities in parallel; activate each production dependency only after its own required platform and operational acceptance gates pass.**

It does not replace:
- 01_MASTER_PROJECT_SPEC.md — TIA product baseline and functional principles.
- Appendix_A_TIA_Expanded_Business_Vision-1.md — expanded business, commercial-network, and deal-role vision.
- AI Group – Organizational & Leadership Manual.md — organizational roles, authority, and shared services.
- Architecture_Master_Register.md — architecture decisions, boundaries, and governance.
- Implementation_Master_Blueprint.md — implementation plan, controls, acceptance, and phases.

Any required changes to those source documents should be made through traceable follow-up updates after this charter is confirmed.
