# TIA Production 2027 — AI Group / TIA Integration & External Production Inputs Review

- **Review ID:** TIA-PROD-2027-REVIEW-001
- **Date:** 26 December 2026
- **Baseline:** current `main` at review start, `17687e9779514c7548316c04b0781e313e3da1d9`
- **Operating decision:** `DEC-TIA-PROD-2027-001` — merged by PR #2182 as `7d9462e37f0d8015f60407e69bdf8ee90bbeec82`
- **Nearest prior review:** `AI_GROUP_TIA_CROSS_REPOSITORY_CONFLICT_AND_MVP_READINESS_AUDIT_2026-12-25.md`
- **Review type:** current-main, source-to-integration readiness refresh for the TIA operational product chain; not a line-by-line re-audit of all 73 architecture decisions and not production acceptance.

## 1. Executive conclusion

The 25 December cross-repository audit remains the correct starting point. The core architecture is still coherent:

- **AI Group owns shared enterprise capabilities:** Foundation identity/authorization/audit, workforce and task execution, model routing, D03 research source governance/projects/evidence/findings/reports, shared knowledge and operational controls.
- **TIA owns trade-domain behavior:** trade requests and product requirements, counterparty identity in the TIA workflow, capability/qualification semantics, RFQ and offer lifecycle, negotiation/commercial analysis, logistics and deal workflow.
- TIA must consume Group services through application/contract boundaries. It must not create a second source registry, research evidence master, task engine, identity authority, audit ledger, finance ledger or canonical D07 opportunity master.

**The principal gap is not missing domain code. It is the missing connected operating path.** There are real PostgreSQL business repositories, a TIA HTTP composition helper, PostgreSQL worker/runtime components, D03 application-service adapters, source-retrieval contracts, a safe pinned HTTP fetcher, model routing and Playwright. But there is no accepted end-to-end operating composition that runs a TIA research request through a real search provider, retrieves approved public sources, captures evidence in D03, links it to TIA product/counterparty/capability records, persists it, and displays the result through the real API/UI.

The highest-value work is therefore integration and the few missing adapters/authorities—not another broad architecture redesign.

## 2. What is already present and reusable

### 2.1 AI Group shared engine

| Capability | Current evidence | Actual remaining gap |
|---|---|---|
| Foundation identity, exact scope and authorization | Foundation application/permission contracts and PostgreSQL-backed components exist | W1/#521 acceptance, trusted workload credential lifecycle, full runtime composition and protected producer/audit outcomes |
| Workforce and task coordination | Task catalogue, workforce/capability models, PostgreSQL task store and lease/fencing components exist | Accepted W2 execution/result/artifact lifecycle and full non-test runtime composition |
| D03 Research & Intelligence | Canonical ResearchSource, ResearchProject, ResearchEvidence, ResearchFinding, ResearchReport and coverage-assertion models; application service; SQLite and PostgreSQL repository adapters | Concrete production SourcePolicyVerifier, source-specific pilot grants, source coverage query/selection wiring and operational acceptance |
| Group model research | OfficialModelSourceFetcher and supervised model-research runner | This fetcher is only for allowlisted official model/provider documentation; it is not a commercial web/company/product search engine |
| Model/provider governance | Platform-owned model registry/router patterns, provider usage controls and PostgreSQL usage components | #417 end-to-end real provider adapter composition and #455 trusted receipt/usage/approval acceptance; no paid fallback |
| Internal collaboration and audit | Group internal notification and Foundation audit primitives | Full W1/W2 operational acceptance; internal notifications are not supplier messaging |
| Company Factory / departmental engine | Architecture and many reference capabilities exist | #510 W0–W7 completion and acceptance; not a prerequisite to build bounded non-production TIA research increments |

**Important distinction:** D03 is the Group's governed research and evidence system; it is not itself a general-purpose search engine. The official model-source fetcher is not a substitute for commercial search.

### 2.2 TIA trade application

| Capability | Current evidence | Actual remaining gap |
|---|---|---|
| Trade requests / product requirements | Domain, API, PostgreSQL repository and request workflow exist | Connected research orchestration and complete operational API/worker path |
| Counterparties and evidence | Scoped identity/evidence repositories and API surfaces exist | Real discovery, evidence corroboration, freshness and capability linkage |
| Discovery | Provider-neutral DiscoveryAdapter; registry; ToolBroker adapter; PostgreSQL candidate repository and fenced PostgreSQL destination adapter | No concrete live search provider registration; candidate shape is company-centric, not a structured product/capability result |
| Website intelligence | Pinned-IP bounded HTTP fetcher, redirect validation, shared PostgreSQL retrieval limiter, static HTML parser and evidence persistence | Automated fetch is disabled by default; requires D03 source-specific grant and trusted verifier; no JS-rendered browser inspection adapter |
| D03 integration | TIA project-version links, authorized D03 application-service adapter, evidence read-back/receipt binding and coverage contract types exist | Coverage currently remains UNKNOWN/empty in the consumer mapping; planner is in-memory and does not select sources or execute a research run |
| Product/service identity | Pure, immutable, non-persistent TIA ProductServiceIdentity, aliases and specification records exist | No accepted Group AD-023 taxonomy/namespace authority, persistence, lifecycle/API or approved cross-Business reuse |
| Counterparty capability | Pure, evidence-linked capability assertions and typed dimensions/geography exist | No persistent lifecycle, freshness/supersession enforcement, API or integrated discovery extraction |
| Capability-led intake | Pure TIAIntakeSignal and lifecycle records exist | No persisted/authenticated end-to-end intake/research workflow; discovery ingestion currently requires a TradeRequest in IN_DISCOVERY |
| Buyer/seller matching | Pure potential-fit assessment exists | Not persisted or composed into a complete workspace; it is not qualification, stock, availability or legal clearance |
| RFQ / offers / analysis | RFQ draft/approval handoff, manual offer intake, commercial/risk analysis and reporting exist | No external RFQ dispatch/inbound correlation; immutable supplier quote history and full negotiation/deal lifecycle remain incomplete |
| TIA API composition | `build_postgres_tia_composition` composes TIA business repositories/routes over the caller-owned PostgreSQL connection shared with Foundation | It is a composition helper, not proof of a deployed API or production factory; runner requires a configured factory and trusted auth |
| TIA Agent Runtime | PostgreSQL task, invocation, model usage, provenance, ToolBroker/audit and recovery components/builders exist | Full PostgreSQL worker/runtime composition remains NON_ACTIVATABLE pending #521/#1358/#455 and D05/EC-08 gates |

### 2.3 Playwright and the real application

Playwright is installed and runs against the real React/Vite dashboard shell. The current browser suite still uses deterministic API fixtures for key model/research views and verifies UI behavior/request contracts. It is not yet evidence of a real TIA API → PostgreSQL → D03/search provider → UI journey. The Vite development server is used; production-bundle browser smoke coverage is also separate.

Keep the deterministic suite. Add a separately named live-integration profile that exercises the real backend and non-production database; do not replace reliable UI regression tests with flaky internet-dependent tests.

## 3. The missing connected architecture

The recommended target flow is:

1. **TIA research intent:** a TradeRequest or capability-led TIAIntakeSignal supplies product/specification, country roles (origin, supplier, target market, buyer, destination, transit), quantity/quality requirements and the decision to be supported.
2. **TIA Research Planner:** converts the trade intent into a versioned, multi-query research brief. It minimizes external query data and preserves the exact TIA request/intake version and Business scope.
3. **Group D03 Research Application Service:** owns the ResearchProject, approved source registry, source policy, coverage assertions, retrieval grants, evidence, findings and report. TIA consumes only the authorized D03 application-service boundary.
4. **Group-owned Search Provider Adapters:** D03/shared Research selects a compatible provider by configuration/capability and calls it through the governed Group provider/usage boundary. TIA must not grow its own parallel general-purpose web-search engine.
5. **Candidate discovery:** search results become unverified leads with source URL, publisher, retrieval time, provider/adapter version and result digest. They do not become verified suppliers merely because a search engine returned them.
6. **Source inspection:** only exact source-granted URLs are retrieved through the pinned HTTP fetcher. Static parsing is the first profile; browser-rendered inspection is a separately controlled adapter/profile.
7. **Evidence and extraction:** D03 records source/evidence provenance and review state. TIA links exact D03 evidence to TIA counterparties, ProductService references and capability assertions. External model processing of source content requires its own exact D03 transfer authorization; retrieval approval alone is not model-transfer approval.
8. **Commercial evaluation:** TIA resolves company identity/duplicates, evaluates potential product/capability fit, freshness and geography, and keeps unverified, AI-inferred and supplier-confirmed claims distinct.
9. **Persistence and presentation:** PostgreSQL stores TIA-owned records and immutable D03 links; the real API returns evidence-backed results to the TIA workspace. Playwright verifies the same end-to-end path.

### Ownership rule

- D03 owns generic research source governance, research projects, source coverage, retrieval grants, captured evidence, findings and reports.
- TIA owns trade-specific query intent, ProductRequirements, TradeRequest/IntakeSignal, counterparty workflow, capability interpretation, potential-fit, offers and commercial decisions.
- The provider adapter/registry for general web research should be a shared Group/D03 capability. TIA may retain a thin domain-specific query planner and candidate mapping adapter.
- AD-023's Group product/service portfolio versus the TIA-scoped non-persistent ProductServiceIdentity remains an ownership seam. Do not create a persistent TIA product master until that seam is explicitly reconciled.

## 4. Search improvement: from one query to commercial research

The present TIA discovery contract is too narrow for the desired product research. `PublicDiscoveryProfile` carries search_terms and target_countries; `CandidateSeed` returns company name, country, role, source and optional website. This is a useful company-lead vertical slice, not a complete product-and-supplier research result.

### 4.1 Query planning

Build a versioned query planner that expands the request into bounded, explainable query families:

- Product identity: canonical/request wording, accepted aliases, trade names, local-language variants and transliterations.
- Product specifics: cultivar/variety, grade, size/caliber, color, quality, processing/form, packaging, intended use and season/storage where applicable.
- Supplier role: grower, manufacturer, packer, exporter, wholesaler, distributor or service provider—without treating a role as capability proof.
- Geography: origin country/region, supplier location, target/buyer market, destination and transit; never collapse these into one country.
- Evidence target: company identity, official product catalogue, export markets, factory/site, certifications, capacity statement, official registry, trade association or trade statistic.
- Search intent: exact phrase, synonyms, domain-restricted official sources, local-language queries, and corroboration queries.

Keep product identity separate from commercial grade. For example, “premium” is a commercial grade, not a cultivar. Do not infer cultivar, caliber, certifications, stock or export eligibility from a generic product-name match.

### 4.2 Source hierarchy

Use source categories, not a single search provider ranking:

1. **Primary / official:** government and exporter registries, regulators, official certification registers, chambers and official company records.
2. **Company primary:** manufacturer/exporter websites, product catalogues, facilities and published export capabilities.
3. **Reliable secondary:** industry associations, trade publications and reputable directories.
4. **Lead-only:** marketplaces, general directories, news and community sources.

A source tier describes source type/trust, not the truth of every claim. Each claim retains its own source, date, scope, evidence and verification state.

### 4.3 Entity resolution and capability extraction

- Resolve legal name, trading name, website domain, country and registration identifier where an official identifier is available.
- Deduplicate candidates across providers and sources; preserve all source references rather than overwriting provenance.
- Extract source-stated product, process, capacity, geography, packaging, export markets and service dimensions as individual claims.
- Attach claims to the existing counterparty identity and ProductService reference; do not create a new company/product master per search result.
- Enforce field-level freshness, conflicting-source handling, supersession and re-check rules.
- Rank **potential fit** only. Qualification, certification validity, stock, current capacity, supplier confirmation and binding offer remain separate states.

### 4.4 Ranking and quality measurement

A useful result score should expose separate dimensions, not one opaque AI score:

- product/specification fit;
- supplier role and evidence-backed capability;
- origin/target geography fit;
- source quality and independent corroboration;
- claim freshness;
- logistics feasibility evidence;
- missing/contradictory facts.

Measure the search system with a labelled benchmark: precision@k, recall@k where ground truth exists, duplicate rate, source diversity, evidence completeness, stale-claim rate, latency, provider errors and credits consumed. Use the same benchmark queries against every adapter before changing the configured provider. Do not rank a supplier on invented price, freight, tax, stock or certification data.

## 5. External production-intended inputs

These are candidates for bounded non-production integration, not blanket provider approvals. Free tiers are useful capacity, not guaranteed production SLAs. No paid tier, account commitment or credential is authorized by this review.

| Input | Candidate / current state | Recommendation |
|---|---|---|
| General web search | No concrete live search adapter is registered. Tavily Researcher currently advertises 1,000 free API credits/month with no credit card. Exa Starter advertises $10 monthly credits with no payment method and company/people/research/legal/public-record index coverage. | Build two interchangeable adapters and benchmark them on the same product/company queries. Start with no-cost quotas only after Owner-authorized credentials and D03 provider/source records are in place. |
| Search alternative | Brave Search API advertises $5 monthly free credits, but its help documentation says a card is needed to access the credits; no standalone free plan. | Keep as a later optional adapter; not the lowest-friction first integration. |
| Google web search | Custom Search JSON API is closed to new customers; Google's current notice says existing customers must transition by 1 January 2027. | Do not build a new dependency on it. |
| Public company/product sources | Official company websites, public registries, chambers, regulators, official certification registers, government trade data and associations. | Register sources in D03 with exact permitted use, terms/license/access/robots evidence, source coverage and source-specific grants before automated fetch. |
| Static website retrieval | Existing `PinnedWebsiteHTTPFetcher` and parser. | Reuse first; keep HTTPS/GET, DNS pinning, redirect revalidation, private-network blocking, byte/time/depth/rate limits and D03 exact URL grant. |
| Dynamic websites | No accepted TIA browser-inspection provider. Playwright currently tests the app UI. | Add a separate sandboxed browser-inspection adapter only after network interception/egress controls, source grants, time/page/download limits and no-auth/CAPTCHA-bypass rules are proven. |
| Model/extraction provider | Model registry/router and Gemini Free scoped decision exist; #417 remains open and D03 model-transfer authorizer is not concretely implemented. | Use deterministic extraction first. Do not send captured source content to an external model until the exact model-processing transfer authorizer, classification and provider route are accepted. |
| PostgreSQL | Supabase is the first TIA MVP database target; Neon is a recovery/resilience design candidate, not an approved automatic production secondary. | Continue provider-neutral PostgreSQL contracts; no dual-writes or live migration/replication until DB2-L/W1/DB3 acceptance. |
| Object/evidence storage | Evidence metadata and content-store abstractions exist; raw page retention is not authorized by the D03 retrieval decision. | Persist metadata, provenance and hashes first. Approve a content retention/storage policy before retaining raw page bodies or documents. |
| Runtime/worker hosting | Cloud Run is the initial runtime target; no production deployment/factory is established. | Prepare actual local/non-production API and worker composition; cloud deployment and credentials remain separate Owner decisions. |
| Observability | Health/operational primitives exist; live integrated trace/error evidence is incomplete. | Add correlation IDs across TIA → D03 → provider → persistence → UI, structured redacted logs, provider latency/quota/error metrics and a single run report before adding a paid monitoring service. |
| External communications | RFQ draft/approval exists; AD-058 external supplier messaging is not an operating gateway. | Not part of the first research integration. Keep all supplier outreach/dispatch disabled pending its own approval and idempotent delivery/reconciliation path. |

### Provider references checked on 26 December 2026

- Tavily pricing: https://www.tavily.com/pricing
- Exa pricing: https://exa.ai/pricing/
- Brave Search API pricing/help: https://brave.com/search/api/ and https://api-dashboard.search.brave.com/documentation/resources/help-feedback
- Google Custom Search API lifecycle: https://developers.google.com/custom-search/v1/overview

## 6. D03 source retrieval: the actual current blocker

The Owner-approved TIA Production 2027 decision changes the engineering posture from mock-only/manual-only development to real, bounded public-source integration. It does **not** make every URL automatically authorized.

The existing D03 delegated retrieval policy requires:
- exact source ID/version and exact Group/Company/Business scope;
- exact HTTPS origin/path, purpose and permitted-use basis;
- current terms/license/access/robots outcomes with evidence;
- expiry/revocation and point-of-use revalidation;
- bounded GET-only public HTML retrieval, pinned public IPs and revalidated redirects;
- no authenticated content, credentials, paywall/CAPTCHA bypass, raw-page retention by default or secret/confidential/personal data transfer.

The versioned TIA retrieval profile already fixes technical bounds (10-second timeout, 2 MB response, three redirects, depth one, one concurrent request per source, up to ten requests/minute, HTML/XHTML only). The pinned fetcher consumes typed `AuthorizedHTTPRetrieval`.

**Current gap:** the 26 December D03 authority inventory found no concrete production `SourcePolicyVerifier` and no concrete `ModelProcessingSourceAuthorizer`; test doubles are not production authorities. Consequently the fetcher remains disabled by default and the model-processing transfer path fails closed. The next work is to implement the trusted D03 policy verifier from authoritative, versioned source/policy/evidence records, approve a narrowly bounded first source pilot, and separately implement/accept the model-transfer authorizer. Do not weaken the current fail-closed checks.

The first search-provider call should send only minimized public query metadata. Results should initially be treated as leads; source-page retrieval is separately authorized per source. Captured source content must not be sent to a model until the model-transfer gate is satisfied.

## 7. Current blockers and their impact

| Work item | Current state | Impact on the target path |
|---|---|---|
| #510 / W0–W7 | OPEN; W0 ACTIVE | Group-engine completion and final TIA operational acceptance remain gated |
| #521 / W1 | OPEN / BLOCKING W2 | Foundation identity, persistence, audit and authority acceptance |
| W2 | NOT ACCEPTED | No accepted shared execution/result/artifact runtime |
| #1358 / DB2-L | OPEN / GATED | Full PostgreSQL Agent Runtime, cross-store transaction and recovery acceptance |
| #455 / TIA Production | OPEN / GATED | Workload identity, durable audit, provider receipt trust, recovery and production operational acceptance |
| #417 | OPEN | Model adapter routing/usage governance not fully accepted |
| #1529 / DB3 | OPEN | Supabase/Neon restore/replication/fencing/RPO/RTO not accepted |
| #2170 / #2181 | #2170 OPEN; #2181 OPEN; latest exact head `cc0e3c2fae920d3412af3a1fefd8c6fa536ce2ea` passed all 8 observed PR workflows, including PostgreSQL Persistence Conformance and Final Enterprise Batch; no PR review is recorded | CI blocker is cleared. Keep the PR unmerged pending review/protection acceptance; permission and D05 producer disposition remain unregistered/unapproved, so no activation is implied |
| #1053 | OPEN; original issue body is stale | Product/capability/intake domain types exist, but persistence/API/integration and AD-023 ownership remain unresolved |
| D03 source-policy authority | Concrete production verifier absent | No live source retrieval until verifier + exact source pilot grant |
| D03 model-transfer authority | Concrete production authorizer absent | No external model processing of captured source content |

### #2181 exact-head finding

The two PostgreSQL conformance failures recorded earlier in this review were fixture defects and have been corrected without weakening production validation:
1. The immutable mapping-set fixture now calculates/uses its canonical digest in the correct construction order.
2. The D03 reader fixture now receives the same frozen clock used by the host, so source-policy receipt timestamps are evaluated against one deterministic clock.

The latest exact head is `cc0e3c2fae920d3412af3a1fefd8c6fa536ce2ea`. The observed PR workflows all completed successfully: TIA Agent Runtime, D03 Research Integration Contracts, Project Activity Ledger, DB2-L AST Census, W1 D05 AST Audit Producer Census, TIA Operational Acceptance, TIA PostgreSQL Persistence Conformance, and Final Enterprise Batch Acceptance.

**Disposition:** the CI blocker is cleared, but PR #2181 remains open because no review is recorded. Its dedicated permission is still not registered/granted and the proposed producer action still requires authoritative D05 disposition. A green CI run is not permission activation, D05 approval, production activation or deployment. Preserve the fail-closed behavior.


## 8. Recommended execution order — integrated increments

### Increment A — close the immediate trusted data path prerequisites
1. **Completed technically:** #2181's PostgreSQL fixture defects are corrected and all 8 observed exact-head PR workflows pass. Keep the PR open pending review/protection acceptance; do not register or grant its proposed permission or producer action as part of this test result.
2. Implement the concrete D03 SourcePolicyVerifier against authoritative current source/policy/evidence records; ensure UNKNOWN, stale, missing and conflicting policies deny. This is the first genuine runtime authority blocker for source inspection.
3. Define the source-catalogue record contract and a tiny official/public-source pilot proposal: canonical origin/path, jurisdiction, language, source class/owner, permitted purposes, terms/access/robots evidence, policy version, expiry/revocation, retrieval budgets and stop conditions. The pilot remains inactive until exact grants are approved.
4. Keep ModelProcessingSourceAuthorizer separate; do not conflate permission to retrieve a page with permission to send its content to a model.
5. Build the provider-neutral Group/D03 SearchProviderAdapter contract and TIA versioned country/commodity query planner as pure, deterministic components before connecting any live provider. The first acceptance fixture is Polish apples for Egypt and must preserve Polish + English queries, source category, country role, language, provider provenance and lead-only status.

### Increment B — implement real search adapters and research orchestration
1. Define a Group/D03-owned versioned SearchProviderAdapter contract and provider registry with capability/readiness/health, result limits, cancellation/deadline, rate/credit usage, provenance and conformance.
2. Implement Tavily and Exa adapters as interchangeable free-tier candidates. Do not hard-code either provider in TIA business logic.
3. Build the TIA request/capability query planner and map search responses into normalized, unverified company/product leads.
4. Connect D03 source coverage and exact project/source/evidence references to the planner; UNKNOWN coverage must never be treated as a match.
5. Benchmark both adapters against the same labelled product/company queries and compare precision@k, source diversity, duplicates, evidence completeness, freshness, latency and free-credit consumption.

### Increment C — connect evidence to TIA commercial records
1. Run source-granted static website inspection through the pinned fetcher.
2. Extract deterministic company/product/capability claims with source text references and timestamps.
3. Resolve candidate identity and link D03 evidence to TIA Evidence, ProductService reference and CounterpartyCapabilityAssertion.
4. Persist immutable claim/capability versions and freshness/supersession history after the AD-023 ownership and applicable W1 write/audit contracts are resolved.
5. Show candidate fit and unresolved facts in the TIA workspace; do not claim qualification or current availability.

### Increment D — prove the actual runtime journey
1. Compose the real non-production TIA API and PostgreSQL business repositories with Foundation under the accepted same-connection/transaction contract.
2. Complete the PostgreSQL worker runtime, ToolBroker, model usage and D03 provenance composition only after #521/#1358 and D05/EC-08 gates are satisfied.
3. Add a separate live Playwright profile: actual browser → actual API → PostgreSQL → D03/search provider → evidence → TIA UI. Use a dedicated non-production Business scope and cleanup/retention controls.
4. Keep deterministic fixture Playwright and unit suites as fast regression checks.
5. Publish one run artifact with request IDs, D03 project/source/evidence IDs, provider/adapter versions, correlation IDs, DB read-back, browser trace, errors, latency and quota usage.

### Increment E — extend production inputs after the first successful vertical slice
- Dynamic-browser inspection for JS-heavy sites.
- Broader official registry/certification/trade-data connectors.
- Object storage and raw-document retention only after policy approval.
- More provider adapters and provider-switch conformance.
- External messaging/inbound supplier documents only under AD-058 and separate authorization.

## 8A. Target operating model: country-level trade desk and best-deal determination

The intended TIA product is not a supplier directory or a two-result search screen. It is a governed international-trade research and procurement workbench that behaves like a capable country/commodity desk: it searches relevant domestic and international sources, builds a broad evidence-backed market picture, compares genuinely comparable offers, identifies missing facts, and recommends the best supportable commercial option.

### Research coverage

For a request such as Polish apples for Egypt, the planner must create a country- and commodity-specific source plan, not rely on one generic web query:
- Polish official export/trade promotion portals, relevant government and regional export agencies, public business/company registries, food/agriculture authorities, chambers and recognized producer/export associations.
- Relevant producer, packhouse, cold-store, exporter and cooperative websites/catalogues, including Polish-language pages and documents.
- Destination-country import/regulatory and customs sources for the Egyptian side, plus relevant international standards and recognized industry sources.
- General search engines and directories are discovery aids, not proof of legal identity, export eligibility, certification, stock or offer validity.

Source discovery must be extensible by country, commodity, language, source class, authority, coverage and terms. Maintain a source catalogue with canonical domain, jurisdiction, language, source owner, source class, policy/terms evidence, allowed purposes, retrieval limits, last checked time, expiry/revocation and evidence references. Do not assume a government-looking domain or a public page is automatically authorized or authoritative.

### Local-language research and communication preparation

Search queries should be generated in the source country's language as well as English and relevant trade terminology. For Poland, that means Polish-language product, variety, grade, packhouse, exporter, producer and export-register terms, with language detection and translation/normalization for analyst comparison. Preserve original snippets/documents and source language alongside any translation; a translation is an aid, not the authoritative source.

TIA may prepare a supplier message in the supplier's likely working language (for example Polish), with a verified English/internal translation, but this is a draft only. It must not send, contact, submit a web form or create an external side effect until the applicable Owner-approved AD-058 communication path, recipient verification, content approval, identity, delivery idempotency and reply/reconciliation controls exist.

### From research leads to a real comparable deal

Separate these evidence states; never collapse them into one supplier score:
1. Discovered lead: a company or product mention found in public sources.
2. Identity/capability evidence: legal entity, operating role, facility, export capability and relevant certificates, each tied to current authoritative evidence where available.
3. Supplier-stated facts: product specifications, packing formats, season, capacity and commercial terms stated by the supplier, with date and exact source.
4. Current availability: stock/season/quantity confirmed for the requested shipment window; a catalogue or old web page is not current stock.
5. Binding or actionable offer: supplier-confirmed quantity, grade/specification, price basis/currency, Incoterm and named place, validity, shipment window, packing, payment terms and conditions, with a verifiable timestamp and source/communication record.
6. Delivered commercial comparison: comparable landed-cost, lead time, spoilage/quality exposure, logistics feasibility, regulatory fit, counterparty risk and payment/contract risk, with assumptions and unknowns explicit.

A genuine “best deal available now” cannot be proven by search snippets or public catalogues alone. It requires sufficiently fresh supplier-confirmed offers for the same normalized specification and comparable delivery/payment basis. Where outreach is not authorized or a supplier has not responded, report “best evidenced candidate” or “best comparable public indication,” not “best current deal.” Show the coverage denominator (how many relevant sources/candidates were searched, verified, contacted only if authorized, and received usable offers), freshness, exclusions and confidence.

### Deal evaluation and recommendation

Normalize offers before ranking. For apples, compare cultivar/variety separately from commercial grade; size/caliber, color, firmness, defects/tolerances, residue/certification requirements, origin, harvest/storage window, packing, pallet/container loading, quantity and destination must be aligned. Compare price only on a like-for-like basis and state whether it is EXW, FCA, FOB, CIF, DAP or another explicitly supplied Incoterm/place. Do not infer a freight leg, insurance, customs duty, tax, FX or port charge.

Produce separate outcomes:
- Lowest evidenced landed cost.
- Fastest feasible delivery.
- Lowest counterparty / quality / compliance / logistics risk.
- Best balanced option under the Owner's or authorized buyer's stated priorities.

A recommendation must include a side-by-side normalized offer table, evidence citations, freshness, assumptions, missing fields, contradictory evidence, sensitivity/risk notes and reasons alternatives were excluded. If no offers are comparable or key data is missing, the correct outcome is “insufficient evidence to determine the best deal,” with the exact next facts required.

### Additional product acceptance requirements

The first vertical slice should demonstrate a country desk workflow, not just a search API call:
- Query plan includes Polish and English terms and official/domestic source categories.
- Search results preserve provider, query, language, URL, timestamp and raw source reference.
- Entity resolution deduplicates company aliases/domains/registration identifiers without merging uncertain identities.
- Product claims are field-level, source-linked and versioned.
- Source verification distinguishes official registry evidence from company self-claims and directory listings.
- TIA displays coverage, evidence quality, freshness, candidate comparison and unresolved questions.
- No outreach is sent and no current-stock or best-deal claim is made without supplier-confirmed, comparable, fresh offers.

## 9. First end-to-end scenario

Use one controlled TIA research request as the acceptance scenario (for example, fresh apples from Poland for the Egyptian market; the example is a test question, not a claim about any supplier or route):

1. Enter explicit product requirements and country roles.
2. Build the multi-query research brief.
3. Search through the configured free-tier provider adapter.
4. Return sourced company/product leads with clear lead-only status.
5. Inspect only source-granted official pages.
6. Persist D03 evidence and exact TIA evidence/capability links.
7. Deduplicate counterparties and show potential fit, unknowns, conflicting claims and freshness.
8. Display the research report in the real TIA UI.
9. Verify persistence by read-back and verify the same journey with live Playwright.

No RFQ is sent, no supplier is contacted, and no price/freight/tax/customs/stock/certification fact is invented.

## 10. Decisions and boundaries

- This review implements no provider activation, credential creation, account signup, paid use, hosted schema migration, production write, deployment, supplier outreach or external side effect.
- Free-tier API credentials still require explicit Owner authorization and must be stored through the approved JIT secret path, never in source code or logs.
- No external model receives captured source content until the separate D03 model-processing authorization exists.
- No raw page/document body is retained until storage, retention, access, deletion and recovery policy is approved.
- W0/W1/W2/W7, DB2-L/#1358, TIA Production/#455, D03 source policy, and all exact-scope/security/authorization controls remain in force.
- A successful non-production end-to-end journey is evidence of integration, not production acceptance or launch approval.

## 11. Review disposition

**Recommended immediate priority:** build the D03-governed public research path and provider adapters, not a new TIA-local search engine. In parallel, close the small #2181 conformance fixture defects and continue W1/DB2-L work. The first meaningful milestone is one real public product/company research journey persisted through D03 and TIA and visible in the actual dashboard, tested by a live Playwright profile.

This is the current integration baseline for TIA Production 2027. Revisit it only when new source/CI/runtime evidence changes a recorded status.


## 8B. D03 source catalogue and policy-verification implementation status (2026-12-26)

A repository inspection confirms that D03 already owns the canonical source catalogue record and grant lifecycle. Do not create a second TIA-local source master or duplicate D03 source identity.

### Existing implemented structures

- `ResearchSource` is the D03 source record: source ID, Foundation scope, name, source type, trust tier, canonical locator, permitted-use basis, terms/license/access/robots policy references, retrieval mode, rate limit, creator, lifecycle status, independent review, Owner approval reference and version.
- Source records are stored through the D03 research repository and are immutable in their identity/policy fields across ordinary version updates.
- `SourceRetrievalAuthorizationGrant` binds one exact source ID/version, Foundation scope, HTTPS origin, normalized path prefix, purpose, permitted-use basis, policy references, approval identity/reference, effective/expiry times, revocation and policy-verification reference.
- D03 application service enforces explicit create/read/revoke permissions, authenticated approver identity, qualified reviewer, verified Owner approval, exact approved source version/scope/policy references, automated retrieval mode, origin/path containment, typed policy receipt and audit.
- The point-of-use evaluator rejects mismatched source/version/scope/purpose, revoked/expired/not-yet-effective grants, unverified policy outcomes, missing policy-verification reference, unsafe URL/path forms and out-of-scope origins.
- The policy receipt contract binds all four policy dimensions (terms, license, access and robots) to the exact source/version/scope/locator/permitted-use/retrieval-mode/purpose, with separate evidence references and verification expiry.

### Actual gap — do not mistake the contract for operational authority

The production `SourcePolicyVerifier` implementation is still absent. Current test doubles synthesize receipts; they prove service enforcement, not the truth or currency of any real policy evidence. Consequently:
- No real source is established as authorized for automated retrieval merely because a `ResearchSource` is approved.
- The current source catalogue is a governed identity/metadata register, not yet a populated and verified country/commodity source directory.
- Country, language, commodity/source-category coverage and canonical domain metadata still need a governed extension or linked catalogue projection; do not weaken or repurpose the D03 source identity fields to carry these concepts.
- Retrieval authorization and model-processing transfer authorization remain separate. A retrieval grant never implies consent to send page content to a model.
- Unknown, stale, inaccessible, contradictory or unresolvable policy evidence remains deny/unknown; no permissive fallback.

### Next implementation sequence

1. Define a non-duplicative source-catalogue projection keyed by exact D03 `source_id + source_version + scope`, adding jurisdiction, country, language, commodity/source category, canonical domain, source owner, coverage and freshness metadata without creating a parallel source identity.
2. Define the policy-evidence reader/verifier composition boundary for the four exact policy references. It must resolve evidence, verify publisher/authority, content hash/version, observed time, purpose compatibility and expiry; no synthetic `VERIFIED` results in runtime composition.
3. Add adversarial tests for changed policy documents, stale evidence, source-version drift, scope mismatch, contradictory terms, robots denial, redirects/origin escape and missing evidence. Default is fail closed.
4. Only after the verifier has an independently trusted evidence authority and the applicable Owner/D03 approvals, compose it into the D03 application service. No source activation is implied by schema or test completion.
5. Populate the Poland/Egypt country-desk catalogue only from identified public sources with documented policy evidence. Search snippets remain leads; page retrieval requires a separate exact D03 grant.

### Related implementation increments

- PR #2184: TIA-owned deterministic country-desk query planner (Polish/English and source-category-aware plan); CI passed on the recorded head.
- PR #2185: Group Research provider-neutral bounded search contract; CI census/ledger checks passed on the recorded head. It does not implement or activate a search provider.
- These increments define the planning/execution seam only. They do not close the D03 policy-verifier gap or authorize external retrieval/model transfer.


## 8C. Policy-evidence trust boundary — implementation findings (2026-12-26)

A focused inspection of the current D03 implementation confirms that the missing production verifier cannot safely be replaced by the existing Foundation evidence-byte reader.

### What the existing reader proves

`FoundationBusinessEvidenceObjectReader`:
- Requires an exact Group/Company/Business scope and checks that the Foundation Business record matches it.
- Resolves an exact Foundation evidence reference and requires `INTEGRITY_VERIFIED` metadata for the same Business resource.
- Reads the scoped stored bytes and independently checks byte length and SHA-256 against immutable Foundation metadata.
- Returns bytes or an integrity result; it does not decide what the document means, who has authority to interpret it, whether the publisher is authoritative for the policy, or whether the policy permits the requested purpose.

This is a valuable integrity primitive, but it is not a terms/license/access/robots policy verifier. A valid hash proves that the bytes match the registered evidence object; it does not prove legal permission.

### What the D03 verifier boundary currently proves

- `SourcePolicyVerifier` is currently a protocol port. The D03 service calls the injected implementation and validates that the returned immutable receipt matches the exact current source ID/version, scope, locator, permitted-use basis, retrieval mode, purpose, all four policy references, four VERIFIED outcomes, four evidence references and the receipt validity window.
- The service correctly rejects absent, boolean, stale, incomplete and mismatched results.
- The trust root is the injected verifier implementation. The receipt's `verifier_id` and `verification_ref` are descriptive identifiers; the current receipt contract does not itself authenticate a verifier signature or independently establish that its evidence references were reviewed by an authorized policy decision-maker.
- Existing lifecycle tests use synthetic verifier doubles. They prove fail-closed service behavior, not the correctness of real policy interpretations.
- The current D03 research reference implementation remains SQLite-backed; the presence of a separate PostgreSQL repository adapter is not evidence that the production D03 authority and its policy-review records are deployed or composed on PostgreSQL.

### Required authority before a concrete verifier can be trusted

Do not implement a verifier that turns readable documents, HTTP status, robots text, metadata, an LLM summary or a hash match directly into `VERIFIED`. The next safe implementation boundary is a separately governed, immutable policy-review decision record (or an explicitly approved equivalent existing Foundation authority) with:

1. Exact D03 source ID/version, Foundation scope, canonical locator, permitted-use basis, retrieval mode and intended purpose.
2. Four independent policy dimensions: terms, license, access policy and robots policy. Each dimension records its exact evidence reference, immutable content hash/version, publisher/authority identity, observation time, outcome (`VERIFIED`, `REJECTED` or `UNKNOWN`), reviewer identity and rationale/reference.
3. Authenticated reviewer identity and an independently verifiable qualification/authority decision for the policy-review type and exact scope. Under current project governance, the Owner is the only authorized human authority; do not invent a committee or treat another department as an approver. Until the Owner explicitly delegates this policy-specific decision to a named qualified role, the exact policy-review decision requires the Owner's approval. A source's ordinary `reviewed_by` field or Owner approval of source registration must not silently stand in for this policy-specific decision.
4. A bounded validity window and explicit invalidation/re-review when evidence changes, expires, becomes inaccessible, conflicts, or the source locator/policy reference/purpose changes.
5. An auditable decision reference that the injected verifier can resolve from the authoritative record store. If no trusted decision record or reviewer authority is configured, the verifier returns UNKNOWN or fails closed.

This is a governance/evidence decision boundary, not an automated legal-opinion engine. Automation may validate binding, integrity, completeness, freshness and explicit outcomes; it must not invent the human policy conclusion.

### Required adversarial acceptance

Before composition into D03, tests must prove rejection/UNKNOWN for at least:
- Any missing one of the four policy dimensions or missing evidence reference.
- Evidence whose current bytes/hash/version differ from the reviewed snapshot.
- Wrong source version, scope, locator, policy reference, permitted-use basis or purpose.
- Unauthenticated or unqualified reviewer, wrong review type/scope, missing decision authority, or a decision record that cannot be read back.
- Explicit terms/license/access/robots rejection, including robots denial.
- Expired, revoked, superseded or otherwise stale review decisions.
- Conflicting policy evidence or an inaccessible publisher/evidence source.
- Redirects to another origin or outside the granted path; each redirect hop must be independently constrained by the retrieval grant, or redirects must be rejected.

Positive tests must use a real-shaped but isolated authoritative review-record fixture and verify exact read-back. Synthetic receipt doubles remain unit-test fixtures only and must never enter production composition.

### Implementation order and non-authorization

1. Identify and approve the canonical authority and record lifecycle for policy-specific review decisions; reuse an existing Foundation authority only if its semantics and controls actually satisfy the requirements above.
2. Define the immutable typed decision record and read-back port, including reviewer qualification, scope, evidence hashes/versions, purpose and expiry.
3. Implement the D03 verifier as a composition of the trusted decision reader and Foundation integrity reader; it may emit VERIFIED only from an exact current approved review decision.
4. Add the adversarial and positive conformance tests, then compose the verifier into D03 without activating any source.
5. Separately complete source-specific D03 retrieval grants and model-processing authorization where applicable.

Until these steps are accepted, no production `SourcePolicyVerifier` exists, no public source is authorized for automated retrieval by this work, and no captured page content may be transferred to an external model. This section changes no permission, source status, grant, credential, runtime, database, deployment or production gate.


## 8D. Adaptive product-led global country research architecture (2026-12-26)

### Architectural decision

Poland/Egypt is one acceptance fixture only. Neither country, nor any fixed country pair/list, is a TIA product default. The research map is generated per trade request from the product, its required specifications, the trade roles and the available evidence.

The system is **product-led and evidence-driven**, not country-led and not a static global country checklist.

### Country roles are distinct

The research model must keep these roles separate rather than collapsing every country into "origin":
- production / growing / extraction country;
- processing / manufacturing / transformation country;
- export / supplier-market country;
- buyer-market / destination country;
- transit country;
- logistics / consolidation hub.

A country may hold multiple roles for one product and transaction. Country role is not proof of legal origin, exporter eligibility, route feasibility or supplier capability. Those are separate claims with their own evidence.

### Adaptive country-map lifecycle

1. **Parse the trade request.** Normalize the product identity and specification without conflating commercial grade with cultivar, material type, processing form or certification.
2. **Preserve explicit constraints.** User-specified origin, destination, excluded countries, preferred markets and mandatory conditions are hard constraints or explicit seeds, not facts to silently override.
3. **Generate candidate country signals.** Use product-specific evidence sources such as official production statistics, agricultural/mining/industrial authorities, customs/trade statistics, export registries, recognized associations and validated market intelligence. A source result is a signal with provenance, not an automatic country qualification.
4. **Classify role and evidence state.** Preserve USER_PROVIDED, SOURCE_VERIFIED, SUPPLIER_CONFIRMED, AI_INFERRED and UNKNOWN distinctly. AI_INFERRED can suggest an exploratory search branch but cannot establish production, export capability or eligibility.
5. **Select a bounded research frontier.** Rank candidates using explicit, inspectable evidence dimensions (relevance to the requested product/role, authority and source quality, freshness, corroboration and coverage). Do not hide the decision in an opaque score. Apply per-role and total query budgets; record why candidates were included, deferred or excluded.
6. **Build each country desk.** Resolve local languages and terminology, local authoritative source classes, registry identifiers, source coverage and policy evidence. Preserve original-language material alongside any translation.
7. **Expand or stop adaptively.** Expand to additional countries when coverage is weak, evidence conflicts, the current frontier has insufficient comparable suppliers/offers, or an explicit user constraint requires it. Stop only against a stated coverage/quality threshold or budget and disclose what remains unsearched.
8. **Feed the trade planner.** Convert selected country-role candidates into country-desk query intents. Search leads remain leads; D03 source grants govern page retrieval and model-processing permission remains separate.
9. **Evaluate the transaction.** Compare suppliers and offers on normalized product/specification, availability, commercial terms, route feasibility, risk and evidence freshness. Do not infer country suitability or "best deal" from country selection alone.

### Required output and explainability

Every research map must preserve:
- product/request ID and version, map version and digest;
- country code/name, one or more distinct trade roles, and whether the country was explicit or evidence-discovered;
- evidence state, exact evidence/source references, source version, observation time and expiry/freshness;
- inclusion/exclusion/defer reason and any contradictory evidence;
- language/source-category plan and bounded query budget;
- selected, exploratory, deferred and unsearched country counts by role.

The UI must distinguish "countries considered" from "countries researched", and both from "countries with verified suppliers" and "countries with comparable current offers". Never claim global coverage because a finite candidate list was generated.

### Ownership and boundaries

- TIA owns product interpretation, trade-role semantics, country-frontier selection policy, request-specific orchestration and commercial comparison.
- AI Group / D03 owns generic research-provider adapters, source governance, evidence identity/storage, source grants and shared research infrastructure.
- Country-specific source terms and country/language metadata belong in governed source-catalogue projections linked to exact D03 source versions; do not create a second source master.
- No country list, source, provider, model, route, supplier, price or regulatory conclusion is hard-coded as globally authoritative.
- User constraints and Owner-reserved approvals remain binding. Adaptive discovery does not authorize external contact, paid providers, model transfer, production activation or supplier outreach.

### Acceptance scenarios

The same code path must support unrelated product families without changing the country-selection algorithm:
- fresh agricultural produce;
- minerals and metals;
- industrial chemicals/materials (subject to applicable safety and policy controls);
- textiles and manufactured goods;
- machinery and components.

Acceptance must prove that different product evidence yields different country maps; multiple roles for one country are retained; explicit constraints survive; AI-inferred candidates remain exploratory; stale/contradictory evidence is surfaced; budgets are enforced without silent truncation; and no map claims exhaustive coverage. Poland-to-Egypt apples remains one fixture, not a production default.


## 8E. Adaptive country-map implementation seam (2026-12-26)

PR #2187 adds the first pure executable country-frontier composition after PR #2184's query planner:
- It accepts product-keyed country/role signals and explicit user constraints; it does not hard-code Poland, Egypt or any other country.
- It distinguishes production, processing, export market, supplier market, buyer market, destination, transit and logistics hub roles.
- It preserves USER_PROVIDED, SOURCE_VERIFIED, SUPPLIER_CONFIRMED, AI_INFERRED and UNKNOWN states with exact source/evidence bindings where applicable.
- Explicit constraints and evidence-backed signals can enter a bounded selected frontier; AI_INFERRED remains exploratory; UNKNOWN remains deferred; over-budget candidates remain visible as deferred rather than silently disappearing.
- It creates a deterministic request-bound map digest and an explainable disposition for every candidate.

The original PR #2187 implementation was superseded by the clean mainline integration in PR #2199. Its country-map and expanded-role code is merged to main as part of #2199 commit `8663696b2046aa6e9fab470acb5737b206f54319`; the integrated adaptive-country test batch passed 56 tests. This acceptance supersedes the earlier stacked-branch CI status. The pure mapper trusts the upstream evidence-state classification and does not verify D03 source policy, discover countries from the internet, infer legal origin, qualify suppliers, establish route feasibility or claim exhaustive coverage.

The next required increment is the evidence-producing country-signal pipeline: product-specific official trade/production/processing/export evidence, source freshness and conflict handling, plus a governed reasoned expansion/stop policy. It must be composed through Group/D03 research and exact source grants; no second source master, provider activation, model transfer, supplier outreach or production activation is implied.


## 8F. D03-to-TIA country evidence projection seam (2026-12-26)

PR #2188 adds a strict read-side projection from canonical D03 `ResearchSource`, `ResearchEvidence` and `ResearchFinding` records into TIA product/country/role signals.

The projection requires:
- exact source ID/version, evidence ID/version and reviewed finding ID/version;
- verified evidence, a reviewed structured `country_market_role` finding, exact evidence-to-finding/project linkage and identical Foundation scope;
- a current UTC observation/expiry window;
- for `SOURCE_VERIFIED`, an Owner-approved tier-1 official registry or regulator source;
- for `SUPPLIER_CONFIRMED`, a company-primary source with tier-1 or tier-2 trust.

It projects explicit structured claims only. It does not mine countries from arbitrary prose, create or verify D03 evidence, fetch a source, validate the production SourcePolicyVerifier, authorize model transfer, determine legal origin, qualify a supplier or assert current availability.

This is a TIA interpretation/projection boundary over Group/D03-owned evidence, not a second evidence store or source catalogue. D03 retrieval grants and model-processing transfer authorization remain independent gates. The original PR #2188 implementation was superseded by the clean mainline integration in PR #2199. The exact-binding projection and selected-map query handoff are merged to main in #2199; the integrated adaptive-country batch passed 56 tests.


PR #2188 also connects the selected adaptive map entries to the existing country-desk query planner. Only `selected` entries become `CountryRole` inputs; exploratory AI hypotheses and budget-deferred candidates do not silently become search targets. Localized country names are accepted only when explicitly supplied; absent translations fall back to the canonical name and are never generated by this projection.


## 8G. Country/source catalogue discovery and sparse localized query handoff (2026-12-26)

### Mainline implementation status

The following increments are now merged to `main`:

- PR #2186: D03 source-catalogue metadata projection, merge commit `356b06806455b0e8596cc3229f42b4bb74b1f9ad`. The projection is keyed to the canonical D03 source ID/version, Foundation scope and canonical HTTPS domain; it carries jurisdiction, language, commodity category, source category, source owner, coverage tags, metadata evidence references and review/expiry metadata. Its dedicated workflow passed 11 tests.
- PR #2199: adaptive country intelligence integration, merge commit `8663696b2046aa6e9fab470acb5737b206f54319`. It integrates the country-role taxonomy, evidence-led country map, D03 country-evidence projection, map-to-query handoff, catalogue-driven country/source discovery and sparse localized query handoff. The combined adaptive-country integration workflow passed 56 tests; the full PR acceptance checks also passed enterprise batch, PostgreSQL conformance, TIA discovery/provider contracts, trade-discovery evidence chain, census and Project Activity Ledger.
- PR #2198: Group search contract and TIA lead/evidence chain, merge commit `76cd8f0ba757c99067df60ef5e5221458a63c309`. It provides the downstream Group search request/result boundary and D03 evidence capture/claim adapters. Search results remain lead-only until separately evidenced.

### Catalogue-driven discovery behavior

The TIA country-intelligence planner composes the selected product/country/role frontier with reviewed D03 catalogue metadata across:
- selected country and trade role;
- requested language;
- commodity category;
- source category.

It emits bounded discovery targets and an explicit coverage matrix with covered and uncovered cells. It excludes non-reviewed source records and stale catalogue reviews. Catalogue jurisdictions that are not present in the selected country map may be retained as exploratory leads, but they are not silently promoted into selected country roles. Missing localized source-category terms fail closed instead of generating guessed translations or empty queries.

The sparse query handoff builds one-cell country-desk research intents so the upstream query planner does not create a Cartesian product of unsupported country/language/category combinations. It preserves request ID/version, deduplicates cells, enforces query bounds and exposes uncovered coverage rather than silently truncating or overstating global research.

### Ownership and trust boundaries

- D03 owns canonical source identity, source lifecycle, policy decisions, retrieval grants and evidence lifecycle.
- The D03 source-catalogue profile is descriptive metadata linked to an exact D03 source version. Matching is not authorization.
- TIA owns product-specific country-role selection, trade query intent, coverage interpretation and commercial semantics.
- Group owns provider-neutral search execution contracts and shared provider adapters.
- Group search responses project into TIA as LEAD_ONLY. They do not establish source verification, supplier qualification, current stock or a binding offer.
- A country/role signal is not legal origin, exporter eligibility, route feasibility or proof of a qualified supplier.
- The country map and catalogue planner are bounded research-planning components, not an exhaustive global survey and not a live provider activation.

### Remaining gaps before live country-desk operation

1. A production D03 SourcePolicyVerifier backed by immutable, qualified, current policy-review decisions for terms, license, access and robots. Test doubles and descriptive verifier identifiers are not production authority.
2. Source-specific approved retrieval grants, retention rules and point-of-use authorization for each source/version/URL/purpose.
3. A real provider implementation behind the Group SearchProviderAdapter, selected from an already authorized free-tier service only after the Owner's applicable credential/external-service approval. No provider is activated by these merges.
4. A bounded HTTP fetcher composed with the acquisition plan and integrity validator, followed by D03 evidence capture and independent D03 verification. CAPTURED is not VERIFIED.
5. PostgreSQL-backed D03 production composition and read-back for the real vertical slice, not merely unit or SQLite reference tests.
6. Product/capability/supplier intelligence composition using existing TIA counterparty and capability models; no parallel Supplier/Product Master should be introduced.
7. Real API/UI/worker integration and a separate live Playwright profile with non-production scope, cleanup and retention evidence.

No paid service, credential creation, supplier outreach, external communication, model transfer, production migration/deployment/cutover/activation or policy approval is authorized by these implementation increments.


## 8H. PostgreSQL Research Desk composition and versioned reference data — 26 December 2026

- PR #2220 merged as `72b1feac74040a9b69be25a048be064a624ffd41`. The PostgreSQL runtime can compose the D03-backed Research Desk from an injected trusted reference-data provider, TIA-owned request/project links and the authorized D03 read port. Composition performs no D03 read or network call.
- PR #2221 merged as `c5b762658f23c0bbef0ce971f62733cbb8dd94d6`. Added an exact-match snapshot-backed provider requiring an injected approved, versioned, non-expired local reference snapshot. Product/country resolution is exact after Unicode/whitespace normalization; there is no fuzzy match, guessed country code, automatic translation or network access. Typed request fields map only to their defined roles; generic `target_countries` remains ambiguous and visible. Snapshot identity and reference issues are carried into the plan.
- This is a provider implementation, not a production reference dataset. No country/product/language corpus is bundled. The snapshot's approval metadata is deployment-supplied attestation, not cryptographic authority verification. An Owner-approved snapshot with traceable source and terms metadata remains a deployment prerequisite.
- The D03 source-catalogue profile projection remains non-persistent. Approved source-coverage assertions are not interchangeable with profiles and cannot be promoted into language/category/source-owner metadata. The next D03 increment requires a separate profile lifecycle, exact evidence binding, real review/expiry, and a typed read contract. This lifecycle remains separate from retrieval grants and model-processing authorization.

## 8I. Authenticated Research Desk planning API — 26 December 2026

- PR #2222 merged as `fa9f3770e4afdb46582a790121fd9796b8bc8f90`. Added authenticated `POST /api/v1/tia/requests/{request_id}/research-desk/plan`. Caller supplies only request ID and Business scope; country maps, query handoffs, claims and provider IDs remain server-derived. Response exposes adaptive country map, D03 catalogue coverage, localized query handoff, reference snapshot identity and reason-coded issues.
- Planning uses `tia.discovery.run`, exact current TradeRequest version/status, trusted server time, correlation and audit. It performs no search I/O. Unconfigured service returns 503.

## 8J. Explicit governed Research Desk execution API — 26 December 2026

- PR #2223 merged as `bc9ed61d6a2c1738edb8dc42550c53ecccacbbb6`. Added authenticated `POST /api/v1/tia/requests/{request_id}/research-desk/run`, requiring CSRF/session, exact Business scope and idempotency key. The endpoint accepts no caller-supplied query handoff or provider identity and delegates to TIAApplication plus Group's governed Research runtime.
- The response preserves lead-only results, provider/query provenance, failures, partial coverage and usage status. It does not promote search leads to suppliers or persist evidence. No-frontier plans return no execution; unconfigured runtime fails closed.
- Exact-head acceptance evidence for #2222: Enterprise Batch 1,082 passed/16 skipped; Operational Acceptance 373 passed/14 skipped. For #2223: Enterprise Batch 1,082 passed/16 skipped; Operational Acceptance 374 passed/14 skipped; all census and append-event checks succeeded.
- These API surfaces do not activate any provider. No credentials, paid services, live external search, target-site retrieval, model transfer, supplier communication or production deployment occurred.

## 8K. Remaining production-critical work

1. Build and Owner-approve a versioned reference snapshot from authoritative, traceable country, language, commodity/product and localized source-category sources; retain exact source/license/version provenance and review expiry.
2. Implement the D03-owned source-catalogue profile lifecycle and authorized read DTO, without converting coverage assertions into profiles or treating profiles as source retrieval grants.
3. Configure a Group Research search provider only after its exact provider contract, terms/retention, data classification, credentials, activation and usage/audit controls are approved.
4. Exercise the full authenticated request → Research Desk plan → explicit governed search → lead projection path using deterministic provider fixtures. Live validation remains separately gated.
5. Keep target-site retrieval, external model processing, and supplier communications as separate operations with their own permissions and evidence gates.

The current mainline now has planning and explicit execution HTTP surfaces, but it is not yet a live production Research Desk: the reference snapshot and live Group provider remain unconfigured, D03 catalogue profiles remain empty, and no live search has been executed.

## 8L. Dynamic Knowledge Acquisition and reference-data discovery gap — 26 December 2026

### Current implementation findings

- The exact snapshot provider in `src/tia/discovery/reference_data.py` intentionally performs exact normalized alias matching only. An unknown product alias raises `TIAResearchReferenceResolutionError`; unresolved typed country values produce reason-coded issues but are not preserved as exploratory country-role query cells; generic `target_countries` remains ambiguous and is not role-assigned.
- `src/tia/discovery/research_desk_inputs.py` requires a reference-data provider in the current D03-backed composition.
- `src/tia/discovery/query_planner.py` requires typed ISO alpha-2 country roles and explicit localized term packs. Missing source-category terms skip the affected cells; no generated queries causes planning failure.
- The behavior preserves canonical correctness but currently makes preloaded reference vocabulary a prerequisite for the only Research Desk planning route. No global country/product/language corpus is bundled.

### Gemini / Agent readiness finding

- The Gemini Interactions adapter and a registration helper are implemented, but the helper requires caller-supplied transport, Foundation JIT secret gateway and deployment readiness callback. No default runtime composition, active credential, live request or project/model/quota eligibility evidence is present in the inspected mainline.
- The existing default TIA prompts are BUSINESS_CONFIDENTIAL and are not eligible for Gemini Free. A synthetic INTERNAL-only adapter test does not alter that classification. No captured source content may be sent to an external model without the separate ModelProcessingSourceAuthorizer and exact classification/route authorization.

### Direction

The new architecture decision `docs/architecture/TIA_DYNAMIC_KNOWLEDGE_ACQUISITION_AND_NON_BLOCKING_REFERENCE_DATA_2026-12-26.md` defines the next increment: optional trusted reference enrichment, preservation of raw request terms, a separate exploratory query contract for unresolved country/product/language/source-category inputs, provenance-bearing Agent proposals, and bounded partial coverage. Keep exact canonical matching strict and keep model-inferred proposals distinct from SOURCE_VERIFIED/SUPPLIER_CONFIRMED facts.

No live provider activation, credentials, source retrieval, model transfer, paid use, supplier communication, deployment or production cutover is authorized by this direction.

## 2026-12-26 — PR #2224 merged: Dynamic Knowledge Acquisition direction

- PR #2224 merged by squash as `789d301b597f3eea3d84b873695c6fab10949d64`, from exact tested head `5513b73fff2759655d27adfbcd8cd8832c04d4e3`.
- Added `docs/architecture/TIA_DYNAMIC_KNOWLEDGE_ACQUISITION_AND_NON_BLOCKING_REFERENCE_DATA_2026-12-26.md`, recording optional reference enrichment, preservation of raw request terms, a separate exploratory query contract, provenance-bearing AI proposals, and non-blocking partial discovery.
- Updated the TIA production integration review, session handover and Owner execution checkpoint with the verified current gaps and Gemini readiness boundary.
- Exact-head checks SUCCESS: Final Enterprise Batch Acceptance, Project Activity Ledger (push and PR runs), and both append-event checks. Documentation-only; no runtime or production capability changed.
- Next: implement non-blocking raw-request/reference composition and the separate bounded exploratory query planner (Increment A+B). Keep exact canonical resolution strict; do not assume Gemini is live or eligible for current business-confidential prompts.

## 2026-12-26 — PR #2226 merged: provenance-aware exploratory query planner

- PR #2226 merged by squash as `dccc10eca17166006d7ad26eac3d746fb4f0289c`, from exact tested head `a159d966211ad6724adcd52e39df3fe042743e2f`.
- Added `src/tia/discovery/exploratory_query_planner.py` as a separate bounded text-first planner. It preserves unresolved raw country wording, optional non-authoritative country-code/role hints, optional language packs, generic source-category fallback, producer/confidence/source references and USER_PROVIDED/AI_INFERRED/UNKNOWN states.
- The planner emits reason-coded exploratory cells, deterministic request-bound IDs/digests and explicit user-supplied / AI-inferred / unknown exploratory disposition. Empty country frontiers are reported rather than fabricated. The strict canonical planner is unchanged.
- Exact-head checks SUCCESS: TIA Discovery and Website Provider Tests, TIA Adaptive Country Intelligence, PostgreSQL Persistence Conformance, Trade Discovery Evidence Chain, Final Enterprise Batch, both Census checks, Project Activity Ledger and both append-event checks.
- A first test run exposed an incorrect test expectation: raw user country text without canonical resolution must remain `COUNTRY_IDENTITY_UNRESOLVED`. The assertion was corrected and the complete exact-head matrix passed on the final SHA.
- This is a planning seam only; it is not yet composed into authenticated Research Desk execution or Group Search. No model invocation, source retrieval, provider activation, credentials, external transfer, paid use, supplier contact or deployment occurred.
- Next: compose raw request/reference enrichment as optional input, then adapt exploratory query plans into the existing Group-governed search contract while preserving per-cell provenance and coverage.

## 2026-12-26 — PR #2228 merged: raw TradeRequest exploratory bridge

- PR #2228 merged by squash as `c0f8caf133648245e3ae4a0b264e491cf9a60666`, from exact tested head `b116ba4205b122ef0e41b9d73c747db6a25fa8f4`.
- Added `exploratory_intent_from_trade_request`: original product text and request specification are retained without requiring a reference snapshot; typed origin/supplier/buyer/destination/transit fields retain their declared roles; generic `target_countries` remains role-ambiguous and is not silently assigned.
- Exact-head checks SUCCESS: TIA Discovery and Website Provider Tests, PostgreSQL Conformance, Adaptive Country Intelligence, Trade Discovery Evidence Chain, Final Enterprise Batch, both Census checks, Project Activity Ledger and both append-event checks.
- This remains a pure planning helper and is not yet wired into the authenticated Research Desk plan/run API. No live provider, model invocation, target retrieval, model transfer, credentials, paid usage, supplier communication or deployment occurred.
- Next: compose exact reference enrichment as optional input and route unresolved requests through this exploratory path; then adapt the exploratory plan to the Group-governed search request while preserving provenance and query-level coverage.


## 2026-12-27 — PR #2230 merged: non-blocking exploratory Research Desk composition

- PR #2230 merged by squash as `3f27f8a21dca0524f726f2b06784a1f14fc803dc`, from exact tested head `d52a1a6294bd068a7ab5093434e8bd85f83b5093`.
- `TIAResearchDeskService` now attaches a provenance-bearing exploratory query plan alongside the existing strict canonical plan. The strict path and its D03 claim validation remain unchanged.
- If exact product/reference resolution raises the dedicated `TIAResearchReferenceResolutionError`, the desk returns `EXPLORATORY_ONLY` instead of failing: raw product wording, request specifications, typed country wording and ambiguous `target_countries` are retained with unresolved-language/role reason codes. Canonical product key/map/handoff remain null rather than being fabricated.
- The authenticated Research Desk plan/run payload now exposes exploratory query text, country/role/language hints, provenance states, producers, confidence/source refs, dispositions and reason codes. Existing plan payload fakes remain backward compatible.
- Exact-head checks SUCCESS: Enterprise Batch, TIA D03 Research Contract Tests, Discovery Provider Contracts, Trade Discovery Evidence Chain, Adaptive Country Intelligence, PostgreSQL Conformance, Operational Acceptance, both Census checks and both append-event checks.
- Exploratory plans remain planning-only. Group `SearchRequest` currently requires resolved language and ISO country code; no fabricated placeholders were added. No unresolved exploratory text was sent to a search provider/model. Canonical governed search remains the only external invocation path, subject to provider/classification/usage controls.
- No live Gemini invocation, model transfer, target-site retrieval, supplier communication, paid use, credentials, provider activation or deployment occurred.
- Next: add a Group-owned provider-neutral exploratory search request contract that explicitly supports unresolved country/language metadata and preserves query-level provenance; then enforce PUBLIC-only classification and provider eligibility before any outbound invocation. Separately inspect/compose the already implemented Gemini adapter only for eligible public, minimized tasks; do not use it to send confidential request or source content.


## 2026-12-27 — PR #2232 merged: Group exploratory SearchRequest and PUBLIC gate

- PR #2232 merged by squash as `135f85d352bc5a957986d042c21344ec6315b15f`, from exact tested head `75bb72a67697c4479ed84acb28b1a13a0eb5521c`.
- Group `SearchQuery` now supports unresolved country/language values without fabricating canonical ISO codes or language tags. It retains original country text, non-authoritative code/role hints, evidence states, query disposition, reason codes, producer identities, confidence values and source references.
- TIA now adapts exploratory plans into the Group-owned `SearchRequest` contract and projects returned leads without promoting hints to canonical country/role/language. Producer/confidence/source-reference provenance survives the round trip; results remain `LEAD_ONLY`.
- Authenticated Research Desk run composition now routes exploratory requests through the same Group governed search runtime as canonical requests. Empty frontiers remain no-ops; ambiguous user-supplied country text can produce exploratory queries without assigning a trade role.
- Added `SearchRequestClassificationResolver` to Group's governed search runtime. Missing resolver, resolver error or any classification other than exact `public` is rejected before provider resolution, usage reservation or provider invocation. Classification is not caller-supplied.
- Exact-head acceptance: TIA D03 Research Integration Contract Tests SUCCESS; TIA Discovery and Website Provider Tests SUCCESS; Adaptive Country Intelligence SUCCESS; Trade Discovery Evidence Chain SUCCESS; D03 Evidence Capture Integration SUCCESS; Operational Acceptance SUCCESS; PostgreSQL Conformance SUCCESS; Final Enterprise Batch SUCCESS; both Census checks SUCCESS; append-event SUCCESS. One duplicate Project Activity Ledger invocation returned a transient GitHub HTML/Unicorn response; the subsequent Project Activity Ledger run completed SUCCESS.
- No production `SearchRequestClassificationResolver` implementation or live search provider is configured in this increment. The runtime therefore fails closed by default until a trusted deployment composition is supplied. No live provider invocation, target-site retrieval, Gemini invocation, model transfer, credentials, paid use, supplier communication or deployment occurred.
- Next: implement and test the trusted classification resolver against authoritative source/request lineage; compose it only in an approved non-production PUBLIC-only lane with exact provider readiness and usage policy. Then run end-to-end public-source search and evidence capture, preserving partial successes and lead-only status.

## 2026-12-27 — PR #2234 merged: exact outbound search disclosure authorization

- PR #2234 merged by squash as `b45b8c596a7b80fffe38c8bd8ddc2c0142d1a0a7`, from exact tested head `c30b990a112ac06038186d5b06b6f1176ce1bd88`.
- Added Group Research's typed `SearchRequestDisclosureAuthorization` contract and `AuthorizedSearchRequestClassificationResolver` adapter. The decision binds exact Business, actor, task, request/version, plan digest, SHA-256 digest of the complete immutable SearchRequest (including query provenance), exact approved query IDs, provider/version/service destination, purpose, source-lineage refs, reviewer/Owner authority refs, approval ref, validity interval, record digest and signature reference.
- Resolver returns effective `public` classification only after an exact current authorization is read, query source-lineage refs are covered, and an injected authority verifier confirms signature/Owner authority/revocation/currentness. Missing, mismatched, altered, expired, denied, unknown or unverifiable decisions fail closed.
- Governed Group search runtime now supplies exact provider ID/version and service ID to the classification resolver before provider resolution, usage reservation or invocation.
- Exact-head checks all SUCCESS: Final Enterprise Batch Acceptance, TIA D03 Research Integration Contract Tests, TIA Trade Discovery Evidence Chain, TIA D03 Evidence Capture Integration, PostgreSQL Persistence Conformance, DB2-L AST Census, W1 D05 AST Census, both append-event checks and Project Activity Ledger.
- **Trust boundary:** this is a typed contract/adapter seam only. No production append-only search-disclosure authorization repository, cryptographic signature/trust-root implementation, Owner-authority resolver, revocation service or production composition exists yet. Synthetic tests are not approvals. No actual Owner authorization was created; no provider was invoked; no external data was transferred; no credentials, paid use, supplier communication or deployment occurred.
- **Next implementation:** establish the authoritative Foundation/Group decision repository and cryptographic/authority verifier; define the exact privacy-safe public query projection and lineage evidence; then request/record an explicit Owner-approved, provider-specific, bounded public-search pilot. Until all three are implemented and approved, governed search remains fail-closed. Do not equate this search-disclosure gate with D03 source-site retrieval grants or ModelProcessingSourceAuthorizer permissions.

## 2026-12-27 — PR #2236 merged: Foundation-backed exact search disclosure approval

- PR #2236 merged to `main` as squash commit `b4b17429726ace3491ceb959e508c5a572db6ab5`, exact tested head `d4a5252b66c289cc6ed2ea5aa59686fd686f2f60`. Superseded PR #2235 was closed after `main` advanced with a test-file commit and the original branch became merge-conflicted; PR #2236 reapplied the complete implementation on the current base.
- Foundation now has `SearchDisclosureApprovalCase` and `FoundationSearchDisclosureApprovalWorkflow`. A case binds Group/Company/Business, requester actor, task, exact TIA request/version, plan digest, complete Group `SearchRequest` SHA-256 digest (including query lineage), provider/version/service, purpose, public classification, exact query IDs, source-lineage refs, creation and expiry.
- The Foundation approval-request ID is deterministically derived from that exact identity. The ID is a locator only; the Group adapter still verifies the approval and evidence independently.
- The workflow stores the immutable case JSON as Foundation evidence scoped to the approval request, requires integrity verification before attaching/submitting, and by default requires a durable Foundation evidence store. It reuses the existing Foundation permission/authority and approval workflow: independent reviewer followed by final Owner approval.
- Foundation evidence now exposes `read_verified_content`, which re-reads scoped bytes and verifies exact size and SHA-256 before returning content.
- Group's `FoundationSearchDisclosureAuthorizationAdapter` implements the disclosure reader/verifier boundary. On every search invocation it re-reads the Foundation approval snapshot and evidence bytes, checks the approved state, exact Business/Company/Group, requester, independent reviewer, final configured Owner, active owner-reserved permission, exactly one active OWNER_ONLY independent-review rule, evidence metadata and live digest, canonical case encoding, exact payload/provider/service/lineage bindings and expiry. Missing or invalid facts fail closed.
- Owner can revoke an individual approved disclosure through the Foundation workflow. Revocation changes the request to REJECTED and appends a dedicated `search_disclosure_approval.revoke` audit event; subsequent runtime verification rejects the prior authorization. Retiring the authority rule or permission also invalidates it.
- D03 Research Integration CI now explicitly runs the two pytest modules for the exact Group disclosure resolver and Foundation approval lifecycle. The exact-head acceptance checks all SUCCESS: Final Enterprise Batch Acceptance (1,082 passed, 0 failures, 0 errors, 16 skipped), TIA D03 Research Integration Contract Tests, PostgreSQL Persistence Conformance, TIA Trade Discovery Evidence Chain, TIA D03 Evidence Capture Integration, DB2-L AST Census, W1 D05 AST Census, both append-event checks and Project Activity Ledger.
- **Trust/activation boundary:** no actual Owner approval case was created for a live request; no search provider was enabled or invoked; no outbound data was transferred; no credentials, paid usage, supplier communications or deployment occurred. Production use still requires the durable Foundation store and authenticated Foundation/TIA composition to be wired into the deployed Research Desk runtime, an explicit Owner-approved case for the exact query/provider/service, and an independently approved provider contract/usage setup. The deterministic ID is never an approval. This disclosure authorization remains separate from D03 target-site retrieval grants and ModelProcessingSourceAuthorizer model-transfer permissions.
- **Next implementation:** wire the authenticated TIA Research Desk preparation/approval lifecycle to this Foundation workflow, expose the exact outbound query payload for independent review and Owner decision, and then implement a provider-specific adapter with governed usage evidence. Keep external invocation disabled until those production dependencies and Owner authorization exist.


## 8M. Integrated Foundation search-disclosure preparation package — 27 December 2026 (in progress)

The implementation branch `tia/integrated-search-disclosure-research-desk` now composes TIA request-bound preparation with the existing Foundation approval workflow and Group governed search runtime. The package adds an authenticated preparation endpoint separate from execution, stores reviewer-readable canonical query text and provenance in immutable Foundation evidence, binds a stable task identity to Business/request/version/plan/payload, and records an idempotency-key digest to prevent key rotation from creating a second approval. Canonical and exploratory execution use the same stable task identity. Preparation does not invoke the provider or reserve usage. The package remains unaccepted pending exact-head tests, API contract coverage and full integration/enterprise checks. No live provider, credentials, outbound transfer, paid use, target retrieval, supplier communication or deployment is authorized.


## 2026-12-27 — PR #2237 merged: TIA Foundation search-disclosure preparation

- Merge commit: `8ceba4052d427aee8f0c0f86f9dff0ad2355440f`; PR #2237; implementation head: `65b75d8b10b11bcb63476d80d2af14c6e6d74d12`.
- Delivered as one integrated package across TIA Application, Group Research runtime, Foundation approval evidence, authenticated TIA API, tests/CI and implementation documentation.
- Added request-bound preparation of the exact canonical/exploratory Group SearchRequest. Preparation stores reviewer-readable canonical query text and source/user-origin lineage in immutable Foundation evidence, and does not invoke the provider or reserve usage.
- Added authenticated CSRF-protected `POST /api/v1/tia/requests/{request_id}/research-desk/disclosure`, separate from `/run`, returning exact query text/provenance, provider/version, request/plan/payload identity and approval/evidence references.
- Canonical and exploratory execution now use the same stable Business/request/version/plan/payload task identity as preparation. Foundation approval locators do not rotate with task IDs, while the immutable case still binds the exact task ID and content.
- Idempotency-key digest is stored in Foundation evidence: same-key retries replay the same approval/evidence across clock changes; key rotation or payload drift conflicts rather than creating a second approval. Foundation workflow also rejects reuse of an existing locator for different evidence.
- Acceptance evidence on exact PR head:
  - TIA Foundation disclosure preparation: 4 passed in the dedicated module, included in D03 Research Integration run #52150401775.
  - D03 Research Integration #52150401775 — success.
  - Final Enterprise Batch #52150401734 — success.
  - PostgreSQL Persistence Conformance #52150401856 — success.
  - TIA Operational Acceptance #52150401729 — success, including API CSRF/idempotency/fail-closed tests.
  - Trade Discovery Evidence Chain #52150401704 — success.
  - D03 Evidence Capture #52150401720 — success.
  - DB2-L AST Census #52150401712 — success.
  - W1 D05 AST Audit Producer Census #52150401804 — success; reference-side census baseline updated for the added Foundation fixture.
  - Project Activity Ledger #52150401752 and #52150396337 — success.
- PR #2237 merged; no branch-protection bypass or self-approval. No live provider activation, credentials, live search, paid usage, model transfer, target-site retrieval, supplier communication or deployment.
- Next package: implement provider-specific governed search adapter and usage-evidence integration in test/sandbox mode, retaining Owner approval gates for live activation and any paid/external processing.


## 2026-12-27 — PostgreSQL Search Usage & Audit Integration package (in progress)

- Branch: `tia/postgres-search-usage-audit-integration`, based on main `a105f282608c0b16e4c127eab1e5ac7533bd5c92`.
- Adds a TIA PostgreSQL composition path that builds `GovernedResearchSearchRuntime` with `PostgreSQLProviderUsageGuard` over the exact same caller-owned connection as Foundation and TIA.
- Requires injected Group Search provider registry, exact provider/version, SearchUsageProfile, provider-specific usage receipt verifier and trusted classification resolver. It creates no usage policy, provider registration, credentials, activation, migration or worker.
- Paid reservation profiles require an explicit Foundation Owner approval verifier; without it, paid composition fails closed. The actual PostgreSQL policy must already exist and match Business/provider/service.
- Builds immutable D05 EC-09 audit metadata from the exact Foundation Business scope and a digest bound to request/version/plan/query payload/provider/version/service.
- Exposes a provider-usage-only `ReconciliationOutboxRelay` on `PostgreSQLTIAComposition`. It relays reservation/settlement/pre-invocation-release events to Foundation and acknowledges only after append or exact event read-back confirmation. Relay execution remains an explicit worker operation; composition does not start it.
- Acceptance is pending exact-head PostgreSQL, Research runtime, Operational Acceptance and Enterprise Batch checks. No provider activation, live search, paid use, external transfer or deployment.


## 2026-12-27 — PR #2238 merged: PostgreSQL TIA Search usage and audit integration

- Merge commit: `da6435e730a5ae2907084fe5f00104f09349e67b`; PR #2238; tested head: `2f8c8487ba465b5cbe6f1be33923ba44f55508b2`.
- Added `build_postgres_tia_research_search_runtime`, composing Group `GovernedResearchSearchRuntime` with `PostgreSQLProviderUsageGuard` over the exact caller-owned connection shared with Foundation/TIA.
- PostgreSQL TIA composition now exposes both `provider_usage_guard` and a provider-usage-only `ReconciliationOutboxRelay`. A deployment-owned worker can explicitly call `provider_usage_audit_relay.relay_provider_usage_batch(usage_outbox_store=provider_usage_guard)`; no worker is started automatically.
- Provider usage audit digest binds request ID/version, plan digest, canonical SearchRequest payload digest, provider ID/version and service ID. Reservation/settlement/pre-invocation-release event metadata is derived from the exact Foundation Business Group/Company scope.
- Relay normalizes PostgreSQL timestamptz values, appends immutable Foundation audit events, confirms exact existing event on replay, and acknowledges the PostgreSQL outbox only after append/read-back success.
- Paid usage profile composition requires an explicit Foundation Owner approval verifier. The factory does not create provider policy/registration, activate a provider, add credentials, run migrations, or perform external I/O.
- Exact-head acceptance checks all passed:
  - TIA PostgreSQL Persistence Conformance #52152208562 — success; includes PostgreSQL outbox-to-Foundation delivery and all 4 new composition contract tests.
  - Final Enterprise Batch #52152208430 — success.
  - TIA Operational Acceptance #52152208621 — success.
  - D03 Research Integration #52152208427 — success.
  - Async Provider Usage #52152208504 — success.
  - Governed Provider Integration #52152208589 — success.
  - Reconciliation Audit Outbox #52152208609 and Reconciliation Tests #52152208415 — success.
  - D03 Evidence Capture #52152208357 and Trade Discovery Evidence Chain #52152208425 — success.
  - W1 D05 Census #52152208558, DB2-L AST Census #52152208484, Agent Runtime #52152208703 — success.
  - Project Activity Ledger #52152208555 and #52152202801 — success.
- PR #2238 merged without self-approval or branch-protection bypass. No live provider, credentials, paid usage, external transfer, target-site retrieval, supplier communication or deployment.
- Remaining production gap: provider-specific search adapter and provider-origin usage receipt authenticity verifier are still injected contracts; synthetic fixtures are not proof of a live provider. Provider selection/activation and credentials remain separate Owner/deployment gates.


## 2026-12-27 — Exa Search Lite adapter candidate (disabled; acceptance pending)

- Added `src/group_operating_systems/research/exa_search_provider.py`: a disabled-by-default HTTPS Search Lite adapter and provider-response usage verifier. No API key, account, registration, activation, or live external request was created.
- The adapter is bounded to 25 queries per invocation, 10 results per query, 5 QPS, no redirects, TLS certificate verification, highlights only, and Exa's `lite` cached-index mode. It does not invoke Exa Contents or fetch target pages.
- Exa's response `requestId` and `costDollars.total` are validated against raw response bytes, exact SearchRequest identity and exact outbound query bodies. This is HTTPS response-backed evidence, not a cryptographically signed provider attestation.
- Added query-scaled SearchUsageProfile reservations. Exa Lite reserves one usage unit and USD 0.004 per query, capped at 25 queries; the PostgreSQL cost approval verifier remains mandatory for non-zero cost.
- Material data-use risk: Exa default query terms allow query data to be used to improve its services, including model training/fine-tuning; Zero Data Retention is only on paid Growth/Enterprise plans. Starter is free with monthly credits and 10 QPS, but is not a confidential-data plan.
- Only exact Owner-approved PUBLIC queries may ever be sent; no customer data or confidential trade terms. Exa Lite results remain LEAD_ONLY and are not current price/stock/availability evidence.
- Candidate review: `docs/implementation/TIA_EXA_SEARCH_PROVIDER_CANDIDATE_REVIEW_2026-12-27.md`.
- Owner approval required before provider selection/activation, acceptance of Exa's data-use terms, and API-key provisioning. Adapter remains disabled. Acceptance pending exact-head tests.


## 2026-12-27 — PR #2239 merged: disabled Exa Search Lite candidate adapter

- Merge commit: `05b6e60a066b18ef9942a65c0de01d3fe8e3645b`; PR #2239; exact tested head: `63a5208791e88640c754710bc358fe98661d74c7`.
- Added `ExaSearchProviderAdapter` and `ExaSearchUsageEvidenceVerifier` in `src/group_operating_systems/research/exa_search_provider.py`. Adapter defaults to disabled, has no registry entry, API key, provider activation or external call.
- Adapter is limited to Exa Search `type=lite`: exact approved query text, optional canonical country code, moderation and highlights only; HTTPS certificate verification, no redirects/proxies, 5 QPS, at most 25 queries per invocation and 10 results per query. It does not call Contents, request summaries or live-fetch target pages.
- Usage evidence verifier binds exact SearchRequest and normalized SearchResponse, validates outbound request-body fields and hashes, TLS transport assertion, Exa request IDs, provider-reported `costDollars.total`, and each projected lead against raw provider response evidence. This is HTTPS response-backed evidence, not a cryptographically signed provider attestation.
- Group `SearchUsageProfile` now supports query-scaled units/cost and a bounded reservation frontier. Exa Lite reserves one unit and USD 0.004 per query, capped at 25 queries. Runtime rejects under-reserved profiles before invocation; PostgreSQL composition requires the explicit Owner cost verifier for non-zero metered cost, including consumption of free credits.
- Candidate review: `docs/implementation/TIA_EXA_SEARCH_PROVIDER_CANDIDATE_REVIEW_2026-12-27.md`. Material constraint: Exa default Query Data terms permit service improvement/training; Starter has no Zero Data Retention. Only exact Owner-approved PUBLIC queries may ever be sent. No customer/confidential data.
- Exact-head checks all passed on `63a5208791e88640c754710bc358fe98661d74c7`:
  - TIA Async Provider Usage #52154260398 — success.
  - TIA PostgreSQL Persistence Conformance #52154260319 — success; new Exa adapter, usage profile and PostgreSQL Owner-cost gate tests passed.
  - Final Enterprise Batch #52154260334 — success.
  - D03 Research Integration #52154260328 — success.
  - D03 Evidence Capture #52154260336 — success.
  - TIA Operational Acceptance #52154260294 — success.
  - TIA Discovery and Website Provider #52154260321 — success.
  - Trade Discovery Evidence Chain #52154260522 — success.
  - W1 D05 AST Census #52154260303 and DB2-L AST Census #52154260322 — success.
  - Project Activity Ledger #52154260308 and #52154258560 — success.
- PR #2239 merged without self-approval or branch-protection bypass. No API key, provider registration, live search, external transfer, paid plan, payment method, auto-recharge, target-site retrieval, supplier communication or deployment.
- **Owner decision remains open:** accept or reject Exa Starter's query-use terms and approve use of its free monthly credits for PUBLIC queries, or nominate another provider. Until then, Exa remains disabled and no live search is possible.


## 2026-12-27 — Research Lead persistence boundary review (proposal only)

- `CountryDeskSearchLead` / `CountryDeskSearchResult` are currently ephemeral projections from Group Search. `TIAApplication.run_research_desk_as` and `_run_group_search_request_as` return the execution and audit the business action; they do not persist the lead projection or run coverage.
- `DiscoveryCandidate` is a structured pre-counterparty identity record requiring legal name, country, roles, source URL and source name. It is not an appropriate sink for raw SearchLead title/snippet results.
- The current ownership register assigns Counterparty identity/roles/capability to the TIA Counterparty Registry and Source Evidence/Claim Assessments to the TIA Evidence Registry. Raw Research Leads are a distinct observation and must not be misrepresented as either verified identity or source evidence.
- The WP5 inventory currently has `tia_discovery_candidates`, but no Research Desk Lead/Run persistent record family. The AD-023 full decision artifact was not found in this repository; the ownership register still marks Product/Service identity and cross-Business reuse boundary unresolved. No Product/Service master persistence is proposed.
- The data-classification working matrix still has no approved classifications; retention/legal hold remains open; source freshness requires source/field-specific policy and no universal TTL is authorized. A lead linked to a TradeRequest can reveal commercial sourcing intent even when its URL is public.
- Proposal only: create a separate TIA Research Lead observation store, LEAD_ONLY / identity UNRESOLVED / source policy UNKNOWN / no Counterparty link. Default persistence would omit raw query text, provider response bodies and snippet text (retain snippet digest/length only). No persistence without approved classification, retention and freshness policy references.
- Discovery must remain productive: absent persistence policy, return leads and coverage normally as ephemeral results; persistence failure must not suppress successful leads. D03 source-policy unknown/denied only blocks the protected retrieval operation.
- Design packet: `docs/implementation/TIA_RESEARCH_LEAD_PERSISTENCE_AND_DATA_OWNERSHIP_REVIEW_2026-12-27.md`. No schema, API, permission, runtime or production change is included in this review.


## 2026-12-27 — PR #2240 merged: Research Lead persistence boundary review

- Merge commit: `08325ce6058f87a9b3ef7080b8996703257cd1f1`; PR #2240.
- Project Activity Ledger #52154965306 — success.
- Recorded the current ephemeral Research Desk lead projection and its separation from structured `DiscoveryCandidate`, Counterparty identity and D03 source evidence.
- Recorded that the inspected data-classification matrix has no approved classifications, retention/legal-hold remains open, and freshness must be source/field-specific. The full AD-023 decision artifact was not located in this repository; product/service identity persistence remains out of scope.
- Proposed (not implemented) a separate policy-gated TIA Research Lead store: LEAD_ONLY, identity unresolved, source policy unknown, no Counterparty link, no raw query/snippet/provider response persistence by default. Missing policy must never suppress live lead discovery/display.
- No schema, API, permission, runtime, provider, source fetch, external transfer or production change.


## 2026-12-27 — Search provider selection review (Owner decision pending)

- Added `docs/implementation/TIA_SEARCH_PROVIDER_SELECTION_COMPARISON_2026-12-27.md`.
- Current preferred candidate is You.com Web Search API on data-handling posture: its product page states queries/results are not used for model training and Web Search API request/response content is automatically purged; Starter credits are $10 at signup plus $90 after verification, no card, expire after 90 days; search is $5/1,000 calls with up to 100 results and country/language filters.
- Important limitation: You.com's `X-YDC-Usage` header provides billed SKU counts and `estimated_cost_usd`, explicitly an estimate; it is not a provider-generated request ID in the documented response example. A You.com adapter would need a PROVIDER_ESTIMATE cost basis and separate invoice/balance reconciliation, not mislabel it as final cost.
- You.com's AUP prohibits storing significant portions of Search Content without written authorization. The proposed Research Lead store therefore retains references/title/URL and snippet digest only by default, not snippet text or raw response bodies.
- Exa remains a disabled fallback: $10 monthly Starter credits, $4/1,000 Lite requests, max 10 results, cache-only; but default Query Data terms allow service improvement/training and Starter has no ZDR.
- Neither provider is selected or activated. No API key, account, external request, payment method, auto-recharge, paid plan or provider registration exists.
- Owner decision is required on provider choice and exact public-query data terms before any adapter activation.


## 2026-12-27 — PR #2241 merged: You.com vs Exa search provider selection packet

- Merge commit: `c76704cc8c2c9617cfa69a4829217346aa42bfc7`; PR #2241.
- Project Activity Ledger #52155325539 — success.
- The decision packet ranks You.com Web Search API as preferred on data-handling posture (no model training; Web Search API ZDR per provider product page; $100 free credit without a card; country/language targeting and up to 100 results).
- You.com `X-YDC-Usage` reports billed SKU counts and an explicitly estimated cost; it is not to be represented as a final charge. A future adapter requires an explicit PROVIDER_ESTIMATE cost basis and reconciliation.
- You.com AUP limits storage of significant Search Content; proposed Research Lead persistence remains metadata/reference-only by default.
- Exa remains a disabled fallback. No provider selection, account, API key, provider registration, activation, external request, credit consumption, payment method, auto-recharge, paid plan or deployment.
- Owner decision required before any provider is selected or activated.


## 2026-12-28 — Dual-provider runtime integration (PR #2243)

TIA's authenticated Research Desk now supports two independently governed provider runtimes and the Group Primary/Fallback router. You.com is default Primary; Exa Lite is default Fallback; configuration can reverse the order. Per-provider exact Foundation disclosure cases are prepared independently, and each runtime retains its own PUBLIC classification, disclosure authorization, usage quota/budget, receipt verification and audit path. API output retains provider-attributed runs and exposes a consolidated deduplicated lead summary.

Fallback is allowed only for definitive quota/budget exhaustion before invocation or definitive provider 429/402 responses. Unknown outcomes, accounting failures, authorization/classification/disclosure denials and paid-usage denials do not trigger fallback. The complete approved SearchRequest is replayed on fallback; duplicate successful queries can consume additional usage.

Exact tested head `5d4fda8826a14bbeb0448c17a3ed0dd334f99603`; all acceptance checks passed (Enterprise 1,082/16 skipped; Operational 375/14 skipped; Async Provider Usage 53; PostgreSQL, D03, DB2-L, W1 D05 and Activity Ledger success). See `TIA_DUAL_PROVIDER_RESEARCH_DESK_RUNTIME_INTEGRATION_2026-12-28.md`.

Owner accepted both provider terms for bounded PUBLIC-only search, but each exact outbound payload still requires the current Foundation approval lifecycle. Its independent-review requirement is not met by the current sole-Owner governance setup, so both adapters remain disabled and no live provider call is authorized. No credentials, free-credit use, paid billing, auto-recharge, target-site retrieval, model transfer, supplier communication or deployment occurred.


## 2026-12-28 — Health-aware Primary/Fallback failover (PR #2245)

PR #2245 is MERGED at `39c0abf37f875f42222afad4276f5294cee993f0` from exact tested head `b4ed8b113213ea9ee00f2687078c84dcd70efb74`. It adds a typed `SearchProviderTemporarilyUnavailable` registry outcome when a provider is enabled, ready and contract-conformant but its known health is `degraded` or `unhealthy`. The existing governed router now switches to the configured fallback on this definitive pre-invocation signal. Unknown health remains fail-closed; disabled, unready, non-conformant, authorization/disclosure/classification denial, accounting failure, paid-use denial and ambiguous post-invocation outcomes do not authorize fallback. This avoids retrying a request that may already have been billed.

This is health-state-aware routing based on the registry's known health value; it does not add a live active-probing/health-monitor service. Quota/budget exhaustion and definitive provider 429/402 handling remain as previously implemented. Provider order remains configurable (You.com Primary / Exa Fallback by default; reversible).

Exact-head checks all succeeded on `b4ed8b113213ea9ee00f2687078c84dcd70efb74`: Final Enterprise Batch #52361839222 (1,079 passed, 16 skipped, zero failures/errors); TIA PostgreSQL Persistence Conformance #52361839282; TIA D03 Research Integration #52361839218; TIA D03 Evidence Capture #52361839439; TIA Trade Discovery Evidence Chain #52361839169; TIA Async Provider Usage #52361839314; TIA DB2-L AST Census #52361839188; W1 D05 AST Census #52361839217; Project Activity Ledger #52361839171. All nine checks succeeded. The cleanup after the first green run removed a duplicate test/import; all nine checks were rerun and passed on the final exact head.

No provider credentials were added, no provider was activated, no live request or health probe was sent, no credits were consumed, no paid billing or auto-recharge was initiated, and no production deployment occurred. Each exact outbound payload still requires its own current Foundation authorization and final Owner approval; acceptance of provider terms is not a blanket payload authorization. Research Lead persistence remains blocked on its separate classification/retention/freshness decision.


## Governance correction — DEC-AUTH-005

The earlier wording in the dual-provider section stating that an independent-review requirement was not met is superseded by the project-wide Owner-only governance decision DEC-AUTH-005 and its merged implementation PR #2244. No separate independent human reviewer is required. The Owner remains the sole human authority for reserved actions. This does not waive exact payload-bound Foundation disclosure authorization, evidence integrity, provider terms, data classification, usage guard, cost authorization, or the requirement to keep adapters disabled until all applicable controls and Owner decisions are actually present.


## 2026-12-28 — PR #2248: provider-account quota runtime integration merged

The shared PostgreSQL account limiter is now connected to the governed Group search executor and PostgreSQL TIA composition. Each primary/fallback runtime accepts a distinct opaque account reference, verifies that an exact provider/account/service minute/day limit row exists, and reserves the shared account request immediately before adapter I/O. Enabled/ready PostgreSQL-composed providers fail closed without this configuration.

The account guard executes after the Business usage reservation but before provider I/O. A definitive minute/day account quota denial releases the Business usage reservation and is surfaced as `ProviderInvocationNotStarted` with the exact `ProviderAccountRateLimitExceeded` cause. The failover router switches only on that proven pre-invocation cause. It does not switch on missing/disabled configuration, policy or disclosure denial, cost approval failure, accounting failure, or ambiguous post-invocation outcomes. Account quota reservation is run off the async event loop.

This closes the prior gap where the shared limiter existed only as a standalone PostgreSQL primitive. It does not provide live provider balance polling or infer actual account limits. Deployment must provision the exact account/provider/service limit rows from the selected account's actual terms and configure the separate primary/fallback references before enabling the adapters.

Exact final-head checks passed on `91010e6ba9e425e2d0a220328cbd0f6b007149ed`: Enterprise Batch Acceptance, PostgreSQL Persistence Conformance, TIA Operational Acceptance, Governed Provider Integration, Async Provider Usage, Research Desk Contract Tests, Reconciliation, D03 Evidence Capture, Trade Discovery Evidence Chain, DB2-L/W1 D05 Census and Project Activity Ledger.

No provider credentials or accounts were created, no provider was activated, no external requests or health probes were sent, no free credits were consumed, no paid billing or auto-recharge was initiated, and no production deployment occurred. You.com remains Primary and Exa Lite Fallback by default, with reversible order; both adapters remain disabled until their separate deployment and authorization prerequisites are met.


## 2026-12-28 — PR #2249 merged: safe partial-primary handling

PR #2249 merged at `3c236a7cccfde2925d3c03c0f790545f530ea2bf` from exact tested head `7c1d1e56beea41c95facf026cabc821a9e9e8c00`.

- Partial primary results are retained. If one or more primary query cells completed and remaining cells report definitive rate-limit/credit exhaustion, the router blocks full-request fallback and reports `partial_primary_completion_requires_exact_subset_disclosure`; it no longer replays already completed work to the fallback provider.
- Full-request fallback remains possible only when no primary query cell completed and the primary failure is definitive. Retrying only failed cells requires a separately prepared, exact subset-bound Foundation disclosure, its own usage reservation/idempotency and provider-specific evidence verification. This is not yet implemented.
- Exact-head Enterprise Batch, PostgreSQL Conformance, Operational Acceptance, Async Usage, Research Contract, D03 Evidence Capture, Trade Discovery Evidence Chain, DB2-L/W1 Census and Project Activity Ledger checks all succeeded.
- The current provider registry accepts externally supplied health states and blocks known degraded/unhealthy providers before invocation. A durable adaptive circuit breaker with rolling-window thresholds, shared account/provider state, half-open recovery and atomic concurrent transitions remains outstanding. It must not count disclosure, classification, usage-budget, accounting or ambiguous post-invocation failures as provider-health failures.
- No provider activation, credential provisioning, live API call, health probe, credit use, paid billing or deployment occurred.


## 2026-12-28 — PR #2250 merged: You.com/Exa deployment factory

PR #2250 merged at `34977b42eefd848170e89fd6c829fdbfd4d67f20` from exact tested head `aeb6317db9e57f8f174686046c89269065dd9467`.

- Group now has an explicit deployment factory registering You.com Web Search as primary and Exa Lite as fallback. Default state is disabled, unready, health unknown and conformance false.
- Enablement requires deployment-supplied lazy secret providers and positive ready/healthy/conformant state. PUBLIC-only classification remains enforced; disclosure, usage, account quota and provider receipt verifier are separately injected and governed.
- Exact-head Enterprise Batch, Async Usage, Contract, PostgreSQL, Evidence Capture, Trade Discovery, Census and Activity Ledger checks passed.
- No credentials, account setup, external API calls, credits, paid billing, provider activation or deployment.


## 2026-12-28 — PR #2251 merged: adaptive search circuit breaker

PR #2251 merged at `5c1195a17189512f8c92feeefdc125ca8fd9d890` from exact tested head `1f1e5fb10305cbeb2fefe480e8a000c4f110318a`.

- Group Research Search now has a durable account/provider/service scoped circuit breaker with CLOSED/OPEN/HALF_OPEN states, rolling failure window, cooldown and a single half-open recovery lease. PostgreSQL transitions use row locks across workers.
- Runtime checks the circuit before reserving usage or making provider calls; only verified `provider_rate_limited` results count as provider-health failures. Authorization, disclosure, budget, accounting and uncertain transport outcomes do not count. Success resets the circuit.
- PostgreSQL TIA composition wires the circuit for configured provider account references. No health probes, provider activation, credentials, live calls, credit consumption or deployment.
- All exact-head acceptance checks passed, including dedicated PostgreSQL conformance and Enterprise Batch.
- Remaining pre-live: exact subset-bound disclosure/retry for partial primary results, usage estimate/invoice reconciliation, complete deployment configuration validation and a bounded live smoke-test runbook.


## 2026-12-28 — PR #2252 merged: exact subset disclosure preparation; execution still gated

PR #2252 merged at `dc57efdcba9b6d04f84c68d27b1c309b5cfaca47` from exact tested head `8341d03e24f09a3bfed86b7d572d938cc95466bc`.

- TIA can prepare a Foundation disclosure for an exact subset of the current Research Desk query plan, bound to the fallback provider/service and a distinct digest over the original plan, selected query IDs and full selected query payloads.
- The authenticated API rejects unknown/duplicate IDs and does not reserve usage or invoke a provider. The original full-request disclosure cannot authorize the subset.
- Partial retry execution is still blocked because run/query coverage is not persisted or otherwise attested. The next prerequisite is an exact prior-run coverage record that proves completed/incomplete query cells and preserves provider response provenance and idempotency. Do not trust a client-supplied failed-query list.
- All exact-head PR #2252 acceptance checks passed: Enterprise Batch, PostgreSQL Conformance, Operational Acceptance, D03 Research Integration, DB2-L Census, W1 D05 Census and Project Activity Ledger.
- This does not activate You.com or Exa, create credentials/accounts, authorize live calls, consume free credits, create paid usage, or deploy production.

## 2026-12-28 — PR #2253 merged: You.com cost-basis persistence and billing reconciliation review

- Merge commit: `4d3e54889535007a0bad6735ea1f12b0b601aff2`; documentation-only review.
- Identified an end-to-end provenance gap: You.com adapter/verifier labels X-YDC-Usage estimated_cost_usd as `PROVIDER_ESTIMATE`, but the governed executor passes only amount/units to usage settlement. PostgreSQL/SQLite reservation records and provider-usage outbox store `actual_cost` without preserving `cost_basis`; Foundation usage projection/digest likewise omits the basis.
- Consequence: after persistence/restart/reporting, a consumer cannot reliably distinguish a provider estimate from provider-reported final cost. This does not establish any actual overcharge or final invoice amount.
- Review defines the next implementation slice: preserve immutable cost basis through receipt → usage reservation → outbox → Foundation audit digest and internal reporting; keep later authenticated account-period invoice/billing evidence as separate append-only evidence. No aggregate invoice should be arbitrarily allocated to requests.
- No You.com balance/invoice API is assumed to exist; exact provider source, granularity, authentication, terms and semantics must be verified before integration. No account access, credentials, live API, credit use, paid billing, auto-recharge or deployment occurred.
- Project Activity Ledger for the docs PR #52377394839 — success.


## 2026-12-28 — PR #2254 merged: provider usage cost-basis persistence

PR #2254 merged at `8870bc7aca7fb9c224df2984aa93d771de238db3` from exact tested head `63ec849c1fd3f095208839a6d34d118a4b91f88a`.

- The governed provider receipt cost basis now survives executor settlement, SQLite/PostgreSQL reservation persistence, provider usage outbox and Foundation audit v3 evidence digest/projection. TIA provider-tool settlement audit binds the same basis.
- PostgreSQL migration `0004_add_provider_usage_cost_basis.sql` and SQLite additive initialization migration preserve legacy ambiguity: existing records remain NULL/UNKNOWN rather than being relabelled. Accepted bases are PROVIDER_REPORTED, PROVIDER_ESTIMATE, FIXED_RATE_ESTIMATE, ZERO_COST and UNKNOWN. Exact v1/v2 Foundation event compatibility is retained.
- All 13 exact-head checks passed, including dedicated PostgreSQL conformance, Enterprise Batch, Operational Acceptance, async usage, provider integration, reconciliation/outbox, contract tests, censuses and append-event checks.
- You.com `estimated_cost_usd` is still a request-time PROVIDER_ESTIMATE, not a final charge. This PR does not implement invoice/balance reconciliation. Any authoritative account-period billing record must be captured as separate append-only evidence with its own source, period and semantics; do not overwrite request estimates or allocate aggregate charges to requests without a documented deterministic rule.
- Pre-live work remains: server-verifiable Research Run Coverage and exact incomplete-subset execution; authoritative provider billing reconciliation; deployment configuration validation and bounded live smoke-test runbook. Existing source-policy, model-transfer, supplier-communication, classification/retention and production gates remain intact.
- No accounts or credentials provisioned, no provider activation, live request, balance/invoice retrieval, credit use, paid usage, auto-recharge or deployment.


## 2026-12-28 — PR #2256 merged: Research Run Coverage persistence decision packet

PR #2256 merged at `aa584bab2c5d15cef3800291525628d964c432de` from exact tested head `5912f53731ed3417dd6df7a488da0221101b44de`.

- The fallback subset-disclosure preparation endpoint already binds selected query IDs and the exact subset payload, but subset execution remains unavailable because the server cannot prove those IDs were incomplete in a prior run.
- Added a decision packet for a minimal payload-free, TIA-owned Research Run Coverage record. It binds exact Group/Company/Business/request/version, plan/payload digests, provider/service, Foundation disclosure, planned/attempted/completed/incomplete/not-started query IDs, bounded outcome codes, usage references and timestamps.
- No query text, provider request/response body, snippets, titles, URLs, or Research Lead/Counterparty/D03 evidence is included. Ambiguous outcomes remain unresolved and are not eligible for automatic retry.
- Owner decisions remain open for classification, audience/purpose, retention/legal hold, freshness and provider/source terms. BUSINESS_CONFIDENTIAL is only a proposed classification; no TTL or deletion behavior is selected.
- Option A remains in force: ephemeral discovery stays productive, while durable coverage and subset execution remain gated. No schema, API, runtime, provider, data transfer or production change was made.
- Exact-head Enterprise Batch and both append-event checks passed.


## 2026-12-28 — PR #2257 merged: provider billing reconciliation evidence review

PR #2257 merged at `a3413c71814f280bccb2906715f82887cd72efeb` from exact tested head `7fcd2bd36a46628e7580dd26ec8819087dc8227b`.

- Provider-period evidence review distinguishes request-level usage from account/key aggregates and financial statements.
- You.com documentation: per-request `X-YDC-Usage.estimated_cost_usd` is an estimate; Account Balance API returns remaining billing-entity credits in cents; Rate Card API returns SKU/list-price/effective-date references and excludes contract rates, discounts and credits. Dashboard usage history is documented, but the reviewed public docs do not expose a historical per-key usage or invoice-download API.
- Exa documentation: Team Management Get API Key Usage returns per-key period totals and cost breakdown, but requires team enablement and a dedicated service key, and supports at most 180 days of lookback. Its `api_key_id` response field is the key secret; future ingestion must redact it and use stable public ID. Exa Search response cost remains response-backed, not cryptographically signed invoice evidence.
- Reconciliation must preserve separate immutable request receipts, period usage reports, balance snapshots, rate cards and invoices. Aggregate reports cannot be allocated to individual requests or overwrite their request-time basis absent exact provider linkage or a documented deterministic allocation rule.
- Documentation only. No billing API calls, account access, credentials, provider activation, credit consumption, paid usage, auto-recharge or deployment.


## 2026-12-28 — PR #2258 merged: provider decision-record refresh

PR #2258 merged at `2faea0c23b87bd7e0cead6d69a2d212d2a6c668e` from exact tested head `c590b03541b144bf82e2bfa7de8773bdea6471bd`.

- The earlier You.com cost-basis review now records its implementation closure in #2254 and points to the current provider-period billing evidence review.
- Provider selection is recorded as You.com Web Search Primary / Exa Search Lite Fallback, reversible, with both terms accepted by the Owner. This is not activation, account access or permission for live calls.
- The comparison record now includes You.com Account Balance/Rate Card API boundaries and Exa Team Management API key-period usage limits and secret-field redaction.
- Exact-head Enterprise Batch and both append-event checks passed. No billing API calls, account access, credentials, provider activation, credits, paid usage or deployment.


## 2026-12-29 continuation — Research Run Coverage persistence landed

PR #2260 merged to `main` as `78f15144cbfc0239a6cc51a61cacd858bc5d9704` from exact validated head `cbb8b74ac912b033c05ecc3e6cab6b97368cfc17`. TIA now persists payload-free Research Run Coverage metadata after governed Research Desk execution through SQLite/PostgreSQL repositories and the PostgreSQL TIA composition. The API exposes a persisted `run_id` and persistence status. Records retain exact Business/request version, plan/payload digests, query coverage sets, provider/service/version and opaque usage reservation references; raw query text, snippets, result titles/URLs, provider bodies and secrets are excluded. If persistence is unavailable, useful discovery results are still returned, but no run ID is issued, preventing an unsupported retry claim. Migration ordering is explicit: coverage table creation precedes Business RLS enablement, with a regression test.

Exact latest-head acceptance checks all passed: PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA Operational Acceptance, TIA Async Provider Usage, TIA Adaptive Country Intelligence Integration, TIA D03 Research Integration Contract Tests, TIA Discovery and Website Provider Tests, TIA Trade Discovery Evidence Chain Acceptance, TIA DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger; main post-merge Project Activity Ledger also passed. This is an incremental persistence capability, not full end-to-end production acceptance. The next highest-value increment is server-authoritative exact subset retry bound to a persisted prior run, exact Business/request/version/plan/payload identity and only stored incomplete/not-started query IDs. Successful queries must never replay; ambiguous timeouts and runs without persisted coverage are ineligible. Each retry requires a distinct exact-subset disclosure and usage reservation/receipt. Provider activation, credentials, live external calls, paid usage, target-site retrieval, model transfer, supplier communication and deployment remain separately gated.


## 2026-12-29 continuation — persisted exact subset retry landed

PR #2261 merged to `main` as `5a3a011216224a2273f6f8ab9d0936bc26b9a5c5` from exact tested head `9a543c68c75464d44ad333ec1bfb2a88bf8e7fbb`. TIA now derives retry eligibility from a persisted exact-Business prior run and binds it to the current TradeRequest version, full plan digest and full payload digest. Only definitive provider `provider_rate_limited` failures explicitly marked retryable and queries never started are eligible. Completed IDs and arbitrary client IDs are rejected; unknown transport outcomes do not become retryable records. Retry disclosure is a distinct exact-subset approval with prior-run evidence lineage and prior-run-bound task identity. The authenticated retry execution endpoint uses a separate governed invocation and usage reservation. Cumulative coverage retains prior completed IDs and `prior_run_id`, preventing later retries from replaying successful queries.

Exact latest-head CI passed: PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA Operational Acceptance, TIA Async Provider Usage, TIA Adaptive Country Intelligence Integration, TIA D03 Research Integration Contract Tests, TIA Discovery and Website Provider Tests, TIA Trade Discovery Evidence Chain Acceptance, TIA DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger. This closes the initial persisted-run exact-subset retry increment, not the complete production research journey. Remaining high-value work: expose run/retry lineage in the TIA workspace; add provider-specific fallback retry only with its own disclosure and usage reservation; then connect discovered leads through D03-authorized source inspection, evidence capture/read-back, TIA counterparty/product/capability linkage and comparable offer intake. Provider activation, account/credential provisioning, live calls, paid usage, model transfer, supplier communication and deployment remain separately Owner-gated.


## 2026-12-29 continuation — Research Run History surfaced in TIA Workspace

PR #2262 merged to `main` as `aa5215e95052ea91c5a21fdf92a92b9800a49158` from exact tested head `b6417d7de0806a04e4e754480a48d7d08ed3b821`. TIA now supports bounded exact-Business run-history listing through SQLite/PostgreSQL repositories, an audited `tia.request.read` application path and a read-only API. The TIA Workspace displays run ID/status/time, request version, provider attribution, query coverage sets/counts, server-derived retry eligibility, stale-version warning and prior-run lineage. Raw query text, snippets, provider bodies, secrets and opaque usage reservation references are not exposed. The UI does not initiate a retry; the separate exact-subset disclosure approval and governed retry endpoint remain authoritative.

Exact latest-head CI passed: Owner Dashboard Web Build, Owner Dashboard Playwright E2E, PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA Operational Acceptance, TIA Async Provider Usage, TIA Adaptive Country Intelligence Integration, TIA D03 Research Integration Contract Tests, TIA Discovery and Website Provider Tests, TIA Trade Discovery Evidence Chain Acceptance, TIA DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger. This adds visibility, not the initial research-run interaction itself. Next increment: initial plan preview and disclosure/approval/run controls in TIA Workspace, followed by exact-subset retry controls; then D03-authorized source inspection, evidence capture/read-back and commercial entity/offer linkage. Provider activation, credentials, live calls, paid usage, model transfer, supplier communication and deployment remain separately Owner-gated.


## 2026-12-29 continuation — governed Research Desk controls delivered

PR #2263 merged to `main` as `4ac2e7c95597093ed15aa153bfac093ab804d679` from exact tested head `7cf0fc26d4e8d73d7583d09c21038715c2a330d9`. TIA Workspace now supports plan preview without provider I/O, exact provider-bound disclosure preparation with query preview and approval metadata, approval status refresh, and governed execution only after primary disclosure approval. The UI displays execution/run coverage and supports exact-subset retry from server-derived eligible IDs. Stable server-side task idempotency plus the Group usage executor's existing-reservation rejection prevent duplicate provider invocation; one child per prior run ensures the next retry advances from cumulative coverage rather than replaying completed queries. Initial disclosure retains rotating-key anti-replay and the workspace retains its key in session storage when available.

Exact latest-head CI passed: Owner Dashboard Web Build, Owner Dashboard Playwright E2E, PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA Operational Acceptance, TIA D03 Research Integration Contract Tests, TIA DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger. This is the first integrated Research Desk run control surface, not full trade-desk completion. Next: surface the canonical Foundation Owner approval record; continue D03-authorized source inspection, evidence capture/read-back, claim assessment and entity resolution; then link verified product/capability claims to counterparties and build comparable supplier-offer intake. Provider account/credential provisioning, activation, live calls, paid usage, model transfer, supplier communication and deployment remain separately Owner-gated.


## 2026-12-29 continuation — canonical Foundation disclosure decisions in TIA Workspace

PR #2264 merged to `main` as `c429ec8ca449ecff12f5d2c1fc8bf2ca23fd50b7` from exact tested head `2d0f7a02ce0d0776f7abb153cfc239143b522468`. The TIA API now exposes a narrowly scoped Owner decision adapter for the existing Foundation `research.search.disclosure` ApprovalRequest. It checks authenticated Owner identity, exact Business and action binding, and the one registered, correctly bound, integrity-verified Foundation evidence record before delegating to the canonical Foundation decision workflow. The workspace now lets the Owner approve or reject primary/fallback provider disclosures and retry disclosures; rejection requires a reason. The existing runtime remains the final enforcement point and re-verifies current approval, exact payload/provider/service binding, authority and evidence before any provider invocation.

Exact PR-head CI passed: Owner Dashboard Web Build, Owner Dashboard Playwright E2E, Final Enterprise Batch Acceptance, TIA DB2-L AST Census, W1 D05 AST Audit Producer Census and Project Activity Ledger. This change did not approve a live disclosure, activate a provider, provision credentials, invoke search, consume credits, transfer data to an external model, contact suppliers, apply migrations or deploy production.

This closes the TIA Workspace-to-Foundation Owner decision handoff only. It does not close D03 source acquisition/evidence review, the missing authorized TIA ClaimAssessment facade/API, supplier-confirmed offer intake, commercial evaluation, provider account/credential setup or production activation. ClaimAssessment write semantics still need an explicit permission and grounded classification/source/freshness policy before exposing a mutation route.


## 2026-12-29 continuation — Research Desk lead results visible

PR #2265 merged to `main` as `984a641335bfeff2cd15d3d6ddbb20e0d9178b00` from exact tested head `43a6769caed9a40e1d9a56fea2ecb9e938dc267f`. The TIA Workspace now displays all leads from the initial governed run and exact-subset retry, including provider, query ID, title and source link. Clickable links are restricted to HTTP(S) URLs without embedded credentials. Results remain LEAD ONLY and explicitly do not establish identity, product capability, stock, supplier-confirmed availability or a binding offer. Raw provider results remain session-visible only; persisted run coverage remains payload-free.

Exact PR-head CI passed: Owner Dashboard Web Build, Owner Dashboard Playwright E2E, Final Enterprise Batch Acceptance and Project Activity Ledger. This closes the immediate visibility gap, not evidence verification or supplier qualification. Next high-value work is D03-authorized evidence read-back and claim/counterparty linkage. ClaimAssessment mutation remains blocked from implementation until its permission/action and evidence-classification/source/freshness policy are resolved; D05 EC-08's existing finite action list must not be silently widened. No live target retrieval, provider activation, credentials, paid usage, model transfer, supplier contact or deployment occurred.


## 2026-12-29 continuation — D03 evidence metadata read-back

PR #2266 merged to `main` as `ecd972562aa2c6b55e6e44dc9699f3cef1dfe5f0` from exact tested head `6bd677f84fbc48b9391781d9bbec0bfd6f5f0bda`. The TIA Workspace now has a user-triggered read-only D03 evidence panel. The API resolves the immutable project link for the exact current TIA request version and authoritative Foundation Business scope, verifies the active D03 project/version and reads the evidence page using the existing D03 research read port. TIA request-read and D03 `research.read` are independent gates. Only metadata is projected; document/object refs, bytes and content hashes are not exposed. Source URLs with invalid schemes or embedded credentials are withheld. Incomplete, denied, unlinked and stale-link states are explicit.

Exact PR-head CI passed: TIA Operational Acceptance, PostgreSQL Persistence Conformance, D03 Research Integration Contract Tests, Owner Dashboard Web Build, Playwright E2E, Final Enterprise Batch Acceptance, DB2-L Census, W1 D05 Census and Project Activity Ledger.

This does not create a TIA↔D03 project link or activate target-site retrieval. The read view is usable only when the exact current link and both read ports are configured. The PostgreSQL link repository remains optional in the current composition and its migration has not been applied. D05 EC-08's finite action set does not currently include a TIA project-link creation action; a write lifecycle needs a separate exact permission/action/resource/scope/audit disposition. ClaimAssessment write workflow remains similarly unresolved. No migration, external source fetch, provider activation, supplier communication or deployment occurred.


## 2026-12-29 continuation — PR #2267 merged: Owner-only immutable TIA↔D03 project link

PR #2267 merged to `main` as `b0b93cf4434835b261a85fb03349551205d56dd7` from exact tested head `79da788e1d36a3f50e9ad83c3bb28d2a67e9418a`. This supersedes the #2266 note below that said no link-creation path existed.

- Added the exact delegated D05 EC-08 action `tia.research.project.link` on resource `tia_d03_research_project_link`, recorded in D05-W1-FND062-005 and the finite EC-08/FND-062 action set. It is FOUNDATION_ONLY and Owner-only; no new permission ID, role mapping or employee grant is created.
- Added CSRF-protected `POST /api/v1/tia/requests/{request_id}/d03-project-link?business_id=...` and the Workspace exact-project-ID control. It links only one existing ACTIVE D03 project version to the exact current TIA TradeRequest version in the authoritative Foundation Business scope.
- The operation requires D03 `research.read`, rechecks the TIA request version before writing, requires the link repository and Foundation audit to share the same physical database transaction, and rolls back the link if audit append fails. Exact replay returns the immutable existing link without a duplicate creation event; conflicting bindings are rejected. A D03 project version cannot be reused for another TIA request version.
- #2266's read-only `GET /api/v1/tia/requests/{request_id}/d03-evidence` and metadata-only Workspace panel remain. No document bytes, object refs or content hashes are exposed; unsafe/credential-bearing URLs are withheld. D03 remains evidence system of record.
- Exact PR-head CI SUCCESS: TIA Operational Acceptance #676, PostgreSQL Persistence Conformance #1163, D03 Research Integration Contract Tests #606, Owner Dashboard Web Build #99, Owner Dashboard Playwright E2E #97, Final Enterprise Batch Acceptance #5462, TIA DB2-L AST Census #1374, W1 D05 AST Audit Producer Census #1533, Project Activity Ledger #25414.

**Runtime boundary:** the PostgreSQL TIA project-link repository remains optional in composition, and its existing migration has not been applied. Both the D03 read port and project-link repository must be configured; otherwise the API reports unavailable. No D03 project or evidence was created/modified, no target site was fetched, no migration was applied, and no provider activation, credentials, paid usage, model transfer, supplier communication or deployment occurred.

**Governance boundary:** the exact EC-08 action is Owner-only and does not create/grant a permission. D05 FOUNDATION_ONLY classification is not production acceptance. D02 append acknowledgement/read-back/UNKNOWN handling, D01 idempotency, D04 minimization, Architecture/Security, W1/#521, DB2-L/#1358 and TIA Production/#455 remain open/gated.

### Next integrated execution

1. Verify/configure the existing PostgreSQL project-link repository and D03 read port in the approved runtime composition; do not apply the migration or change production runtime without the relevant Owner gate. Do not create a live link until an exact active D03 project ID and configured authorized runtime are available.
2. Connect linked D03 evidence metadata to TIA product/capability claims through provenance-only references; do not copy D03 masters or promote D03 VERIFIED to commercial truth.
3. Resolve the missing authorized TIA ClaimAssessment write facade and its exact action, classification, source hierarchy, corroboration and field-specific freshness semantics.
4. Continue supplier-confirmed comparable-offer intake and evidence-backed landed-cost/time/risk comparison.


## 2026-12-29 continuation — PR #2268 merged: Owner-only ClaimAssessment workflow

PR #2268 merged to `main` as `bcbf29a68202591d6b771668db0e284764dcd4bd` from exact tested head `2340b483f67929c2e4b496e83953ed3af77d590a`.

- Added the exact D05-W1-FND062-006 disposition for only `tia.evidence.assess` on resource `claim_assessment`, EC-08 FOUNDATION_ONLY and Owner-only. No permission ID, role mapping or employee grant is created.
- Added `TIAApplication.assess_claim_as_owner` and CSRF-protected `POST /api/v1/tia/claim-assessments`. The facade requires an authenticated Foundation Owner context, exact Group/Company/Business scope, a registered Counterparty or TradeRequest, and every EvidenceItem reference to match the exact scope, subject and claim key.
- ClaimAssessment actor and timestamp are server-attributed. Assessment ID is deterministic from Owner, Business and `Idempotency-Key`; exact replay returns the original record without a second audit event, while same-key/different-payload conflicts.
- SQLite and PostgreSQL evidence repositories now support exact assessment read-back. Assessment persistence and minimal Foundation audit event share the caller-owned transaction; audit failure rolls back the assessment.
- All six existing EvidenceClassification values remain explicit Owner-authored labels. No automatic source hierarchy, corroboration count, freshness TTL, website verification or promotion to commercial truth was added. In particular, `confirmed`/`corroborated` are recorded as Owner-attributed assessment labels, not live supplier availability or binding offers.
- Exact PR-head checks all SUCCESS: TIA Operational Acceptance #678; PostgreSQL Persistence Conformance #1165; D03 Research Integration Contract Tests #608; Final Enterprise Batch Acceptance #5464; TIA DB2-L AST Census #1376; W1 D05 AST Audit Producer Census #1536; Project Activity Ledger #25446.

**Runtime/governance boundary:** no migration was applied, no production runtime changed, no D03 evidence master mutated, no source retrieved, no external model/provider invoked, no supplier communication or RFQ dispatch, no paid usage or deployment. D02 typed append acknowledgement/read-back/UNKNOWN, D01/D04, Architecture/Security, W1/#521, DB2-L/#1358 and TIA Production/#455 remain open/gated. The new API is an application capability, not proof of a live production workflow.

### Next integrated execution

1. Connect the Owner assessment workflow to the TIA Workspace for existing TIA EvidenceItems, with explicit display of scope, subject, claim, evidence refs, classification, rationale, actor and timestamp; no assessment of raw D03 metadata as if it were a TIA EvidenceItem.
2. Implement provenance-only TIA references to exact D03 evidence IDs/versions, preserving D03 as evidence system of record and preventing D03 VERIFIED from being promoted automatically to TIA commercial truth.
3. Add read-back/history for ClaimAssessment and ensure idempotent UI replay uses the same Idempotency-Key.
4. Continue supplier-confirmed comparable-offer intake and evidence-backed landed-cost/time/risk comparison.


## 2026-12-29 continuation — PR #2269 merged: ClaimAssessment in TIA Commercial Workspace

PR #2269 merged to `main` as `19af6b966db946e6a2f390ad86b1d8049b48ab46` from exact tested head `9e76c9e42b9ce7c02ae35eb573a410e5966d8cb6`.

- Added Business-scoped ClaimAssessment history through the existing exact classified `tia.evidence.list` action and `tia.counterparty.read` scope authorization. Repository adapters now provide one bounded subject-history query in SQLite and PostgreSQL, avoiding per-claim N+1 reads.
- TIA Commercial Workspace now loads claim assessment history alongside source evidence and verification checks. Owner can select one or more evidence records belonging to exactly one claim, choose one of the six existing classifications, provide rationale, and submit using a stable Idempotency-Key.
- History displays assessment ID, claim/classification, exact evidence IDs, Owner employee attribution, timestamp and the explicit non-truth-promotion boundary. Existing verification checks remain separate from ClaimAssessment.
- Exact PR-head checks all SUCCESS: TIA Operational Acceptance #680; PostgreSQL Persistence Conformance #1167; D03 Research Integration Contract Tests #610; Final Enterprise Batch Acceptance #5466; TIA DB2-L AST Census #1378; W1 D05 AST Census #1539; Owner Dashboard Web Build #102; Owner Dashboard Playwright E2E #100; Project Activity Ledger #25474.

**Runtime boundary:** This is a Workspace/API integration, not a production activation. No migrations were applied, no D03 evidence master was mutated/copied, no provider activated, no external model transfer, supplier communication, RFQ dispatch, paid usage, deployment or production cutover occurred. Claim classifications remain explicit Owner-attributed assessments, not automatic proof of current capability, stock or binding offers.

### Next integrated execution

1. Connect the existing TIA D03 receipt-binding reader to an explicit Owner review flow for evidence references, using the established typed byte-read receipt and exact project/source/evidence versions; do not create a parallel D03 evidence store.
2. Expose D03 receipt-binding history next to the ClaimAssessment history while preserving D03 as evidence system of record and its status as distinct from TIA commercial assessment.
3. Resolve source hierarchy, independent corroboration and field-specific freshness semantics through evidence-backed policy, without inventing universal TTLs.
4. Continue supplier-confirmed comparable-offer intake and evidence-backed landed-cost/time/risk comparison.


## 2026-12-29 continuation — PR #2270 merged: exact TIA↔D03 capability provenance preview

PR #2270 merged to `main` as `4f0b460c7d440531bef20f0a5fc443ea277820ea` from exact tested head `c6b4a72d3ca2eeac7d3c3cdb987ff4a62349249b`.

- Added `TIAApplication.preview_capability_evidence_provenance_as`, CSRF-protected POST `/api/v1/tia/requests/{request_id}/capability-evidence-provenance`, typed client support and a per-evidence preview control in TIA Commercial Workspace.
- The user selects one exact TIA counterparty EvidenceItem, capability family and source-grounded activity. TIA builds an ephemeral WP-2 assertion with the original EvidenceItem observation and `UNASSESSED` state; no capability assertion is persisted.
- The preview reads only through the exact immutable current-request D03 project link and D03 `research.read` contract. It matches source URLs byte-for-byte; no URL normalization, hostname/company-name matching, target fetch or source-content copy.
- D03 pages are read in a bounded maximum of five pages × 100 records. Every page must preserve the same request version, immutable project link, scope, query fingerprint, snapshot and ordering. The set must end in a terminal `COMPLETE` page before matching. Incomplete, denied, drifting or over-limit reads produce a gap and no match.
- Exact D03 evidence IDs/versions/status/publisher/title/timestamps are returned as metadata only. `CAPTURED`/`REJECTED` warnings remain visible. D03 `VERIFIED` is not TIA claim verification, supplier qualification, current capability, stock or offer confirmation.
- This is a read-only composition over existing `tia.counterparty.read`, `tia.evidence.list`, `tia.request.read` and D03 `research.read` paths. No new permission, Foundation action, D05 disposition, evidence master, data classification or retention decision is introduced.

**Exact PR-head validation all SUCCESS:** TIA Operational Acceptance #684; PostgreSQL Conformance #1171; D03 Contract Tests #614; Enterprise Batch #5470; DB2-L AST Census #1382; W1 D05 Census #1544; Web Build #107; Playwright E2E #105; Project Activity Ledger #25508. Post-merge checks: Project Activity Ledger #25512 and W1 D05 Census #1545 completed SUCCESS; Web Build #108 and Playwright E2E #106 were still running at this documentation update and must be refreshed before further merge/production claims.

No D03 project/evidence mutation, target-site retrieval, capability persistence, migration, provider activation, credentials, paid usage, model transfer, supplier communication, deployment or production cutover occurred.

### Next integrated execution
1. Connect the existing TIA D03 receipt-binding reader to an explicit Owner review flow for exact project/source/evidence versions and typed byte-read receipts; do not create a parallel evidence store.
2. Expose D03 receipt-binding history alongside ClaimAssessment history while keeping D03 as evidence system of record and preserving the difference between D03 evidence verification and TIA commercial assessment.
3. Resolve source hierarchy, independent corroboration and field-specific freshness semantics without universal TTL assumptions.
4. Continue supplier-confirmed comparable-offer intake and evidence-backed landed-cost/time/risk comparison.


## 2026-12-29 continuation — PR #2271 merged: Owner D03 receipt-binding history review

PR #2271 merged to `main` as `5c4970c14b30a1b765f35592f0099c889f51422b` from exact tested head `5edbd7d24bb3484a5327314c48c8b79c6ac18318`.

- Added exact D05 action `tia.evidence.d03_receipt_binding.list` on resource `tia_d03_receipt_binding_collection`, EC-08 FOUNDATION_ONLY under D05-W1-FND062-007. The action is Owner-only; no permission ID, role mapping or employee grant is created.
- Added `TIAApplication.list_counterparty_d03_receipt_bindings_as_owner` and GET `/api/v1/tia/requests/{request_id}/counterparties/{counterparty_id}/d03-receipt-bindings`. The method checks the authenticated Owner identity and matching Business authorization actor before repository reads, exact Group/Company/Business scope, and a shared physical transaction connection across Foundation/TIA repositories.
- The Owner Workspace now displays immutable receipt-binding history alongside ClaimAssessment history. Each binding is classified CURRENT, HISTORICAL, LINK_MISSING, LINK_CONFLICT or LEGACY_UNBOUND by comparing the stored request version and exact immutable project-link/project identity. The result exposes an explicit history-complete/truncated flag.
- Existing receipt metadata is preserved: TIA/D03 evidence IDs and versions/status, D03 project/source versions, source URL, opaque document reference, digest, byte size, storage verifier, verification/policy/transfer references, purpose, destination class and verified timestamp. No document bytes, download/export or D03 re-read occurs.
- The exact Foundation audit action is appended in the same transaction. Audit append failure withholds the response. This does not close D02 typed acknowledgement/read-back/UNKNOWN handling.
- The PostgreSQL receipt-binding repository is already part of `src/tia/postgres_runtime.py` composition and the existing migration bundle. Its migration has not been applied here; the immutable project-link repository/read port remains a required runtime dependency for current-vs-historical reconciliation.

**Exact PR-head validation all SUCCESS:** TIA Operational Acceptance #687; PostgreSQL Conformance #1174; D03 Contract Tests #617; Enterprise Batch #5473; DB2-L AST Census #1385; W1 D05 Census #1548; Web Build #110; Playwright E2E #108; Project Activity Ledger #25607. **Post-merge checks all SUCCESS:** W1 D05 Census #1549; Project Activity Ledger #25609; Web Build #111; Playwright E2E #109.

No migration was applied, no runtime/production activation occurred, and no D03 project/evidence was read, mutated or re-fetched by the history endpoint. No document bytes/download/export, provider activation, credentials, paid usage, model transfer, supplier communication, deployment or production cutover occurred.

### Next integrated execution
1. Perform a read-only preflight of the deployed/approved PostgreSQL migration ledger and exact D03 project-link/read-port composition for receipt history. Do not apply migrations or change production runtime without the Owner production gate.
2. Reconcile the receipt-binding producer with D02 typed append acknowledgement, exact read-back, restart durability and UNKNOWN handling; same-connection transaction tests alone are not production audit acceptance.
3. Implement field-specific source hierarchy, independent corroboration and freshness semantics without universal TTL or promoting D03 status to commercial truth.
4. Continue supplier-confirmed comparable-offer intake and evidence-backed landed-cost/time/risk comparison.


## 2026-12-29 continuation — PR #2181 merged: authenticated immutable Intake mapping writer

PR #2181 merged to `main` as `2c5377c275d6b66eb6191782aa48123ba8d31b42` from exact tested head `a468866f7bf6ac1781056d97b7b3f224f875eb39`, after reconciliation against `main` at `9b01e98ddae055adef13da8e87150499b92c5753`. The merged change set contains 31 files (3,382 additions / 331 deletions); the PR was refreshed on the current mainline rather than leaving the original branch stale or opening a replacement PR.

- Added the authenticated `TIAApplication.create_intake_payload_mapping_set_as` write path. It requires the exact Business-scoped Foundation permission `tia.intake.payload_mapping.write`, trusted actor-kind resolution, current Intake/request context, exact D03 provenance, source-policy verification for the mapping purpose, and evidence read-back before creating an immutable mapping set.
- Added PostgreSQL persistence for immutable mapping-set revisions and field mappings, with the corresponding append-only audit outbox and row-level security migration. The repository and migration code are present; this merge did not apply a database migration.
- Added the typed `PostgreSQLIntakePayloadMappingAuditRelay` and its caller-scheduled delivery contract. Its presence is not evidence of a deployed production scheduler, durable Foundation acknowledgement/read-back, or active delivery.
- Connected the authenticated Intake task host to the verified mapping set and exact D03 provenance so task enqueue and immutable provenance persistence are covered by the same PostgreSQL unit of work. D03 remains the evidence system of record; TIA stores exact references and mapping decisions rather than duplicating D03 evidence.
- Added authenticated D03 source-policy verification receipt contracts and the PostgreSQL reader composition needed by the Intake mapping path.

**Exact PR-head validation all SUCCESS:** TIA PostgreSQL Persistence Conformance; Final Enterprise Batch Acceptance Tests; TIA Agent Runtime Tests; TIA D03 Research Integration Contract Tests; TIA D03 Evidence Capture Integration Tests; TIA Async Provider Usage Tests; TIA Operational Acceptance; TIA Trade Claim D03 Integration Tests; TIA Trade Discovery Evidence Chain Acceptance; TIA DB2-L AST Census; W1 D05 AST Audit Producer Census; Project Activity Ledger; and append-event. **Post-merge validation:** Project Activity Ledger and W1 D05 AST Audit Producer Census both completed SUCCESS.

**Governance and production boundary unchanged:** this merge did not register or grant `tia.intake.payload_mapping.write`, approve the D05 disposition for the `tia.intake.payload_mapping.create` action, activate a production writer/relay, apply migrations, provision credentials, perform target-site retrieval, transfer source data to an external model, contact suppliers, or deploy/cut over production. The new code remains fail-closed until the required permission/action disposition, D02 audit acknowledgement/read-back, and runtime composition gates are satisfied. W0/W1 status is not closed by this PR.

### Next integrated execution

1. Complete the exact D05 action disposition and Foundation permission registration/grant through their authorized governance paths; do not infer approval from code merge or passing tests.
2. Wire the caller-scheduled mapping audit relay only after exact D02 append acknowledgement, same-event read-back, restart durability and UNKNOWN handling are established.
3. Complete a read-only PostgreSQL migration/runtime preflight before any Owner-authorized production activation; do not apply migrations or activate the writer as part of this documentation update.
4. Continue the independent D03 receipt-binding history, Research Run Coverage and supplier-confirmed comparable-offer work without making them depend on this writer's production activation.
