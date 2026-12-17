# TIA Progressive Research & Country-Specific Verification — Current-Main Design Reconciliation

**Date:** 2026-12-17  
**Status:** CURRENT-MAIN DESIGN RECONCILIATION — PROPOSED WORKFLOW; NOT A RUNTIME, SOURCE-POLICY, OR PROVIDER APPROVAL  
**Supersedes:** Historical design content in PR #1218 (2026-12-09); PR #1218 remains the historical source for its original discussion.  
**Scope:** TIA buyer, supplier, manufacturer, exporter, importer, distributor, and service-provider research.  
**Execution boundary:** Documentation only. No runtime, schema, migration, permission, source activation, external transfer, paid usage, outreach, legal opinion, or production change is authorized.

## 1. Purpose and current disposition

TIA research must progress beyond discovery leads when the commercial question and available evidence justify deeper checks. The intended outcome is a traceable, claim-level commercial intelligence profile—not a directory list and not an unsupported company-wide label such as "verified supplier".

The 9 December design remains useful for its progressive research stages, claim-level evidence discipline, independent corroboration, and country/jurisdiction-aware source selection. Its source architecture and gap statements require correction against current main:

1. **D03 Group Research is the proposed canonical system of record** for governed ResearchSource, ResearchProject, ResearchEvidence, ResearchFinding, and ResearchReport. The TIA–D03 integration contract remains a proposal, not an approved runtime contract.
2. **Do not create a separate TIA Country Source Registry, ResearchSource master, or duplicate source-document store.** Country/product/industry coverage is a proposed D03-owned, versioned source-coverage assertion attached to an exact source ID and source version. The coverage contract remains a proposal; the current authorized D03 read surface does not return country/product coverage.
3. **TIA remains the system of record for commercial workflow**: TradeRequest, request requirements, DiscoveryCandidate, CounterpartyProfile, commercial claim associations, VerificationCheck, RFQ, Offer and commercial analysis.
4. **D03 source trust tier is not a legal conclusion.** Competent-authority status and jurisdictional/legal effect for a specific claim require D05 interpretation where applicable.
5. Current repository evidence includes a bounded website-inspection path and TIA evidence/verification primitives. That does not establish complete live country-register coverage, a fully integrated research run, or production-ready external retrieval.

This is a source/design reconciliation only. It does not close W0/W1, DB2-L, W2–W7, or TIA production gates.

## 2. Authority, ownership, and systems of record

| Concern | Current owner / canonical boundary | TIA treatment |
|---|---|---|
| ResearchSource identity, approval, locator, trust tier, permitted use, terms/access policy, version | D03 Research | Consume only through the D03 application-service boundary and its approved source lifecycle. |
| ResearchProject question, methodology, market/geography, source allowlist, activity-jurisdiction context and approval lifecycle | D03 Research | Link to the TIA request; do not create a parallel project/source policy. |
| Captured source document, publisher, source version, content hash, publication/retrieval times and extraction provenance | D03 ResearchEvidence and its approved document-storage contract | Reference canonical D03 evidence; do not duplicate source bytes into TIA by default. |
| Reviewed research findings and reports | D03 ResearchFinding / ResearchReport | Consume reviewed findings as research inputs; preserve their limitations and review state. |
| Buyer requirements and commercial request lifecycle | TIA TradeRequest and versioned requirements | Preserve original buyer wording, source and unresolved fields. |
| Candidate and counterparty identity/role | TIA DiscoveryCandidate / CounterpartyProfile | Keep request-bound candidate provenance and exact Business scope. Role is not proof of capability. |
| Commercial claim/subject association and criterion outcome | TIA EvidenceItem / ClaimAssessment / VerificationCheck, within accepted contracts | Associate the claim with D03 evidence references; do not create another evidence master. |
| Legal identity, licensing, regulatory applicability and legal interpretation | D05 specialist authority and competent external issuer | Preserve source evidence; do not infer legal standing from a domain, directory, or model output. |
| Financial/trade cost interpretation | D06 within its mandate | Keep sourced observations and assumptions distinct; no invented taxes, duties, freight or FX. |
| Group-level opportunity identity/lifecycle | D07 canonical OpportunityRecord | TIA may link through the approved contract; do not create a parallel Group opportunity record. |
| Technical custody, adapters, authorization, audit, persistence and recovery | D02 under accepted contracts | No live integration or external provider use outside those controls. |

These are accountability boundaries, not automatic permissions or cross-Business access grants.

## 3. Progressive research workflow

The workflow is adaptive. A stage may be skipped only with a recorded reason, and a skipped or unavailable stage must remain visible in the result. A deeper stage does not silently upgrade the evidentiary status of earlier claims.

### Stage 0 — Research brief and claim plan

Normalize the current TIA request version and record:

- target role: buyer, supplier, manufacturer, exporter, importer, distributor, trader, agent, or service provider;
- product/service, grade, form, specification and intended commercial role;
- distinct geography roles: SUPPLIER, ORIGIN, BUYER, TARGET_MARKET, DESTINATION and TRANSIT;
- legal jurisdiction and operating location only where established by evidence; do not infer jurisdiction from a website suffix, telephone prefix, marketplace location or shipping route;
- material claims to examine: identity, operating status, role, facility/manufacturing, product fit, certification, export activity, service coverage, contacts and capacity;
- exact Group/Company/Business scope, permitted purpose and required research depth;
- evidence categories, expected checks, decision use, time horizon and unresolved inputs.

The plan is a work specification, not a source registry, research source, or evidence record. Do not fabricate product specifications, legal identifiers, HS codes, source coverage or buyer intent.

### Stage 1 — Broad candidate discovery

Use only source types permitted by the approved D03 source policy and the applicable task/data-handling boundary. Candidate discovery may include public search, approved directories, industry associations, trade-fair/exhibitor material, B2B marketplaces, public company sites and permitted open datasets.

For every lead, preserve the source/evidence reference, retrieval/observation time where available, exact wording, identity ambiguity and reason for candidate inclusion. A search result, marketplace listing or self-description is a lead—not proof of legal identity, manufacturing, capacity, certification, export eligibility or current availability.

Deduplicate conservatively. Similar names, addresses or domains do not alone establish that two records refer to the same legal entity.

### Stage 2 — Direct company and website intelligence

Where permitted and useful, inspect the candidate's own public website and approved public materials for:

- legal/trading names and stated registration details;
- declared offices, factories, facilities and operating locations;
- products, grades, services, brands and published specifications;
- stated role as manufacturer, trader, distributor, exporter or agent;
- stated export markets, sectors, service regions and public contacts;
- published certificates, licences and other documents;
- dates, page provenance, missing content, contradictions and claims needing independent checks.

Preserve "the company states X" separately from "X independently verified". WebsiteInspectionService can create TIA EvidenceItem observations; that does not make the website the canonical D03 source/evidence store or prove the claim itself.

All retrieval remains subject to the actual adapter's bounded network/security controls, D03 source permissions, source terms, robots/access policy, data classification, retention and approved purpose. No CAPTCHA/authentication bypass, access-control evasion, unrestricted crawling, uncontrolled downloads, unsafe redirects or private-network access.

### Stage 3 — Jurisdiction- and claim-specific source selection

Select a competent source for the exact claim and jurisdiction. Illustrative source families include:

- company/commercial registries for the legal identity fields they publish;
- industrial authorities for licences or declared industrial activity;
- official exporter/importer directories for the exact registration or participation fields exposed;
- customs and official trade-statistics sources for the reporting period and granularity actually published;
- certification/accreditation issuers for issuer identity, scope, site, status and validity;
- competent product regulators for product-specific approvals or permits;
- transport/port regulators for the regulated operator status within their remit.

A source's country-code or government-looking domain is not sufficient proof of authority. Confirm the publisher, mandate, scope, jurisdiction, record key, coverage, effective dates and limitations. An official source can still be incomplete, stale, inaccessible, or irrelevant to the claim.

**Source selection must use D03's governed ResearchSource lifecycle.** A source must be APPROVED and its permitted use, terms, access/robots policy, scope, review state and relevant project/jurisdiction approvals must permit the intended research. A source being public or discoverable does not automatically authorize reuse or provider transfer.

### Stage 4 — Country/product coverage and completeness

Current D03 authorized reads provide exact-scope, purpose-bound reads of approved ResearchSource and active ResearchProject records, plus paginated evidence enumeration with explicit COMPLETE, INCOMPLETE, DENIED and NOT_FOUND outcomes. They require verified TrustedRequestContext, the existing `research.read` permission reference, exact scope, purpose and correlation ID. Pinned snapshots, stable ordering, signed continuation cursors and fail-closed bounds protect completeness.

**Important limitation:** current ResearchSource has no governed country, region, industry or product coverage fields in the inspected contract. The D03 read surface does not prove that a source matches a country/product selector. Missing coverage is UNKNOWN / NEEDS REVIEW—not a match and not a negative result.

A separate D03 source-coverage assertion proposal defines versioned assertions subordinate to exact `source_id + source_version`, with exact scope, one coverage dimension, supporting evidence, limitations, freshness and review state. It proposes MATCH / PARTIAL / NO_MATCH / UNKNOWN semantics. This remains a proposal: do not implement or assume the fields, vocabulary, matching behavior, or new read operation are approved. In particular:
- absence of an assertion is never NO_MATCH;
- incomplete/denied/inaccessible enumeration is never proof of absence;
- only complete, approved, current-source-version evidence under an accepted coverage contract could support a match;
- geography coverage is distinct from legal activity jurisdiction and from TIA's separate geography roles;
- product/industry machine matching requires an approved taxonomy and version; otherwise preserve descriptive wording and return UNKNOWN for automated matching;
- never infer an HS/customs code from product text.

Until coverage semantics are approved and implemented, country/product source suitability requires attributable manual review through the existing D03 process.

### Stage 5 — Independent corroboration

Compare material claims across genuinely independent sources where feasible:

- company-provided registration details against the competent registry;
- manufacturer/factory claims against industrial records, facility evidence or independent industry sources;
- exporter claims against the official exporter record or published trade evidence at its actual granularity;
- certificate claims against issuer/accreditation evidence, exact site/product scope and validity;
- product claims against technical documents and the competent regulator/standard where applicable;
- capacity/availability claims against dated evidence from the responsible source owner.

Copied directory entries and multiple pages controlled by one company are not independent corroboration. Retain source relationships and contradictions; do not choose the most favorable value or overwrite historical evidence.

### Stage 6 — Claim-level assessment and commercial profile

Assess each material claim independently. Preserve at least:

- subject, normalized claim and claim type (self-asserted, observed, official-record match, independently corroborated, analyst inference or hypothesis);
- original wording, source/publisher/issuer, jurisdiction, D03 source ID/version and D03 evidence reference;
- canonical URL/document reference, publication/effective/expiry time when stated, observation/retrieval time and collection method;
- exact scope, applicable product/site/location and reporting period;
- evidence links, content hash/revision where supported, source limitations and independence relationship;
- outcome, rationale, reviewer and review time, contradictions, missing evidence and next check;
- decision-use freshness state under the approved field/source/decision rule.

A counterparty profile's VERIFIED status does not verify a capability. A role does not establish capability; a certificate does not cover every site/product; a registry match does not prove manufacturing; an exporter listing does not prove current shipments; historical capacity does not prove present availability.

Use existing TIA EvidenceItem, ClaimAssessment and VerificationCheck semantics where they fit. Any extension requires the relevant approved contract and W1 controls. Do not add a second TIA evidence store or a company-wide confidence score.

## 4. Freshness, confidence and unknowns

The delegated internal freshness decision establishes conservative decision-use semantics but does **not** authorize runtime TTLs, numeric age thresholds, enums or an automatic evaluator.

Keep these time dimensions separate: source publication/issuance, source-stated as-of/observation, TIA collection, claim assessment, verification review, supplier quote, supplier-stated offer validity, commercial analysis, and issuer/contract effective dates.

Use the current decision semantics:
- **FRESH_FOR_DECISION:** the applicable source/field/decision rule is known and met, with no unresolved material conflict;
- **STALE:** an approved rule or explicit issuer validity is exceeded; retain historically but do not use as current for that decision;
- **UNKNOWN:** source, timestamp, policy, comparability or verification evidence is insufficient;
- **CONFLICTING:** material sources or validity assertions disagree;
- **RECHECK_REQUIRED:** a material trigger requires new evidence or review.

No universal freshness TTL or confidence threshold is defined. Recent collection or review does not refresh an older source fact. A model probability is not evidence-based analyst confidence.

Offer validity remains separate: explicit supplier `valid_until` is supplier-stated; missing validity is VALIDITY_UNSPECIFIED / UNKNOWN, not presumed current or expired. No Agent may extend a supplier validity period or initiate reconfirmation without separate approval.

## 5. Data handling, provider and external-action boundaries

- TIA's data-classification working matrix remains UNASSESSED at field level. Do not infer a universal TIA classification from D04's knowledge taxonomy.
- A public source URL does not make TIA annotations, compiled research, private contacts, buyer/supplier context, quotes, negotiation terms or derived conclusions public.
- The Free-tier handling decision permits only a narrow, task-level eligible lane after the effective classification and source terms are established. UNASSESSED or uncertain payloads are ineligible for Free routing; public facts mixed with sensitive commercial context do not become PUBLIC.
- Preserve source provenance internally and send only minimum necessary content through a separately approved provider route. No paid fallback, credential use, new provider, third-party transfer or data purchase is authorized here.
- Research permission does not authorize account creation, supplier contact, RFQ, quote requests, outreach, publishing, procurement or commercial commitment.
- Legal eligibility, sanctions, licensing and regulatory conclusions remain with D05/qualified review. This document is not legal, tax, customs or compliance advice.

## 6. Current repository capability and gaps

This is a bounded documentation/source reconciliation, not a fresh exhaustive code audit, runtime test, live-source check or production readiness assessment.

| Capability | Current-main evidence | Bounded disposition |
|---|---|---|
| TIA request-bound discovery | DiscoveryCandidate and discovery workflow/tests; current WP-5 traceability keeps candidate discovery request-bound | Existing foundations; do not turn candidates into a parallel capability-led signal store. |
| Counterparty identity and roles | CounterpartyProfile, CounterpartyRole, repository and tests | Identity/role only; no role-to-capability inference. |
| Website intelligence | WebsiteInspectionService and bounded public retrieval; observations persist as TIA EvidenceItem | Useful observation path; website claim remains self-asserted until assessed. |
| TIA evidence and verification | EvidenceItem, ClaimAssessment, VerificationCheck and tests | Claim/criterion primitives exist; no single integrated company dossier or automatic legal conclusion is established. |
| D03 canonical research | ResearchSource, ResearchProject, ResearchEvidence, ResearchFinding, ResearchReport and ResearchIntelligenceApplicationService | Existing D03 capability and authorized read surface; use its service boundary, not direct TIA repository access. |
| D03 source coverage | Current read-surface doc says country/region/industry/product coverage fields are absent; source-coverage contract is a proposal | Coverage matching remains UNKNOWN / NEEDS REVIEW until approved and implemented. |
| D03 ↔ TIA integration | TIA–D03 Research Integration Contract proposal | SoR split and linkage design are proposed; no production composition or runtime contract is implied. |
| Source freshness and offer validity | Delegated internal decision and current TIA source/offer model review | Decision-use semantics exist; no runtime TTL/evaluator or offer-expiry enforcement is claimed. |
| Classification and provider transfer | Free-tier data handling decision; TIA-wide matrix remains UNASSESSED | No blanket public/internal downgrade or provider-transfer authorization. |
| Country-specific live registry retrieval | No claim of exhaustive live source catalogue or complete country coverage is made here | Must be planned source-by-source through D03, with actual availability and terms verified when authorized. |

## 7. Deterministic acceptance scenarios for a future approved implementation

These are proposed test inputs, not executed tests or approved runtime requirements. Start with synthetic fixtures and fake adapters; do not use live external data for initial contract tests.

1. **Discovery is not verification:** marketplace lead remains a lead; no VERIFIED counterparty/capability promotion.
2. **Exact scope:** source/project/evidence reads outside the authorized Group/Company/Business scope are denied or hidden under the D03 contract.
3. **D03 completeness:** incomplete page, missing signer, tampered cursor, source-version drift, record bound, denied read or snapshot change cannot be treated as complete.
4. **No coverage assertion:** missing country/product coverage returns UNKNOWN / NEEDS REVIEW.
5. **Coverage source-version pinning:** an assertion for source version N cannot silently apply to N+1.
6. **Coverage dimensions:** geography roles remain distinct; unapproved taxonomy identifiers do not machine-match.
7. **No-record ambiguity:** unavailable, truncated, wrong-jurisdiction or ambiguous search key returns UNKNOWN / INCOMPLETE, not "unregistered".
8. **Manufacturer vs trader:** evidence supports trading only; retain the manufacturer contradiction.
9. **Exporter claim:** directory registration supports only the exact published fields, not current shipments or product capacity.
10. **Certificate scope:** issuer, number, site, product scope, status and validity must match the claim.
11. **Independent corroboration:** copied or commonly controlled listings do not count as independent sources.
12. **Freshness:** retain stale evidence historically but do not use it as current under an applicable approved rule; unknown policy remains UNKNOWN.
13. **Offer validity:** explicit expiry, unspecified validity and ambiguous timezone/date boundaries remain distinct.
14. **Provider classification:** public facts mixed with commercial context are not routed as PUBLIC; unassessed inputs fail closed from Free routing.
15. **Safe retrieval:** unsafe destinations, redirects, private/loopback/link-local/metadata targets, excessive size/depth, disallowed content types and prohibited access attempts are rejected by the approved adapter.
16. **No outreach side effect:** completing research cannot send an email, RFQ, message, inquiry or request for quotation.
17. **Conflicting evidence:** retain both claims, provenance and reviewer disposition; no silent overwrite.
18. **Partial research:** report stages skipped, inaccessible sources, missing evidence and unresolved questions; do not label incomplete coverage as complete.

No test is claimed to have been run by this document.

## 8. Sequencing and decisions still open

1. Preserve current W0/W1 and DB2-L gates. The D03 read contract, source/evidence ownership, authorization, audit, persistence and recovery dependencies must be accepted before production composition.
2. Complete the D03/TIA integration and source-coverage design reviews under their existing work items. Confirm whether and how D03 coverage assertions are approved; do not create a TIA-local registry.
3. Resolve D05 source authority/jurisdiction and TIA-wide classification/retention/transfer decisions with the relevant Data Owner. No legal conclusion or external provider transfer is inferred.
4. Resolve D03/D02 source policy, terms, source version, coverage evidence, freshness and exact-scope read semantics.
5. Only after the existing W0–W7 and TIA gates permit it, implement a bounded pilot with synthetic fixtures first and explicitly approved sources/jurisdictions thereafter.
6. Expand coverage only from measured, source-specific demand and reviewed evidence; do not assume every country has a public searchable registry or API.

Owner/domain decisions still required include: approval of the D03/TIA integration contract; approval of the source-coverage assertion vocabulary/read contract; initial pilot jurisdictions and claim types; D05 legal authority interpretation; TIA field-level classification, retention and permitted transfer; and any live source/provider, credentials, paid usage or external action.

## 9. Current-main source basis

This reconciliation was checked against the repository's current `main` on 2026-12-17, including:

- `docs/architecture/TIA_D03_RESEARCH_INTEGRATION_CONTRACT_PROPOSAL_2026-12-10.md`
- `docs/architecture/TIA_D03_SOURCE_COVERAGE_CONTRACT_PROPOSAL_2026-12-13.md`
- `docs/implementation/D03_AUTHORIZED_RESEARCH_READS_2026-12-11.md`
- `docs/implementation/TIA_COUNTERPARTY_CAPABILITY_SOURCE_AUDIT_2026-12-16.md`
- `docs/implementation/TIA_WP5_COMMERCIAL_DOMAIN_TRACEABILITY_AND_GOVERNANCE_RECONCILIATION_2026-12-16.md`
- `docs/governance/TIA_SOURCE_FRESHNESS_AND_OFFER_VALIDITY_DECISION_2026-12-09.md`
- `docs/governance/TIA_FREE_TIER_DATA_HANDLING_DECISION_2026-12-14.md`
- `docs/governance/TIA_DATA_CLASSIFICATION_WORKING_MATRIX.md`
- `docs/implementation/AI_GROUP_TIA_INTEGRATED_MVP_EXECUTION_PACKAGE_2026-12-14.md`

**Conclusion:** TIA should perform progressive, jurisdiction-aware, claim-specific research by reusing D03's governed research source/evidence lifecycle and TIA's commercial claim/verification records. The 9 December design's core workflow remains valid, but a standalone TIA Country Source Registry and its old gap assumptions are not the current architecture. Country/product coverage matching remains a proposed D03 extension, and all implementation remains subject to the existing governance and phase gates.
