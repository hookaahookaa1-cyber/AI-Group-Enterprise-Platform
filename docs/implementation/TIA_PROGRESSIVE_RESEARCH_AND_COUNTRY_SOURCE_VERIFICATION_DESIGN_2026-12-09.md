# TIA Progressive Research & Country-Specific Source Verification Design

**Date:** 2026-12-09  
**Status:** PROPOSED DESIGN CLARIFICATION — OWNER REVIEW REQUIRED / NOT A RUNTIME ACCEPTANCE  
**Scope:** TIA supplier, buyer, producer, manufacturer, service-provider and commercial-demand research.  
**Relationship:** Clarifies and operationalizes existing TR-BASE-034/035/036, the TIA search/browser provider audit, D03 Research responsibilities, DEC-ARCH-002 and the existing TIA evidence/verification model.  
**Execution boundary:** Documentation and design preparation only. This document does not authorize live providers, external data transfers, paid usage, outreach, production enablement or changes to W0–W7/TIA-after-W7 sequencing.

## 1. Purpose

TIA research must not stop after finding a company or contact in a general search engine, directory or B2B marketplace. Discovery is the first stage of a progressive research process. Where the task and available sources justify it, TIA must continue into direct website inspection, country-specific official-source checks, independent corroboration and claim-level evidence assessment.

The objective is a traceable commercial intelligence profile, not a list of search results and not an unsupported binary label such as "verified supplier".

This clarification does not create a new agent, department, source-of-record, opportunity engine or provider architecture. It reuses existing TIA discovery, website intelligence, evidence and verification capabilities; D03 source appraisal; D02 provider/security boundaries; D05 legal interpretation; D06 financial/trade analysis where applicable; and D07's existing Group opportunity lifecycle where a Group-level opportunity is involved.

## 2. Required progressive research workflow

The workflow is adaptive: stages may be skipped only with a recorded reason, and deeper checks are selected according to the claim, jurisdiction, risk, task purpose and source availability. A stage result must not be silently promoted into a stronger verification status.

### Stage 0 — Research brief and verification plan

Before retrieval, normalize:
- target type: supplier, manufacturer, exporter, importer, buyer, distributor, logistics/service provider or other counterparty;
- product/service, grade/specification and intended commercial role;
- relevant country, legal jurisdiction, operating locations and trade corridor;
- claims that need checking (legal existence, operating status, manufacturing, export activity, certifications, capacity, product suitability, contacts, sanctions/eligibility where authorized);
- task purpose, Business scope, permitted data classification and allowed source types;
- required depth, decision deadline and materiality.

Produce a research plan listing claims, candidate sources, expected evidence and checks that may be unavailable. Do not assume that the country of a website, a phone prefix or a marketplace listing proves legal jurisdiction or factory location.

### Stage 1 — Broad discovery

Use the least-cost permitted discovery methods to identify candidates:
- general web search;
- public business directories and industry associations;
- B2B marketplaces and supplier/buyer portals;
- trade fair/exhibitor directories and public catalogues;
- public company websites and public professional/company pages;
- permitted open datasets and relevant public trade information.

Capture the exact source and retrieval time for every candidate. A directory listing, marketplace profile, search snippet or company self-description is a discovery lead only. It does not prove legal identity, manufacturing ownership, capacity, certification, export eligibility or current availability.

Deduplicate candidates using existing counterparty/discovery identity boundaries. Preserve ambiguous identity matches instead of merging records solely because names are similar.

### Stage 2 — Direct company and website intelligence

Inspect the candidate's own public website and permitted public materials to extract:
- legal/trading names and stated registration details;
- declared locations, factories, offices and operating sites;
- products, grades, services, technical specifications and brands;
- stated manufacturing versus trading/distribution role;
- stated export markets, customers or sectors;
- public certificates, licenses, contact channels and named representatives;
- dates, inconsistencies, missing pages and claims that need external corroboration.

Record the exact page/document URL, publisher, retrieval timestamp, relevant excerpt or structured observation, and content revision/digest when supported. Distinguish "company states X" from "X independently verified".

Website retrieval and browser automation must obey the existing security boundary: no authentication or CAPTCHA bypass, no access-control evasion, no unsafe destinations, no uncontrolled downloads, and no unrestricted crawling. Apply URL/DNS/IP/redirect checks, bounded time/size/depth and terms/robots policy in the concrete adapter before enabling live retrieval.

### Stage 3 — Country-specific official-source verification

For each material claim, identify the relevant authority in the jurisdiction that can actually establish that claim. Examples of source categories include:
- company/commercial registries for legal registration, entity number, legal name and status where published;
- ministries or industrial authorities for industrial registration, licenses or declared manufacturing activity;
- export-development agencies and official exporter directories for exporter registration or export-support participation;
- customs or official trade-statistics portals for published trade activity at the level they expose;
- standards, accreditation and certification bodies for certificate issuer, scope, status and validity;
- food, health, agriculture, chemicals or other competent regulators for product-specific permits and approvals;
- port, transport or logistics regulators for regulated operator status where relevant.

The system must select sources by jurisdiction, claim type and competent authority—not by domain suffix alone. A .gov or country-code domain may help identify a source but is not sufficient proof of authority. Confirm the publisher, legal mandate, source identity and scope. Official sources can also be incomplete, stale, unavailable or limited to a particular registry field.

Country-specific source examples must be maintained as a configurable registry, not hard-coded into agent prompts or business logic. No country is assumed to have a public API or a searchable public register for every claim. Where access is unavailable, restricted, manual, paid or legally constrained, record that limitation and route for authorized human review rather than attempting to bypass it.

### Stage 4 — Independent corroboration and cross-checks

Compare material claims across independent sources where feasible:
- official registry vs company-provided registration number/name;
- manufacturer claim vs industrial authority, facility evidence, product documentation or independent industry sources;
- exporter claim vs official exporter record or available customs/trade evidence;
- certificate claim vs issuer/accreditation directory and certificate scope/validity;
- product claim vs technical documents and competent regulator/standard where applicable;
- capacity/availability claim vs dated operational evidence from the responsible source owner.

Independence matters: copied directory content and multiple pages controlled by the same company are not independent corroboration. Preserve contradictions and source relationships. Do not resolve a conflict by selecting the most favorable source.

### Stage 5 — Claim-level assessment and commercial intelligence profile

The final profile must be claim-based, not one undifferentiated company score. For every material claim preserve:
- normalized claim and subject;
- claim type (self-asserted, observed, official-record match, independently corroborated, analyst inference or hypothesis);
- source identity, publisher/issuer, source class and jurisdiction;
- original and canonical/final URL or document reference;
- retrieval/observation time and publication/effective/expiry dates when available;
- exact evidence reference and content digest/revision when supported;
- retrieval method and provider/adapter/contract version;
- verification outcome, rationale, confidence assessment and limitations;
- contradiction, missing evidence and next required check;
- reviewer/assessor and assessment time;
- freshness/recheck requirement appropriate to the field and decision.

Use the existing evidence and verification records as the starting point. Extend them only through an approved, backward-compatible contract after the relevant ownership, classification and W1 controls are accepted. Do not invent a universal freshness TTL or confidence threshold. Confidence is an evidence-based analyst assessment, not a raw model probability.

The profile should separately summarize:
1. legal/entity identity status;
2. business role (manufacturer, trader, exporter, buyer, service provider, etc.);
3. product/service suitability;
4. certifications and regulatory evidence;
5. geographic/operational coverage;
6. capacity and availability (only when supported by current owner-sourced evidence);
7. commercial activity evidence;
8. contact/representative evidence;
9. unresolved risks, contradictions and unknowns.

A registration match does not prove manufacturing capability. An exporter listing does not prove current export activity or product suitability. A certificate does not prove every product/site is covered. Historical capacity or location does not prove current availability.

## 3. Country Source Registry — proposed reusable capability

Introduce a governed, versioned source catalogue as configuration/reference data, not as a new legal source-of-record. It should be reusable across TIA and relevant Group research.

Each source entry should support:
- stable source ID and source name;
- country/jurisdiction and geographic coverage;
- competent authority/issuer and official publisher identity;
- source category and claim types it can support;
- source authority tier and the reason for that tier;
- access method: API, public website/search, downloadable register, document, licensed service or manual verification;
- public URL/API documentation and allowed hostnames;
- authentication/credential reference only (never secret values);
- access terms, license, permitted use, privacy/data-transfer constraints and robots/access policy;
- free/paid status, quota/cost notes and last checked date;
- available fields, search limitations, pagination/completeness behavior and known exclusions;
- update cadence or source-stated effective dates, where known;
- adapter ID/version and supported contract version, if automated;
- health/readiness and last successful conformance check;
- fallback source or manual review route;
- owner/steward and review/revalidation date.

Source authority tiers are claim-specific:
- **Tier 1 — Competent primary source:** the authority or issuer responsible for the underlying record/decision.
- **Tier 2 — Independent authoritative source:** an accredited body, recognized association or independent official source with relevant scope.
- **Tier 3 — Reputable secondary source:** established industry databases, directories or commercial information providers.
- **Tier 4 — Lead/self-asserted source:** company website, marketplace listing, social profile, search snippet or unverified submission.

A source can be Tier 1 for one claim and irrelevant or lower-value for another. Tier labels must never be assigned solely from a domain suffix or brand reputation.

## 4. Source selection and orchestration rules

1. Select sources based on the claim and jurisdiction, not by running every available source for every candidate.
2. Prefer public official/primary sources for claims they are competent to establish.
3. Use broad discovery sources to find leads, not as substitutes for official verification.
4. Use the least-cost permitted method first; escalate to deeper retrieval only when expected decision value justifies it.
5. Do not automatically invoke a paid provider or silently fall back from a failed free provider to a paid one.
6. Record provider/adapter identity, version, cost/quota receipt and retrieval outcome where the governed provider contract supports them.
7. If a source is unavailable, rate-limited, incomplete, inaccessible or not public, return UNKNOWN / NOT CHECKED / INCOMPLETE as appropriate—not "no record" or "not registered".
8. A negative result is meaningful only when the source's coverage, search keys, date, jurisdiction, pagination and completeness are known well enough to support it.
9. If two sources conflict, retain both observations, record the conflict and route for review. Never silently overwrite historical evidence.
10. Browser automation is a retrieval method, not a separate truth authority.
11. External contact, RFQ, quote request, account creation, paid lookup, data purchase or other side effect remains separately authorized. Research permission does not imply outreach or procurement permission.
12. Respect source terms, licensing, privacy, classification, retention and jurisdictional constraints. Publicly reachable does not automatically mean unrestricted reuse.

## 5. Roles and ownership

- **TIA commercial owner:** defines the business question, material claims, required research depth and decision use.
- **D03 Research:** owns research method, source appraisal, source registry stewardship, independence assessment, evidence quality and research findings.
- **D02 Technology/Integrations/Security:** owns provider adapters, safe retrieval, secrets, network controls, adapter contracts, usage governance, audit and observability.
- **D05 Legal/Governance:** interprets legal identity, registration, licensing, regulatory, sanctions and jurisdiction-specific legal significance; escalates to qualified counsel where required.
- **D06 Finance:** interprets sourced trade/financial data, pricing, duties/taxes/cost assumptions and commercial scenarios within its mandate.
- **D01 Operations:** validates operational execution and dated capacity/availability evidence with the responsible source owner.
- **D07 Strategy:** receives qualified Group-level opportunity signals through its existing canonical opportunity lifecycle; TIA must not create a parallel Group opportunity register.

These are functional responsibilities, not automatic permissions or individual appointments. Source owners remain authoritative for their records.

## 6. Existing repository capability and gap assessment

This is a documentation/source review based on the existing repository artifacts; it is not a new exhaustive code audit, runtime test, deployment check or live-source verification.

| Area | Existing evidence in repository | Current assessment | Gap / required next work |
|---|---|---|---|
| Staged workflow | TR-BASE-034/035/036; TIA request → discovery → website intelligence → verification workflow | **Specified; partial reference implementation** | Make progressive stage transitions, skip reasons, escalation and completion criteria explicit in TIA acceptance tests. |
| Broad discovery | DiscoveryAdapter, DiscoveryIngestionService, CandidateSeed and discovery tests | **Partial** | No concrete production search adapter was found in the 2026-11-29 provider audit; live source coverage and provider substitution are not proven. |
| Direct website intelligence | WebsiteInspectionAdapter, WebsiteInspectionService, website evidence records/tests | **Partial** | No concrete production website/browser adapter was found in the provider audit; network/SSRF/redirect safety is not enforced by a proven live adapter. |
| Official country registries | General evidence/verification primitives and country/jurisdiction references elsewhere in the platform | **Not demonstrated for TIA** | No governed country-to-authority source registry or live commercial/company registry adapter was identified in the reviewed TIA artifacts. Build the catalogue and claim/source mapping before selecting providers. |
| Claim-level evidence | EvidenceItem, ClaimAssessment, VerificationCheck | **Reference models exist** | Full end-to-end lineage, issuer authority, canonical URL, content digest/revision, retrieval adapter version, source-specific freshness and conflict lifecycle are not demonstrated as one integrated TIA workflow. |
| Confidence and independent review | D03 Research design specifies evidence-linked findings, confidence rationale and review expectations | **Specified at department-design level** | Wire D03 review and source independence into TIA claim assessments; test that confidence is not treated as model probability. |
| Source security and provider neutrality | DEC-ARCH-002; TIA provider-independence audit; bounded official model-research fetcher | **Architecture specified; TIA adapters partial** | Implement and adversarially test TIA-specific safe retrieval, adapter identity/version, health/readiness, quota/usage, retry and conformance behavior. The model-research fetcher is not a TIA search/browser integration. |
| Country/legal interpretation | D05 responsibilities and jurisdiction governance boundaries | **Functionally assigned; not integrated as TIA country verification** | Define country-specific legal interpretation handoff and qualified human review. No legal conclusion may be inferred from a registry lookup alone. |
| Search-to-commercial profile | Counterparty, discovery, evidence, verification and offer records | **Partial reference slices** | No demonstrated end-to-end dossier combining identity, role, product fit, certificates, trade activity, capacity, contacts, contradictions and unknowns. |
| Test evidence | Existing TIA discovery/evidence/verification/website tests and fake adapters | **Component tests exist** | Add deterministic fixtures for multiple countries, source tiers, independent vs copied sources, unavailable/incomplete registries, negative-result semantics, stale/conflicting claims, URL safety and full profile assembly. No tests are claimed as executed by this document. |

The 2026-11-29 TIA Search & Browser Provider Independence Audit remains the detailed technical audit for concrete adapter/security gaps. This document does not replace or silently revise it.

## 7. Acceptance scenarios to add to the TIA test plan

Use deterministic synthetic fixtures and fake adapters first. No real company personal data, live external calls or paid services are required for the initial conformance tests.

1. **Discovery is not verification:** a marketplace candidate remains a lead until claim-specific evidence is assessed.
2. **Official identity match:** a registry fixture matches legal name/number/jurisdiction; only the supported identity claims are promoted.
3. **No-record ambiguity:** registry unavailable, truncated, wrong jurisdiction or ambiguous search key returns UNKNOWN/INCOMPLETE, not "unregistered".
4. **Manufacturer vs trader:** website says manufacturer but official/independent evidence only supports trading activity; retain contradiction and do not label manufacturer verified.
5. **Exporter claim:** an exporter-directory match supports only the fields and status exposed by that source; it does not prove recent shipments or current product capacity.
6. **Certificate scope:** issuer, certificate number, site, product scope and validity dates must match; expired, suspended or mismatched certificates fail the relevant claim.
7. **Independent corroboration:** duplicated/copied listings do not count as independent sources.
8. **Freshness:** stale evidence is retained historically but cannot satisfy a decision-specific current-evidence requirement.
9. **Country routing:** the same claim type selects the appropriate country/jurisdiction source set; unavailable source coverage remains explicit.
10. **Safe retrieval:** private/loopback/link-local/metadata destinations, unsafe redirects, DNS rebinding, excessive response sizes, disallowed content types and prohibited access attempts are rejected.
11. **Provider substitution:** two fake adapters pass the same contract suite; switching configuration does not change claim semantics, scope, permissions or evidence lineage.
12. **Cost governance:** free provider exhaustion does not trigger paid fallback; a paid lookup requires its own approval and usage reservation.
13. **Human/legal escalation:** legal eligibility, sanctions, licensing ambiguity and conflicting official records are routed to D05/qualified review; the model does not issue a legal opinion.
14. **No outreach side effect:** research completion cannot send an email, RFQ, message or inquiry without the separate action-specific approval.

## 8. Free-first test strategy and paid-value assessment

Apply the approved project principle **Free-First, Evidence-Based Upgrade**:
- begin with open/public official sources, open datasets, free search tiers and synthetic fixtures;
- record real quota, latency, result coverage, failure and completeness limits;
- distinguish a free-tier limitation from a TIA workflow defect;
- estimate whether a paid registry/database/API would materially improve coverage, freshness, verification depth or analyst time;
- trial paid capability only when a documented gap and measurable expected benefit justify a bounded, separately approved test;
- never auto-upgrade or silently route to paid sources.

A provider is worth paying for only when its incremental evidence or operational value is demonstrated against cost, reliability, legal reuse rights and a viable fallback.

## 9. Sequencing and implementation boundaries

1. **Current W0/W1:** this design clarification and source/requirement/test mapping may be prepared in parallel. Do not change W1 gates, identity, permissions, audit, classification or recovery requirements.
2. **Before live cross-company research:** satisfy the existing W1 dedicated-principal, purpose/scope, full-detail read, complete-enumeration and audit requirements. No cross-company runtime access before acceptance.
3. **W2–W7:** deliver shared Foundation, provider, evidence, D03/D05/D06 and D07 capabilities in their existing order and ownership.
4. **After W7:** integrate the TIA progressive research workflow and concrete provider adapters through the existing TIA commercial completion workstream (including Issue #1053 where applicable).
5. **Pilot rollout:** begin with one or a small number of explicitly selected jurisdictions and claim types, using fake adapters first and public/free sources after safety and authorization acceptance. Expand country coverage based on measured demand and source quality.

This design creates no new phase and does not authorize TIA runtime completion before the existing gate.

## 10. Decisions still requiring Owner / domain review

- Approve the progressive research stages and the claim-level distinction between discovery, observation, corroboration and verification.
- Confirm D03 as steward of the reusable Country Source Registry, with D02 technical custody and D05 jurisdiction/legal interpretation.
- Select the initial pilot jurisdictions and claim types only when the TIA implementation sequence reaches the appropriate gate.
- Approve the evidence fields, confidence/review semantics and freshness rules through the existing data-owner and W1 governance process.
- Approve any live source/provider, terms, credential, paid usage or external data transfer separately.

**Conclusion:** TIA is intended to move from broad discovery into progressively deeper, jurisdiction-aware and claim-specific verification. The repository already specifies layered discovery and contains reference discovery, website, evidence and verification components. The key gaps are not the absence of the idea; they are the absence of concrete live search/browser adapters, a governed country-specific official-source catalogue, integrated claim-level provenance/freshness/conflict handling, and end-to-end acceptance evidence. These should be completed through existing ownership and sequencing—not by creating a parallel engine or bypassing W1/W7 gates.
