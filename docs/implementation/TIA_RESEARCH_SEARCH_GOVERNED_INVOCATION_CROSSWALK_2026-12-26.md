# TIA Research Search — Governed Provider Invocation Crosswalk

**Date:** 2026-12-26  
**Status:** Current-main source crosswalk and implementation boundary; not a production approval.

## 1. Purpose

PR #2205 added the Group-owned Research search-provider registry and connected the TIA Country Desk execution seam to exact provider ID/version resolution. The next step is not another registry. It is to connect this selection seam to the platform's existing provider invocation, usage accounting, uncertainty and audit controls without making TIA a second owner of Group provider infrastructure.

This document records the source-grounded integration path and the conditions that must be preserved before implementation is considered complete.

## 2. Current Group Research search path

Current main contains:

- `src/group_operating_systems/research/search_provider.py`: provider-neutral `SearchRequest`, `SearchResponse`, `SearchLead`, failure and query-state contracts. Search output is explicitly lead-only. `SearchResponse.usage_units` exists, but it does not provide actual cost, currency, provider receipt identity or authenticated metering evidence.
- `src/group_operating_systems/research/search_provider_registry.py`: immutable provider/version registrations, capability and accepted-classification checks, and enabled/ready/healthy/conformance resolution. Registration is metadata, not activation.
- `src/tia/discovery/country_desk_execution.py`: composes Country Intelligence handoff → Group SearchRequest → provider adapter → TIA lead projection, preserving planned/attempted/completed/failed/incomplete/not-started coverage. It can resolve a provider through the Group registry, but invocation is still a direct `.search()` call.
- The Country Desk docstring explicitly states that registry resolution does not replace provider usage accounting and audit.

## 3. Existing reusable provider usage execution

Current main also contains a provider-neutral usage-control foundation:

- `src/ai_group_platform/provider_execution.py`: `GovernedProviderExecutor`, `ProviderUsageGuard`, pre-invocation reservation, typed `ProviderUsageReceipt`, post-invocation settlement, ambiguous-outcome reservation retention, pre-invocation release and asynchronous cancellation handling.
- `src/ai_group_platform/usage.py`: Business-scoped policy, quota/spend reservations, idempotency, settlement bounds and a transactional provider-usage audit outbox in the SQLite reference guard.
- `src/tia/provider_tool_adapters.py`: an existing TIA integration pattern using `ProviderUsageBinding`, `ProviderAdapterResponse`, `GovernedProviderExecutor.execute_async`, transactional reservation/settlement audit metadata, and reconciliation-case creation when invocation/accounting outcomes are ambiguous.
- D05 EC-09 decision `W1_D05_EC09_PROVIDER_MODEL_USAGE_ACCOUNTING_DECISION.md` enumerates exact permitted actions including `tia.provider_usage.reservation_recorded`, `tia.provider_usage.settled`, and `tia.provider_usage.released_before_invocation`. It does not approve wildcard provider action families or paid usage.
- `docs/architecture/PROVIDER_USAGE_RECEIPT_EVIDENCE_CONTRACT.md` requires provider-specific authenticity/provenance verification and exact binding to provider, service, Business, policy, reservation, attempt, request/receipt identity, units, cost, currency and evidence digests.

These are reusable contracts and patterns, not proof of a production-ready Search invocation runtime.

## 4. Gaps that must not be papered over

1. **No trusted Search metering contract:** `SearchResponse.usage_units` is not enough to settle usage. It has no actual cost, currency, provider request ID, receipt ID or evidence-authenticity result.
2. **No invented zero-cost assumption:** absence of a price or receipt does not mean zero cost. The runtime must not settle with zero cost unless the exact provider/service profile establishes that fact through an approved, verifiable source.
3. **Typed receipt is not authenticated evidence:** `ProviderUsageReceipt` is a normalized object. The provider usage evidence contract explicitly says a typed adapter object, local digest or HTTPS response alone is not proof of provider origin.
4. **Ambiguous invocation is not a failed/no-cost invocation:** timeout, cancellation, connection reset or lost response must retain the reservation and enter reconciliation; no blind retry with a new idempotency key.
5. **Audit action scope is exact:** only the D05-enumerated provider-usage actions may be emitted. Do not invent a Group wildcard or reuse the model-usage event stream. Preserve source outbox identity and exact Foundation append/read-back semantics.
6. **Existing TIA adapter code is not the Group registry:** do not copy the TIA-local `TIAProviderRegistry` or make Group depend on TIA. The Group Research runtime must own generic provider selection/invocation; TIA supplies trade-specific scope, policy and request context.
7. **Provider-level controls are separate from target-source policy:** provider terms, quotas, retention and accepted data classifications govern the search provider call. D03 target-domain policy governs a later protected target-site retrieval/capture operation. Unknown target policy must not suppress the discovered lead or unrelated query cells.
8. **Model transfer and supplier contact remain separate:** search-provider permission does not authorize external model processing or supplier communications.

## 5. Recommended implementation shape

Implement one Group-owned Research search invocation runtime, rather than a second registry or TIA-local provider executor.

The runtime should:

1. Resolve the exact `(provider_id, provider_version)` registration and required capability/classification from `ResearchSearchProviderRegistry`.
2. Require an exact provider/service usage policy and Business scope before invocation; no implicit policy defaults.
3. Reserve quota before entering the adapter, using the existing `GovernedProviderExecutor` and a production-appropriate `ProviderUsageGuard` port implementation.
4. Require a provider-specific usage-evidence verifier/profile bound to the exact provider, adapter version and service. The adapter's raw/opaque receipt evidence must be verified before it becomes a normalized `ProviderUsageReceipt`.
5. Settle only from the verified receipt. If evidence is missing, invalid, late or ambiguous, preserve the reservation and create a reconciliation-required outcome.
6. Bind audit metadata to immutable Business scope, actor/task/correlation, provider/service, reservation, idempotency key, request/receipt evidence digest, units, cost, currency and outcome. Use only exact D05-approved actions and the established source-outbox → Foundation append → exact read-back → ACK path.
7. Return the validated `SearchResponse` unchanged to the TIA projection layer, preserving attempted/completed/incomplete/failed/not-started query states and all successful leads.
8. Keep registry resolution, usage authorization, provider evidence verification, target-site D03 retrieval, model-processing authorization and AD-058 supplier communication as distinct gates.

A first implementation may expose injectable ports and deterministic synthetic conformance tests, but it must label those as reference/test composition. It must not claim production provider authenticity, hosted durable accounting, provider activation or live invocation until the concrete provider profile, verifier, usage guard, audit relay and operational evidence exist.

## 6. Acceptance tests for the next code increment

- No matching registration/version, capability, classification, readiness, health or conformance → no reservation and no provider call.
- Missing/inactive/out-of-window Business policy or exhausted quota → no provider call.
- Reservation and immutable reservation audit intent exist before provider entry.
- Provider response is validated against exact request/version/plan digest and query-state invariants.
- Provider identity/version/service/attempt/currency mismatch in usage evidence → no settlement; reservation remains held for reconciliation.
- Missing/invalid/unverifiable usage evidence → never infer zero units or zero cost; preserve the lead response only if the provider result itself is safely available, while marking accounting unresolved.
- Verified receipt settles exact units/cost/currency once; overrun enters the existing reconciliation path, not silent clipping.
- Timeout/cancellation/lost acknowledgement → reservation retained; no automatic replay.
- Pre-invocation audit failure releases only through the exact release-before-invocation path.
- Duplicate receipt, receipt replay across reservations/Businesses, conflicting amount/currency/units/digest and concurrent settlement are rejected.
- Provider usage audit events map only to exact D05-approved EC-09 actions and ACK only after exact Foundation read-back.
- Target-source D03 unknown/denied status does not erase leads or suppress unrelated country/role/language query cells.
- External model transfer and supplier communication remain separately denied absent their own authority.

## 7. Current status and non-authorization

PR #2205 is merged. Its exact-head provider contracts, Enterprise Batch, Evidence Capture Integration, Contract Tests, Census, Trade Discovery Evidence Chain, Adaptive Country Intelligence and PostgreSQL Conformance checks succeeded. The post-merge append-event check and merge-commit Census/append-event checks subsequently completed successfully.

No Search provider is activated by #2205. No provider credentials, production usage policy, provider-specific trust profile/verifier, live external search call, target-page retrieval, evidence persistence, external model transfer, supplier communication, paid usage, deployment or production cutover was authorized or performed.

The next engineering increment is the Group-owned governed Research invocation runtime described above, with the TIA Country Desk consuming it through an adapter seam. Production activation and all reserved external/financial actions remain Owner-gated.


## 8. Implementation update — PR #2207

PR #2207 is merged as `ae19d2b20e5d87f33f42468aa33dc5b5d647935c`. The Group Research package now exports `GovernedResearchSearchRuntime` from `search_provider_runtime.py`. It resolves the exact registry identity, requires a `search_with_usage` adapter returning raw usage evidence, derives a hashed Business/provider/version-scoped attempt identity, and composes `GovernedProviderExecutor`. A mandatory injected provider-specific verifier binds the raw evidence to provider/version/service/attempt/request/plan before the typed receipt can settle usage. Exact audit-event factories are also mandatory. SearchResponse validation runs after accounting to avoid unmetered consumed calls.

Five new deterministic runtime tests pass in CI. The Research/D03 contract suite passed 261 tests (16 skipped), and Enterprise Batch, PostgreSQL Conformance, Evidence Capture Integration, Trade Discovery Evidence Chain, both Census checks and both append-event checks all passed on the exact PR head.

This is not provider activation or production readiness. No production cryptographic verifier/trust root, provider adapter, hosted durable usage guard, concrete D05/Foundation audit mapping, provider terms/retention profile, credentials, live search, paid usage, model transfer, supplier communication or deployment was activated. Continue with provider-specific trust/terms profiles and exact approved audit mapping, then route TIA Country Desk through this runtime while preserving progressive discovery and separate D03/model-transfer/AD-058 gates.


## 9. TIA Country Desk composition — PR #2208

PR #2208 merged as `9082413cf6079f8cc31bdf351bef30095cb10a08`. TIA now exposes `execute_country_desk_search_governed`, which builds the exact Group SearchRequest and invokes `GovernedResearchSearchRuntime` with provider ID/version and Business/actor/task/correlation/idempotency context. It preserves all planned/attempted/completed/failed/incomplete/not-started coverage, returns lead-only projections, and surfaces the verified usage receipt, reservation ID and settlement status. The legacy synchronous provider path is now explicitly compatibility/test-only and non-metered; registry resolution requires exact provider ID/version, `web_search` capability and public classification.

The Country Desk direct-registry and governed composition tests (8 tests) pass, along with Discovery Provider Contracts, D03 Research Integration, Adaptive Country Intelligence, Trade Discovery Evidence Chain, PostgreSQL Conformance, Enterprise Batch, Census and append-event checks. This merges the composition seam only; the authenticated TIA application has not yet been switched to use it by default. Next is application/workflow integration using approved Business-scoped policy and audit configuration, without activating a provider or collapsing D03 retrieval, model transfer and AD-058 communication gates.


## 10. Authorized TIA application composition — PR #2210

PR #2210 merged as `92f391ea73ec5f85a3d78c41c313f4adb196c291`. TIAApplication now accepts an optional exact Group runtime/provider binding and exposes authorized async `run_country_desk_search_as`. It requires `tia.discovery.run`, an `IN_DISCOVERY` request and an exact request ID/version-bound handoff; the provider ID/version are deployment configuration, not caller input. The external provider call is outside the TIA/Foundation transaction, with TIA action audit written in a separate UoW after the governed invocation. PostgreSQL composition can inject the exact runtime binding, but defaults remain unconfigured.

The authenticated HTTP endpoint is intentionally not exposed yet. The next step is to create a TIA-owned research-desk orchestrator that derives the adaptive country map and localized query handoff from the current TradeRequest and evidence-backed country signals, then calls this application method. This prevents callers from fabricating internal country-map/query-plan handoffs. Exact-head D03, Operational Acceptance, Enterprise Batch, PostgreSQL Conformance, Census and append-event checks all passed.


## 11. Evidence-led Research Desk planning — PR #2211

PR #2211 merged as `118cf21d91034db51d8215606af429435da69b7b`. TIA now exports `build_tia_research_desk_plan` from `tia.discovery.research_desk`. The pure planner composes TradeRequest specifications, explicit country-role constraints, exact D03 country evidence bundles, AI_INFERRED/UNKNOWN hypotheses, localized query terms, trusted commodity categories and D03 source-catalogue metadata. It projects verified claims only through the strict D03 country evidence adapter; hypotheses cannot assert verified states. It produces an adaptive map, catalogue coverage and query handoff. A zero-target catalogue still yields search queries and uncovered coverage; no selected country roles yields an explicit no-run plan.

The exact-head Adaptive Country Intelligence suite passed 62 tests, alongside D03 Research, Discovery Provider Contracts, Trade Discovery Evidence Chain, Enterprise Batch, PostgreSQL Conformance, Census and append-event checks. Next is a TIA-owned service composition around this planner and `TIAApplication.run_country_desk_search_as`, supplied by trusted country-identity, D03 claim, commodity classification, localization and catalogue read ports. A public API must not accept caller-fabricated verified claims or internal handoffs.


## 10. Authenticated TIA application entrypoint — PR #2210

PR #2210 merged as `92f391ea73ec5f85a3d78c41c313f4adb196c291`. `TIAApplication.run_country_desk_search_as` requires Foundation authorization, exact Business/TradeRequest identity and version, `IN_DISCOVERY` lifecycle state, bounded idempotency/correlation context, and an explicitly composed Group governed Research runtime with exact provider ID/version. The provider identity is deployment-owned, not caller-selected. The application uses short TIA/Foundation transactions around the external provider call; Group runtime owns provider reservation, invocation, usage receipt verification and settlement, while TIA records the business action separately. PostgreSQL composition supports explicit injection. No provider activation or production policy configuration is implied.

Exact-head D03 Research Integration, Enterprise Batch, PostgreSQL Conformance, TIA Operational Acceptance, Census and append-event checks passed. Four application/composition tests and eight Country Desk direct/governed composition tests passed. Next: generate the adaptive country map and localized query plan from the authenticated TradeRequest within the application workflow, rather than requiring an internal handoff to be supplied. Source retrieval, model processing and supplier communication remain separate authorization boundaries.


## 12. Trusted Research Desk service/application workflow — PR #2213

PR #2213 merged as `78649357fca1c308a3fd7a76ed8fc199b1d78a7d`. A trusted `TIAResearchDeskInputsProvider` and `TIAResearchDeskService` now compose the request-bound plan from country identity/role inputs, canonical D03 evidence bundles, exploratory hypotheses, localized terms, product taxonomy and source-catalogue metadata. TIAApplication exposes authorized planning and plan-and-run methods; it invokes the governed search runtime only when selected country roles produce a query frontier. AI_INFERRED-only/no-role plans return without provider invocation or reservation. PostgreSQL composition can inject the service, but it is unconfigured by default.

D03 Research, Discovery Provider Contracts, Adaptive Country Intelligence, Trade Discovery Evidence Chain, Operational Acceptance, Enterprise Batch, PostgreSQL Conformance, Census and append-event checks all passed on the exact PR head. No public HTTP endpoint or concrete trusted inputs adapter exists yet. Next is to implement that adapter over canonical current TIA/D03/country/product/localization ports, then expose a request-bound authenticated endpoint that accepts no caller-fabricated internal plan or verified evidence.


## 11. Authorized D03 reviewed-finding read — PR #2214

PR #2214 merged as `14bb1085dd9b8ff3b8ec3a60afea0fd227afe505`. D03 now offers an authorized, exact-scope, active-project `list_project_findings` read. It requires trusted context, `research.read`, purpose and correlation; returns only independently REVIEWED findings; hides DRAFT/REJECTED records; and preserves pinned snapshots, deterministic ordering, signed keyset pagination and explicit completeness outcomes. Reaching the repository's 500-record snapshot cap is INCOMPLETE with no partial records exposed.

TIA's D03 port/adapter maps reviewed findings into an immutable `ResearchFindingReference`, retaining exact finding identity/version, claim type/text, evidence refs, confidence and reviewer metadata. Exact-head D03/domain batch passed 267 tests, plus 8 Country Desk, 6 application, 32 country-map/planning tests, PostgreSQL conformance, Enterprise Batch, Trade Discovery Evidence Chain, D03 Evidence Capture, Census and append-event checks.

This does not make arbitrary finding text a trusted country-market claim. Next is a versioned structured claim payload contract and exact linkage to D03 source/evidence/finding records, then a concrete trusted TIA Research Desk input provider. Source retrieval, model transfer and supplier communications remain independently gated.


## 12. Versioned country-market claim payload and DTO boundary — PR #2217

PR #2217 merged as `0e39da977bdb7df3343b41b2fe5a92ad51b39968`. Reviewed D03 `country_market_role` findings now have a strict `tia.country-market-role.v1` JSON payload parser. Duplicate keys, schema drift, extra/missing fields and unsupported versions fail closed. Source/evidence/finding IDs and versions are derived from exact authorized D03 read DTOs, never trusted from the claim payload.

D03 exact-source reads now expose REVIEWED or APPROVED source identity/lifecycle data without granting retrieval. TIA's D03 adapter maps it to immutable `ResearchSourceReference`; evidence DTOs carry verification timestamps. Country-market projection and evidence bundles consume TIA DTOs rather than canonical D03 models. SOURCE_VERIFIED and SUPPLIER_CONFIRMED source-tier/type rules remain distinct and exact evidence/finding/version/scope/project linkage is enforced.

Exact-head D03/domain batch passed 269 tests; Country Desk 8; TIA application 6; country evidence/planning 35; plus adaptive-country, discovery provider, trade evidence chain, evidence capture, PostgreSQL, Enterprise Batch, Census and append-event checks. Next is the concrete trusted `TIAResearchDeskInputsProvider`, backed only by exact TIA request/project links, authorized D03 reads and governed country/language/product reference data.


## 13. D03-backed Research Desk input provider — PR #2218

PR #2218 merged as `610c2fc0547f7100b62b0aa3b252405808c81d97`. The concrete `D03BackedTIAResearchDeskInputsProvider` resolves exact TIA request/project links and reads exact active D03 project versions, reviewed findings, project evidence and reviewed/approved source references only through the authorized D03 read port. It validates request/project identity and versions, scope, evidence/source/finding linkage, product key, expiry, evidence/finding status and source type/trust tier before a country claim can enter the adaptive map.

Partial successes are retained across projects and pages; stale links, denied/incomplete reads, missing evidence/source and rejected claim projections become reason-coded plan `input_issues`. D03 pagination snapshot consistency is preserved. The TIA application passes trusted context/correlation to the D03 reader and supplies server-owned UTC time. No direct D03 repository access is introduced.

A separate `TIAResearchDeskReferenceDataProvider` port remains unimplemented: it must supply product identity, canonical country resolution, country languages, approved localized lexicons and commodity taxonomy. Catalogue profiles/source population is also still separate. Exact-head checks passed: D03 269, Country Desk 8, TIA application 6, Research Desk application 3, country evidence/planning 42, adaptive-country 73, plus discovery provider, PostgreSQL, Enterprise Batch, Operational Acceptance, Trade Discovery Evidence Chain, Census and append-event checks.


## 7. PostgreSQL TIA Search Usage & Audit composition — 27 December 2026 (in progress)

The new `build_postgres_tia_research_search_runtime` composition creates a Group `GovernedResearchSearchRuntime` using `PostgreSQLProviderUsageGuard` and the exact same caller-managed connection used by Foundation/TIA. It requires the exact provider registry/version, SearchUsageProfile, provider-specific raw usage evidence verifier and trusted classification resolver. The factory creates no provider registration, credentials, policy, activation, migration or worker. The Business-scoped provider usage policy must already exist; paid reserved cost requires an explicit Foundation Owner approval verifier.

The Group runtime now exposes its exact injected usage guard for composition verification and includes the exact SearchRequest digest plus provider/version/service in the usage audit digest. TIA's PostgreSQL composition rejects a prebuilt search runtime whose guard is not the exact shared PostgreSQL guard. It exposes a provider-usage-only `ReconciliationOutboxRelay` so a separately managed worker can deliver D05 EC-09 reservation, settlement and pre-invocation-release outbox events to Foundation. The relay acknowledges only after append or exact immutable event read-back confirmation.

The relay is not started by composition. Provider adapter credentials, provider-specific authenticity verification, policy provisioning, paid usage, external transfer and live provider activation remain separate deployment/Owner gates. The new integration tests use synthetic provider/receipt fixtures and do not establish live provider authenticity.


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
