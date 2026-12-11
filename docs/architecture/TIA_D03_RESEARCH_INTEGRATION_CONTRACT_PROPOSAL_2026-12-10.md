# TIA–D03 Research & Intelligence Integration Contract — Proposal

**Document ID:** TIA-ARCH-PROP-001  
**Version:** 1.1  
**Date:** 2026-12-11  
**Status:** PROPOSAL FOR D03 / D02 / OWNER REVIEW — NOT AN APPROVED RUNTIME CONTRACT  
**Parent work item:** Issue #1313  
**Related program:** DEC-PROGRAM-001 — Parallel AI Group & TIA Delivery Charter  
**Related assessment:** TIA-GAP-001 — TIA Capability Gap Assessment  
**Purpose:** Define how TIA should consume the existing Group Research & Intelligence source/evidence capabilities to perform repeatable country- and product-specific commercial research without creating duplicate source or evidence masters.

---

## 1. Executive decision sought

Approve the architectural direction that:

1. **D03 Group Research & Intelligence remains the system of record** for governed research sources, source policy, research projects, captured source documents/evidence, findings, and research reports.
2. **TIA remains the system of record for its commercial workflow**, including TradeRequests, counterparties, supplier qualification checks, RFQs, supplier offers, commercial analysis, and TIA deal workflow.
3. TIA links its commercial requests and research executions to D03 research records through explicit, exact-scope references.
4. Country/region/industry/product coverage metadata is added to the existing D03 source capability only if the responsible owners approve an additive extension.
5. No parallel TIA SourceRegistry, ResearchSource master, or duplicate source-document store is introduced.

This proposal is a design and review artifact. It does not authorize schema migration, permission changes, production composition, live provider activation, external data transfer, supplier outreach, or paid usage.

## 2. Current-main components to reuse

### 2.1 Group Research & Intelligence (D03)

The current repository already contains:

- `ResearchSource`: source identity, source type, trust tier, locator, permitted use, terms/license/access/robots policy references, retrieval mode, rate limit, creator, review, Owner approval, and version.
- `ResearchProject`: research question, decision context, market, geography, period, methodology, source allowlist, activity-jurisdiction context, and approval lifecycle.
- `ResearchEvidence`: project/source references, source URL, publisher/title, publication and retrieval times, document reference, content hash, source version, extraction method, and independent verification state.
- `ResearchFinding`: evidence-backed claim, claim type, confidence, rationale, limitations, and review state.
- `ResearchReport`: reviewed findings, methodology, assumptions, limitations, recommendation, and approval lifecycle.
- `SQLiteResearchRepository` and `ResearchIntelligenceApplicationService`: scoped persistence and trusted-context, authorization, source-policy, reviewer, Owner-approval, evidence-integrity, and audit workflows.

Relevant implementation:
- `src/group_operating_systems/research/models.py`
- `src/group_operating_systems/research/repository.py`
- `src/group_operating_systems/research/service.py`
- `tests/test_research_intelligence_workflows.py`

### 2.2 TIA commercial modules

TIA already provides:
- `TradeRequest` and request lifecycle.
- `CounterpartyProfile` and candidate discovery records.
- `EvidenceItem` and criterion-level `VerificationCheck`.
- Website inspection and bounded public HTTP retrieval.
- RFQ draft/approval handoff, structured Offer records, landed-cost analysis, risk review, and reporting.
- Agent task contracts, task store/worker, ToolBroker, provider registry, invocation ledgers, and Foundation authorization interfaces.

Relevant implementation:
- `src/tia/requests/`
- `src/tia/discovery/`
- `src/tia/companies/`
- `src/tia/evidence/`
- `src/tia/verification/`
- `src/tia/website_intelligence/`
- `src/tia/agents/`

### 2.3 Existing boundaries that must remain

- D07 remains the canonical Group Opportunity identity/lifecycle; TIA-to-D07 commercial linkage remains a separate unresolved contract.
- D05 remains responsible for legal/regulatory interpretation and legal source/contract authority as applicable.
- D06 remains responsible for financial input interpretation and authoritative finance records.
- D02 remains responsible for technical architecture, persistence, authorization and integration contracts.
- D03 remains responsible for source methodology, research-source quality and the Group Research source lifecycle.
- TIA must not infer legal eligibility, certification, export authority, physical capacity, stock availability, contractual rights, brokerage, commission entitlement, or principal-trading authority.

## 3. Proposed responsibility and system-of-record split

| Information / operation | System of record / accountable capability | TIA's role |
|---|---|---|
| Research source identity, locator, source family, trust tier, terms, license, robots/access policy, rate limits, review and approval | D03 Group Research `ResearchSource` | Select and consume only approved, in-scope sources through an authorized interface |
| Research question, methodology, geography, period, source allowlist, jurisdiction context, Owner approval | D03 `ResearchProject` | Link the project to the TIA request and supply commercial context without replacing D03 ownership |
| Original captured document/source snapshot, content hash, source version, extraction method, retrieval timestamps | D03 `ResearchEvidence` plus approved document storage | Reference the D03 evidence object from TIA candidate/claim/verification records |
| Research finding and reviewed research report | D03 `ResearchFinding` / `ResearchReport` | Consume reviewed findings as research input; create TIA-specific commercial assessments separately |
| Buyer request and product requirements | TIA `TradeRequest` | Preserve buyer requirements, version and open questions |
| Candidate and external counterparty identity | TIA `DiscoveryCandidate` / `CounterpartyProfile` | Link each candidate to originating D03 source/evidence references |
| Counterparty claim assessment and supplier qualification | TIA `EvidenceItem` / `VerificationCheck` within the approved policy | Record commercial criterion outcomes and uncertainty, referencing the canonical D03 evidence object |
| RFQ, supplier reply, quotation and commercial offer | TIA `RFQDraft` / `Offer` and approved communication/offer intake contracts | Preserve original supplier communication and offer provenance when those transports exist |
| Group opportunity identity and lifecycle | D07 `OpportunityRecord` | Link TIA commercial request/deal records; do not create a parallel Group opportunity master |

The split is intentionally asymmetric: D03 owns the source and research-evidence lifecycle; TIA owns the commercial meaning, counterparty association, supplier qualification, offer and deal workflow.

## 4. Proposed integration records and references

The exact implementation shape is open for D02/D03 review. The minimum semantics are:

### 4.1 TIA research-plan link

A TIA-owned link/plan record should associate:
- TIA request ID.
- D03 research project ID.
- Exact Group/Company/Business scope.
- Product/market context and target-country set copied from the approved TIA request version.
- Research depth/coverage objective and required evidence categories.
- Link state, version, creator, timestamps, and audit/correlation references.

The link is not a second research project. The D03 ResearchProject remains the source of record for research question, methodology, approved source set, jurisdiction determination, and approval lifecycle.

**Cardinality is OPEN:** confirm whether one TIA request may link to multiple D03 projects over time, whether a D03 project may serve multiple TIA requests, and what controls apply if so. No many-to-many relationship should be assumed without D03/D02 review.

### 4.2 Research execution/run linkage

TIA needs a resumable execution record for each bounded research attempt or stage, linked to the TIA request and D03 project. It should record, at minimum:
- Run ID, request ID, project ID, exact scope, status and version.
- Research stage (source discovery, directory/registry review, company website inspection, corroboration, or follow-up).
- Approved source IDs and provider/adapter contract identity used.
- Started/completed timestamps, correlation ID, task IDs, and idempotency identity.
- Candidate/evidence/finding references created or consumed.
- Coverage counts, partial-result state, inaccessible sources, unresolved gaps, and failure reasons.
- Usage receipt references where a governed provider was invoked.

A run record is operational execution history; it must not become another source, evidence, or research-project master.

### 4.3 Evidence linkage

- D03 ResearchEvidence should remain the canonical captured source/document object with content hash, source version, publisher, publication/retrieval time, extraction method and document reference.
- TIA EvidenceItem should represent the TIA commercial claim/subject association (for example, a supplier claim about crude fish oil capability) and reference the D03 ResearchEvidence object.
- TIA VerificationCheck should reference the TIA claim/evidence relationship and retain criterion, outcome, reviewer, rationale, and uncertainty.
- CandidateSeed/DiscoveryCandidate should retain stable source and evidence references, not only a free-form URL/name.
- The original source/document bytes must not be duplicated into a second TIA evidence store unless a separately approved retention/storage contract requires a controlled copy.

This split must be validated by D02 and D03 to avoid duplicate evidence semantics.

## 5. Country / industry / product coverage metadata

### 5.1 Existing gap

The current D03 ResearchSource model has source type and trust tier, locator, terms/access policy, retrieval mode, rate limit, review and approval fields. ResearchProject has market and geography. The inspected model does not expose structured coverage dimensions sufficient for TIA to reliably select sources for a country/product request.

### 5.2 Proposed additive coverage vocabulary

D03 and TIA should agree a controlled, versioned coverage contract. Candidate fields for review:

- **Country coverage:** ISO 3166-1 alpha-2 country references, with explicit source-specific coverage evidence and no automatic alias inference.
- **Region coverage:** controlled region references or explicitly labelled free-text coverage notes; region labels must not silently imply legal jurisdiction.
- **Industry coverage:** controlled industry taxonomy references once the taxonomy owner/version is approved; otherwise explicitly non-canonical tags.
- **Product coverage:** product keywords/tags and product-form limitations, distinguishing crude, refined, concentrated, and finished consumer products where applicable.
- **Evidence types:** what the source can actually support (legal identity, export statistics, factory listing, certification issuer data, product catalogue, published contacts, etc.).
- **HS/customs references:** optional source-provided or independently verified references with issuer/source, jurisdiction, version/date, status and confidence. Never infer a code from product text or treat an unverified code as a customs determination.
- **Coverage limitations:** geographic/product exclusions, reporting periods, update frequency, known completeness gaps, and source-specific caveats.

These are coverage descriptors, not verified claims about a company. A source may be authoritative for one fact type and unsuitable for another.

### 5.3 Source selection rules

A source is eligible for a TIA research plan only when:
1. It is in the exact authorized scope or an explicit, purpose-bound cross-scope access contract has been accepted.
2. Its D03 source status is APPROVED and the source-policy verification is current under the approved policy.
3. Its permitted use, license, access and robots policy allow the planned retrieval.
4. Its source type/trust tier and coverage metadata are compatible with the requested country/product/evidence need.
5. Its rate limit, freshness expectations, and access constraints can be respected.
6. The selected research project is approved/active under the D03 lifecycle, including the applicable activity-jurisdiction determination.

If a coverage field is missing or ambiguous, the selection result must be UNKNOWN / NEEDS REVIEW, not an inferred match.

## 6. REQ-0001 pilot mapping

The first pilot coverage plan should map the approved TIA request to:
- Product context: Crude Fish Oil, food-grade raw material, preserving the exact approved buyer specifications and unresolved questions.
- Target-country coverage: Peru, Morocco, Mauritania.
- Evidence families to plan for: official company/exporter/factory registries where available; export-promotion and trade/statistical sources; chambers and industry associations; company-owned product/factory/quality/export/contact pages; relevant certification/standards issuers; and destination/import regulatory sources when separately approved.
- Supplier categories to distinguish: manufacturer/factory, exporter, trader, broker/agent, and distributor. A directory label alone is not proof of actual role.
- Source outputs: source coverage map, candidate leads, page/document evidence, corroborated claims, verification gaps, and a record of sources that could not be accessed or did not cover the required product/country.

No specific country source is pre-approved by this proposal. Each source must be added/reviewed/approved through D03's existing source lifecycle before it is treated as an approved research source.

## 7. Research workflow

1. **Request preparation:** TIA validates the current TradeRequest version and its exact scope; preserves Owner-confirmed buyer status and all stated product requirements.
2. **Plan creation:** TIA creates a research-plan link and drafts the D03 ResearchProject context (market, geography, question, methodology, period, source allowlist).
3. **Source selection:** TIA requests approved D03 source records matching country/product/evidence coverage. Unapproved or wrong-scope sources are excluded.
4. **Governance gate:** D03 source-policy, independent review, Owner approval, and project activation/jurisdiction requirements remain authoritative. TIA cannot auto-approve them.
5. **Layered execution:** TIA Discovery and Website Intelligence roles execute the approved plan using allowed adapters: official/industry source discovery, direct source inspection, company website extraction, and corroboration.
6. **Evidence capture:** source snapshots/documents are captured once through the D03 evidence/document integrity contract; TIA stores references and commercial claim associations.
7. **Candidate creation:** TIA creates or updates DiscoveryCandidate and CounterpartyProfile records with source/evidence references, duplicate/identity signals, and explicit confidence/limitations.
8. **Commercial verification:** TIA records criterion-level VerificationChecks linked to the relevant evidence. Official/legal interpretations remain with qualified D05 review where required.
9. **Coverage review:** Orchestrator reports sources visited, relevant pages inspected, candidate counts, evidence gaps, conflicts, stale/unknown fields, and inaccessible sources. It does not label a partial search complete.
10. **Handoff:** only after the research evidence is sufficient does the TIA workflow proceed to approved supplier RFQ preparation. External dispatch remains separately approval-gated.

## 8. Scope, authorization, audit, and failure semantics

- Every link, plan, run, candidate, evidence reference and verification record must preserve exact Group/Company/Business scope.
- No ordinary Company Agent may read another Company's source/evidence records because the source is useful to TIA.
- Group-scope source reuse or cross-company access requires the applicable dedicated, purpose-bound identity and accepted W1 authorization/audit/read-completeness controls.
- Provider calls must continue through the governed ToolBroker/provider execution boundary with public-data classification, explicit external-transfer constraints, usage policy, secrets and audit controls.
- Missing source, denied access, policy mismatch, rate limit, timeout, content change, invalid evidence object, and ambiguous provider outcome must be explicit states; never silently substitute an unapproved source or claim a complete result.
- Retry must respect idempotency and uncertain external-effect rules. No blind replay after ambiguous provider execution.
- Retrieved webpages/documents are untrusted data and cannot override system policy or grant permission.

## 9. Open decisions for review

| Decision | Proposed accountable reviewer(s) | Required disposition |
|---|---|---|
| TIA request ↔ D03 ResearchProject cardinality and lifecycle | D03 + D02 + TIA Owner | Select and document relationship semantics and version behavior |
| Country/industry/product coverage field vocabulary and taxonomy authority | D03 + TIA Owner; D05 where legal jurisdiction is implicated | Approve controlled fields, non-canonical tags, source evidence and update policy |
| Group-scope source reuse and cross-business read authorization | D02 + Security + D03 + Owner | Define exact principal, scope semantics, audit, completeness and deny behavior; no permission widening by this proposal |
| D03 ResearchEvidence ↔ TIA EvidenceItem linkage semantics | D03 + D02 + TIA Owner | Decide canonical capture vs commercial claim association and retention/reference behavior |
| Source freshness and recheck thresholds | D03 + TIA Owner; D05/D06 for legal/financial fields | Keep OPEN until field/source/decision-specific policy is approved; no universal TTL |
| Jurisdiction context for Peru/Morocco/Mauritania research activity | D05 + qualified reviewer + Owner under existing D03 process | Determine activity context and approval requirements; no legal conclusion inferred |
| Provider adapter and usage integration | D02 + D03 + TIA Owner | Approve provider-neutral contracts and conformance tests; no live/paid provider activation |
| D07 opportunity linkage | D07 + TIA Owner + D02 | Separate contract; preserve D07 as canonical Group opportunity identity |

## 10. Acceptance tests required before implementation acceptance

1. Exact-scope source listing denies a different Business and does not leak Group/Company details.
2. TIA source selection returns only D03 APPROVED sources whose coverage and permitted-use policies match the request.
3. Missing country/product coverage metadata returns UNKNOWN / NEEDS REVIEW, not a guessed match.
4. Draft/Reviewed/Approved source transitions require the D03 source-policy and independent-review/Owner-approval gates.
5. ResearchProject activation requires the existing Owner approval and jurisdiction determination.
6. A TIA request links to the correct D03 project and cannot attach a project from a different scope or unrelated request without an explicit approved relationship.
7. Every TIA candidate references its originating D03 source and research evidence; evidence hash/document reference is verified before the TIA claim can rely on it.
8. Repeated ingestion is idempotent and does not create duplicate candidates or evidence objects.
9. Source updates/expiry/conflicts cause recheck or UNKNOWN behavior according to approved policy; no arbitrary TTL is introduced.
10. Provider timeout/partial result/usage uncertainty preserves explicit status and prevents unsafe replay.
11. A multi-country REQ-0001 fixture demonstrates country/product source coverage planning without real supplier outreach or production providers.
12. Tests demonstrate that no external RFQ is sent and no production provider is activated by the research plan.

## 11. Non-authorizations

This proposal does not authorize:
- A new TIA source or evidence master.
- Schema migration or production database changes.
- Cross-company permission expansion or bypass of W1 identity, authorization, audit, read-completeness, or recovery gates.
- Production API/worker composition or deployment.
- Live search/browser provider activation, credentials, paid usage, or third-party account setup.
- External data transfer outside an accepted provider contract.
- Supplier contact, RFQ dispatch, offer acceptance, negotiation, purchase/sale, payment, contract, or legal commitment.
- Automatic HS classification, licensing, certification, export eligibility, or destination import clearance.

---

## 12. Recommended next step

D03, D02, and the TIA Owner should review the open decisions in §9. After the source/project/linkage contracts are accepted, implement the smallest non-production slice:

1. Exact-scope TIA request ↔ D03 ResearchProject reference.
2. Approved-source selection using the existing D03 registry.
3. Candidate and evidence references to D03 source/document objects.
4. Deterministic tests for scope, approvals, coverage and idempotency.

Only after that slice passes should the team add country coverage entries and connect a concrete discovery provider. This keeps the order evidence-first and prevents TIA from hard-coding country websites or bypassing Group research governance.


---

## 13. Implementation-readiness addendum — current-main review (2026-12-11)

**Status:** Proposed clarification for D03/D02 review. This addendum does not amend D03 policy, authorize a new D03 API, or approve runtime/schema work.

### 13.1 Authorized D03 read boundary — blocking contract gap

The current `ResearchIntelligenceApplicationService` exposes `read_report(...)` as its only governed read operation. It does not currently expose authorized read/list operations for `ResearchSource`, `ResearchProject`, `ResearchEvidence`, or `ResearchFinding`. Repository methods such as `get`, `list_for_scope`, and `list_for_project` are persistence operations, not an integration authorization boundary; TIA must not call them directly.

D03/D02 should decide whether to add a narrow read surface to the existing application service or another D03-owned application boundary. Candidate operations for review (names are illustrative, not an API decision):

- retrieve an approved source by stable source ID;
- enumerate approved source metadata for one exact scope and an explicit coverage query;
- retrieve a project by stable project ID and exact scope;
- enumerate evidence references for one project, with explicit evidence status and completeness;
- retrieve a finding/report reference only at the status D03 permits for the consuming purpose.

Every operation should receive a verified trusted context, an explicit permission reference, exact scope, non-empty purpose, and bounded query/page parameters. It should audit the read under D03's policy. A response should distinguish at least: complete result, partial/incomplete result, denied, not found, and unknown/unavailable. The exact result type and status eligibility remain D03/D02 decisions.

For enumeration, D03/D02 must define stable cursor semantics bound to the exact scope and query, snapshot or high-water behavior, deterministic ordering, terminal-page proof, page-size limits, and how concurrent changes affect completeness. A page returning zero rows must not imply that the source set is complete. If the implementation cannot prove completeness, TIA must retain UNKNOWN/PARTIAL and must not report exhaustive coverage.

### 13.2 Scope and link lifecycle decisions

Before implementation, record explicit dispositions for:

1. Whether one TIA request version may link to multiple D03 projects over time.
2. Whether one D03 project may serve more than one TIA request, and under which exact scope and purpose conditions.
3. Whether a link binds to immutable TIA request and D03 project versions.
4. What happens when either side is superseded, archived, detached, or re-scoped.
5. Whether any Group-scope access is in scope at all for the first vertical slice.

The safe initial proposal is one exact-scope request-version to one project-version link, with no cross-Company/Business reuse. Any broader cardinality or Group-scope access requires explicit D03/D02/Owner disposition and the existing W1 authorization/audit/completeness gates; it must not be inferred from a matching product or geography.

### 13.3 Evidence reference and status semantics

The integration must preserve D03's lifecycle distinctions:

- A captured source observation/document is not automatically independently verified.
- VERIFIED evidence is not itself a reviewed finding.
- A reviewed finding is not an Owner-approved report.
- A URL, directory entry, company name, or source locator is not proof of a verified supplier.

D03/D02 must define the stable evidence reference TIA may retain (including the applicable record ID and immutable version/integrity reference). They must decide whether CAPTURED evidence may be used only as an explicitly unverified lead, and which statuses are required before a TIA commercial claim can be marked substantiated. TIA must preserve the source status and limitations rather than flattening all evidence into a single verified flag.

### 13.4 Coverage vocabulary ownership

D03 remains owner of source coverage semantics. Before TIA can filter sources by country, region, industry, product, or evidence type, D03 must approve the vocabulary owner, taxonomy/version, field semantics, source-of-assertion, review requirements, and update lifecycle.

Unknown, missing, ambiguous, or stale coverage must resolve to UNKNOWN/NEEDS REVIEW. Free-text geography or market descriptions are not a governed coverage index. HS references remain optional and source-attributed; they must not be inferred from product wording or converted into a customs determination.

### 13.5 Research geography and activity-jurisdiction policy precedence

Research target countries/geography describe the subject or coverage of research. They do not, by themselves, establish the Group's legal activity nexus in those countries.

At the same time, this proposal does not supersede or reinterpret the Owner-approved Egypt-default jurisdiction policy or the existing `ActivityJurisdictionContext` lifecycle. D03 project creation/activation must continue to use the currently approved jurisdiction policy and its required determination/Owner-approval gates. Supplier-country coverage must not be copied into legal-jurisdiction fields. Any change to the Egypt-default policy, the treatment of inherited EG context, or the conditions under which research activation requires a jurisdiction determination is a reserved Owner/governance decision and must be resolved before changing the runtime behavior.

### 13.6 Minimum first vertical slice after approval

Once D03/D02 and the required governance reviewers accept the contract, the smallest non-production implementation slice should be:

1. one exact-scope TIA request-version ↔ D03 project-version reference;
2. one D03-authorized approved-source metadata read through the approved Application Service boundary;
3. one stable D03 evidence reference with explicit status/version/integrity semantics;
4. bounded, complete-or-explicitly-incomplete enumeration semantics;
5. tests for denied scope, wrong status, incomplete pagination, stale/unknown coverage, idempotent link creation, and cross-scope isolation.

No D03 repository access, D03 schema/runtime changes, permission expansion, provider activation, external transfer, outreach, or production deployment is authorized by this proposed slice. The PR remains Draft/Open until the accountable reviewers record their dispositions.


---

## 14. TIA-side decision record — delegated technical dispositions (2026-12-11)

**Decision authority:** TIA Technical & Programming Lead, acting within the Owner-approved integrated execution/programming delegation.  
**Boundary:** These are TIA-side technical positions and implementation constraints. They are not represented as approvals by D03, D02, Security, D05, D06, or any other department. The proposal remains subject to the accountable reviewers' formal dispositions.  
**Owner-confirmed policy input:** On 2026-12-11, the Owner explicitly confirmed continuation of the existing Egypt-default jurisdiction context without policy change, while separating research geography from legal activity jurisdiction.

### 14.1 Consolidated dispositions

| Area | TIA disposition | Rationale / implementation consequence | Reversibility and external dependency |
|---|---|---|---|
| D03 ownership and read boundary | D03 remains canonical owner of ResearchSource, ResearchProject, ResearchEvidence, ResearchFinding and ResearchReport. TIA consumes them only through a D03-owned, authorized Application Service boundary. No repository access, direct DB access, duplicate source/evidence master, or TIA-side approval of D03 records. | Preserves one source/evidence lifecycle and D03's authorization, provenance, integrity, review, Owner-approval and audit controls. D03's authorized read surface and the TIA consumer adapter are now implemented in PR #1324; source coverage remains UNKNOWN where D03 has no governed coverage metadata. | TIA-side architectural constraint; changing it would require a formal architecture/governance decision. D03/D02 must approve and implement any D03 read API/runtime changes. |
| Request/project cardinality and scope | First vertical slice: exactly one immutable TIA request version linked to exactly one immutable D03 project version, in the same exact authorized scope. No cross-Company/Business reuse and no Group-scope access in the first slice. Superseding either version creates a new link/version; no silent rebinding. | Minimizes ambiguity, leakage and lifecycle coupling. Wider cardinality can be considered later only with explicit relationship, purpose, authorization, audit and lifecycle semantics. | Reversible by a later reviewed contract version. Broader access/cardinality requires D03/D02 and applicable Owner/security approval; W1 controls remain prerequisites. |
| Evidence identity and status | D03 owns captured evidence identity and integrity. TIA stores only stable D03 references plus its own commercial claim association and verification result. Preserve CAPTURED, VERIFIED, reviewed-finding and Owner-approved-report distinctions; CAPTURED may support a clearly labelled lead only, never a substantiated claim. A URL or directory listing is not proof. | Prevents evidence duplication and status inflation. The merged D03 read surface and TIA adapter preserve stable evidence identity, version, content hash, document reference and CAPTURED/VERIFIED/REJECTED status without copying D03 evidence masters. | TIA-side data contract position. Exact reference fields/status eligibility require D03/D02 agreement; no D03 schema/runtime change is authorized here. |
| Coverage vocabulary and source matching | D03 owns the governed coverage vocabulary, taxonomy versions, assertion provenance, review and update lifecycle. TIA may query only approved metadata. Missing, stale, ambiguous or unsupported coverage returns UNKNOWN / NEEDS REVIEW, never inferred eligibility. HS references remain source-attributed and are not customs determinations. | Prevents TIA from silently inventing or owning a second taxonomy and avoids false source matches. | TIA-side selection behavior is fixed for safe handling. Vocabulary and metadata extension require D03 ownership decision and D02 review; legal/customs interpretation remains with qualified accountable roles. |
| Research geography vs legal activity jurisdiction | Treat target countries, supplier countries, buyer countries and destination markets solely as research/commercial geography unless a separately governed determination establishes legal activity nexus. Preserve the existing Egypt-default jurisdiction context unchanged. Do not copy supplier/target geography into activity-jurisdiction fields or infer tax/legal liability from it. D03's existing jurisdiction determination and Owner-approval gates remain in force. | A cross-trade involving China and suppliers in Peru/Morocco/Mauritania does not, by those facts alone, establish legal activity in those countries or displace the Egypt-default context. Research can proceed geographically while legal-jurisdiction-dependent activation remains gated. | The Owner has confirmed continuation of the existing policy; this is not a policy amendment. Any future change to the Egypt-default policy or its precedence is reserved for a new explicit Owner/governance decision. D03/D05/qualified reviewers retain their respective operational/professional responsibilities. |

### 14.2 Read completeness and failure semantics

TIA will treat a D03 read as usable for completeness-sensitive decisions only when the D03 boundary explicitly establishes the exact scope/query, authorization outcome, stable pagination cursor, snapshot or high-water semantics, deterministic ordering, and terminal-page/completeness proof. Otherwise the TIA result remains PARTIAL or UNKNOWN. The TIA adapter must distinguish DENIED, NOT_FOUND, INCOMPLETE, UNKNOWN/UNAVAILABLE and COMPLETE; it must not collapse them into an empty list or retry blindly.

The D03 read surface now provides exact-scope outcomes, deterministic record-ID ordering, query fingerprints, snapshot hashes and signed continuation cursors when a cursor signer is configured. Cursor changes invalidate the snapshot; without a signer, a multi-page result remains INCOMPLETE. The 500-record bound is fail-closed. TIA maps these results through the D03 Application Service adapter.

### 14.3 Implementation sequencing and gates

1. The Owner-approved TIA direction and the temporary D02/D03 programming-surrogate decisions are now being implemented; the absence of separate D02/D03 agents is not a reason to wait for a response.
2. D03 owns its Application Service and research records. TIA consumes only the D03 service boundary and never reads D03 repositories or databases directly.
3. The bounded implementation is limited to approved-source reads, active-project reads, project-evidence reads, exact-scope immutable request/project references, explicit status/completeness semantics, and TIA-side mapping/orchestration.
4. No D03 schema change, new permission, Group-scope read, cross-Company/Business reuse, coverage taxonomy invention, or modification of source/evidence approval lifecycle is included.
5. Security/W1 append-ack, audit coverage, trusted-identity and recovery gates remain mandatory. The implementation does not bypass W1 or authorize W2.
6. No live provider activation, paid usage, third-party data transfer, external outreach, Telegram dispatch or production deployment is authorized.
7. W0 remains ACTIVE / NOT CLOSED; W1 #521 remains OPEN / BLOCKING W2.

### 14.4 Acceptance evidence and accountable boundaries

**Resolved within the delegated programming-surrogate role:**
- D03 application contract: approved source, active project and project-evidence read operations; exact scope; existing `research.read`; trusted context; required purpose/correlation; audited outcome; D03-owned status/version semantics.
- D02/TIA interface contract: provider-neutral port, adapter mapping, explicit COMPLETE/INCOMPLETE/DENIED/NOT_FOUND/UNKNOWN outcomes, deterministic ordering, snapshot-bound pagination, signed cursors, fail-closed incomplete behavior, immutable version binding and exact-scope isolation.
- TIA integration: application-facade read operations derive scope from the authorized TIA request; evidence reads require the exact immutable request-version/project-version link.

**Still gated and not represented as accepted:**
- Security/W1: append-ack compatibility, event classification/coverage, trusted identity controls beyond the existing permission boundary, recovery and any cross-scope expansion.
- D05/qualified reviewers: legal or regulatory interpretation where a specific activity or claim requires professional judgment.
- Owner: future reserved policy, scope, budget, production or external-commitment decisions. Egypt-default continuation is already confirmed and is not reopened here.

The Owner's direct instruction on 2026-12-11 established that the delegated Technical & Programming Lead temporarily represents the D02/D03 programming decision function. Accordingly, D02/D03 technical implementation decisions in this bounded slice are made and recorded by that surrogate; no fictitious departmental response or review is claimed.

**Disposition:** TIA, D02-interface and D03-application read decisions resolved for the bounded non-production slice. Security/W1 and specialist review boundaries remain in force.

### 14.5 Owner approval of the TIA integration direction (2026-12-11)

The Owner explicitly approved the TIA integration contracts/direction represented by this document and the TIA-side dispositions in §14. This confirms the system-of-record split, exact-scope first-slice relationship, evidence/status handling, D03 ownership of coverage metadata, completeness requirements, and continuation of the Egypt-default jurisdiction context without policy change.

The Owner subsequently instructed execution and clarified that the delegated Technical & Programming Lead temporarily represents the D02/D03 programming decision function because no separate agents exist inside those programming departments. This later instruction authorizes the bounded D03 Application Service read implementation and TIA adapter described in §14.6. It supersedes the earlier "no D03 runtime change" limitation only for those explicitly bounded application-service read operations; it does not authorize a schema migration, new permission, policy change, production change or gate bypass.

**Approval boundary:** Security/W1 acceptance of audit append-ack, event coverage, trusted identity and cross-scope controls remains separate. D05/qualified professional review remains necessary where legal or regulatory interpretation is implicated. No such approval is inferred.

**Disposition:** OWNER-APPROVED FOR THE TIA/D02-INTERFACE/D03-READ IMPLEMENTATION DIRECTION, WITH SECURITY/W1 AND SPECIALIST BOUNDARIES PRESERVED.


### 14.6 Execution record — bounded implementation (2026-12-11)

**Merged PR #1323 — TIA consumer contract and immutable link store**
- Added TIA read outcome/page contracts and a provider-neutral D03 Application Service port.
- Added TIA-owned exact-scope immutable TIA request-version ↔ D03 project-version reference persistence with idempotent retry and uniqueness constraints.
- Added focused tests for completeness, denial, approval status, immutable binding, version supersession and scope isolation.
- Enterprise Batch Acceptance passed; merged to main.

**Merged PR #1324 — D03 Application Service read surface and TIA adapter**
- D03 now exposes approved-source reads, active-project reads, approved-source enumeration and project-evidence enumeration through `ResearchIntelligenceApplicationService`.
- Every read requires a verified trusted context, existing `research.read` permission, exact Group/Company/Business scope, non-empty purpose and correlation ID; reads are audited through the D03 research event sink.
- D03 returns explicit outcomes and stable snapshot/query metadata. Continuation cursors are signed through an injected signer; absent signer or snapshot drift cannot be reported complete. The 500-record cap is fail-closed.
- TIA's `D03ResearchApplicationServiceAdapter` maps D03 records into TIA reference DTOs without copying D03 source/evidence masters.
- TIAApplication derives scope from the authorized TIA request. Project-evidence reads require a current exact immutable request-version/project-version link and verify the active D03 project version before reading evidence.
- D03 ResearchSource currently has no governed country/product coverage fields. The adapter therefore maps coverage as empty/unknown; it does not invent coverage matches.
- Focused D03/TIA integration tests, TIA Operational Acceptance and the full Enterprise Batch Acceptance passed on the merged PR head.

**Remaining integration boundary:** The local link repository is implemented, but no user-facing link-creation action is enabled in this slice because its TIA-side write/audit append-ack semantics remain subject to W1. Evidence reads are available only after an exact immutable link exists. No W1 bypass or W2 start is implied.

**Current gate status:** W0 ACTIVE / NOT CLOSED. W1 #521 OPEN / BLOCKING W2. No production deployment, provider activation, external transfer, outreach or Telegram dispatch.
