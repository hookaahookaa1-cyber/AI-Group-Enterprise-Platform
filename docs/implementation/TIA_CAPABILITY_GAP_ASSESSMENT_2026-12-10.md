# TIA Capability Gap Assessment — Initial Repository Baseline

**Document ID:** TIA-GAP-001  
**Version:** 1.0  
**Assessment date:** 2026-12-10  
**Repository baseline:** `main` after DEC-PROGRAM-001 Owner approval; source tree inspected at the 2026-12-10 baseline  
**Status:** BOUNDED SOURCE-TO-CODE ASSESSMENT — NOT OPERATIONAL ACCEPTANCE  
**Related decision:** DEC-PROGRAM-001 — Parallel AI Group & TIA Delivery Charter  
**Purpose:** Establish what TIA demonstrably has in source and tests, what is only a contract/design, what is missing, and what is blocked by platform or external dependencies.

---

## 1. Executive finding

TIA is **not an empty project**. The repository contains a substantial, modular reference implementation for request intake, counterparties, evidence, website inspection, criterion-level verification, RFQ drafting and approval handoff, offer records, landed-cost analysis, risk review, reporting, agent task execution, provider governance, and authenticated API route adapters.

However, the repository does **not yet demonstrate a live, autonomous commercial research and deal-operation system**. The most important distinction is:

- TIA has a number of domain services, persistence adapters, API route adapters, provider contracts, task-runtime components, and deterministic tests. In addition, AI Group already has a separate D03 Research & Intelligence capability with a governed source registry, research projects, evidence, findings, and reports.
- It does not demonstrate TIA integration with D03's governed source registry and research projects, country/industry coverage metadata for the pilot, concrete live search and browser providers, autonomous multi-source deep research, independent automated registry verification, outbound RFQ transport, inbound email/document ingestion, supplier-originated offer authentication, or a complete deal/negotiation/fulfillment state machine.
- A production TIA application/API composition root was not identified in the bounded current-main review. The default ASGI application is created without a TIA application, so the default app does not register TIA routes.
- The tests demonstrate bounded reference flows using fake adapters and controlled fixtures. They do not establish real supplier discovery, real supplier contact, genuine received quotations, or production operation.

**Conclusion:** TIA has a useful foundation to build on, but the key missing capability is the connected research-to-commercial-execution chain. The next work should connect and extend existing modules, not multiply agent roles or create duplicate domain masters.

## 2. Assessment method and confidence

The assessment reviewed the current repository tree (1,110 paths), the TIA source modules, TIA API route adapters, relevant tests, and the current implementation/architecture/governance records. Key inspected sources include:

- `src/tia/requests/`, `companies/`, `discovery/`, `evidence/`, `website_intelligence/`, `verification/`, `outreach/`, `offers/`, `analysis/`, `reporting/`, and `agents/`.
- `src/ai_group_api/app.py` and `src/ai_group_api/tia_*.py`.
- TIA-focused tests including `test_tia_end_to_end.py`, `test_tia_phase5_end_to_end.py`, `test_tia_runtime_composition.py`, discovery, website, verification, RFQ, offer, and API tests.
- `docs/implementation/W1_D02_TIA_API_COMPOSITION_READ_AUDIT_CORRELATION_REVALIDATION_2026-12-10.md`.
- `docs/implementation/TIA_COMMERCIAL_DOMAIN_SOURCE_TO_CODE_REVIEW_2026-12-09.md`.
- `docs/implementation/TIA_COMMERCIAL_DOMAIN_IMPLEMENTATION_PACKAGE_MAP_2026-12-09.md`.
- `docs/architecture/TIA_SEARCH_BROWSER_PROVIDER_INDEPENDENCE_AUDIT_2026-11-29.md`.
- `docs/governance/TIA_SOURCE_FRESHNESS_AND_OFFER_VALIDITY_WORKING_MATRIX.md`.
- `docs/implementation/PHASE6_OPERATIONAL_ACCEPTANCE_GAP_MATRIX.md` and repository `README.md`.

Classification meanings:

- **Implemented — reference level:** source behavior and relevant tests exist; this does not mean production-connected.
- **Partial:** a useful bounded part exists, but one or more essential end-to-end behaviors are missing.
- **Design/contract only:** an interface, proposal, role catalogue, or policy matrix exists without a complete executable capability.
- **Missing:** no corresponding TIA runtime capability was identified in the bounded source inspection.
- **Blocked:** a dependency or governance gate prevents production use, regardless of source-code presence.

This is a source inspection, not a full independent security review, not a live-provider exercise, and not an exhaustive execution of every TIA test. The documentation-only PR CI run passed the configured Final Enterprise Batch Acceptance workflow; that workflow is not the entire TIA test suite and did not exercise live external providers.

## 3. Capability matrix

| Capability | Current classification | What the repository demonstrates | Gap / limitation |
|---|---|---|---|
| Buyer request intake | **Implemented — reference level** | `TradeRequest` models, SQLite repository, lifecycle/completeness rules, authenticated create/list/read/transition API routes. | Completeness is currently narrow (notably target countries and annual quantity). Full product-specific validation, clarification workflow, and approved requirement-change control need further coverage. |
| Counterparty registry | **Partial** | Business-scoped counterparty records, roles, website/source references, normalized legal name, and deterministic duplicate handling. | Normalization does not resolve aliases, parent/subsidiary relationships, multiple domains, or authoritative legal identity. A role such as manufacturer/exporter remains an assertion until supported by independent evidence. |
| Discovery ingestion | **Partial** | Provider-neutral discovery contract, candidate records, duplicate suppression, source references, request-state guard, and a versioned provider registry/ToolBroker invocation path. | `DiscoveryIngestionService` ingests sourced candidates; it does not itself search. Bounded current-main code search found provider registrations only in tests, not a production registration/composition. No concrete production search adapter was identified. |
| Country & Industry Source Coverage | **Group capability implemented — TIA integration/coverage partial** | D03 already has `ResearchSource`, `ResearchProject`, `ResearchEvidence`, `ResearchFinding`, and `ResearchReport` models, a scoped SQLite repository, a governed application service, source-policy checks, independent review, Owner approval, source trust tiers, retrieval/robots/license constraints, source version and content hash. | TIA does not yet link a TradeRequest/research plan to D03 ResearchProject records or select approved sources by country/region/industry/product/HS-code coverage. The current `ResearchSource` model does not itself expose all TIA commercial coverage dimensions. No validated Peru, Morocco, Mauritania source coverage set was identified. Do not build a duplicate TIA source master. |
| Layered research planner | **Missing / partial foundations** | Separate discovery and website-intelligence modules; agent catalogue describes iterative research and source-quality responsibilities. | No end-to-end planner was identified that selects source families by country/product, sequences research layers, tracks coverage, retries gaps, and produces a completeness report. |
| Website intelligence | **Partial** | Bounded public HTTP fetcher with pinned-IP/redirect validation and URL policy; deterministic HTML parser; structured observations persisted as evidence. | Current path is direct bounded HTTP + static HTML parsing. It is not a general browser automation system, JavaScript-rendered site inspector, or systematic multi-page/site-map crawler. |
| Evidence provenance | **Implemented in D03; partial in TIA integration** | TIA `EvidenceItem` preserves scope, subject, claim key, source URL/name, collection time, observation, polarity, and linked assessments. D03 `ResearchEvidence` additionally supports source/project linkage, source version, publication/retrieval times, document reference, content hash, extraction method, and independent verification. | TIA does not yet consistently link its commercial evidence to D03 ResearchEvidence/document objects or reuse D03 source-policy and evidence-capture verification. TIA's local evidence record alone lacks the richer document/hash/source-version fields. |
| Source freshness & offer validity | **Design/working matrix only** | Timestamp fields and `valid_until` are represented; a working review matrix defines FRESH, STALE, UNKNOWN, CONFLICTING, EXPIRED OFFER, and RECHECK REQUIRED states. | No approved age thresholds or complete automatic enforcement rules. The working matrix explicitly leaves policy thresholds and enforcement OPEN. |
| Supplier verification | **Partial** | Criterion-level verification records require evidence linked to the exact counterparty and claim; outcomes include confirmed, not confirmed, inconclusive, conflicting, outdated, rejected, and unverified. | Verification is a record/review service, not an autonomous official-registry, export-license, certification-issuer, factory, or sanctions verification engine. It does not itself establish legal eligibility. |
| RFQ drafting and approval | **Partial** | RFQ draft records, lifecycle transitions, Foundation approval-request reference, authenticated create/read/submit-for-approval API. | No outbound email/WhatsApp/Telegram transport or delivery receipt path was identified. RFQ tests explicitly assert that no dispatch state is defined. |
| Outbound correspondence | **Missing as connected transport** | Role catalogue and tool contracts describe draft/approval/send-after-approval behavior and prohibit unapproved dispatch. | No connected sender, durable dispatch outbox, recipient resolution, provider acknowledgement, delivery reconciliation, or safe retry implementation was identified for TIA production use. |
| Inbound supplier response | **Missing as connected intake** | Offer API accepts structured offer fields and evidence references; RFQ and offer records can be linked to counterparties and requests. | No connected mailbox/message intake, reply threading, attachment capture, document parsing, supplier-origin authentication, or automatic response-to-RFQ correlation was identified. |
| Genuine offer capture | **Partial** | Structured Offer records retain supplier, request, price, currency, quantity, Incoterm, delivery port, quality specs, quote time, validity, payment terms, lead time, open questions, and source evidence IDs. | API creation is structured/manual. A source reference and evidence link do not independently prove the message/document originated from the supplier or that the quoted capacity/availability is genuine. |
| Offer normalization and comparison | **Partial** | Typed offer model and commercial analysis service compare multiple same-request/same-scope offer scenarios; landed-cost calculator records assumptions and excluded costs. | FX rates and cost components are supplied to the analysis, not sourced live. No integrated freight, insurance, customs, duty, tax, port, or regulatory data source was identified. |
| Risk review and reporting | **Implemented — reference level** | Evidence-linked risk flags/dispositions and persisted TIA report records with open items and evidence references. | Quality depends on evidence quality and manually supplied analysis; not a substitute for external due diligence or an operational decision authority. |
| End-to-end deal lifecycle | **Partial / major gap** | Request, discovery, RFQ, offer, analysis, risk, and report records form a testable request-to-report reference flow. The Group D07 OpportunityRecord is a separate canonical Group opportunity capability. | No unified TIA Deal aggregate/state machine was identified for supplier negotiations, revised offers, split awards, buyer/seller approvals, contract handoff, shipment/delivery, commissions/fees, and won/lost closure. The TIA-to-D07 linkage contract (including cardinality and lifecycle synchronization) remains unresolved; do not create a second Group opportunity master. |
| Agent role catalogue | **Design/contract + tests** | Seven logical profiles and nine skills are registered and validated: Orchestrator, Request Manager, Discovery, Website Intelligence, Verification, Outreach, and Commercial Analyst. | Catalogue is declarative. Capability labels do not instantiate agents, grant permissions, connect tools, or prove autonomous task execution. |
| Agent task runtime | **Partial — reference runtime** | Task contracts/store/worker, lease/retry/dead-letter behavior, Foundation authorizer, ToolBroker, tool/model invocation ledgers, model routing/provider registry, usage controls, and secret gateway are present. | Runtime builder is a composition helper; worker lifecycle is caller-owned. No non-test production composition for TIA runtime/API was identified. No approved live model/search/browser/communications provider is connected. |
| TIA API | **Partial — test composition** | Authenticated route adapters exist for requests, commercial/evidence/verification, RFQs/offers, analysis, risk, and reporting. | `create_app()` only registers TIA routes when a TIAApplication is injected. The module-level default ASGI app is created without one. The 2026-12-10 D02 source revalidation found no non-test in-repository TIAApplication composition root. |
| Production operation | **Blocked / not demonstrated** | Reference modules and CI/test infrastructure exist. | No evidence of a production TIA API + worker composition, durable production store, live provider connections, operational runbooks, or real-data end-to-end acceptance. Existing W0/W1 and later platform gates remain controlling. |

## 4. Evidence and important source findings

### 4.1 Existing D03 Research & Intelligence capability should be reused

- `src/group_operating_systems/research/models.py` defines governed `ResearchSource`, `ResearchProject`, `ResearchEvidence`, `ResearchFinding`, and `ResearchReport` records.
- `ResearchSource` already captures source type, trust tier, locator, permitted use, terms/license/access/robots policy references, retrieval mode, rate limit, reviewer, Owner approval, and version.
- `ResearchProject` captures market, geography, methodology, source allowlist, and activity-jurisdiction context. Activation requires the applicable Owner approval and determined jurisdiction context.
- `ResearchEvidence` captures source/project references, source version, publication/retrieval times, document reference, content hash, extraction method, and independent verification.
- `ResearchIntelligenceApplicationService` enforces trusted context, scoped permissions, source-policy verification, independent source review, Owner approval, evidence/document integrity checks, audit, and research findings/reports.
- `tests/test_research_intelligence_workflows.py` exercises the controlled source → project → evidence → finding → report lifecycle with deterministic test doubles.
- The missing capability is not a second source registry. It is TIA's commercial request/research-plan integration with D03, plus queryable country/region/sector/product coverage metadata and TIA's ability to orchestrate approved sources under the D03 lifecycle.

### 4.2 Discovery is currently ingestion, not autonomous deep search

- `src/tia/discovery/ports.py` defines a provider-neutral `DiscoveryAdapter` protocol.
- `src/tia/discovery/ingestion.py` defines `DiscoveryIngestionService`; its own class documentation says it ingests sourced candidates and does not search the web by itself.
- `TIAProviderRegistry` can resolve only registrations marked enabled, ready, healthy, and conformant with a compatible contract.
- `src/tia/provider_tool_adapters.py` wraps provider invocation through the governed ToolBroker/provider-usage boundary.
- Bounded code search for `ProviderRegistration(` returned test registrations and the provider-composition census; it did not identify a production provider registration.
- The 2026-11-29 search/browser provider audit similarly found no concrete production search or browser provider at its inspected baseline. The current code has since gained additional registry/wrapper structure, but the production-adapter gap remains.

### 4.3 Website inspection is real code, but it is not browser automation

- `PinnedWebsiteHTTPFetcher` performs bounded public HTTP retrieval with IP pinning, redirect revalidation, and URL safety controls.
- `BasicHTMLWebsiteInspectionAdapter` extracts static HTML text, headings, metadata, and published mailto/tel links.
- `WebsiteInspectionService` persists extracted observations as evidence.
- The adapter receives fetched HTML, not a destination URL; the port documentation explicitly says external browser adapters are unsupported in this boundary.
- This is a useful safe static-site inspection layer. It does not satisfy the broader requirement for browser-assisted inspection of complex sites or systematic traversal of relevant company pages.

### 4.4 Verification is evidence-bound review, not an external verification network

- `CounterpartyVerificationService` records a criterion-level outcome and enforces evidence linkage, same-scope rules, and supporting/contradicting evidence requirements.
- It does not itself query official registries, certification issuers, export licensing systems, factory databases, or destination import systems.
- A `VERIFIED` counterparty status must not be inferred merely from a manually entered `CONFIRMED` check without the applicable independent evidence and review policy.

### 4.5 Outreach and offers stop before live supplier communications

- `RFQDraftLifecycle` supports drafting and submission to a Foundation approval request; it does not define a send/dispatch state.
- `tests/test_tia_rfq_drafting.py` includes `test_no_dispatch_state_is_defined`.
- `src/ai_group_api/tia_outreach.py` exposes RFQ create/read/submit and structured offer receive/list routes.
- No production transport, reply ingestion, attachment parser, or delivery reconciliation was identified.
- Offer records are source-linked, but source linkage alone does not establish supplier-origin authenticity.

### 4.6 Commercial deal identity must not duplicate D07

- Current design reviews preserve D07 as the canonical Group opportunity identity/lifecycle and TIA as owner of specialist commercial request/deal workflow records.
- The TIA-to-D07 linkage contract remains open, including link cardinality, lifecycle synchronization, and projections.
- TIA should not create a parallel Group Opportunity register or assume TIA is the principal trader, contracting party, or owner of goods.

### 4.7 The reference runtime is not the production application composition

- `src/tia/agents/runtime.py` provides `build_tia_agent_runtime`, a safe composition helper that requires Foundation authorization, durable invocation ledgers, and audit interfaces.
- `src/tia/agents/worker.py` runs a bounded batch; the caller owns scheduling and process lifecycle.
- `tests/test_tia_runtime_composition.py` validates the helper using in-memory/test objects and explicitly injected adapters.
- `src/ai_group_api/app.py` accepts optional `tia_application`; it registers TIA routes only when that object is supplied.
- The current-main review `W1_D02_TIA_API_COMPOSITION_READ_AUDIT_CORRELATION_REVALIDATION_2026-12-10.md` records no non-test in-repository TIAApplication composition root and says the default ASGI app does not expose TIA routes.
- The repository README and Phase 6 gap matrix retain live-provider, outbound transport, production persistence/hosting, and real-data operational acceptance as open.

## 5. What the current end-to-end tests actually prove

The repository contains meaningful reference tests, including:

- `tests/test_tia_end_to_end.py`: request → fake discovery adapter → counterparty/evidence → fake website inspection → evidence-backed verification.
- `tests/test_tia_phase5_end_to_end.py`: RFQ approval handoff → structured offer → analysis → risk review/report flow with controlled test fixtures.
- `tests/test_tia_request_to_report_acceptance.py`: request-to-report acceptance path with test adapters.
- `tests/test_tia_runtime_composition.py`: explicit runtime-builder wiring and opt-in adapter injection.
- Focused tests for discovery deduplication, website URL policy and parsing, evidence linkage, verification rules, RFQ lifecycle, offer intake, and landed-cost calculations.

These are valuable proofs of deterministic domain behavior and integration seams. They do **not** prove:
- a search provider actually discovered the companies;
- a browser agent actually inspected multi-page live company websites;
- an official source independently verified a supplier;
- an RFQ was delivered to a real supplier;
- a supplier sent a genuine offer;
- an attachment was received and parsed;
- a full live commercial deal was completed.

The PR CI for the Owner-approved charter passed the configured Final Enterprise Batch Acceptance workflow and Project Activity Ledger. That batch is not a complete execution of every TIA-focused test file and did not exercise live providers.

## 6. Platform dependencies and current gates

| Dependency | Current source position | Production consequence |
|---|---|---|
| Foundation identity and Business-scoped authorization | TIA application and ToolBroker consume Foundation-backed context/authorization interfaces. | Production use depends on accepted Foundation composition and authorization evidence. |
| Audit, read completeness, durable acknowledgement and recovery | TIA application audit calls, tool audit sink, invocation ledgers, and outboxes exist; current D02/W1 reviews still record unresolved append/ack/read-completeness and producer-contract questions. | Do not infer accepted production audit coverage from local tests or the presence of an AuditEvent call. |
| Provider usage, secrets and external transfer | Provider wrapper and usage/secret boundaries exist; provider registration/adapter production composition is absent. | No live external provider activation or paid usage is authorized by this assessment. |
| API and worker composition | Test-level application and worker builders exist; production TIA composition not identified. | Do not claim a running TIA endpoint or worker. |
| Source freshness and offer validity | Working matrix maps required timestamps and states. | Thresholds and automatic enforcement remain OPEN; stale/unknown/expired distinctions must be implemented after policy decisions. |
| Data ownership and Group opportunity linkage | Existing ownership register and commercial-domain source-to-code review set boundaries; some product/service/capability/intake and D07 link semantics remain proposed/open. | Do not create duplicate masters or infer legal rights, capacity, brokerage, commissions, or principal-trading authority. |

W0 remains ACTIVE / NOT CLOSED and W1 remains OPEN / BLOCKING W2. The current program direction permits TIA design and bounded non-production implementation to proceed in parallel with AI Group foundation work. It does not permit TIA to bypass the required Group controls or activate production integrations ahead of acceptance. The repository README continues to place TIA production integration after the required platform gates.

## 7. Prioritized implementation plan

The following order is recommended from the observed gaps. It deliberately reuses the existing TIA domain modules and seven logical roles.

### P0 — Integrate TIA with the existing D03 Research & Intelligence registry

Deliver:
- A traceable link from a TIA TradeRequest and its research plan to a D03 ResearchProject, preserving exact Group/Company/Business scope and activity-jurisdiction context.
- An approved-source selection/query contract that can filter the existing D03 ResearchSource records by source type, trust tier, geography, sector, product, and coverage metadata.
- An additive proposal for missing country/region/industry/product/HS-code coverage metadata on the existing Group ResearchSource model, if required; no parallel TIA SourceRegistry.
- A country/source coverage plan for Peru, Morocco, and Mauritania under REQ-0001, with every source following D03 terms/license/access/robots policy, independent review, and Owner approval lifecycle.
- Research-run linkage that connects discovery queries, direct website inspections, results, TIA candidates, D03 ResearchEvidence/document objects, and later verification checks.
- Tests for exact scope, source approval, geography/product coverage filtering, duplicate source references, stale/inaccessible sources, provenance, and rejected/unsupported sources.

Acceptance:
- A TIA request can produce a country/product research plan using only approved D03 sources and explicit coverage metadata, without relying on model memory.
- Every discovered candidate and evidence observation links to its source, research project/run, and exact request scope.
- Unreviewed/unapproved sources are not presented as trusted official sources; TIA does not create a duplicate source or evidence master.

No live provider or paid service is required to design the integration and deterministic contract tests. Actual country source entries must be researched and reviewed through the D03 lifecycle; this assessment does not invent or pre-approve them.

### P1 — Implement the layered research planner and concrete discovery adapters

Deliver:
- Research plan engine that selects source families by country/product and unresolved evidence.
- Concrete, provider-neutral adapters for approved public search/directories/official sources.
- Source-specific access policies, bounded timeouts/rate limits, retries, and partial-result reporting.
- Coverage accounting and gap-driven follow-up planning.
- Cross-source corroboration and duplicate/entity-resolution signals.

Acceptance:
- The same REQ-0001 research plan can be resumed and produces source-linked results with explicit coverage and limitations.
- No search result is promoted to verified supplier status.
- Every provider call passes the accepted ToolBroker, authorization, data-classification, usage, and audit boundaries.

### P2 — Extend website intelligence safely

Deliver:
- Multi-page company-site traversal for relevant pages (About, Products, Factory, Quality, Certifications, Exports, Contact).
- Browser-assisted adapter only if the permitted static HTTP layer cannot satisfy the research need and an approved browser/provider boundary exists.
- Page-level snapshots/hashes, timestamps, extraction confidence, and source links.
- Explicit robots/terms/access checks and safe file/document handling.

Acceptance:
- A research run records which relevant page families were inspected, which were unavailable, and why.
- Browser automation is not treated as permission to bypass login, CAPTCHA, or access restrictions.

### P3 — Evidence-led verification and freshness enforcement

Deliver:
- Verification check templates by product, country, supplier role, and destination.
- Approved source hierarchy and independent corroboration rules.
- Separate self-claims, third-party claims, official registry facts, issuer-confirmed documents, and reviewer conclusions.
- Freshness and expiry policy decisions from the accountable owners before implementing thresholds.
- Recheck triggers and decision-time freshness evaluation.

Acceptance:
- A supplier qualification report lists each criterion, evidence, authority, date, outcome, conflict, and unresolved item.
- No legal eligibility or certificate validity is claimed without issuer/official evidence and required review.

### P4 — RFQ dispatch and inbound response pipeline (approval-gated)

Deliver:
- Approved transport adapter and recipient/channel registry.
- Approval-bound send command, durable dispatch outbox, idempotency key, provider receipt, delivery state, and reconciliation.
- Inbound message/attachment intake with original artifact preservation, sender identity evidence, and request/RFQ/counterparty matching.
- Document extraction for quotations, COA, certificates, origin/export documents, with field-level provenance and reviewer correction.

Acceptance:
- A test demonstrates approval → exactly-once-or-reconciled dispatch behavior → provider receipt/status → inbound reply linked to the correct RFQ.
- No external message is sent without the required Owner/human approval and separate transport activation approval.

### P5 — Genuine offers, comparison, and deal lifecycle

Deliver:
- Supplier-origin authenticity and evidence policy for each offer.
- Multiple offer versions per supplier/request and explicit supersession/validity behavior.
- Live or explicitly dated FX/freight/insurance/tax/duty/port cost inputs only when approved sources are available.
- Deal aggregate and lifecycle for shortlist, negotiation, revised terms, split awards, approval, handoff, shipment/delivery, and won/lost outcomes.
- Explicit TIA transaction role and linkage to D07 Group opportunity without creating a duplicate opportunity master.

Acceptance:
- A multi-supplier controlled test produces a like-for-like comparison with sourced facts, assumptions, exclusions, and open risks.
- The deal history can be reconstructed from persisted, scope-bound records and audit events.

### P6 — Production composition and operational acceptance

Deliver:
- Owner-approved production TIAApplication/API composition and separate worker lifecycle/scheduler.
- Accepted Foundation identity, authorization, audit, read completeness, durable acknowledgement, recovery, and data-governance contracts.
- Selected production database, backup/restore, secrets, monitoring, runbooks, incident handling, and provider usage settlement.
- Bounded shadow/pilot with real authorized data and explicit acceptance evidence.

Acceptance:
- Production endpoints and workers are demonstrably composed, secured, observable, recoverable, and accepted.
- W0/W1 and every relevant platform gate are independently accepted; no status is inferred from TIA tests.

## 8. Recommended first implementation slice

Start with **P0 TIA–D03 Research & Intelligence integration** and its country/industry coverage metadata and research-run/evidence linkage, while separately preparing the P1 provider contract and adapter conformance plan.

Reason:
- The Owner's defining requirement is systematic deep research by country and industry, not another generic search call.
- AI Group already has a governed D03 source registry and evidence workflow; duplicating it in TIA would create competing source masters and inconsistent review/approval controls.
- TIA currently has its own commercial request/candidate/evidence records but no demonstrated link to D03 ResearchProject/ResearchEvidence or country/product source coverage selection.
- Integrating first makes research repeatable and source-governed before live provider execution, without embedding websites in prompts or individual agents.
- This can be developed and tested in a bounded local environment without activating a live provider, spending money, or contacting suppliers.

Do not create additional agents for this slice. Extend the existing Discovery and Website Intelligence roles and let the Orchestrator coordinate their tasks.

## 9. Explicit non-claims and restrictions

This assessment does not claim:
- TIA is running in production or that a production API/worker exists.
- A live search engine, browser, email, WhatsApp, Telegram, company registry, or data provider is connected.
- Any supplier has been found, verified, contacted, or has supplied a genuine offer.
- Any offer, price, capacity, certification, export license, or import eligibility is current or independently verified.
- W0/W1 or later Group gates are closed.
- TIA may send external RFQs, spend money, activate paid providers, make commitments, or bypass platform controls.

REQ-0001 remains the first pilot request. Preserve the Owner-confirmed buyer status and the request's existing product/quantity/destination requirements. Do not silently add missing technical thresholds or turn unconfirmed assumptions into requirements.

## 10. Immediate next decision

The repository evidence supports proceeding with P0 as the first bounded implementation package. The next engineering change should be a focused design-and-test PR for TIA's integration with the existing D03 Research & Intelligence source/project/evidence contracts, including country/industry coverage metadata and research-run linkage. Do not create a second TIA source registry or duplicate evidence store. Actual source entries for Peru, Morocco, and Mauritania should be added only after each source has been reviewed for authority, relevance, coverage, freshness, access terms, and what it can prove through the D03 lifecycle.

This is a recommendation for the next bounded work item, not approval for production schema migration, live provider activation, external communications, or paid services.
