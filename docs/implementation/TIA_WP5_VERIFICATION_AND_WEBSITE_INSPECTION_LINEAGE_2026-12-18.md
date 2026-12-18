# TIA WP-5 — Verification and Website Inspection Lineage
**Date:** 2026-12-18  
**Review basis:** repository `main` at `3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6`  
**Scope:** bounded source, persistence, application-facade, HTTP-route, migration and test inspection. Documentation only.

## 1. Executive result

The current TIA implementation has two distinct layers:

1. **Website inspection** retrieves a public HTML page through a bounded, pinned-IP HTTP fetcher, extracts observations, and persists each observation as an ordinary `EvidenceItem` associated with a counterparty.
2. **Counterparty verification** records a human-reviewed, criterion-level outcome against evidence for the same counterparty, claim key and Business scope.

Neither layer establishes a company-wide VERIFIED status, legal eligibility, current operating capacity, physical stock, ownership/control, regulatory compliance or contractual authority. Website content remains a sourced statement/observation until separately assessed against the decision that relies on it.

This inventory does not close W1/#521, DB2-L/#1358, any W2–W7 acceptance, D03 provenance/jurisdiction decisions, data-classification decisions, or production gate #455.

## 2. Source inventory and hashes

| Area | Source | Blob SHA |
|---|---|---|
| Verification domain | `src/tia/verification/models.py` | `81e3f3dfe5213cb49a82a3a4384094b64060e356` |
| Verification codec | `src/tia/verification/codec.py` | `b7de4c6c1009acd4df58d7e5bd27919acf2759e4` |
| Verification service | `src/tia/verification/service.py` | `c631fd52a74094f18807db71433efe6f4aa1f050` |
| Verification repository contract | `src/tia/verification/repository.py` | `10534ec96da08b7a471bdae8a1f1a1c16a7bc0ac` |
| PostgreSQL verification adapter | `src/tia/verification/postgres_repository.py` | `10da9ec8dde161a279dec6bcf89b39c668f4edfb` |
| SQLite verification adapter | `src/tia/verification/sqlite_repository.py` | `6c31b5c375086de3e8dd81f20a1b771a527fe483` |
| Website inspection service | `src/tia/website_intelligence/inspection.py` | `97420ac2c2f3e87b593ec4dbadd26b97e4f8a614` |
| Website result models | `src/tia/website_intelligence/models.py` | `aecb52996486b87ce7a7c54714025bbb2c21e6e0` |
| Parser adapter contract | `src/tia/website_intelligence/ports.py` | `b32861ad13b317b4efffa396852bc91f608c640d` |
| Basic HTML parser | `src/tia/website_intelligence/html_parser.py` | `d5a282fb830228abf0f0ab763acc8e46689559c0` |
| Pinned HTTP fetcher | `src/tia/website_intelligence/pinned_http.py` | `fc96d356657af268bd428bb6398a8a730b3c9683` |
| Public URL policy | `src/tia/website_intelligence/url_policy.py` | `b8e029c7a08b583fee1cb31e2cfc4c8666e7f138` |
| Evidence domain | `src/tia/evidence/models.py` | `65114e1ed2a1fa13b7e0d1bcd4d4df06d3cdf810` |
| Evidence PostgreSQL adapter | `src/tia/evidence/postgres_repository.py` | `2ded6b7987502fdd054b02b119cdb17698a711ad` |
| Application facade | `src/tia/application.py` | `68d85c471f9ae22fd8ad919a4090c5cef13f9da0` |
| HTTP routes | `src/ai_group_api/tia_commercial.py` | `7dc5e282fc9fdec6e5faef7b2386b30735e4ad0e` |
| PostgreSQL composition | `src/tia/postgres_runtime.py` | `378550b6be2b34b7dce108f144608afe503ed540` |
| Verification migration | `db/migrations/tia/0011_create_tia_verification_checks.sql` | `6cf540ebc51ef3713c27322c3d49772ef4b2ac1f` |
| End-to-end reference test | `tests/test_tia_end_to_end.py` | `deb5a053251239f686768ecd0b3f96ad1f1461d2` |
| Website inspection tests | `tests/test_tia_website_intelligence.py` | `78dc85a49747af451ab5686197dd0d039de8f15e` |
| Verification tests | `tests/test_tia_verification.py` | `e22437622e7fecb54a4fe09495636f5636764e9d` |

## 3. VerificationCheck field and persistence catalogue

### 3.1 Domain fields

`VerificationCheck` is a frozen record with ten top-level fields:

| Field | Meaning evidenced by source | Validation / notes |
|---|---|---|
| `check_id` | Identifier for this review record | Required non-empty string |
| `scope` | Foundation `Scope` | Group and Business required; Company may be present |
| `counterparty_id` | Reviewed counterparty | Required non-empty string |
| `criterion_key` | Exact reviewed criterion / claim key | Required non-empty string |
| `outcome` | `VerificationOutcome` | Enum below |
| `evidence_ids` | Evidence references supporting the review | Unique non-empty strings; empty only for UNVERIFIED |
| `rationale` | Reviewer explanation | Required non-empty string |
| `reviewed_by` | Reviewer identity string | Required; application facade supplies authorized actor |
| `reviewed_at` | Review timestamp string | Required; model does not parse/normalize timestamp |

Outcomes are `CONFIRMED`, `NOT_CONFIRMED`, `INCONCLUSIVE`, `CONFLICTING`, `OUTDATED`, `REJECTED`, and `UNVERIFIED`.

### 3.2 Service invariants

`CounterpartyVerificationService.record` enforces:

- Each evidence ID must resolve within the requested Business.
- Each linked item must have the same Group, `subject_type="counterparty"`, exact counterparty ID, and exact `claim_key == criterion_key`.
- All linked evidence must have identical full `Scope` values; an optional supplied scope must match.
- CONFIRMED requires at least one SUPPORTS item.
- NOT_CONFIRMED requires at least one CONTRADICTS item.
- CONFLICTING requires both SUPPORTS and CONTRADICTS.
- UNVERIFIED carries no evidence and requires the exact counterparty scope.
- Other evidence-backed outcomes require evidence, but the service does not impose a polarity-specific rule for INCONCLUSIVE, OUTDATED or REJECTED.

The record is criterion-level. It is not a reusable capability assertion and does not mutate `CounterpartyProfile.status`.

### 3.3 Storage projection

PostgreSQL table `tia_verification_checks` stores seven relational columns:

- `check_id` primary key
- `group_id`
- `business_id`
- `counterparty_id`
- `criterion_key`
- `reviewed_at`
- `record_json`

The JSON payload carries the full record, including `scope.company_id`, outcome, evidence IDs, rationale and reviewer. The lookup index is `(business_id, counterparty_id, reviewed_at DESC, check_id)`. SQLite reference storage has the same seven-column shape. The repository contract supports add and list-for-counterparty; the list is Business-filtered and capped at 500.

The migration and repository schema do not declare relational foreign keys from verification rows to counterparties or evidence rows. Evidence existence and claim matching are service-level checks on the write path, not database-enforced referential constraints. Direct repository callers can bypass service invariants unless separately constrained by their authorized composition.

### 3.4 Application and HTTP boundary

| Operation | Facade permission | Audit action | HTTP route |
|---|---|---|---|
| Record verification | `tia.verification.record` | `tia.verification.record` | POST `/api/v1/tia/counterparties/{counterparty_id}/verifications` |
| List verification checks | `tia.counterparty.read` | `tia.verification.list` | GET same path |

The facade loads the counterparty in the requested Business and runs the service within the Foundation repository transaction. It derives `reviewed_by` from the authorized actor; the HTTP client cannot choose that identity. The HTTP layer supplies `reviewed_at` from the server clock. The list route first checks that the counterparty exists in the Business.

This is an observed code path, not proof that W1's complete authorization/audit contract has been accepted or that every deployment uses this composition.

## 4. Website inspection lineage

### 4.1 Input and retrieval boundary

The default inspection path starts from `CounterpartyProfile.website_url`. The service rejects a missing website URL and rejects legacy adapters that accept a URL and perform their own fetching. A parser adapter receives only `WebsitePageDocument(content_type, body)`; it does not receive the destination URL.

`PinnedWebsiteHTTPFetcher` currently:

- Allows HTTP(S), standard ports 80/443, and public IP destinations only.
- Rejects credentials in URLs, local hostnames and non-public/reserved/private address ranges.
- Resolves and validates DNS answers and connects to a selected validated IP rather than resolving again at socket connection.
- Repeats validation for each redirect and enforces a configured redirect limit.
- Uses a shared request deadline, bounded response bytes, HTML/XHTML content-type checks, and rejects compressed responses.
- Uses TLS hostname verification for HTTPS.

Default `WebsiteFetchLimits`: 10-second timeout, 2,000,000 response bytes, 5 redirects, depth 1. The configured decompressed limit is present in the limits model; the inspected fetch path rejects compressed responses rather than decompressing them. No recursive crawling behavior was found in this bounded path.

### 4.2 Parser output

The basic parser extracts:
- HTML meta description;
- page headings;
- published `mailto:` and `tel:` links;
- bounded visible page text;
- page title (or first heading / fallback title).

It excludes script, style, noscript, SVG and template content. Extracted facts are marked SUPPORTS by this parser, with context identifying the HTML element/text source. That polarity means the page text supports the proposition that the page contains that text; it does not independently prove the real-world claim stated by the page.

The parser explicitly does not infer manufacturer status, certifications, capacity, regulatory eligibility or product conformity.

### 4.3 Evidence persistence

For each extracted fact, `WebsiteInspectionService` creates an ordinary `EvidenceItem`:

| Evidence field | Value source |
|---|---|
| `evidence_id` | WEB-prefixed UUID, or deterministic hash when an idempotency namespace is supplied |
| `scope` | Counterparty's exact scope |
| `subject_type` | `counterparty` |
| `subject_id` | Counterparty ID |
| `claim_key` | Extracted fact's claim key |
| `source_url` | Final URL after redirects |
| `source_name` | Extracted page title |
| `collected_at` | Inspection timestamp |
| `observation` | Extracted text |
| `polarity` | Parser/provider fact polarity |
| `source_published_at` | Not populated by this inspection path |
| `source_context` | Parser/provider context |

The persisted EvidenceItem does not include the original requested URL separately, redirect chain, connected IP, HTTP status, response headers, content hash, parser version or raw HTML bytes. Those values are not represented as fields in the current EvidenceItem model. The final URL is retained as `source_url`.

If an idempotency namespace is used, an existing identical EvidenceItem is reused; a conflicting payload under the same generated ID fails closed.

### 4.4 Provider-assisted path

A separate `inspect_with_provider` method exists. It requires a Foundation-authorized `AgentExecutionContext`, the website-intelligence role, exact Business scope, an explicitly task-approved public URL, public data classification, approved external-transfer task constraints, a registered provider and invocation through `ToolBroker`. It validates the provider/tool contract and provider identity/version before persisting returned facts.

The inspected HTTP route calls `inspect_counterparty_website_as(..., adapter=None)`, which uses the local fetcher/parser path. The bounded route does not itself invoke the provider-assisted method. PostgreSQL composition constructs the local `WebsiteInspectionService`; this inventory does not establish a deployed provider configuration or live provider use.

## 5. End-to-end action and audit lineage

The application facade `inspect_counterparty_website_as` authorizes `tia.website.inspect`, loads the counterparty in the requested Business, inspects the site, and writes audit events for each created evidence record using `tia.evidence.add.website_inspection`, followed by `tia.website.inspect` for the counterparty. These operations are enclosed in the Foundation repository transaction.

The HTTP route is POST `/api/v1/tia/counterparties/{counterparty_id}/website-inspection`, uses the CSRF-protected context dependency, and returns the evidence payloads and count. The route maps unsafe URL/fetch/inspection failures to a 422 response.

The end-to-end reference test covers request → discovery candidate → counterparty → website evidence → criterion-level verification. Website tests cover parser input isolation, source URL handling, rejection of URL-fetching adapters, missing website handling, and no automatic verified classification. Verification tests cover same-Business/counterparty/criterion linkage, polarity requirements, UNVERIFIED behavior, and no automatic counterparty-status promotion.

These are repository reference tests and fixtures; this document does not claim a test run or production acceptance.

## 6. Freshness, classification and evidence interpretation

- `VerificationOutcome.OUTDATED` is a reviewer-recorded enum value. No automatic age calculation, TTL or expiry transition is implemented in the inspected verification service.
- `EvidenceItem.collected_at` is the inspection/collection time. `source_published_at` is optional in the model but is not populated by website inspection.
- A website's current HTTP response does not prove that each statement is current, complete, independently corroborated or applicable to a target transaction.
- The code does not automatically create a `ClaimAssessment` from website facts and does not automatically change the counterparty's status.
- No universal freshness duration should be inferred. The repository's working freshness/validity decision materials leave source-specific rules and legal/operational reliance criteria to the relevant owners.

All field classifications, purpose, audience, retention, transfer and handling decisions remain subject to the approved governance process; this catalogue assigns no classification.

## 7. Gaps and owner decisions — not implementation authorization

| ID | Open point | Required owner / boundary |
|---|---|---|
| VFY-01 | Define permitted evidence classes and source hierarchy per criterion and decision (identity, licence, export activity, capability, stock, quality, etc.). | D03 provenance/jurisdiction and relevant legal/commercial owners |
| VFY-02 | Define whether/how `OUTDATED`, `REJECTED` and `INCONCLUSIVE` require evidence polarity, expiry or explicit reviewer reason. | Product/process owner with D05/D03 input |
| VFY-03 | Define claim-specific freshness and recheck triggers; no universal TTL. | D03 / commercial owner; D05 for legal implications |
| VFY-04 | Decide whether to persist retrieval metadata (requested URL, redirect chain, connected IP, status, content hash, parser version, raw-content reference) and its classification/retention. | D03 and data-governance owners |
| VFY-05 | Decide if criterion-level verification requires explicit supersession/history semantics beyond immutable append records and ordered listing. | Product owner / governance |
| VFY-06 | Reconcile database-level referential integrity with the service-level evidence and counterparty checks, without weakening shared transaction/W1 requirements. | W1/D02 and DB2-L |
| VFY-07 | Approve external provider transfer purpose, data classification, destination and retention before using `inspect_with_provider`. | Owner-reserved provider/data-transfer decisions |
| VFY-08 | Establish the authoritative review workflow for legal identity, licences, regulatory findings and capability claims. | D05 and relevant specialist owners |

No code or schema change is proposed in this PR. Do not infer authorization to introduce a capability assertion model, alter verification outcomes, add retention/freshness policy, widen provider access, or activate production inspection.

## 8. Explicit non-claims

This document is not:
- a complete security/SSRF penetration test or proof of DNS/network behavior in a deployed environment;
- proof that the public page is authentic, controlled by the counterparty, legally authoritative or independently verified;
- proof of company ownership, manufacturing, current capacity, inventory, shipment history, certification, licence validity or regulatory eligibility;
- proof that every audit event is independently anchored or that W1 transaction/audit requirements are accepted;
- a live database, deployed API, provider, credentials, spend, or production-state assessment;
- acceptance of WP5, W1, DB2-L, W2–W7 or production release.

## 9. Relevant existing tests and migration

- `tests/test_tia_website_intelligence.py`
- `tests/test_tia_verification.py`
- `tests/test_tia_end_to_end.py`
- `db/migrations/tia/0011_create_tia_verification_checks.sql`

The migration creates the seven-column verification table and ordering index. No test execution is asserted by this source inventory.
