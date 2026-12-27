# TIA Dynamic Knowledge Acquisition and Non-Blocking Reference Data

**Date:** 26 December 2026  
**Status:** Approved engineering direction under the existing delegated implementation authority; no provider, source, model-transfer or production activation is implied.  
**Scope:** TIA Research Desk, AI Group shared Agents/Model Gateway/Knowledge capabilities, and the existing D03 evidence boundary.  
**Related:** `TIA_PROGRESSIVE_DISCOVERY_AND_NON_BLOCKING_SOURCE_POLICY_2026-12-26.md`, `TIA_PRODUCTION_2027_AI_GROUP_TIA_INTEGRATION_AND_EXTERNAL_INPUTS_REVIEW_2026-12-26.md`, PRs #2220–#2223, #2207 and #2206.

## 1. Decision

Adopt **Dynamic Knowledge Acquisition** as the target operating model for TIA research.

A versioned trusted reference snapshot is an optional, high-value foundation for canonical resolution and validated reuse. It must not be a mandatory gate for exploratory discovery when the request contains usable original wording or when a governed Agent can propose bounded exploratory terms.

The operating principle is:

> Maximize useful discovery; preserve the epistemic status and provenance of every claim.

TIA must be able to start with a user's raw product and country wording, discover candidate terminology, identify likely languages and source classes, and continue across usable search cells even when a reference alias, official-language pack, source-category term or country-code mapping is absent.

Unknown or AI-inferred information may guide exploration. It must never silently become a verified product identity, legal country identity, supplier capability, stock position, current offer, regulatory conclusion or commercial fact.

## 2. Current mainline facts and the gap

The current implementation is intentionally deterministic and exact, but its composition creates a discovery dependency:

1. `build_d03_backed_research_desk_service` requires a `TIAResearchDeskReferenceDataProvider`.
2. `SnapshotTIAResearchDeskReferenceDataProvider` requires an injected approved, versioned, non-expired snapshot.
3. The snapshot provider raises `TIAResearchReferenceResolutionError` when the request's product name has no exact approved alias.
4. Typed country fields that do not resolve exactly become reason-coded issues but are not projected as country-role candidates. Generic `target_countries` remains ambiguous, correctly, but has no exploratory handoff.
5. `CountryDeskResearchIntent` requires at least one typed country role and at least one explicit `LocalizedQueryTerms` set.
6. `build_country_desk_query_plan` skips category/language cells with no supplied localized source-category terms and raises when no queries remain.

These are safe canonical-resolution rules, but they are too restrictive as the only route into discovery. The snapshot is currently a deployment-supplied attestation, not a bundled global dataset or a cryptographically verified authority. No production reference corpus is bundled.

The current Gemini adapter is also not proof of an active AI capability:
- `GeminiInteractionsAdapter` and its registration helper exist.
- Registration is constructed by an explicit caller; readiness is deployment-supplied and must remain false until exact project/model/quota eligibility and Business-scoped secret authorization are configured.
- No live Google request, active credential or production Gemini composition is evidenced.
- Existing default TIA prompts are `business_confidential`; Gemini Free targets reject BUSINESS_CONFIDENTIAL and RESTRICTED data. A synthetic INTERNAL-only test does not change the shipped prompt classification.
- Captured target-site content must not be sent to an external model until the separate ModelProcessingSourceAuthorizer, classification and provider route are accepted.

Therefore the system must not claim that Gemini currently fills missing dictionaries in live TIA operation.

## 3. Three knowledge planes

Keep three distinct planes and their lifecycles.

### A. Trusted foundation knowledge

Small, versioned, reusable reference material, for example:
- country identifiers and canonical names;
- official language declarations with source/version and review expiry;
- stable product/commodity identities and reviewed aliases;
- approved category mappings and localized terminology packs;
- source-catalogue metadata with exact D03 source/version linkage.

This is enrichment and exact resolution, not an exhaustive copy of the world's trade knowledge. It should be sourced from authoritative, traceable materials and refreshed according to field-specific review policy.

### B. Dynamically acquired exploratory knowledge

Request-scoped proposals created by Agents or other explicitly trusted processors:
- detected language candidates;
- localized product-name and supplier-role terms;
- possible local business-register, export-agency, producer/packer or association terminology;
- candidate country names/codes and possible trade roles;
- source-class and query expansions;
- product taxonomy candidates and spelling/transliteration variants.

Every proposal must retain:
- original input text and proposed normalized text;
- request and task identity;
- producer (human, deterministic parser, model/provider and exact version where applicable);
- evidence/source references, if any;
- evidence state (`USER_PROVIDED`, `AI_INFERRED`, `SOURCE_VERIFIED`, `SUPPLIER_CONFIRMED`, `UNKNOWN`);
- confidence as a diagnostic signal, not an authorization or truth value;
- assumptions, language identification and translation status;
- created-at, freshness/expiry and supersession links.

Exploratory records are not canonical reference data. They can be reused as hypotheses with their original status and provenance; reuse must not promote them.

### C. Request-specific live research

Current search results, company pages, registries, catalogues, dated source observations, supplier statements and offers remain bound to their exact request/run/source/evidence identity and freshness. Search results are leads until independently evidenced. A supplier's current stock and commercial offer require supplier confirmation through an authorized channel.

## 4. Required execution flow

1. Preserve the user's original product wording, country wording, specifications and explicit constraints.
2. Resolve exact known product/country aliases from the trusted snapshot when available.
3. For each unresolved value, retain the raw text as `USER_PROVIDED`; do not discard the request or invent an ISO code.
4. Invoke a bounded knowledge-acquisition task where an authorized model/agent route exists. The task may propose languages, translations, transliterations, product terms, supplier terms, source-category terms, country candidates and role hypotheses.
5. If no eligible model route exists, continue with raw user wording, known language packs, and other deterministic/provider search paths. Report reduced coverage, not a hard stop.
6. Convert each usable proposal into a typed exploratory query cell. Preserve whether a country identity/role is canonical, user-specified but unresolved, or model-inferred.
7. Submit usable search queries through the existing Group-governed Research provider runtime. Search-provider terms, quotas, classification and usage authorization remain provider-level gates.
8. Preserve every query's terminal state and all partial successes/failures. One unresolved country/language/category cell must not suppress unrelated cells.
9. Keep target-domain retrieval/evidence capture subject to the exact D03 source policy and grants. A denied/unknown target source must not erase a search-result lead or stop other source cells.
10. Keep external model processing of captured content separately gated. Keep supplier communications separately gated by AD-058.
11. Store new knowledge as exploratory or verified according to actual evidence. Only governed review and exact evidence binding can promote a claim to `SOURCE_VERIFIED` or `SUPPLIER_CONFIRMED`.

## 5. Query-planning contract changes required

The current strict `CountryRole` and `LocalizedQueryTerms` contracts should remain available for canonical/verified planning. Add a separate exploratory contract rather than weakening the meaning of the strict one.

The exploratory contract should support:
- original country text without a fabricated country code;
- optional resolved ISO/canonical identity;
- optional trade role, with `UNKNOWN` retained when ambiguous;
- original product wording even when no product key is resolved;
- proposed language and localized terms with producer/provenance/status;
- generic source-category intents when exact localized vocabulary is unavailable;
- reason-coded cells such as `LANGUAGE_UNRESOLVED`, `COUNTRY_IDENTITY_UNRESOLVED`, `ROLE_AMBIGUOUS`, `SOURCE_TERM_PROPOSED`, `REFERENCE_DATA_MISSING`;
- bounded query count, per-country/language/source budgets, deterministic IDs and plan digest;
- explicit `canonical`, `user_supplied_exploratory`, or `ai_inferred_exploratory` disposition.

Search adapters may accept exploratory query text. They must not interpret its provenance as source authorization or supplier verification.

Do not make the snapshot provider silently fuzzy-match. Keep exact matching exact. Add a separate fallback/enrichment port that returns unresolved raw inputs and reason-coded issues when snapshot matching is absent or partial. Reference snapshot expiry or unavailability must be visible; it must not destroy the raw request.

## 6. Shared Group capability ownership

AI Group owns the generic capability:
- task contract for language identification, translation/proposal, terminology expansion, taxonomy suggestions and structured extraction;
- model-neutral orchestration over eligible model routes;
- prompt/data-classification enforcement, model/provider binding and usage governance;
- knowledge record lifecycle, provenance, deduplication, versioning, freshness and review status;
- shared evidence references and audit contracts.

TIA owns:
- trade-request interpretation and preservation of original wording;
- product/commodity semantics and trade-role semantics;
- selection of request-specific country/role/language/source research frontier;
- query budgets, expansion/stop logic and commercial interpretation;
- acceptance rules for supplier identity, capability and offer comparability.

D03 remains owner of canonical research source/evidence/finding identity, source-policy decisions, retrieval grants and evidence lifecycle. Do not build a second source master or evidence store in TIA.

## 7. Gemini and model-routing boundaries

- Reuse the existing Model Gateway, registry, JIT secret boundary, invocation ledger, quota pools and provider adapters. Do not create a parallel Gemini registry or agent runtime.
- Gemini adapter presence is not provider activation.
- Gemini Free may be considered only for a specifically eligible project/model/quota and permitted data classification. The current default TIA business-confidential prompts are not eligible.
- A model task for language/term proposals may use only the minimum request fields permitted by the approved classification and transfer policy.
- Do not send target-site captured text, confidential commercial context or supplier/private information to Gemini (or another external model) without the exact model-processing authorization and route.
- No credential creation, provider activation, live smoke test, paid fallback or external transfer is authorized by this decision.

## 8. Non-blocking behavior and acceptance criteria

The implementation is acceptable only if tests prove:

1. Exact snapshot match enriches canonical identity and terminology.
2. Unknown product alias preserves the original product text and still creates bounded exploratory search work.
3. Unknown country name/code remains visible and may create a text-only exploratory query without fabricated ISO identity.
4. Ambiguous generic `target_countries` is not silently assigned an origin/destination role; it can remain a generic exploratory country hint with an explicit ambiguity reason.
5. Missing official language pack does not suppress English, user language, or other available query cells.
6. Missing localized source-category term does not erase the category; it creates a bounded generic/proposed-term cell with provenance or a visible uncovered cell.
7. Agent-proposed language/terms remain `AI_INFERRED` and never become canonical reference facts by reuse.
8. A failed/unavailable model route does not block deterministic/raw-term discovery.
9. A missing/expired snapshot yields reason-coded degraded enrichment, not total loss of the research plan.
10. Partial successes and per-cell failures survive through Group search, TIA projection and the UI coverage denominator.
11. D03 target retrieval denial/unknown blocks only the protected retrieval for that source, not lead display or unrelated search cells.
12. Captured content is not transferred to external models without the separate authorizer.
13. Search leads never become verified suppliers, stock or offers solely because an Agent proposed or translated terms.
14. Query and model budgets remain bounded; no Cartesian explosion or silent truncation.
15. All output shows searched, partially searched, failed, deferred and unsearched cells with reasons.

## 9. Implementation sequence

**Increment A — non-blocking request/reference composition**
- Preserve raw request product/country terms alongside optional exact canonical matches.
- Change the reference provider composition seam so an unavailable snapshot is an explicit degraded enrichment result, not a mandatory discovery gate.
- Keep exact snapshot resolution unchanged.
- Add tests for unknown product/country and missing/expired snapshot.

**Increment B — exploratory query contract**
- Add a separate exploratory country/query DTO and planner.
- Allow text-only country hints and generic source-category intents with provenance.
- Preserve strict typed country-role planner for canonical selected roles.
- Add query-cell coverage/reason codes and deterministic bounded planning.

**Increment C — Group Dynamic Knowledge Acquisition**
- Define the model-neutral Agent task and result contract.
- Reuse existing Agent runtime and Model Gateway.
- Add a deterministic fake/local implementation for conformance; do not require Gemini live.
- Store proposals with provenance/status/freshness and deduplicate without promotion.

**Increment D — production composition and UI**
- Compose eligible provider/model route only after data classification, source-transfer authorization, provider eligibility and credentials are independently proven.
- Show raw, canonical, inferred and verified terms distinctly.
- Add run-level coverage, partial failures and evidence lineage to the authenticated Research Desk response.

## 10. Explicit non-goals

This decision does not:
- bundle a global country/product/language dataset;
- approve a taxonomy authority or a universal product ontology;
- authorize fuzzy canonical matching;
- allow model inference to establish legal country codes, origin, supplier qualification, regulatory compliance, stock or offers;
- authorize target-site retrieval, model transfer, external communications, paid usage, credentials, provider activation, migration or production deployment;
- change D03, AD-058, classification, W0/W1/W2/W7, DB2-L/#1358, TIA Production/#455 or other reserved gates.

## 11. Current disposition

The current implementation remains safe but incomplete as an adaptive discovery desk. The next code increment should start with **Increment A + B**, using the existing raw TradeRequest fields and strict snapshot path as optional enrichment. Gemini live activation is not a prerequisite for this work and must not be assumed.

## 12. Implementation status — PR #2226

PR #2226 merged as `dccc10eca17166006d7ad26eac3d746fb4f0289c`. The new pure exploratory planner supports raw country text, optional non-authoritative country/role hints, optional language packs, generic source-category fallback, provenance states, producer/confidence/source references, reason codes, deterministic IDs/digests and bounded query budgets. The strict canonical planner is unchanged.

The planner is not yet composed into the authenticated Research Desk or Group-governed search runtime. The next work is to preserve unresolved TradeRequest product/country text when exact snapshot enrichment is absent, then bridge exploratory plans to Group Search without treating hints as canonical identity or evidence. Exact-head discovery/provider, adaptive-country, PostgreSQL, trade-discovery, enterprise, census, ledger and append-event checks passed. No live provider/model/source/production action occurred.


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

## 2026-12-27 — Foundation-backed exact search disclosure approval (PR #2236)

PR #2236 merged as `b4b17429726ace3491ceb959e508c5a572db6ab5`. Foundation now stores an immutable exact Search Disclosure case as evidence on the ordinary approval request. Its deterministic request ID binds Business, actor, task, TIA request/version, plan digest, complete query/provenance digest, provider/version/service and purpose. The ID is a locator, not authority.

The case is submitted through the existing Foundation approval lifecycle and requires an independent reviewer followed by final Owner approval. Group re-reads the live Foundation approval snapshot and evidence bytes before each provider invocation; it verifies the Owner, reviewer separation, active Owner-only rule and permission, exact Business scope, canonical evidence bytes and digest, query lineage, provider destination and expiry. Foundation Owner revocation invalidates the individual approval and writes a dedicated audit event. Durable evidence storage is required in production composition.

Exact-head checks passed: Enterprise Batch 1,082 passed / 0 failed / 0 errors / 16 skipped; D03 Research Integration, PostgreSQL Conformance, Trade Discovery Evidence Chain, D03 Evidence Capture, DB2-L and W1 Census, append-event checks and Project Activity Ledger.

This is the authorization foundation, not an activated search service. No live Owner case, provider invocation, external data transfer, provider credential, paid use, supplier communication or deployment occurred. TIA must next expose the exact planned query payload for independent review and Owner approval, then compose the durable Foundation verifier into Research Desk runtime. Provider-specific search transport and governed usage evidence remain separate work. D03 target-site retrieval and ModelProcessingSourceAuthorizer permissions remain independent.
