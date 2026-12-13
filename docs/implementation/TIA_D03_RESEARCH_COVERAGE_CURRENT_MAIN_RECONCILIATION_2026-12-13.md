# TIA / D03 research coverage — current-main reconciliation and delegated design disposition

**Date:** 2026-12-13  
**Parent:** Issue #1313; commercial-domain workstream #1053  
**Authority:** Owner-approved parallel delivery charter DEC-PROGRAM-001 and interim D03/D02 decision-surrogate delegation  
**Status:** ACCEPTED FOR BOUNDED DESIGN / TEST PLANNING; source-coverage schema and runtime changes remain gated by the required contract review and W1 controls  
**Baseline:** `main` at `b54b7e75c156eda8642d1cb6e980479eaa197cc7`

## 1. Purpose

Reconcile Issue #1313 and the 10–11 December TIA–D03 proposal against current merged source. The issue's original statement that no TradeRequest-to-ResearchProject link exists is stale: the immutable TIA-owned project-version link, its SQLite/PostgreSQL repository adapters, the D03 read adapter and a non-persistent research coverage planner are now present. The remaining work is source-coverage metadata and governed source selection, link creation/runtime activation, and an end-to-end resumable research run—not rebuilding the integration from zero.

This record does not authorize live search/browser providers, paid use, source activation, supplier outreach, production integration, permission changes, or any W0/W1/W7 gate waiver.

## 2. Current-main facts

### 2.1 D03 remains the sole source and research system of record

`src/group_operating_systems/research/models.py` contains D03-owned `ResearchSource`, `ResearchProject`, `ResearchEvidence`, `ResearchFinding` and `ResearchReport` records. The source model includes source identity/type, trust tier, locator, permitted use, terms/license/access/robots references, retrieval mode, rate limit, independent review, Owner approval and version. The project owns its source allowlist and activity-jurisdiction context. Evidence owns source/project references, document reference, content hash, source version, retrieval/publication timestamps and independent-verification state.

The D03 `ResearchIntelligenceApplicationService` enforces trusted context, exact-scope permission, approved-source/project lifecycle, independent review, Owner approval, evidence/document integrity and audited reads. TIA must continue to call the D03 application-service boundary; it must not read D03 repositories or tables directly.

### 2.2 TIA-to-D03 project-version link already exists

Current files:
- `src/tia/research_integration/link_models.py`
- `src/tia/research_integration/link_repository_port.py`
- `src/tia/research_integration/link_repository.py`
- `src/tia/research_integration/postgres_link_repository.py`
- `src/tia/research_integration/link_codec.py`

The immutable link binds `request_id + request_version` to `project_id + project_version` and exact Group/Company/Business scope. Both repository adapters enforce one link per exact TIA request version and one TIA request version per exact D03 project version within that scope. A different binding raises a conflict; no silent reassignment or overwrite is permitted.

The link is TIA-owned reference metadata only. It does not copy or own the D03 project, source, evidence or report.

### 2.3 Read-only integration exists; link creation remains gated

`src/tia/research_integration/d03_adapter.py` maps D03 application-service responses to immutable TIA read DTOs. `src/tia/application.py` exposes approved-source listing, active-project reads and evidence reads. Evidence reads require an exact immutable request-version/project-version link and revalidate the active D03 project version before returning evidence.

No user-facing link-creation operation is exposed in the inspected TIA application path. The integration record states that link creation remains withheld because the TIA-side write/audit append-ack semantics are subject to W1. This is intentional and must not be bypassed.

### 2.4 Planner exists, but it does not select sources

`src/tia/research_integration/planner.py` builds an immutable, in-memory draft from explicit `TradeRequest` fields. It preserves the distinct roles target market, supplier, origin, buyer, destination and transit. Each requirement uses the explicit product name and one explicit country selector. Coverage remains UNKNOWN and no source IDs are selected. It does not persist, execute research, infer jurisdiction or call an external provider.

### 2.5 Coverage metadata is the actual model gap

`ResearchSource` has no governed country, region, industry, product or HS-code coverage fields. The D03 read service therefore lists approved sources without claiming that they match a country/product selector; the TIA adapter currently maps `coverage={}`. Missing coverage must remain UNKNOWN / NEEDS REVIEW, never be treated as a match.

The existing TIA–D03 contract proposal and `D03_AUTHORIZED_RESEARCH_READS_2026-12-11.md` already state this limitation. The present record reconciles current implementation and chooses the next bounded design, rather than replacing those contracts.

## 3. Delegated design decisions

### D03-1 — Keep coverage assertions inside D03 ownership

Additive coverage metadata, if implemented, belongs to the existing D03 `ResearchSource` version and its lifecycle. It must not create a TIA SourceRegistry, a second source master, a separate evidence master, or a free-form prompt URL catalogue.

Preferred design for the next reviewed increment: a versioned set of source-coverage assertions subordinate to one exact `source_id + source_version`. A coverage assertion is descriptive metadata backed by D03 evidence/review; it is not proof of legal authorization, supplier qualification, certification validity, or transaction eligibility.

### D03-2 — Minimum coverage assertion shape

The contract proposal should define, without inventing a new taxonomy authority:
- geography dimension and explicit country/region references; retain the source's original geographic wording and use a canonical identifier only when an approved reference is available;
- industry/product references, with controlled identifiers only when an approved Group taxonomy exists; otherwise preserve a labelled claim and keep automated matching UNKNOWN;
- evidence/service coverage categories (for example: company/factory registers, exporters, trade statistics, permits/licences, certifications, ports/logistics, contacts), describing what the source can provide rather than what it legally proves;
- coverage period/freshness, last checked time, known access/completeness limitations, permitted retrieval mode and rate constraints;
- source/version linkage, supporting D03 evidence references, reviewer identity/time and approval state.

HS-code coverage is usable only when the relevant classification is already established by authoritative evidence and qualified review. The research planner must never infer or assign an HS code from a product name.

### D03-3 — Matching semantics must fail closed

The source-selection read contract should distinguish at least MATCH, PARTIAL, NO_MATCH and UNKNOWN. Only approved source versions with approved coverage assertions and exact scope may be returned as matches. Missing, stale, unreviewed, inaccessible, conflicting or taxonomy-unresolved coverage remains UNKNOWN/PARTIAL and must be shown as a gap. A source's presence in D03's approved registry does not prove that it covers a requested country/product.

Selection must preserve each commercial geography role independently. Country of supplier, origin, buyer, destination, transit and target market are not interchangeable. Source coverage is not the `ActivityJurisdictionContext`; it must not infer where TIA activity occurs or change legal jurisdiction.

### D03-4 — Preserve the existing project lifecycle

The D03 `ResearchProject` source allowlist remains authoritative. TIA may prepare a draft coverage plan, but only D03 may create/review/approve/activate the project and its source allowlist under existing authorization, independent-review, jurisdiction and Owner-approval controls. Evidence capture, verification, findings and reports continue through D03.

### D02-1 — Keep link and run state separate

The existing immutable project-version link is the cross-system reference. A future TIA-owned research-run record may track execution stage, attempt/idempotency identity, task references, source IDs, candidate/evidence references, coverage gaps and resume state. It must not become a second D03 project, source or evidence record. Link creation and any persistent run-state write remain gated by W1 typed append/acknowledgement, exact scope, audit and recovery contracts.

### D05/D06 boundary

This bounded design records source subject-matter coverage only. It does not determine export/import eligibility, licence validity, sanctions status, tax/customs treatment, price, freight, insurance or financial suitability. Those conclusions remain in the relevant governed Legal/Finance workflows and require their own evidence and qualified review. No D05 or D06 approval is claimed by this record.

## 4. Pilot coverage and acceptance plan

The first source-coverage plan must address Peru, Morocco and Mauritania for REQ-0001. This is a coverage objective, not a claim that any source is already validated or approved.

Before a source can be selected for a pilot query, D03 must establish and review:
- source identity, operator/authority and canonical locator;
- exact country/region, sector/product and evidence categories it covers;
- what each source can and cannot prove;
- source publication/update cadence, last successful access and freshness limits;
- permitted retrieval mode, terms/license/robots/access policy and rate limits;
- independent source review and required Owner approval;
- supporting evidence and metadata version.

The integrated acceptance suite should cover:
1. Exact Group/Company/Business scope isolation for source reads and project links.
2. One-to-one immutable request-version/project-version binding, duplicate idempotency and conflicting rebind rejection.
3. Country/product/industry/evidence-type matching only against approved D03 coverage assertions.
4. Unknown country or product taxonomy, absent coverage, stale metadata, inaccessible source and source-version drift.
5. Distinct target/supplier/origin/buyer/destination/transit roles, including cross-trade where supplier country differs from origin and destination.
6. Approved-source-only selection and unchanged D03 project allowlist/activation gates.
7. Candidate/evidence provenance back to exact D03 source, project and evidence versions.
8. No promotion from directory lead to independently verified supplier.
9. No HS-code inference, licensing/certification conclusion, legal eligibility, or invented market/price facts.
10. Resume after new evidence or source metadata without rebuilding the full research plan.

## 5. Execution sequence

| Batch | Deliverable | Gate |
|---|---|---|
| A — Current-main reconciliation | This record plus correction of Issue #1313's stale "no link exists" description | Documentation-only; no runtime claim |
| B — D03 coverage contract | Versioned coverage assertion value model, controlled matching outcomes and D03 read-port extension proposal | D03/D02 internal review; D05 only for legal interpretation; no schema write yet |
| C — D03 implementation | Additive source-version coverage persistence and exact-scope approved-coverage query, reusing the existing D03 repository/migration framework | Only after Batch B contract review; SQLite/reference tests first; no production migration |
| D — TIA planner integration | Match explicit request selectors to D03-approved coverage and report match/partial/unknown gaps | Non-production only; no external provider execution |
| E — Link/run integration | Enable exact project-version link creation and resumable research-run state | Only after W1 write/audit/ack/recovery controls permit; no W1 bypass |
| F — Integrated acceptance | Cross-trade pilot, source policy, provenance, stale/inaccessible source, scope isolation and resume tests | Exact-head package CI; no production or outreach authorization |

## 6. Explicit non-authorization

This record does not authorize:
- a D03 source/evidence master outside the existing Group Research system;
- a new product or country taxonomy master without its own approved owner;
- any schema migration, runtime write, production database change or link-creation action;
- live search/browser provider registration, paid usage, external data transfer or credentials;
- supplier outreach, RFQ dispatch, external commercial communication or production deployment;
- legal, customs, licensing, certification or tax conclusions;
- W1/W7 acceptance or TIA production integration.

**Disposition:** D03/D02 interim internal design direction accepted for the bounded contract and test-planning work above. This is not an independent D05/D06 review, Owner production approval, or evidence that the pilot source set exists.


## Live execution checkpoint — TIA D03 Batch-D1 — 13 December 2026

PR #1475 merged to main as `acb171a517a5ffbb29056c9152d31b213f6136f1`; exact tested PR head was `2e7e5ceb29d8b00e258721430020e2fa250a38f2`.

The accepted D03 Batch-D0 descriptive coverage reader is now exposed through `TIAApplication.assess_d03_research_coverage_as`. The facade first reads the exact TIA TradeRequest under the existing `tia.request.read` boundary, checks the request Scope against the authoritative Foundation Business tuple, derives the deterministic geography/product plan, then delegates only to the D03 application-service read port. D03 retains its independent `research.read` authorization and typed audit receipt. The result remains immutable/in-memory, descriptive and UNKNOWN; no source IDs are selected and no TIA research plan/result is persisted. The assessment API is exported from `tia.research_integration`.

Exact-head validation:
- TIA D03 Research Integration Contract Tests — **60 passed**.
- TIA Operational Acceptance — **42 passed**.
- Final Enterprise Batch — **1,054 tests passed**.
- TIA PostgreSQL persistence conformance — **481 passed**.
- W1 D05 AST Audit Producer Census — succeeded; artifact uploaded.
- Project Activity Ledger — succeeded.

No API route, D03 write, taxonomy/freshness authority, MATCH/PARTIAL/NO_MATCH inference, source selection, project link, TIA persistence, external provider, paid use, outreach, schema migration, production integration or deployment was added. The current slice is application-facade integration only; a separately bounded API/UI slice may follow after review.

Phase gates unchanged: W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2 BLOCKED / NOT ACCEPTED. All 11 EC-02 D05 rows remain UNKNOWN / NOT_PROVABLE. Continue parallel non-production TIA work and source-to-sink W1 evidence only within approved contracts; Owner-reserved independent failure-domain and trusted system identity decisions remain unselected.


## Live execution checkpoint — TIA D03 Batch-D2 API — 13 December 2026

PR #1476 merged to main as `0febd9431f77cae62c91754a2c88294cfb0dfd12`; exact tested PR head was `cb24bc04a3d8290a072147be4641c9b353daf08d`.

Added authenticated `GET /api/v1/tia/requests/{request_id}/research-coverage?business_id=...` over the Batch-D1 TIA application facade. The response preserves exact request version and Group/Company/Business Scope, distinct geography roles (supplier, buyer, destination, origin, transit and target market), approved source-version references, raw assertion claim labels, evidence references, freshness labels and limitations. It explicitly reports UNKNOWN, blockers and an empty selected-source list. If D03 is unavailable or the exact-scope integration check fails, the endpoint returns a generic fail-closed 503 without exposing partial assertions.

Exact-head validation:
- TIA Operational Acceptance — **44 passed** (including authenticated coverage endpoint, descriptive UNKNOWN response, and D03-unavailable 503 behavior).
- Final Enterprise Batch — **1,054 passed**.
- W1 D05 AST Audit Producer Census — succeeded.
- Project Activity Ledger — succeeded.

This is an API capability in the opt-in TIA application composition, not evidence of production API deployment or live D03 production integration. No D03 write, taxonomy/freshness authority, MATCH/PARTIAL/NO_MATCH inference, source selection, TIA persistence, external provider, paid use, outreach, migration, production activation or deployment was added.

Phase gates unchanged: W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2 BLOCKED / NOT ACCEPTED. All 11 EC-02 D05 rows remain UNKNOWN / NOT_PROVABLE. Continue bounded TIA work and W1 evidence closure in parallel; Owner-reserved failure-domain and trusted system identity gates remain unresolved.


## Live execution checkpoint — TIA D03 Batch-D3 Owner Dashboard — 13 December 2026

PR #1480 merged to main as `675e97d8fccb988c875ee25683de2c03eee70964`; exact tested PR head was `ad185995e3fc4c3227b9167a24f31e77ad2491ff`.

Added a read-only TIA research-coverage view to the React/TypeScript Owner Dashboard. The page accepts an exact Trade Request ID and Business ID and calls the authenticated same-origin `GET /api/v1/tia/requests/{request_id}/research-coverage?business_id=...` endpoint. It displays request version, exact Group/Company/Business scope, geography/product requirements, source-version-bound approved D03 assertions, evidence references, freshness labels, limitations and blocking gaps. It preserves UNKNOWN, explicitly shows no source selection, and does not infer NO_MATCH from absent assertions. The UI handles 401/403/404/503 without exposing partial coverage on a failed D03 read.

Exact-head checks all succeeded:
- Owner Dashboard Web Build — run #49154353616.
- Owner Dashboard Playwright E2E — run #49154353513.
- Final Enterprise Batch Acceptance Tests — run #49154353839.
- Project Activity Ledger — run #49154353593.

This is a UI/client increment only. It does not add backend routes, change Foundation permissions, create TIA/D03 records, select sources, activate providers, use paid services, send outreach, change schemas, deploy or establish production composition. The existing TIA API remains opt-in and non-production.

Phase gates unchanged: W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2 BLOCKED / NOT ACCEPTED. The 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; D02 R8, durable denial-gap visibility, trusted system identity and Owner-approved independent failure-domain topology remain open.
