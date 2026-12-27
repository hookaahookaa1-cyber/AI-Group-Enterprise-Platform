# TIA Progressive Discovery and Non-Blocking Source Policy — 2026-12-26

**Decision status:** Architecture direction approved for implementation under the existing Owner delegation.
**Applies to:** TIA market discovery, country desks, lead generation, source enrichment and D03 evidence acquisition.
**Primary product objective:** Maximize useful discovery while preserving evidence integrity and respecting the permissions attached to each individual operation.

## 1. The failure mode we must avoid

A source-policy control must not become a global kill switch for TIA. If one discovered website has unknown terms, no source-specific retrieval grant, a robots restriction, a stale profile or a failed fetch, TIA must not discard the entire market survey or suppress unrelated search results.

A system that is safe only because it returns no useful results is not an acceptable TIA implementation.

## 2. Scope permissions to the operation, not to the entire research run

The pipeline is separated into independently governed stages:

| Stage | Output | Required control | Effect of an unknown/denied target website |
|---|---|---|---|
| A. Query planning | Localized country/role/product queries | Query minimization; provider-level authorization and provider terms | Does not apply: no target website has been selected yet |
| B. Search/discovery | URLs, titles, snippets and provider metadata | Search-provider adapter is enabled for this purpose; comply with provider contract, quotas and permitted response use | Preserve returned leads subject to provider terms; do not claim they are verified |
| C. Lead triage | Deduplicated company/product/source leads and coverage | Provenance, identity confidence, data minimization and retention rules | Keep as LEAD_ONLY / POLICY_UNKNOWN / MANUAL_REVIEW as appropriate |
| D. Target-site evidence acquisition | Bounded retrieval of a specific source URL | Exact D03 source/version/scope/purpose decision and retrieval grant, including terms/license/access/robots and technical bounds | Block only automated retrieval from that target; continue other targets and alternative discovery |
| E. Claim verification | Evidence-backed findings | D03 evidence integrity, claim support, reviewer and finding lifecycle | Leave affected claims UNVERIFIED; continue unrelated claims |
| F. Model processing | Sending source content to an external model/provider | Separate ModelProcessingSourceAuthorizer for classification, destination, purpose, retention/training and jurisdiction | Do not transfer that content; keep local/manual or use an independently authorized path |
| G. Supplier engagement | Contact, form submission, quote request or negotiation | AD-058 and explicit external-action authority | Draft internally; do not send. Does not suppress research results |

Search-provider approval is a provider-level control for using that search provider. It is not a requirement to pre-approve every domain returned by that provider. Target-domain D03 policy is evaluated only when TIA proposes an operation on that target domain.

## 3. Progressive outcomes; no binary research-run status

Each lead/source/claim carries its own state. Suggested externally visible states:

- `DISCOVERED_LEAD`: returned by an enabled search/discovery path; not verified.
- `IDENTITY_CORROBORATED`: identity signals agree; still not proof of product capability.
- `POLICY_UNKNOWN`: target-site policy has not been reviewed or cannot currently be established.
- `MANUAL_REVIEW_AVAILABLE`: automated retrieval is not currently authorized, but a lawful human/manual evidence path may be available.
- `RETRIEVAL_AUTHORIZED`: exact source, version, scope, purpose and policy decision support the specific bounded retrieval.
- `EVIDENCE_CAPTURED_UNVERIFIED`: bytes/metadata captured with integrity checks; not a verified finding.
- `CLAIM_VERIFIED`: only after D03's evidence and finding review requirements are met.
- `CURRENT_SUPPLIER_CONFIRMED`: only with current supplier-confirmed facts/offer; never inferred from a catalogue or search snippet.

A lead may progress independently. A policy state on one URL must not contaminate other URLs, suppliers, countries, languages or claims.

## 4. Non-blocking orchestration rules

1. A source-level denial, unknown outcome, expiry, revocation, timeout, malformed page or redirect violation marks that source operation unavailable; it does not fail the whole research run.
2. The orchestrator continues all other eligible country-role-language-source cells within the configured query and time budgets.
3. A source-policy review queue is created as an optional enrichment path, not as a prerequisite to showing the lead.
4. A manual review/manual evidence route is shown where appropriate. It must not be represented as automated capture or verified evidence.
5. Partial provider failures are preserved per query/provider and do not erase successful results from other queries/providers.
6. The user sees searched versus deferred/unsearched coverage, reasons, source freshness and evidence status. Do not claim exhaustive/global coverage.
7. If no current supplier-confirmed comparable offers exist, TIA still returns the best evidenced candidate set and clearly states that current best deal cannot yet be determined.
8. Apply rate, byte, redirect and concurrency limits per source/provider. Limits protect a specific operation; they must not silently reduce the entire country/product search to zero.
9. Never fabricate missing prices, stock, routes, freight, duties, certifications or legal conclusions to make a result appear complete.

## 5. Query and data minimization without destroying discovery quality

- Search broad public product/country/role terms and local-language variants.
- Do not transmit private buyer identities, confidential target prices, contact details, credentials or unnecessary deal-specific information to search providers.
- Preserve exact product specifications internally; send only the minimum query terms required for useful discovery.
- Where query minimization would materially change the search, report that trade-off and use a broader generic query rather than silently dropping the country/product cell.
- Provider-specific result retention, display and caching must follow the provider contract; do not assume all snippets can be stored indefinitely.

## 6. Metrics that detect policy-induced under-discovery

Every research run should expose:
- planned, attempted, successful, partial and failed query counts;
- discovered leads by country, role, language and source category;
- unique lead count before and after deduplication;
- policy-unknown, manually reviewable, retrieval-authorized and retrieval-blocked source counts;
- claims verified versus unverified;
- source-level failures versus run-level failures;
- coverage denominator and explicit unsearched/deferred cells;
- reason-coded result loss at each stage.

A policy change that materially reduces lead yield, country coverage or useful evidence must trigger an observable regression signal. Do not optimize by weakening evidence labels; improve discovery breadth, provider diversity, query localization and review throughput instead.

## 7. Acceptance tests

The implementation must prove at least:

1. A denied/unknown target source does not suppress other discovered leads in the same run.
2. A failed fetch does not discard the original lead or successful evidence from other sources.
3. Partial provider/query failures preserve successful results and expose the failure reason.
4. A lead remains visible when no target-site retrieval grant exists, with a truthful LEAD_ONLY / POLICY_UNKNOWN label.
5. One country's blocked source does not block another country's desk or another source category.
6. Manual-review availability is distinguishable from automated retrieval authorization.
7. A policy rejection blocks only the prohibited operation on the exact source/version/scope/purpose.
8. External model transfer and supplier communication remain independently gated.
9. Coverage metrics make omitted and deferred cells visible.
10. No search snippet, directory listing or AI inference is promoted to verified capability, stock, offer or supplier confirmation.

## 8. Relationship to the D03 decision-record work

PR #2201's immutable decision-record contract remains useful: it protects the evidence-capture and retrieval boundary. It must not be used as a prerequisite for search-result discovery or lead display.

The next implementation step is not to make every domain pass a policy gate before TIA can show anything. It is to make the TIA orchestrator preserve lead results, apply per-source dispositions, continue alternative searches, and surface manual-review/coverage states while D03 controls only the protected evidence operation.

This decision does not activate a search provider, grant any source permission, authorize external model transfer, authorize supplier contact, or approve production deployment. Those remain separate provider/source/action decisions.

## 2026-12-27 — PR #2234 merged: exact outbound search disclosure authorization

- PR #2234 merged by squash as `b45b8c596a7b80fffe38c8bd8ddc2c0142d1a0a7`, from exact tested head `c30b990a112ac06038186d5b06b6f1176ce1bd88`.
- Added Group Research's typed `SearchRequestDisclosureAuthorization` contract and `AuthorizedSearchRequestClassificationResolver` adapter. The decision binds exact Business, actor, task, request/version, plan digest, SHA-256 digest of the complete immutable SearchRequest (including query provenance), exact approved query IDs, provider/version/service destination, purpose, source-lineage refs, reviewer/Owner authority refs, approval ref, validity interval, record digest and signature reference.
- Resolver returns effective `public` classification only after an exact current authorization is read, query source-lineage refs are covered, and an injected authority verifier confirms signature/Owner authority/revocation/currentness. Missing, mismatched, altered, expired, denied, unknown or unverifiable decisions fail closed.
- Governed Group search runtime now supplies exact provider ID/version and service ID to the classification resolver before provider resolution, usage reservation or invocation.
- Exact-head checks all SUCCESS: Final Enterprise Batch Acceptance, TIA D03 Research Integration Contract Tests, TIA Trade Discovery Evidence Chain, TIA D03 Evidence Capture Integration, PostgreSQL Persistence Conformance, DB2-L AST Census, W1 D05 AST Census, both append-event checks and Project Activity Ledger.
- **Trust boundary:** this is a typed contract/adapter seam only. No production append-only search-disclosure authorization repository, cryptographic signature/trust-root implementation, Owner-authority resolver, revocation service or production composition exists yet. Synthetic tests are not approvals. No actual Owner authorization was created; no provider was invoked; no external data was transferred; no credentials, paid use, supplier communication or deployment occurred.
- **Next implementation:** establish the authoritative Foundation/Group decision repository and cryptographic/authority verifier; define the exact privacy-safe public query projection and lineage evidence; then request/record an explicit Owner-approved, provider-specific, bounded public-search pilot. Until all three are implemented and approved, governed search remains fail-closed. Do not equate this search-disclosure gate with D03 source-site retrieval grants or ModelProcessingSourceAuthorizer permissions.

## 2026-12-27 — Foundation-backed exact search disclosure approval (PR #2236)

PR #2236 merged as `b4b17429726ace3491ceb959e508c5a572db6ab5`. Foundation now stores an immutable exact Search Disclosure case as evidence on the ordinary approval request. Its deterministic request ID binds Business, actor, task, TIA request/version, plan digest, complete query/provenance digest, provider/version/service and purpose. The ID is a locator, not authority.

The case is submitted through the existing Foundation approval lifecycle and requires an independent reviewer followed by final Owner approval. Group re-reads the live Foundation approval snapshot and evidence bytes before each provider invocation; it verifies the Owner, reviewer separation, active Owner-only rule and permission, exact Business scope, canonical evidence bytes and digest, query lineage, provider destination and expiry. Foundation Owner revocation invalidates the individual approval and writes a dedicated audit event. Durable evidence storage is required in production composition.

Exact-head checks passed: Enterprise Batch 1,082 passed / 0 failed / 0 errors / 16 skipped; D03 Research Integration, PostgreSQL Conformance, Trade Discovery Evidence Chain, D03 Evidence Capture, DB2-L and W1 Census, append-event checks and Project Activity Ledger.

This is the authorization foundation, not an activated search service. No live Owner case, provider invocation, external data transfer, provider credential, paid use, supplier communication or deployment occurred. TIA must next expose the exact planned query payload for independent review and Owner approval, then compose the durable Foundation verifier into Research Desk runtime. Provider-specific search transport and governed usage evidence remain separate work. D03 target-site retrieval and ModelProcessingSourceAuthorizer permissions remain independent.
