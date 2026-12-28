## 2026-12-26 — PR #2218 merged: D03-backed Research Desk input composition

- PR #2218 merged by squash as `610c2fc0547f7100b62b0aa3b252405808c81d97`, from exact tested head `f01f848b884730eb92f336b7a9e4c503fcfc6283`.
- Added `D03BackedTIAResearchDeskInputsProvider`: it reads TIA-owned exact request/project links, then obtains exact ACTIVE D03 project versions, REVIEWED findings, project evidence and REVIEWED/APPROVED source references only through the authorized D03 read port. No direct D03 repository/SQL access.
- Enforces exact request ID/version, project ID/version, Foundation scope, evidence/finding/source linkage and versions, product key, current claim time window, evidence VERIFIED state, finding REVIEWED state, source lifecycle/type/trust tier.
- Preserves valid country claims across linked projects when another project/read/page/source is stale, denied, missing or incomplete. Reason-coded `input_issues` flow into the Research Desk plan; partial pinned pages remain usable with explicit incompleteness.
- Research Desk service now passes authenticated trusted context and correlation ID to D03 reads. TIAApplication uses a server-owned UTC clock, not caller-supplied time.
- Introduced `TIAResearchDeskReferenceDataProvider` as a separate trusted port for product identity, canonical country resolution, local-language term packs and commodity taxonomy. It is intentionally not backed by guessed translations or arbitrary AI-generated country codes.
- Catalogue profiles/source population remains empty in this composition; zero catalogue targets do not suppress the localized search query frontier.
- Exact-head checks SUCCESS: D03/domain 269 tests; Country Desk 8; application Country Desk 6; Research Desk application 3; country evidence/planning 42; adaptive country intelligence 73; discovery provider contracts; PostgreSQL Conformance; Enterprise Batch; TIA Operational Acceptance; Trade Discovery Evidence Chain; both Census and append-event checks.
- Next: implement the governed reference-data provider (country/ISO registry + official language map + product taxonomy/identity + approved localized lexicon), derive explicit roles from typed TradeRequest country fields without guessing ambiguous target countries, and connect catalogue profile reads separately. Then compose this provider into the PostgreSQL TIA application runtime. No target-site retrieval, provider activation, paid usage, model transfer, supplier communication or deployment occurred.

## 2026-12-26 — PR #2217 merged: versioned country-market claim contract and D03 read DTO boundary

- PR #2217 merged by squash as `0e39da977bdb7df3343b41b2fe5a92ad51b39968`, from exact tested head `0e3c2c5a9bc34e358f51d03914fc453dc1b1ce02`.
- Added strict `tia.country-market-role.v1` JSON payload parsing for reviewed D03 `country_market_role` findings. Duplicate keys, unknown/missing fields and unsupported schema versions are rejected. Payloads may not supply authoritative D03 IDs/versions: exact finding, evidence and source identities/versions are derived from the authorized D03 read DTOs.
- D03 now supports exact `read_research_source` for REVIEWED or APPROVED source identity/lifecycle metadata. This does not grant retrieval. TIA's D03 read port/adapter maps it to immutable `ResearchSourceReference`; evidence DTOs preserve optional verified-by/verified-at metadata.
- Country-market projection and Research Desk evidence bundles now consume TIA-owned D03 read DTOs, not canonical D03 domain objects. This restores the cross-domain ownership boundary.
- Evidence rules remain strict: SOURCE_VERIFIED requires Owner-approved Tier-1 official registry/regulator; SUPPLIER_CONFIRMED requires Tier-1/Tier-2 company-primary; both require exact VERIFIED evidence, exact REVIEWED finding, current time window, exact source/evidence/finding versions, and matching project/scope/evidence linkage.
- Exact-head checks SUCCESS: D03/domain contract batch (269 tests), Country Desk direct/governed (8), TIA application (6), evidence-led country planning (35), adaptive country intelligence, discovery provider contracts, Trade Discovery Evidence Chain, D03 Evidence Capture, PostgreSQL Conformance, Enterprise Batch, both Census checks and append-event.
- Next: implement the concrete trusted `TIAResearchDeskInputsProvider`: resolve immutable TIA project links for the exact TradeRequest version; read exact active D03 projects, reviewed findings, verified evidence and source references through the authorized D03 port; parse/project only valid current structured country claims; compose country/language/product taxonomy inputs from governed reference data. Preserve incomplete read outcomes and source-specific diagnostics rather than silently dropping records. No direct D03 repository access.
- Still no automated target-site retrieval, model transfer, supplier communication, live provider activation, paid usage or deployment.

## 2026-12-26 — PR #2214 merged: authorized D03 reviewed-finding reads

- PR #2214 merged by squash as `14bb1085dd9b8ff3b8ec3a60afea0fd227afe505`, from exact tested head `ab9299023de10ab800971153f0d5a11629eec1dd`.
- D03 now exposes `list_project_findings` through its authorized ResearchIntelligenceApplicationService. It requires trusted context, `research.read` permission, exact Foundation scope, exact ACTIVE project, purpose and correlation ID.
- Only independently REVIEWED findings are visible. DRAFT and REJECTED findings remain hidden. Read pages retain pinned snapshot, deterministic ordering, signed keyset pagination, and explicit COMPLETE/INCOMPLETE/DENIED/NOT_FOUND outcomes. A 500-record repository cap returns INCOMPLETE with no misleading partial page.
- TIA's D03 read port and application-service adapter now expose an immutable `ResearchFindingReference` DTO with finding ID/version, claim type/text, exact evidence refs, confidence, reviewer and timestamps. The adapter rejects non-reviewed findings and cross-project/scope records.
- Exact-head checks SUCCESS: D03 Research Integration Contract Tests (267 tests in the D03/domain batch, 8 Country Desk tests, 6 authorized TIA application tests, 32 evidence-led country-map/planning tests); PostgreSQL Conformance; Enterprise Batch; Trade Discovery Evidence Chain; D03 Evidence Capture Integration; both Census checks and append-event checks.
- This is a read seam only. It does not parse free-form claim text as a trusted TIA country-role claim and does not itself create a concrete `TIAResearchDeskInputsProvider`.
- Next: define a versioned, typed country-market claim payload carried by reviewed D03 findings; resolve its exact source/evidence/finding references via the authorized D03 read port; then compose the concrete trusted TIA Research Desk inputs provider using TIA request/project links plus approved country/language/product taxonomy data. Keep D03 retrieval grants, external model transfer and AD-058 supplier communication separate.

## 2026-12-26 — PR #2213 merged: trusted TIA Research Desk service and application workflow

- PR #2213 merged to `main` by squash as `78649357fca1c308a3fd7a76ed8fc199b1d78a7d`, from exact tested head `e40671e415a6c506e8bb55876b2c22bf504a12da`.
- Added `TIAResearchDeskInputsProvider` and `TIAResearchDeskService`. The trusted composite input port supplies request-scoped explicit country roles, canonical D03 country evidence bundles, exploratory hypotheses, localized query terms, trusted commodity categories and current descriptive catalogue metadata. The deterministic planner revalidates D03 source/evidence/finding identity, freshness, review status and exact Foundation scope.
- TIAApplication now exposes authenticated `plan_country_desk_search_as` and `run_research_desk_as`. It plans against the exact current TradeRequest, audits the plan, and invokes governed search only when a selected country-role frontier exists. AI_INFERRED-only/no-role plans return without external invocation or usage reservation.
- PostgreSQL composition can inject the trusted Research Desk service. Both service and runtime remain optional/unconfigured by default; no live provider was enabled.
- Exact-head CI SUCCESS: D03 Research Integration (including new service/application tests), Discovery Provider Contracts, Adaptive Country Intelligence, Trade Discovery Evidence Chain, Operational Acceptance, Enterprise Batch, PostgreSQL Conformance, both Census checks and both append-event checks.
- No public HTTP endpoint has been added yet. Next: provide a concrete trusted inputs adapter over current TIA request/country identity, D03 evidence and source catalogue, product taxonomy and localization ports; then expose a request-bound authenticated API that accepts no internal handoff or caller-asserted verified evidence. Keep provider activation and all external side effects Owner-gated.

## 2026-12-26 — PR #2210 merged: authenticated TIA application Country Desk orchestration

- PR #2210 merged as `92f391ea73ec5f85a3d78c41c313f4adb196c291` from exact tested head `bfcf97aa68d677abc5dd08881a9084370af8f1e8`.
- `TIAApplication.run_country_desk_search_as` now provides the authorized application entrypoint for the governed Country Desk path. It requires Foundation `tia.discovery.run` authorization, a TradeRequest in `IN_DISCOVERY`, exact request ID/version binding, bounded idempotency and correlation identifiers, and deployment-composed Group runtime plus exact provider ID/version.
- Provider identity is not caller-selected. The Group `GovernedResearchSearchRuntime` owns provider selection, reservation, invocation, usage receipt verification and settlement. The application does not hold the TIA/Foundation database transaction open during external provider I/O; it records the TIA action in a separate transaction after governed execution.
- PostgreSQL TIA composition can receive the runtime/provider binding explicitly. Runtime is optional and fail-closed when not configured. This is not provider activation or production provider policy configuration.
- Exact-head checks passed: D03 Research Integration Contract Tests (including 4 new application/composition tests), Enterprise Batch Acceptance, PostgreSQL Conformance, TIA Operational Acceptance, both Census checks and append-event checks. The Country Desk direct-registry/governed composition suite passed 8 tests; application suite passed 4 tests.
- No credentials, live search, paid usage, target-site retrieval, evidence persistence, model transfer, supplier communication or deployment occurred.
- Next engineering step: integrate adaptive country-map and localized query-plan construction into the authenticated request workflow so users invoke an actual trade-research desk, not an internally supplied handoff. Keep search leads visible as LEAD_ONLY; do not collapse source retrieval (D03), model processing authorization, or AD-058 supplier communications into the search permission.

## 2026-12-26 — PR #2211 merged: evidence-led TIA Research Desk orchestrator

- PR #2211 merged to `main` by squash as `118cf21d91034db51d8215606af429435da69b7b`, from exact tested head `3172d9965f39f283e85e9481aebe15559212a719`.
- Added `src/tia/discovery/research_desk.py` with a pure TIA-owned planner composing current TradeRequest specification, explicit country-role constraints, exact D03-reviewed country claims, AI_INFERRED/UNKNOWN hypotheses, localized query terms, trusted commodity categories and descriptive D03 source-catalogue metadata.
- Verified country roles are projected only by `project_country_market_claim` from exact source/evidence/finding records and versions, current freshness, approved source status and exact TradeRequest Foundation scope. Caller-asserted SOURCE_VERIFIED/SUPPLIER_CONFIRMED hypotheses are rejected.
- AI_INFERRED/UNKNOWN hypotheses remain exploratory/deferred and cannot create selected country roles alone. No selected role returns an inspectable `NO_SELECTED_COUNTRY_ROLES` plan and no search handoff.
- The orchestrator builds adaptive country map → D03 catalogue coverage → localized query handoff. Zero catalogue targets still produces the declared query frontier and visible uncovered denominator; catalogue metadata remains descriptive and does not grant target retrieval.
- Product specification terms are projected from TradeRequest fields (grade/intended use, percentages and other requirements). Country identity, commodity categories and localized terms remain explicit trusted inputs; no aliases or translations are fabricated.
- Exact-head CI SUCCESS: Adaptive Country Intelligence suite (62 tests), Discovery Provider Contracts, D03 Research Integration, Trade Discovery Evidence Chain, Enterprise Batch, PostgreSQL Conformance, both Census checks and both append-event checks.
- Next: compose a TIA-owned Country Desk service around this planner and authorized `TIAApplication.run_country_desk_search_as`, supplying country identity resolution, D03 country-claim reads, commodity classification, localization and current catalogue metadata from trusted ports. Only then expose a public authenticated API; do not accept caller-fabricated verified claims or internal handoffs. Keep provider activation and all external side effects Owner-gated.

## 2026-12-26 — PR #2210 merged: TIA application governed Country Desk orchestration

- PR #2210 merged to `main` by squash as `92f391ea73ec5f85a3d78c41c313f4adb196c291`, from exact tested head `bfcf97aa68d677abc5dd08881a9084370af8f1e8`.
- `TIAApplication` now accepts an optional Group-owned `GovernedResearchSearchRuntime` plus exact deployment-configured provider ID/version. Partial configuration is rejected; absent runtime fails closed.
- Added authorized async `run_country_desk_search_as`: requires `tia.discovery.run`, a TradeRequest in `IN_DISCOVERY`, and a Country Desk handoff bound to the exact current request ID/version. Provider identity is not caller-selected. Idempotency and correlation inputs are bounded.
- External provider invocation runs outside the TIA/Foundation DB transaction. The application reads and authorizes in a short UoW, invokes the governed Group runtime, then writes the TIA action audit in a separate UoW. Group remains responsible for Business-scoped usage reservation, provider receipt verification, settlement and provider usage audit.
- PostgreSQL TIA composition can inject the exact runtime/provider binding only when explicitly configured; no runtime/provider is configured by default.
- Exact-head CI SUCCESS: D03 Research contract tests (including 5 Group runtime tests, 8 Country Desk composition tests and 4 application/PostgreSQL composition tests), Operational Acceptance, Enterprise Batch, PostgreSQL Conformance, both Census checks and both append-event checks.
- No HTTP endpoint was added. The next step is a TIA-owned research-desk orchestrator that derives the adaptive country map and localized query handoff from the current TradeRequest and evidence-backed country signals, then calls this authorized application method. Do not accept caller-fabricated internal handoffs as a public API payload.
- No provider activation, credentials, live search, paid usage, target-site retrieval, evidence persistence, model transfer, supplier communication or deployment occurred.

## 2026-12-26 — PR #2208 merged: TIA Country Desk governed search composition

- PR #2208 merged to `main` by squash as `9082413cf6079f8cc31bdf351bef30095cb10a08`, from exact tested head `c86a6abd41bc9fc5455ec28123cc2ae9e8d7cc16`.
- TIA `execute_country_desk_search_governed` now builds the exact Group SearchRequest and invokes `GovernedResearchSearchRuntime` with exact provider ID/version, Business, actor, task, correlation and idempotency context. It returns the projected lead-only search result, complete query coverage, verified usage receipt, reservation ID and settlement status.
- The old synchronous direct adapter entrypoint remains explicitly documented as deterministic fixture/compatibility-only and non-metered. Its Group registry selection path now enforces exact provider ID/version, `web_search` capability and public classification; no implicit provider version.
- Repaired a previously inconsistent Country Desk registry-selection seam and added direct-registry plus governed-runtime composition tests. The governed integration regression proves partial query success/failure survives composition, the lead remains `LEAD_ONLY`, and the usage receipt/reservation settles.
- Wired the Country Desk tests into both D03 Research Integration and Discovery Provider CI. Exact-head checks SUCCESS: Country Desk direct-registry/governed integration tests (8 tests), Discovery and Website Provider Contracts, D03 Research Integration Contracts (including Group runtime tests), Adaptive Country Intelligence, Trade Discovery Evidence Chain, PostgreSQL Conformance, Enterprise Batch, both Census checks and both append-event checks.
- No provider was activated; no credentials, live search, paid usage, target-site retrieval, evidence persistence, model transfer, supplier communication or deployment occurred.
- Next: wire the governed Country Desk entrypoint into the authenticated TIA discovery application/workflow so actual request execution uses the Group runtime by default; resolve provider usage policy and audit factories from approved Business-scoped configuration, preserve the public-only search provider boundary, and keep D03 target-site retrieval, model transfer and AD-058 supplier communication separate. Do not switch the application to the unmetered synchronous compatibility path.

## 2026-12-26 — PR #2207 merged: governed Group Research search runtime

- PR #2207 merged to `main` by squash as `ae19d2b20e5d87f33f42468aa33dc5b5d647935c`, from exact tested head `43e363fbfccedd8b47fdd2f516c61aa5640c1cd9`.
- Added `src/group_operating_systems/research/search_provider_runtime.py` and exported it from Group Research. `GovernedResearchSearchRuntime` resolves the exact provider/version/capability/public-classification registration, requires an adapter exposing `search_with_usage`, derives a stable Business/provider/version-scoped hashed attempt/reservation identity, and composes the existing `GovernedProviderExecutor`.
- The adapter must return `SearchProviderInvocation` containing a normalized `SearchResponse` plus opaque raw provider usage evidence. A mandatory injected provider-specific verifier must bind evidence to provider/version/service/attempt/request/plan and return the exact typed `ProviderUsageReceipt`; no normalized receipt alone is treated as proof of provider origin.
- Reservation, pre-invocation audit, release-before-invocation, ambiguous-outcome retention, receipt verification and settlement use existing governed execution contracts. Exact audit-event factories are mandatory injection points; production D05/Foundation action mapping is not supplied by this PR.
- Search response validation intentionally occurs after accounting so an invalid result cannot turn a consumed provider call into unmetered usage. Valid partial query states remain governed by the existing SearchResponse contract.
- Added five deterministic tests and wired them into `.github/workflows/tia-d03-research-integration.yml` using `asyncio.run` (no new pytest async plugin dependency). Exact-head CI SUCCESS: Research/D03 contract suite (261 tests, 16 skipped), the five new runtime tests, Evidence Capture Integration, Trade Discovery Evidence Chain, PostgreSQL Conformance, Enterprise Batch Acceptance, both Census checks and both append-event checks.
- This remains a reference composition seam, not a production provider activation: no provider-specific cryptographic verifier/trust root, concrete search adapter, durable hosted usage guard, production D05/Foundation audit mapping, provider terms/retention profile, credentials, live search, paid usage, target-site retrieval, model transfer, supplier communication or deployment was activated or performed.
- Next: add provider-specific terms/quota/retention/data-classification profiles and a real evidence verifier only for an Owner-authorized provider; bind the runtime to the exact approved D05 usage actions and durable outbox/read-back path; then integrate TIA Country Desk through this runtime without losing partial query outcomes or lead-only semantics. Keep target-source D03 retrieval, model transfer and AD-058 supplier communication separate.

## 2026-12-26 — PR #2206 merged: governed Research Search invocation crosswalk

- PR #2206 merged to `main` by squash as `86e0668e78de32a9ac9a63e0a2bb50a90232be7a`, from exact tested head `718665c638257cc0341248e2d7017d3d961e5b84`.
- Added `docs/implementation/TIA_RESEARCH_SEARCH_GOVERNED_INVOCATION_CROSSWALK_2026-12-26.md`, documenting the current Group Research registry/Country Desk boundary and the existing `GovernedProviderExecutor`, Business-scoped usage guard, TIA provider usage audit/reconciliation pattern, exact D05 EC-09 action scope, and required provider-specific usage-evidence verification.
- Exact-head checks completed SUCCESS: Enterprise Batch Tests and both append-event checks. No runtime/provider/policy/credential/external-call/paid-usage/deployment change was made.
- Critical design constraint: current `SearchResponse.usage_units` is insufficient for financial settlement; no zero-cost assumption, invented cost, or unverified typed receipt may be accepted. Ambiguous invocation retains reservation and enters reconciliation. Search provider usage, target-site D03 retrieval, model transfer and supplier communication remain separate gates.
- Next engineering task: implement a Group-owned Research Search invocation runtime that resolves exact registry identity, applies Business-scoped provider usage policy, reserves before invocation, verifies provider-specific receipt evidence before settlement, preserves query-level partial outcomes, and uses only exact approved D05 usage audit actions. Reuse existing governed execution contracts where their semantics fit; do not duplicate a TIA-local registry or confuse GroupToolBroker with an external provider broker.
- Production provider activation, credentials, live external search, paid usage, model transfer, supplier communication, deployment and cutover remain Owner-gated.

## 2026-12-26 — PR #2205 merged: Group Research search-provider registry

- PR #2205 merged to `main` by squash as `f8fecc68b8cb8fa44803f069d24b10ae5cd0c245`, from exact PR head `134d7aebf14b1363f6d5c7f9f9d42d4baf4afb1c`.
- Added a narrowly scoped Group-owned Research search-provider registry with immutable registrations, exact provider ID/version identity, capability and accepted-data-classification checks, and enabled/ready/healthy/conformance resolution gates. Registration metadata is not activation and does not provide credentials.
- TIA Country Desk execution can resolve an exact provider ID/version through the Group registry; deterministic direct adapter injection remains available for tests and fixtures. This is a registry/selection seam only: no governed external invocation audit, usage settlement/receipt, production provider adapter or generic Group-wide provider lifecycle broker is implemented.
- Repaired the #2204 early-stop/interrupted query tests so unittest discovers them as test-class methods.
- Exact PR-head checks observed SUCCESS: TIA discovery provider contracts, Enterprise Batch Tests, Evidence Capture Integration, Contract Tests, both Census checks, Trade Discovery Evidence Chain, Adaptive Country Intelligence, PostgreSQL Conformance and the completed pre-merge append-event checks. The additional post-merge append-event job `160781918405` subsequently completed SUCCESS (all three steps, including repository-ledger append, completed); post-merge Census and append-event checks on merge commit `f8fecc68b8cb8fa44803f069d24b10ae5cd0c245` also completed SUCCESS.
- The merge does not activate a provider, add credentials, perform external search calls, retrieve target pages, persist/verify evidence, transfer data to models, contact suppliers, incur paid usage or deploy production.
- Next: verify the queued post-merge append-event check; then implement the separate Group-owned governed Search provider invocation/usage/audit runtime around the registry, preserving query-level partial outcomes and provider-level controls. Inspect and reuse existing governed execution contracts only where their exact semantics fit; do not equate GroupToolBroker with an external provider broker. Keep source-domain D03 retrieval policy scoped to target-site retrieval/capture, not lead discovery.
- Production authority, source grants, model-processing authorization, supplier communication, paid usage and deployment gates remain unchanged.

## 2026-12-26 — TIA progressive discovery / non-blocking source policy

- Added `docs/architecture/TIA_PROGRESSIVE_DISCOVERY_AND_NON_BLOCKING_SOURCE_POLICY_2026-12-26.md` (commit `00018058b7897f24918f3b974707b7f903e0605b`).
- Architectural direction: maximize useful discovery while preserving evidence integrity. D03 target-domain policy applies to the specific protected operation (automated target-site retrieval/evidence capture), not as a global kill switch for the research run.
- Search-provider authorization is provider-level and separate from each discovered target website's D03 source decision. Provider terms/quotas/retention still apply. Query minimization must protect confidential trade data without silently suppressing useful country/product searches.
- Unknown/denied target source remains visible as a lead with LEAD_ONLY / POLICY_UNKNOWN or MANUAL_REVIEW_AVAILABLE status; only that source's prohibited automated retrieval is blocked. Continue alternative sources, countries, languages, providers and query cells; preserve partial results and failures.
- External model transfer (ModelProcessingSourceAuthorizer) and supplier communication (AD-058) remain independent gates.
- Acceptance criteria include non-blocking per-source failures, preserving leads absent retrieval grants, partial-provider failure continuation, cross-country/source isolation, manual-vs-automated distinction, visible coverage denominators and no promotion of snippets/AI inference to verified claims.
- This is an architecture policy direction, not a provider activation or source approval. Next code work should add tests and orchestration behavior proving that a target-source policy failure does not erase discovery leads or stop unrelated cells.
## 2026-12-26 — PR #2201 merged: immutable D03 source-policy decision contract

- PR #2201 merged to `main` as `2aad5134bfeada21c229e6e9453e25d8d2705b31`; this is the verified current main HEAD.
- Added `src/group_operating_systems/research/source_policy_decisions.py`: immutable typed source-policy dimension decisions (TERMS, LICENSE, ACCESS, ROBOTS), exact-source/version/scope/locator/permitted-use/retrieval-mode/purpose decision records, reviewer and reviewer-authority references, record digest/signature references, an authoritative decision-reader port, an authority-verifier port and `D03SourcePolicyDecisionReceiptAdapter` to map an exact, current, authority-verified decision into the existing `SourcePolicyVerificationReceipt`.
- Exported the contracts from the D03 research package. Added `tests/test_d03_source_policy_decision_records.py` for positive mapping and fail-closed missing-record, signature/reviewer-authority rejection, source-version mismatch, policy-reference mismatch, expiry and rejected-dimension cases.
- Updated `.github/workflows/tia-d03-research-integration.yml` so the new test is included in the dedicated D03 contract batch and path filters.
- Exact-head checks on branch head `489dc6e5ead752dcadcb2641ad7bd58c39d6122b`: D03 Research Integration Contract Tests run `51993485313` SUCCESS (261 tests, 16 skipped); Final Enterprise Batch run `51993485367` SUCCESS (1,082 tests, 16 skipped); PostgreSQL Persistence Conformance run `51993485296` SUCCESS; D03 Evidence Capture run `51993485347` SUCCESS; Trade Discovery Evidence Chain run `51993485307` SUCCESS; DB2-L AST Census run `51993485327` SUCCESS; W1 D05 Census run `51993485379` SUCCESS; Project Activity Ledger run `51993485300` SUCCESS.
- Trust boundary remains explicit: this is a typed decision-record contract and adapter seam, not a production verifier. No cryptographic trust root/key implementation, reviewer-authority resolver, immutable decision-record repository, evidence-byte read-back verifier, source-specific policy conclusion, source grant, network fetch, model transfer, provider activation or deployment was added. The injected authority verifier must actually authenticate digest/signature, reviewer qualification and revocation/currentness; the evidence reader must verify the exact policy evidence bytes against their SHA-256.
- D03 remains manual-only until authoritative production ports and Owner-authorized source-specific decisions/grants exist. `ModelProcessingSourceAuthorizer` remains a separate absent production authority. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; no production readiness or gate closure is implied.

## 2026-12-26 — PR #2175 merged: typed Foundation audit and Intake outbox crosswalk

- PR #2175 merged as `2fdb3e5f0dd7d5b2edd41b85623af3ccbac03260`; exact validated head `85ffbf56878684ec45a9ab6111aef8c45f67c91a`.
- Source reconciliation confirms existing typed Foundation append/read-back on `audit_events`, and a TIA ToolBroker source-outbox/relay pattern. ToolBroker's implementation is fixed to `tia.tool.invoke`; only its architecture is a candidate for Intake.
- Generic PostgreSQL UoW reference (`postgres-uow:<uuid>`) does not match Foundation audit's connection/XID reference (`pg-uow:<connection-id>:<xid>)); direct staged append cannot be assumed.
- Candidate future Intake design: persist immutable mapping revision and immutable source audit intent in one caller-owned TIA transaction, then relay to Foundation typed append with exact read-back and explicit PENDING/DELIVERED/QUARANTINED/UNKNOWN semantics. Requires D02/W1 acceptance; no cross-store atomicity claimed.
- Exact-head Project Activity Ledger run `51868444123` succeeded. Documentation-only; no code tests or Enterprise Batch Acceptance claimed.
- No Intake outbox/schema/relay, audit producer, permission, grant, code or persistent write implemented. Issue #2170 OPEN/BLOCKED; W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED; D03 source-policy/transfer authorities absent; PostgreSQL Agent Runtime NON_ACTIVATABLE.

## 2026-12-26 — PR #2174 merged: separate mapping permission and producer event

- PR #2174 merged: `cb7e574af33de7376261734a19cbd41636384349`; validated head `9ff358e53a30bf0390845bcb79736f9b8d83c3c8`.
- Updated the D05 decision request with a precise distinction between the proposed permission `tia.intake.payload_mapping.write` and candidate successful business event `tia.intake.payload_mapping.create` on resource `tia_intake_payload_mapping_set`.
- Current D05 EC-08/FND062 decisions enumerate exact actions only; unlisted actions remain UNKNOWN / NOT_PROVABLE. The new mapping event is only a recommendation awaiting D05 disposition, not an approved event.
- Project Activity Ledger run `51868309325` succeeded on the exact head. Documentation-only; no code tests or Enterprise Batch Acceptance claimed.
- No permission registration/activation/grant, audit producer, source/schema/API change, persistent write or production activation. Issue #2170 remains OPEN/BLOCKED; W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED; D03 source-policy and model-transfer authorities remain absent; Agent Runtime NON_ACTIVATABLE.

## 2026-12-26 — PR #2173 merged: canonical Intake mapping-writer boundary

- Merge: PR #2173, `8d6e95c810c25efe07092c3173c9f5e3ea48c3fa`; validated PR head `ea7f304951e189a813fa25200e5e2f15c3edb2d3`.
- Added source-grounded crosswalk `docs/implementation/TIA_INTAKE_MAPPING_WRITER_CANONICAL_APPLICATION_BOUNDARY_CROSSWALK_2026-12-26.md`.
- Canonical application seam: extend existing `TIAApplication`; do not create a parallel Intake application service. Existing Intake signal/mapping repositories are currently not injected into that facade; no production mapping writer was found.
- `PostgreSQLIntakePayloadMappingRepository.save_for_request` accepts caller-provided classifications without trusted context, permission or trusted policy/evidence receipt. Existing authenticated host enqueue authority does not authenticate the mapping writer.
- Existing `TIAApplication._audit` is legacy UUID-based and does not provide typed append acknowledgement/read-back/correlation. W1/D02 transaction and audit contract remains open; do not claim atomic acceptance by reusing the legacy helper.
- PR exact-head Project Activity Ledger succeeded. No Enterprise Batch Acceptance or tests are claimed; PR was documentation-only.
- D05 disposition of proposed `tia.intake.payload_mapping.write` and EC-02/EC-04/EC-08 mapping remains pending. No catalogue registration, activation, role mapping or grant occurred.
- Issue #2170 remains OPEN/BLOCKED. W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED; concrete D03 SourcePolicyVerifier and ModelProcessingSourceAuthorizer remain absent; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

## 2026-12-26 — PR #2172 merged: D05 mapping permission decision request

- PR #2172 merged: `e9747e959946759897c88eefb13b53d7479f6fee`; decision-request document `docs/implementation/TIA_INTAKE_PAYLOAD_MAPPING_PERMISSION_D05_DECISION_REQUEST_2026-12-26.md`.
- The packet requests D05 disposition of proposed `tia.intake.payload_mapping.write`, including exact action/resource/scope, EC-02 authorization outcomes, EC-04 catalogue lifecycle, unresolved EC-08 business producer classification, Owner-reserved status, role/grant/SoD prerequisites and audit/transaction semantics.
- No D05 decision is claimed. EC-02/EC-04 event-class decisions are boundaries only; they do not approve this permission. EC-08 mapping producer classification remains open.
- PR #2171 contract merged at `69cf5e57bddc3cc3ce91e68fa8744e05da2844d1`. The proposed action is not registered, activated or granted. `tia.intake.task.enqueue` remains unchanged and cannot substitute.
- Issue #2170 remains OPEN/BLOCKED at the formal D05 authority gate. No code, schema, migration, catalogue state, role mapping, grant, production write, provider call or external transfer changed.
- Next: obtain exact D05 disposition, then separately follow Foundation catalogue DRAFT/Owner-only activation and EC-02 role/grant governance if approved. Continue canonical Intake writer implementation only after authority and transaction/audit conditions are settled.
- W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

## 2026-12-26 — PR #2171 merged: Intake mapping-write permission contract

- Owner direction: prepare a dedicated permission design for Intake payload-mapping creation, separate from `tia.intake.task.enqueue`; no activation or grant was authorized by this direction.
- PR #2171 merged to `main`: `69cf5e57bddc3cc3ce91e68fa8744e05da2844d1`. Documentation-only; new contract `docs/implementation/TIA_INTAKE_PAYLOAD_MAPPING_WRITE_AUTHORITY_CONTRACT_2026-12-26.md`.
- Proposed action `tia.intake.payload_mapping.write` remains PROPOSED only: not registered in Permission Catalogue, not activated, not granted. No source-code, schema, migration, API, runtime or production data changes.
- Contract covers fresh Foundation `TrustedRequestContext`, exact Business scope, canonical Intake application service, trusted signal/request/hypothesis/D03 evidence readback, policy-derived field classifications, immutable mapping versions, idempotency, transaction/audit atomicity and verified host consumption.
- Foundation governance split confirmed from current source/decisions: `permission_catalog.create/transition` is EC-04; role mapping and individual grants are EC-02; Owner approval request/record is EC-03. The existing D05 class decisions do not approve this individual permission. Exact action semantics and event/resource mapping need D05 disposition before catalogue registration. Owner-only activation and grants remain separate.
- Existing `tia.intake.task.enqueue` semantics remain narrow and unchanged. Do not reuse it for mapping writes or automatically activate the proposed action.
- PR was documentation-only; no tests were run. Mergeability was confirmed before merge. No production catalogue state was inspected; no permission registration, activation, grant, authenticated writer, schema/migration, provider call, external transfer or production activation occurred.
- Issue #2170 remains OPEN/BLOCKED at the Foundation/D05 authority gate. D03 source-policy verifier and model-processing transfer authorizer remain independent prerequisites.
- Production gates unchanged: W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 26 December 2026 (Intake/runtime D03 identity):** PR #2166 merged at `c19383e697758418e127390f1d2caa9fe6b950fe`; exact-head runtime, PostgreSQL conformance, Enterprise Batch, DB2-L census, W1 D05 census and Project Activity Ledger checks passed. Follow-up PR `feat/tia-intake-runtime-provenance-identity-guard-2026-12-26` requires AuthenticatedIntakeTaskHost to share the exact `PostgreSQLD03TaskProvenanceComposition` held by the routed runtime, closing the enqueue-plan vs execution-resolver composition seam. Runtime remains NON_ACTIVATABLE. D03 concrete SourcePolicyVerifier and model-processing transfer authorizer remain unimplemented/injected prerequisites; no live Gemini request or provider transfer. See `docs/implementation/TIA_INTAKE_RUNTIME_D03_PROVENANCE_IDENTITY_GUARD_2026-12-26.md`.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 26 December 2026 (D03 provenance/runtime composition):** PR #2165 merged at `d5322a6dc330b3022f90630f7d2f9c0199c42fe3`; Enterprise Batch Acceptance, Project Activity Ledger and append-event checks all succeeded on its exact head. Current-main source review found the authenticated Intake/D03 provenance pipeline already includes immutable PostgreSQL task provenance plans, D03 byte-readback and exact-task classification attestation, but PostgreSQL runtime composition did not enforce that the routed executor used the same provenance resolver. PR in progress: `feat/tia-postgres-d03-provenance-runtime-binding-2026-12-26`; it adds exact composition identity checks and focused tests, retaining NON_ACTIVATABLE. See `docs/implementation/TIA_D03_PROVENANCE_POSTGRES_RUNTIME_BINDING_2026-12-26.md`. Concrete production D03 SourcePolicyVerifier and production byte reader remain absent/gated; W0 ACTIVE, W1/#521 OPEN/BLOCKING W2, DB2-L/#1358 and TIA Production/#455 OPEN/GATED.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 26 December 2026 (RFQ transaction / approval / typed-audit design):** PR #2164 merged as `32b7a3e24594e56e04a02c0ddfe61a3e21614c96`. Exact-head Project Activity Ledger and Final Enterprise Batch Acceptance succeeded; the enterprise batch included the D01-D09 acceptance suite. New docs-only design proposal: `docs/implementation/TIA_RFQ_TRANSACTION_APPROVAL_TYPED_AUDIT_CONTRACT_2026-12-26.md`. It defines (a) an explicit canonical PostgreSQL UoW ↔ Foundation connection/XID transaction-reference binding, (b) EC-03 approval binding to exact RFQ version + lineage + digest, and (c) a stable TIA EC-08 typed RFQ audit producer with D04/D05 acceptance still open. No code/schema/API/permission/persistent write/audit producer/approval behavior/external dispatch/production activation was changed or authorized. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN / GATED; PostgreSQL Agent Runtime NON_ACTIVATABLE.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 26 December 2026 (RFQ lineage crosswalk):** After PR #2163 merged (`b09a0087dba4d26e9309a8920bfbfb64f713c99b`), a source-grounded design crosswalk was prepared. Important current-main correction: PostgreSQL FoundationAuditAppendPort now exists on the existing audit_events system-of-record table; however, its connection/XID transaction_ref differs from the UUID transaction_ref generated by PostgresRepositoryUnitOfWorkFactory, so a common binding contract is required. TIA RFQ approval handoff still uses legacy _audit and ApprovalRequest `APR-RFQ-{rfq_id}` does not bind rfq_version + lineage_id + content_digest; RFQ storage is a current versioned projection, not append-only revision history. Crosswalk is documentation-only; no schema/write/API/permission/audit/approval behavior authorized. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN / GATED; PostgreSQL Agent Runtime NON_ACTIVATABLE.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 26 December 2026:** PR #2162 merged to main as `f3db5bf12962a5bb13d7cdb7cf187ae55e3052ef` from exact validated head `8417132d80f5a84e3b1f2ebc967bd6388a7d6153`. Exact-head Project Activity Ledger run `51853621443` and Final Enterprise Batch Acceptance run `51853621536` succeeded. The RFQ match-lineage contract is design-only: immutable RFQ-version lineage, exact match/evidence snapshots, approval binding to version + lineage + digest, one caller-owned RFQ/lineage/audit transaction, CAS/idempotency/recovery and no fabricated legacy history. No schema, repository, persistent write, API, permission, audit producer, approval dispatch or production activation was authorized. Next: crosswalk this proposal against actual Group D05/W1 audit, Foundation identity/scope, DB2-L transaction/migration and existing approval contracts. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN / GATED; PostgreSQL Agent Runtime NON_ACTIVATABLE.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 25 December 2026:** PR #2161 merged as `95943ca0c301c06688ce6c7364e049b32369528c`; exact-head Project Activity Ledger and Final Enterprise Batch Acceptance succeeded. Latest feature slice remains PR #2160 (pure RFQ match/evidence preparation packet, deliberately non-persistable). A design-only proposal now exists at `docs/implementation/TIA_RFQ_MATCH_LINEAGE_PERSISTENCE_CONTRACT_PROPOSAL_2026-12-25.md`, defining immutable lineage per RFQ version, exact match/evidence snapshots, atomic RFQ+lineage+audit write, approval binding to exact version/digest, CAS/idempotency/recovery and legacy no-fabrication. It is not authorization for schema, repository, persistent writes, API, permissions, audit producer, approval dispatch or production activation. Next review against current W1/D05, DB2-L and Group approval/audit contracts. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN / GATED; PostgreSQL Agent Runtime NON_ACTIVATABLE. Do not implement persistence until all gates are accepted and Owner explicitly authorizes scope.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 25 December 2026, after PR #2160:** PR #2160 merged to `main` as `aa88924b9b7a5535b32e794999901a015ed6a604` from exact validated head `a1f51b8e11d1548acfd33bdddff5af1a20842c78`. It adds pure `RFQDraftPreparationPacket` composition: exact-scope `TradeMatchPacket` + matching `CounterpartyProfile` + new human-authored `RFQDraft` + complete evidence records. It rejects non-potential matches, wrong request/counterparty/scope, wrong buyer/seller direction, closed/on-hold requests, rejected/archived counterparties, non-DRAFT/submitted RFQs and missing/cross-scope evidence. It preserves the full match packet, product identity ref, capability assertion IDs and evidence IDs. Exact-head TIA Operational Acceptance, TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, W1 D05 AST Census, TIA DB2-L AST Census and Project Activity Ledger all succeeded. Important limit: preparation packet is deliberately non-persistable because current RFQDraft storage does not preserve match/evidence lineage. No repository, schema, API, permission/audit/UI, approval submission or external dispatch behavior was added. Human review is mandatory; no commercial terms are inferred. Next: design the durable RFQ lineage persistence/API/audit contract, but do not implement or activate production writes until W1/#521, DB2-L/#1358 and TIA Production/#455 gates are accepted. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN / GATED; PostgreSQL Agent Runtime NON_ACTIVATABLE. D07 runtime linkage and AD-058 external interaction remain design-only until their gates/approvals.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 25 December 2026, after PR #2158:** PR #2158 merged to `main` as `93c61b3d42c34340c7d5e6debea348e929e579f7` from exact validated head `453fc378d2c00eae70707ef37010b9fb8b7201c1`. It adds immutable non-binding NegotiationProposal/NegotiationTerm records and an append-only NegotiationEvent timeline anchored to an exact immutable OfferRevision ID. Supplier quote revisions remain distinct from buyer/TIA/supplier counterproposals. Proposal/event linkage, scope, ordering, clarification/counterproposal references and lifecycle transitions are validated. `PROPOSAL_ACCEPTED_FOR_NEXT_STEP` is workflow-only, not legal acceptance, contract, order, payment or shipment authority. Exact-head TIA Operational Acceptance, TIA PostgreSQL Persistence Conformance (run 51851561122), Final Enterprise Batch Acceptance, W1 D05 AST Census, TIA DB2-L AST Census and Project Activity Ledger all succeeded. This is code/test evidence, not production acceptance. No persistence, migration, API, permission/audit producer, UI, external message, RFQ dispatch, expiry enforcement or production write behavior was added. Next: inspect and implement the narrow composition of the existing buyer/seller match assessment into candidate review and RFQ draft preparation, preserving exact request/counterparty/product/evidence scope and human approval; do not create another matcher or RFQ engine. Keep it non-binding and avoid a disconnected persisted draft whose match provenance is lost. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN / GATED; PostgreSQL Agent Runtime NON_ACTIVATABLE. External dispatch, live retrieval/transfer, paid usage, credentials, deployment, cutover and production release remain unauthorized.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 25 December 2026, after PRs #2153–#2156:** Current main feature baseline is `5bced0918bd775c848e28028e068aed2a0d54d71`. PR #2153 merged the AI Group ↔ TIA operative trade lifecycle matrix. PR #2154 merged the pure, immutable, non-persistent, non-binding buyer/seller potential-fit assessment and buyer-first/seller-first/balanced request direction. PR #2155 merged the cross-repository conflict audit and reconciled stale provider/status and TIA/D07 ownership records. PR #2156 merged the pure immutable OfferRevision/OfferRevisionChain domain under DEC-TIA-OFR-003. Offer.version remains the optimistic record version, separate from supplier revision_number; current OfferFactEvidenceLink.offer_version is not a supplier revision ID. No persistent revision ledger or API activation is included.
>
> Exact-head CI for PR #2156 succeeded: TIA Operational Acceptance **355 passed, 14 skipped, 1 warning**; TIA PostgreSQL Persistence Conformance **797 passed, 1 warning**; Final Enterprise Batch Acceptance **1,082 passed, 0 failures, 0 errors, 16 skipped**; W1 D05 AST Census, TIA DB2-L AST Census and Project Activity Ledger succeeded. These are code/test results, not production acceptance.
>
> Current next step: continue safe non-production composition of match assessments into existing candidate review/RFQ drafting and design a separate non-binding NegotiationProposal/NegotiationEvent lifecycle linked to exact immutable OfferRevision IDs. Persistent offer revision history, revision-aware evidence linkage, authenticated write/API composition and D07 association runtime remain gated by W1/#521, DB2-L/#1358 and TIA Production/#455. Continue W1/#521 and D03 production-authority closure in parallel. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE. No live D03 retrieval, provider/model transfer, external RFQ dispatch, automated inbound mailbox ingestion, paid provider use, credentials, deployment, cutover or production release is authorized. External communication and other Owner-reserved actions still require separate explicit approval.
>
> Resume from docs/implementation/TIA_SESSION_HANDOVER.md, docs/implementation/AI_GROUP_TIA_OPERATIVE_TRADE_LIFECYCLE_GAP_MATRIX_2026-12-25.md and docs/implementation/AI_GROUP_TIA_CROSS_REPOSITORY_CONFLICT_AND_MVP_READINESS_AUDIT_2026-12-25.md. PR #2155 reconciled DEC-BASE-007 provider scope and TIA Data Ownership Register wording; PR #2156 resolved OFR-03 pure semantics only. Preserve the AI Group shared-engine / TIA trade-domain boundary and do not restart the architecture discussion.
>
> **AUTHORITATIVE CONTINUATION OVERRIDE — 23 December 2026, after PR #1995:** PR #1995 is merged to `main` as `d23a01315238116bddeeec321e8b18f446d49a86`. It adds `src/tia/agents/task_payload_classification.py` and focused tests. The contract computes a canonical SHA-256 payload digest, requires complete non-overlapping JSON-leaf-path coverage by typed source bindings, binds the attestation to exact task/request/role/input-contract/Business scope/payload, validates time bounds, requires model_processing purpose and explicit provider-transfer permission, and derives the most restrictive source classification. Exact-head checks on `ee41c3daf0d7a33170b43bc8ef157ffdc9ed74b0` all succeeded: TIA Agent Runtime, Enterprise Batch Tests, both Census checks and both Append Event checks. Important limit: this is a resolver/validation contract only, not a concrete trusted D03/Foundation attestor; source/evidence/policy references are trusted-port assertions and are not independently verified by this class. No runtime composition was changed, and the default `FailClosedTaskClassificationResolver` remains BUSINESS_CONFIDENTIAL. No provider transfer, live model invocation, paid usage, credentials, production activation, deployment or release was authorized. Next engineering step: inspect the actual D03/Foundation typed provenance and policy-verification interfaces; implement a concrete adapter only if they can authenticate exact source/version/evidence/policy/purpose/transfer permission. Otherwise document the missing API and retain fail-closed behavior. Runtime injection already accepts the `TaskClassificationResolver.resolve(task)` protocol, so composition can be wired once a genuine trusted attestor exists. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING; DB2-L #1358 and TIA Production #455 OPEN / GATED; full PostgreSQL Agent Runtime remains NON_ACTIVATABLE. Historical snapshots below are retained for lineage and do not override this update or live GitHub evidence.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 22 December 2026, after PR #1982 and current PR #1983 branch work:** This checkpoint's original snapshot and several historical sections predate merged work; do not use their older claims that the ToolBroker outbox is unwired. PR #1948 connected the PostgreSQL ToolBroker invocation ledger and typed source audit outbox atomically; PR #1953 added the PostgreSQL ToolBroker composition factory. PRs #1955/#1958 cover exact Foundation primary read-back recovery and the actual Foundation audit store. PR #1959 adds D05 effect classification/Witness gate; #1962 adds the TIA-specific witness coordinator and migration 0021. PRs #1974/#1976/#1978 harden checkpoint verification, signing-key binding, UNKNOWN handling and monotonic epoch transition. PR #1980 defines provider-neutral CP-01..CP-24; #1981 adds deterministic CAS fault harness; #1982 adds synthetic restore/anchor model. PR #1983 adds synthetic CP-19/20/22, explicitly leaves CP-21 unmodeled because the current port has no transaction API, and defines CP-24 provider-drill evidence template. Its latest exact-head CI failure was a CP-22 fixture inconsistency (the test configured primary as current while expecting stale); latest branch commit corrects that fixture and awaits exact-head CI. The CP-24 drill has not run. None of these establish a real independent production witness, real provider restore/failover, Foundation cross-domain acceptance, or production readiness. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING; DB2-L #1358 and TIA Production #455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE. Next focus after #1983: integrated PostgreSQL Agent Runtime vertical slice and Foundation workload identity/transaction acceptance. No paid provider, credentials, live source retrieval/transfer, deployment, cutover or production release is authorized.

# TIA Owner Execution Checkpoint — 22 December 2026

**Snapshot:** 22 December 2026, after PR #1946 fixed EC-08 producer action/outcome contract  
**Repository:** `hookaahookaa1-cyber/AI-Group-Enterprise-Platform`  
**Default branch:** `main`  
**Latest verified code baseline:** `bb884f6a72a85b87111dd6e1015848a6786d839a`  
**Authority:** TIA-DEC-2026-12-20-02; TIA-DEC-2026-12-10-01; TIA-DEC-2026-12-20-04; DEC-AUTH-001..004 and other applicable Owner decisions.

## Current continuation snapshot — 22 December 2026 (after PR #1946)

- Latest verified merged code baseline: `bb884f6a72a85b87111dd6e1015848a6786d839a`.
- PR #1932 remains the bounded PostgreSQL worker-loop incident recovery proof using actual PostgreSQL task/reconciliation/incident/notification stores and Foundation workforce enumeration; Foundation workload authorization and synthetic recipient queue remain controlled test dependencies.
- PR #1942 merged as `76d015021540a5a7f82fe676cc0202c9cdda6cc8`: typed Foundation append/read/resolve port on the existing `audit_events` table. The same-table additive migration component preserves the old v1 history/checksum. No production DB migration.
- PR #1944 merged as `8c204f56ccc6d774459b42c0a9f9699f1ae33cf2`: PostgreSQL TIA ToolBroker source outbox and typed Foundation relay, with immutable canonical envelope bytes, deterministic semantic transition identity and separate delivery state.
- PR #1945 merged as `659257eac8f6f2cd1ab4219626ab7b30a0ee5c30`: exact eight D02-selected outcome allowlist and explicit PostgreSQL conformance workflow coverage for the new outbox test module.
- PR #1946 merged as `bb884f6a72a85b87111dd6e1015848a6786d839a`: fixed `producer_event_name="tia.tool.invoke"`; the selected semantic row is carried in `outcome`.
- Exact-head PR #1946 PostgreSQL Conformance passed **687 tests**, including the outbox module; TIA Runtime, Final Enterprise Batch Acceptance including D01-D09, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger all succeeded.
- The initial PR #1944 conformance run passed 675 existing tests but omitted the new outbox module from the explicit workflow test list. PR #1945 corrected that gap; only the 687-test runs count as outbox-specific conformance.
- Owner accepted the interim Owner-only fail-closed operating model and cached READ_ONLY replay Option A. This is an interim Owner disposition only, not independent D01 or Foundation/Architecture-Security acceptance.
- The Foundation typed port and TIA source outbox/relay are not yet wired atomically into `PostgreSQLTIAToolInvocationLedger` or ToolBroker. The current ToolBroker still uses the legacy `FoundationRegistryToolAuditSink`. Source-transition atomicity and end-to-end restart recovery remain unproven.
- W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE. No production DB migration, live source activation, paid provider usage, credential change, deployment or production release occurred.

## 1. Resume here first

A new TIA conversation must:
1. Read this checkpoint.
2. Read `docs/implementation/TIA_AGENT_QUICK_START.md` and `docs/implementation/PROJECT_CONTINUATION_PROTOCOL.md`.
3. Read `docs/governance/TIA_EXECUTION_DELEGATION.md`, the relevant Owner decisions and Decision Register entries.
4. Fetch live `main`, open PRs, blocker issues and exact workflow results before making changes. This checkpoint is a handoff, not a substitute for live repository evidence.
5. Continue backend/runtime integration and AI Group Foundation dependencies. Do not prioritize dashboard polish.

## 2. Owner direction and execution boundaries

- The Owner is the only human participant and final authority.
- The assistant is delegated as interim cross-functional execution lead and may make routine internal engineering/departmental decisions within the approved strategy, mandates, architecture and governance.
- Integrated work packages are preferred over unnecessary isolated micro-PRs; tests and evidence remain required.
- Owner-reserved: spending, paid services, provider accounts/credentials, live external data transfer or retrieval activation, sensitive permission changes, external correspondence/commitments, contracts, production deployment/cutover/release and formal production gate acceptance.
- No bypass of branch protection, required checks, security, Architecture, W0-W7 or Foundation controls.
- No production agent staffing, reviewer or independent assurance may be invented.
- Free-first, bounded, synthetic/reference-only work continues unless separately authorized.
- The user's current priority is to complete the backend/runtime operating line to a semi-production engineering standard and integrate it with AI Group before professionalizing the Owner Dashboard.

## 3. Verified repository position

- Current `main` at the latest verified code baseline: `bb884f6a72a85b87111dd6e1015848a6786d839a` (PR #1946).
- PR #1815 merged: D03 grant revocation blocks website inspection before adapter side effects. Merge `78affd01d0ca6e6630370c5270f89d1b14095add`.
- PR #1816 merged: D03 retrieval authorization rejects encoded path traversal. Merge `954080a2060da7409e8337f885f0c4a8304537ea`.
- PR #1817 merged: provider-neutral `ModelUsageGuard` protocol; routed executor accepts SQLite/PostgreSQL guards while retaining exact connection-object identity with invocation ledger. Merge `555da93e197b07cc2c740591a99d12e57ecb1b65`.
- PR #1818 merged: PostgreSQL conformance exercises target-bound adapter reservation release before invocation and `OUTCOME_UNCERTAIN` handling after ambiguous provider outcome. Merge `f17c0d3c9acca762ac7a27f46270775a0935ae10`.
- PR #1818 exact-head PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA DB2-L AST Census and Project Activity Ledger were reported successful before merge.
- PR #1807/#1808 preserve commercial-analysis input provenance through persistence/API and request-to-report journey; UNKNOWN required insurance remains incomplete/unranked rather than coerced to zero.
- PR #1809 provides Business-scoped saved-analysis reads using distinct `tia.analysis.read` and audit action. Code/tests exist; production permission catalog/role/subject grant remains unactivated and Owner-governed.
- PR #1810/#1812 provide a narrow saved-analysis detail UI and verify data is cleared on later read denial. This is not a dashboard redesign priority.
- PR #1813/#1814 prove PostgreSQL analysis provenance and a real D03 application-service grant in a synthetic test journey; D03 repository there is in-memory SQLite and does not establish D03 PostgreSQL production persistence.
- PR #1794 records D03 delegated retrieval policy. Automated HTTP retrieval remains candidate-only; no live pilot/source activation, external permission, live fetch, provider transfer or production retrieval is authorized. Open PR #1793 is historical/superseded by #1794 and must not be treated as an active implementation path.

## 4. What is implemented vs what is not

### Implemented and tested (bounded)
- TIA commercial request/offer/analysis/risk/report paths and immutable input provenance.
- Business-scoped commercial analysis read API and audit semantics.
- D03 grant lifecycle and D03-backed authorization seam for TIA website inspection.
- Revocation and URL-path traversal negative tests.
- PostgreSQL TIA business composition helper and PostgreSQL model invocation/usage guard adapters.
- Bounded PostgreSQL incident-recovery composition and worker-loop integration (PR #1932); it remains non-activatable and does not establish the full Foundation audit/runtime contract.
- Foundation typed PostgreSQL append/read/resolve port (PR #1942) and TIA ToolBroker source outbox/relay (PR #1944–#1946), with exact-head PostgreSQL conformance at 687 tests. These are not yet wired into the PostgreSQL invocation ledger or ToolBroker.
- Provider-neutral usage guard protocol and target-bound lifecycle compatibility tests on PostgreSQL.
- Existing portable API/worker launcher shells and test/reference runtime paths.

### Still not proven / not operationally accepted
- No concrete production-reachable Foundation/TIA API or worker factory binding all trusted identity, active permissions/grants, PostgreSQL Agent/Runtime participants, model usage audit relay and durable audit recovery.
- The legacy `build_tia_agent_runtime` remains SQLite-bound. PR #1932 proves a bounded PostgreSQL recovery composition through the existing worker loop, but not a complete production-reachable PostgreSQL Agent Runtime factory.
- No accepted end-to-end PostgreSQL Agent Runtime transaction owner across task store, tool/model invocation ledgers, provider/model usage guards, Foundation typed audit outbox/relay, reconciliation/overrun and live Foundation authorization. The new outbox/relay are not yet wired atomically into `PostgreSQLTIAToolInvocationLedger` or ToolBroker. The PR #1932 worker-loop proof uses controlled Foundation authorization and queue policy.
- D03 grant persistence remains SQLite-backed in the current implementation; no verified production D03 service composition root or PostgreSQL D03 grant repository.
- No live HTTP retrieval, provider call, external data transfer, credentials, paid usage, production permission activation, deployment or production launch.
- A passing synthetic test is not production readiness or operational acceptance.

## 5. Open blockers and dependencies

- Issue #510 — AI Group engine completion before TIA production: OPEN.
- Issue #521 — Foundation shared persistence, audit and workload identity: OPEN; blocking W1/W2 acceptance.
- Issue #1358 — TIA DB2-L Agent/runtime persistence and cross-store audit consistency: OPEN.
- Issue #455 — TIA production controls/acceptance: OPEN and gated.
- Issue #417 — governed TIA model routing/provider adapter execution: OPEN.
- Open PRs at checkpoint include #1793 (superseded historical proposal), #1769, #1756, #1750, #1068 and #904. Reconcile each live before touching it; do not merge stale drafts merely because they remain open.

## 6. Next execution sequence

1. **Completed:** PR #1932 proves the composed PostgreSQL incident-recovery path through `TIAAgentTaskWorker.run_once`, using actual PostgreSQL task/reconciliation/incident/notification stores and Foundation workforce enumeration. It also corrects the provider-usage vs model-usage composition boundary and closes standalone task-store read transactions.
2. Continue the EC-08 typed-audit contract reconciliation: reconcile the accepted D02 source map with D04 minimization/provenance, D05 actor/effect/scope rules, and D01 UNKNOWN/quarantine/escalation/inspection/resolution/restart/cached-replay handling.
3. Do not implement a PostgreSQL `FoundationAuditAppendPort` adapter or migrate the legacy `FoundationRegistryToolAuditSink` until the required Foundation and Architecture/Security contract acceptance is recorded. Keep incident lifecycle history, internal notification actions, external delivery receipts, independent witness durability and EC-08 audit as distinct records.
4. After the audit contract is accepted, implement the smallest compatible PostgreSQL typed-audit append/read-back and recovery slice; retain idempotent source identity, failure recovery and independent-witness requirements. No live relay, external delivery or production activation is implied.
5. Close DB2-L #1358 only with evidence for actual composition, ownership, recovery and audit semantics; then re-evaluate TIA Production #455.
6. Keep the Owner Dashboard at integration/verification level only until backend capability is real and accepted.

## 7. Required status language

Use separate labels: Designed / Implemented / Tested / Merged / Operationally Accepted / Production Ready. Current state is bounded implementation and test integration, not full PostgreSQL Agent Runtime operational acceptance or production readiness.


## 8. Current-main census addendum — 21 December 2026

- main HEAD is 9dc420e1f5f5d39f43a601363722d0da86043259; code behavior remains at f17c0d3c9acca762ac7a27f46270775a0935ae10 because subsequent commits are continuity documentation only.
- Exact PR #1818-head DB2-L AST workflow 50718335561 succeeded and uploaded artifact tia-db2l-dependency-census (artifact 17403835620). Census: 387 source Python files, 379 test/reference files, 413 files with SQLite/PostgreSQL/connection/transaction/target-symbol indicators.
- The bounded scan found 82 source files importing sqlite3 across src/tia, src/group_foundation and src/group_operating_systems; 21 are under src/tia, and 8 are specifically under src/tia/agents: invocation_ledger.py, model_invocation_ledger.py, model_usage_audit.py, model_usage_governance.py, runtime.py, sqlite_reconciliation.py, sqlite_usage_overrun.py, task_store.py.
- No source call-site construction was found for the inspected PostgreSQL Agent/Runtime adapters; their observed constructor call sites remain tests. build_tia_agent_runtime has 11 call sites, all tests, plus its source definition. This does not resolve reflection, dynamic imports, external host wiring or runtime reachability.
- PR #1817 now makes RoutedLLMRoleExecutor accept the provider-neutral ModelUsageGuard protocol, including PostgreSQL implementation, when it shares the exact connection object with the model invocation ledger. PR #1818 exercises the target-bound adapter's PostgreSQL pre-entry release and OUTCOME_UNCERTAIN lifecycle. This is bounded model-execution conformance, not a complete PostgreSQL Agent Runtime.
- build_tia_agent_runtime remains explicitly SQLite-bound: it accepts SQLiteAgentTaskStore, enforces SQLite connection identity, constructs SQLiteModelUsageAuditOutboxRelay, and builds SQLiteTIAReconciliationStore in the separate SQLite overrun helper. ToolBroker audit typed receipt/identity and Foundation workload-auth transaction/recovery remain blocked by #521.
- The census artifact is available in the PR #1818 workflow run; do not rerun it at every conversation start. Reuse this evidence until a source/code change materially changes the census inputs.

**Disposition:** direct-import census refreshed; full Agent/Runtime participant classification, Foundation W1 acceptance, cross-store recovery and production runtime composition remain open.

## 9. Current-main execution addendum — PR #1819/#1820, 21 December 2026

- **Current main:** `3128008f14cf6a10ef1f1d7a2fd6545e2c6155a9`.
- **PR #1819 merged** as `9601831b4c034dfd52cef15d9769dbe46f0bf44b`: refreshed the checkpoint and reconciled the Agent Runtime composition/participant matrices with PR #1817/#1818 and the exact-head DB2-L AST census. Documentation-only.
- **PR #1820 merged** as `3128008f14cf6a10ef1f1d7a2fd6545e2c6155a9`: adds an end-to-end disposable-PostgreSQL test joining `PostgreSQLAgentTaskStore`, durable supervisor claim-intent resolution and the actual `TIAAgentTaskWorker.run_once(supervisor_id=...)` path.
- The PR #1820 test verifies a governed task's exact employee assignment, PostgreSQL task-claim/receipt binding, durable `ACKNOWLEDGED` state before executor entry, exact live attempt/fencing validation, successful task completion, and release of the Group workforce capacity reservation. Exact PR head: `43292c8ae744d33b08f62e7474ed673cc74f1f52`.
- Exact-head PR #1820 checks all succeeded: TIA PostgreSQL Persistence Conformance (**572 passed**), TIA Agent Runtime Tests, Final Enterprise Batch Acceptance, both AST census workflows and Project Activity Ledger.
- PR #1820 also makes the worker execution boundary explicit: only policy-bound tasks pass the claimed worker/attempt identity into Foundation authorization and execution context. A supervisor/claim owner is not silently treated as a task-assigned employee.
- This closes the tested **PostgreSQL task-store ↔ worker supervisor-claim integration seam**. It does not create the PostgreSQL Agent Runtime composition root, real Foundation credential configuration, production workforce/capability repositories, ToolBroker typed audit receipts, D02 replay/session recovery, or production worker factory/deployment.
- The #521 issue history's December 19 B0 claim-acknowledgement gap is superseded by merged PRs #1770/#1774 (caller-correlated claim intent and restart-stable supervisor cursor), with PR #1820 now covering the worker/store integration. Do not reopen that solved implementation slice. W1/#521 remains open for workload-auth replay/session recovery, shared Foundation transaction/audit contracts, typed append/read-back, UNKNOWN operations and recovery.
- Full eight-module classification: `docs/implementation/TIA_DB2L_DIRECT_SQLITE_AGENT_MODULE_CLASSIFICATION_2026-12-21.md`.

**Updated next sequence:**
1. Reconcile the eight-module classification against the indirect imports and the complete participant inventory only where a source change or new runtime binding changes the evidence; do not rerun the same static census at each conversation start.
2. Continue the actual Foundation W1/#521 blockers: typed workload identity/replay/session recovery, typed audit append receipt and exact read-back, transaction ownership, UNKNOWN/quarantine/release and restart recovery. Reuse already-merged B0 claim-intent work.
3. After the required Foundation contracts are accepted, design one dependency-safe PostgreSQL Agent Runtime composition root using the existing adapters; no parallel runtime, duplicate worker launcher or live activation before then.
4. Close DB2-L/#1358 only with evidence for production-reachable composition, ownership, recovery, audit and restore semantics; then re-evaluate #455.
5. Keep dashboard work at backend integration/verification level until the operating capabilities are real and accepted.


## 11. Foundation PostgreSQL typed-audit gap review — 21 December 2026

- Revalidated live `main` at `319713e4a9b745f22c1e50e9f715857eb292c2d1`.
- Added `docs/implementation/TIA_FOUNDATION_POSTGRES_TYPED_AUDIT_PORT_GAP_REVIEW_2026-12-21.md` as a source-grounded comparison of the new `FoundationAuditAppendPort`, existing PostgreSQL legacy `AuditEvent` store, SQLite reference adapter and TIA `FoundationRegistryToolAuditSink`.
- Finding: `PostgreSQLFoundationAuditStore` exposes legacy `append_audit_once` / `lookup_audit_event` over the legacy `audit_events` shape; it does not implement `FoundationAuditAppendPort`. The new SQLite adapter writes a separate `foundation_audit_contract_events` table and is not the authoritative Foundation audit store.
- Finding: TIA `FoundationRegistryToolAuditSink` still emits a fresh UUID per call, collapses scope into one `scope_key`, stores metadata in free-form `reason`, and returns no typed receipt or exact read-back.
- **No runtime/schema change made:** EC-08 producer identity, transition/event mapping, immutable projection, actor/scope mapping, D01 UNKNOWN handling and cross-domain API/UoW acceptance remain open. FND-074 Company Factory identity decisions are not generalized to TIA ToolBroker.
- **Next safe work:** finish the EC-08 producer-specific D02 decision set, reconcile D04/D05/D01, obtain Foundation + Architecture/Security acceptance, then implement one adapter against the authoritative Foundation audit system of record with exact PostgreSQL conformance/recovery tests.
- #521, #1358 and #455 remain OPEN / gated; no production activation or readiness claim.


## 12. EC-08 Foundation typed-audit gap and PR #1822 — 21 December 2026

- **Current main:** `cc76556d24e7eecbe089c4d8b2d404988b2e5cfd`; PR #1822 merged as `cc76556d24e7eecbe089c4d8b2d404988b2e5cfd`.
- PR #1822 documents the source-grounded gap between provider-neutral `FoundationAuditAppendPort`, the legacy PostgreSQL `AuditEvent` repository, SQLite reference adapter and TIA `FoundationRegistryToolAuditSink`. It is documentation-only; no runtime/schema/producer changes.
- Exact PR #1822 head `2bee8f763a460dfa3a0bb8b637d0cf2f838f7719`: Final Enterprise Batch Acceptance **success**; Project Activity Ledger **success**. Merged after both completed successfully.
- EC-08 D02 dependency ledger remains authoritative: generic append/ack semantics are selected for fresh cross-domain review only; producer-specific event rows, event-vs-state-update decisions, stable identity inputs/preimage, immutable projection, API/receipt mapping, UoW ownership and UNKNOWN/recovery remain open.
- Revalidated ToolBroker source: `ToolAuditSink.record_attempt` still returns `None`; current producer attempts `started` before adapter entry and terminal outcomes after operation/ledger processing. The execution ledger and Foundation append state remain distinct. Existing fake-sink tests do not prove a PostgreSQL typed Foundation append path.
- Critical edge: after a successful READ_ONLY operation and completed invocation-ledger record, a terminal audit acknowledgement can be lost. Current source/test behavior keeps execution completed and avoids a second adapter call, but the audit transition still lacks an accepted stable identity and authoritative exact lookup/recovery. Preserve this as a separate unresolved append state; do not infer it from the invocation ledger.
- The detailed source-row proposal and 18-Dec dependency ledger already enumerate the EC-08 branches and blockers. Do not create a duplicate proposal or treat these observations as D02 decisions.
- **Next action:** cross-functional D02 decision work on the existing EC-08 matrix, starting with exact in-scope ToolBroker source rows and event-vs-state-update disposition. Keep unresolved rows explicitly deferred with fail-closed stop rules; no identity algorithm or schema mapping is to be invented by implementation.
- #521, #1358 and #455 remain OPEN / gated. No production activation, live provider use, paid usage, external transfer or deployment authorized.


## 13. PR #1823 merge and EC-08 Owner decision brief — 21 December 2026

- PR #1823 merged successfully as `086ad5a1ddbee0ef29dd082b7c2b9eedd6eb2344`; exact-head Final Enterprise Batch Acceptance and Project Activity Ledger both succeeded.
- Current `main` at this checkpoint: `086ad5a1ddbee0ef29dd082b7c2b9eedd6eb2344`.
- Added candidate-only decision brief: `docs/implementation/W1_D02_EC08_OWNER_DECISION_BRIEF_CANDIDATES_2026-12-21.md`. It maps existing EC08-D02-01..09 to bounded recommendations for Owner review. It does not replace the 14-Dec source-row proposal or 18-Dec dependency ledger, and makes no decision.
- Recommended bounded scope is limited to currently emitted `tia.tool.invoke` transitions; pre-entry validation and claim-conflict branches are deferred unless selected. Append retry/read-back are operations on the same event, never new events.
- Key safe gate recommendation: adapter entry requires authoritative start-event COMMITTED; REJECTED or UNKNOWN blocks entry. Once the adapter has been entered, terminal append ambiguity never authorizes replay.
- D04/D05/D01 and Foundation / Architecture-Security acceptance remain separate prerequisites. No identity preimage, schema, API, runtime behavior or production activation is selected.
- #521, #1358 and #455 remain OPEN / gated.


## 14. PR #1824/#1826 — EC-08 source clarification and current execution position — 21 December 2026

- **PR #1824 merged** as `38d983c86aae435650282062199bfa89fe7343d8`. It added the candidate-only EC-08 D02 Owner decision brief covering the nine existing decision items. It did not select or accept any D02 disposition.
- **PR #1826 merged** as `99fd5551aa395f87a1e5b0de68369e955fc784e7`. Exact-head Enterprise Batch Acceptance succeeded, including the one-shot D01-D09 enterprise acceptance suite and the focused W1/EC-12/Foundation/TIA migration and integration probes. Project Activity Ledger succeeded.
- PR #1826 adds a source-grounded clarification to the existing decision brief; no runtime, schema, API, permission or production behavior changed.
- The source and EC-12 probe distinguish three states:
  1. **Start append ambiguity before adapter entry:** invocation claim remains retained; adapter/secret gateway are not entered; same-identity retry remains blocked pending reconciliation.
  2. **Terminal append ambiguity after successful execution:** invocation ledger can be completed while terminal audit acknowledgement is unresolved; execution result remains completed and adapter is not called again. The unresolved audit event requires its own stable identity and authoritative exact lookup/recovery.
  3. **Later cached READ_ONLY result reuse:** current ToolBroker may return the already-completed cached result without another adapter call and attempts a separate `idempotent_replay` audit record. This does not resolve the earlier `completed` append ambiguity; the existing probe uses a fake sink and does not prove durable typed append for either event.
- A successful return from the current legacy `ToolAuditSink.record_attempt` is not COMMITTED proof because it returns `None`. The typed start-event gate in the candidate brief is a future contract requirement, not a current runtime guarantee.
- D02/D01 must explicitly decide whether cached READ_ONLY result reuse is permitted while the previous terminal append remains unresolved, and how the replay observation is identified and recovered. No runtime semantics were changed pending that decision.
- **Current main:** `99fd5551aa395f87a1e5b0de68369e955fc784e7`.
- **Next action:** resume the existing EC-08 decision matrix, not create another duplicate proposal. Owner selection of D02 dispositions remains outstanding; D04 field minimization, D05 actor/effect/scope, D01 UNKNOWN/quarantine/release, and Foundation + Architecture/Security acceptance of the authoritative PostgreSQL typed-audit API/receipt/read-back/transaction owner remain independent gates. Once accepted, implement one PostgreSQL adapter and exact conformance/recovery tests.
- #521, #1358 and #455 remain OPEN / gated. No production activation, live provider use, paid usage, external transfer, deployment or production readiness is authorized.


## 15. PR #1827 merge and immediate continuation point — 21 December 2026

- **PR #1827 merged** as `a54f385ada696f57d691f832b7b0fe8f2774ee22`; current `main` at this checkpoint refresh is `a54f385ada696f57d691f832b7b0fe8f2774ee22`.
- PR #1827 is a continuity-only update recording the PR #1824/#1826 EC-08 source clarification and preserving the distinction between (a) start-append ambiguity before adapter entry, (b) terminal-append ambiguity after successful execution, and (c) later cached READ_ONLY result reuse.
- Exact PR #1827 head `b7857c1f0669a86d588d32e77f985b08b995023a`: Final Enterprise Batch Acceptance Tests run `50731980249` succeeded; Project Activity Ledger run `50731980259` succeeded. Both runs were verified against the exact PR head.
- No runtime, schema, API, permission, identity, transaction, provider or production behavior changed.
- **Immediate continuation:** do not create another EC-08 proposal. Resume the existing EC08-D02-01..09 matrix. The candidate brief remains recommendations only; Owner selection of producer source rows/event-vs-state-update and identity semantics is outstanding. D04 field/provenance, D05 actor/effect/scope, D01 UNKNOWN/quarantine/release, and Foundation + Architecture/Security acceptance remain separate gates.
- Do not implement a speculative PostgreSQL Foundation typed-audit adapter or PostgreSQL Agent Runtime composition root before those contracts are accepted. Continue only dependency-free source verification and bounded conformance work; preserve #521, #1358 and #455 as OPEN / gated.
- No production activation, live retrieval/provider use, paid usage, external transfer, credentials, deployment or production-readiness claim is authorized.


## 16. Owner approval of EC-08 D02 dispositions — 21 December 2026

- **Owner decision:** all nine recommendations in `W1_D02_EC08_OWNER_DECISION_BRIEF_CANDIDATES_2026-12-21.md` are approved as the selected D02 baseline. The brief now records the nine selections and their bounded scope.
- **PR #1828 merged** as `426980695a7295fc31e04c8ad2d592914109b192`, recording the PR #1827 merge in this canonical checkpoint.
- D02-01 selects the currently emitted `tia.tool.invoke` source rows only; generic pre-entry validation and claim-conflict/reconciliation branches remain deferred.
- D02-02 selects immutable events for selected semantic transitions; append retry/read-back are operations on the same event.
- D02-03 selects the producer- and contract-version-namespaced hybrid identity abstraction only. No concrete key/preimage, encoding, digest, event-ID algorithm or immutable field list is approved.
- D02-04 selects typed append receipt and exact lookup outcome semantics; the actual PostgreSQL API, primary lookup and completeness proof remain Foundation / Architecture-Security gates.
- D02-05 selects the authoritative start-event COMMITTED adapter-entry gate; REJECTED/UNKNOWN block entry, and terminal audit ambiguity after adapter entry never authorizes repeating the tool effect.
- D02-06 selects caller-owned shared UoW only where genuinely shared; otherwise a separately approved Foundation-owned append transaction. No cross-store atomicity is presumed.
- D02-07 approves D04 minimization direction, not final fields, bounds, retention or schema. D04 approval remains required.
- D02-08 preserves the D05 actor/effect/scope/witness requirements; D05 / Architecture-Security approval remains required.
- D02-09 selects fail-closed UNKNOWN/quarantine/reconciliation semantics; D01 still must accept operational queue, ownership, alerts, escalation and release controls.
- Cached READ_ONLY replay is included as a distinct source row/observation only with distinguishable identity. It does not resolve an earlier terminal append ambiguity. The policy interaction when that earlier append remains UNKNOWN must be settled within D01/D02 operational controls before activation.
- **Next safe work:** update the D02 decision ledger and implementation traceability, then perform dependency-safe source mapping and prepare the Foundation / Architecture-Security API acceptance package. Do not implement an adapter, schema, concrete identity or runtime gate until its independent contract prerequisites are accepted.
- #521, #1358 and #455 remain OPEN / gated. No production activation, live retrieval/provider use, paid usage, external transfer, credentials, deployment or production-readiness claim is authorized.


## 17. PR #1829 merge and EC-08 source mapping continuation — 21 December 2026

- **PR #1829 merged** as `0360a1d1763a00e9c4a990e1cb6190b217c47d5f`. Its exact head `f01a7a59b9bf386a353091e6cb6f836820a2e795` passed Final Enterprise Batch Acceptance run `50732613323` and Project Activity Ledger run `50732613309`; both completed successfully before merge.
- Owner approval of all nine EC-08 D02 dispositions is now recorded in `TIA-DEC-2026-12-21-05_EC08_D02_Owner_Selection.md`.
- The selected EC-08 v1 immutable source rows are: destination-fence unavailable; invocation-ledger fence unavailable; stale-lease denial; cached READ_ONLY `idempotent_replay` observation; `started`; trusted `not_executed_before_provider`; `outcome_unknown`; and `completed`.
- Generic pre-entry validation denials and invocation claim-conflict/reconciliation branches are explicitly deferred; do not synthesize Foundation audit events for them.
- The source transition mapping and current non-conformance are documented in the EC-08 proposal and dependency ledger. Current TIA sink remains legacy: `None` return, fresh UUID per append, legacy `append_audit`, collapsed scope key and free-form reason. No typed PostgreSQL end-to-end path is proven.
- **Next:** close D04 final event projection/provenance/bounds, D05 actor/effect/scope/witness, D01 UNKNOWN operational ownership/release and Foundation + Architecture/Security typed PostgreSQL API/primary read-back/UoW/failure semantics. Then and only then implement the single Foundation-backed adapter and WP-B/WP-C/WP-D tests.
- No new event identity algorithm, schema, adapter, runtime gate, permission, provider, credential, retention, export, production deployment or activation is approved. #521, #1358 and #455 remain OPEN / gated.





## 18. PR #1830 merge and cross-domain acceptance continuation — 21 December 2026

- **PR #1830 merged** as `baffda7fe0cf97af8aaaea8055ffbc88fd541aec`; exact-head Enterprise Batch Acceptance run `50732879100` and Project Activity Ledger run `50732879093` both succeeded before merge.
- The EC-08 source map records the eight Owner-selected immutable ToolBroker semantic rows and explicitly defers generic pre-entry validation and invocation claim-conflict/reconciliation branches. No runtime behavior changed.
- Prepared `docs/implementation/EC08_CROSS_DOMAIN_ACCEPTANCE_PACKAGE_2026-12-21.md`, consolidating existing D04 conditional minimization, D05 actor/effect dispositions, outstanding D01 UNKNOWN operations decisions and Foundation + Architecture/Security PostgreSQL acceptance criteria.
- Existing D04 disposition is ACCEPT-WITH-CONDITIONS for records/provenance only; existing D05 disposition is APPROVE-WITH-CONDITIONS for exact actor/effect rows. Neither is generalized to schema/API/production acceptance.
- D01 UNKNOWN operational ownership/queue/escalation/recovery remains unaccepted. Foundation has a provider-neutral typed contract but no PostgreSQL implementation of `FoundationAuditAppendPort`; the legacy TIA sink remains non-conformant.
- **Next:** submit the package for accountable D04/D05/D01 and Foundation/Architecture-Security review. Until accepted, do not implement adapter, schema or runtime gate. #521, #1358 and #455 remain OPEN / gated.


## 19. PR #1831 merged — EC-08 cross-domain acceptance package baseline — 21 December 2026

- **PR #1831 merged** as `efe982a1701f6b7e34d24248ccec7b24d525844b`. Exact-head Final Enterprise Batch Acceptance run `50733236103` and Project Activity Ledger run `50733235884` both completed successfully.
- Canonical package is now on main: `docs/implementation/EC08_CROSS_DOMAIN_ACCEPTANCE_PACKAGE_2026-12-21.md`.
- Package is an engineering handoff only. It carries forward D04 ACCEPT-WITH-CONDITIONS and D05 APPROVE-WITH-CONDITIONS without broadening them; lists D01 UNKNOWN operational decisions requiring accountable disposition; and specifies Foundation + Architecture/Security acceptance evidence for authoritative PostgreSQL typed append, exact lookup/completeness, transaction ownership, recovery, restore and failure-domain behavior.
- No accountable D01/D04/D05/Foundation/Architecture-Security acceptance has been inferred from PR merge or CI success.
- **Current hard gate:** do not implement EC-08 Foundation adapter, schema or ToolBroker runtime gate until the required domain owners accept their respective items and Foundation + Architecture/Security accept the concrete PostgreSQL contract. No parallel audit journal/table.
- No live provider, credential, paid usage, external transfer, deployment, production activation or production readiness is authorized. #521, #1358 and #455 remain OPEN / gated.
- **Next execution:** use the package as the agenda for explicit domain-owner acceptance. Once those decisions are recorded, translate only accepted decisions into a single Foundation-backed PostgreSQL implementation and its failure/recovery conformance suite.


## 20. PR #1832 merged — canonical checkpoint continuity — 21 December 2026

- **PR #1832 merged** as `19e492ad0bd2efea012104eff002d2ca5f299d85`. Exact-head Final Enterprise Batch Acceptance run `50733393428` and Project Activity Ledger run `50733393377` both completed successfully.
- Canonical checkpoint header now identifies this merge as the verified main baseline. The duplicate PR #1830 continuation entry was consolidated; the PR #1831 and #1832 merge records remain distinct.
- Current Agent Runtime gap remains source-confirmed: `build_tia_agent_runtime` is SQLite-bound and constructs the SQLite model-usage relay; PostgreSQL task store, invocation ledgers, usage guard, reconciliation and model-usage relay adapters exist, but there is no equivalent PostgreSQL Agent Runtime composition root.
- EC-08 remains a separate hard dependency for the ToolBroker/Foundation audit path. The existing legacy TIA ToolAuditSink does not satisfy the typed Foundation append/receipt/read-back contract. Do not route ToolBroker production execution through a speculative adapter or parallel audit store.
- **Next safe work:** continue source-grounded PostgreSQL runtime composition design only where it does not assume the unaccepted Foundation audit API, D01 operational ownership, D04 field policy or D05 actor/witness semantics. Keep any candidate composition non-activatable and test-only until those gates are accepted.
- No live retrieval/provider, external transfer, credentials, paid usage, deployment, production activation or production-readiness claim is authorized. #521, #1358, #455, #510 and #417 remain open/gated as applicable.


## 21. PR #1833 merged — checkpoint refresh — 21 December 2026

- **PR #1833 merged** as `b9017eb61b27bd754a4d7d9726e50c4bdd3f9a21`. Its purpose was to reconcile the canonical checkpoint after PR #1832 and retain the PostgreSQL Agent Runtime gap as the next safe workstream.
- This section records the verified main baseline before the current PostgreSQL worker-composition branch. The current branch is not part of main until its PR and exact-head checks complete.

## 22. PostgreSQL worker-only runtime composition — implementation in progress

- New candidate module: `src/tia/agents/postgres_runtime.py`; new focused tests: `tests/test_tia_postgres_runtime_composition.py`.
- The candidate composes the existing PostgreSQL task store, Foundation workforce read port, Group capability repository, model invocation ledger, model usage guard, Foundation workload authorizer and TIA task worker.
- Composition requires exact Python connection identity across task store, Foundation workforce port, capability repository, model invocation ledger and model usage guard; it also requires the routed executor to share the exact model ledger and usage guard.
- The factory injects already-constructed persistence participants. It does not apply migrations, open/close connections, start a worker loop, request credentials during composition, activate providers, or deliver the model-usage audit outbox.
- The returned runtime is explicitly `NON_ACTIVATABLE`. It has no ToolBroker, tool adapters, secret gateway or ToolAuditSink. ToolBroker remains blocked by EC-08 cross-domain acceptance; this work does not infer D01/D04/D05/Foundation/Architecture-Security approval.
- **Validation state:** PR #1834 merged as `6d5e877ee20f6638f4a0ff255e9179b68cab0479`. Exact-head TIA Agent Runtime Tests run `50812543807`, Final Enterprise Batch Acceptance run `50812543812`, TIA DB2-L AST Census run `50812543869`, W1 D05 AST Audit Producer Census run `50812543890`, and Project Activity Ledger run `50812543721` all succeeded. This proves code/test integration only; not operational acceptance or production readiness.
- **Known remaining gap:** model-usage audit outbox delivery is not composed by this candidate; it remains explicitly unconfigured. No production worker activation is authorized.


## 23. PR #1834 merged — PostgreSQL worker-only composition — 21 December 2026

- **PR #1834 merged** as `6d5e877ee20f6638f4a0ff255e9179b68cab0479`.
- Added `src/tia/agents/postgres_runtime.py` and focused tests in `tests/test_tia_postgres_runtime_composition.py`.
- The factory composes the existing PostgreSQL task store, Foundation workforce port, Group capability repository, PostgreSQL model invocation ledger, PostgreSQL model usage guard, Foundation workload authorizer and TIA task worker. It enforces exact shared connection identity and exact executor/ledger/guard identity.
- Factory injection avoids schema migrations and connection creation; caller retains connection and lifecycle ownership. Composition does not request credentials at construction time or start a worker loop.
- Exact-head checks all succeeded: TIA Agent Runtime Tests `50812543807`; Final Enterprise Batch Acceptance `50812543812`; TIA DB2-L AST Census `50812543869`; W1 D05 AST Audit Producer Census `50812543890`; Project Activity Ledger `50812543721`.
- **Important limitations:** runtime status remains `NON_ACTIVATABLE`; model-usage audit delivery is opt-in and requires a separately supplied Foundation audit repository on a distinct authoritative connection. ToolBroker/tools/secret gateway/ToolAuditSink remain absent. EC-08 remains a hard gate for ToolBroker. This work is not operationally accepted or production-ready.
- **Next safe step:** extend the PostgreSQL worker integration tests with real disposable PostgreSQL persistence and governed task claim/completion using synthetic Foundation ports, then review operational controls and acceptance. No deployment/activation absent separate Owner approval.


## 24. PR #1836 merged — opt-in PostgreSQL model-usage audit relay — 21 December 2026

- **PR #1836 merged** as `6974a4a51e340d3578eac5e5b5bf077d479e5507`.
- The worker-only PostgreSQL composition now optionally accepts a preconstructed Foundation audit repository on a distinct authoritative connection and composes the existing `PostgreSQLModelUsageAuditOutboxRelay` with `FoundationModelUsageActorResolver`.
- This is the existing FND-079 model-usage outbox path. It uses the existing append-or-confirm/quarantine relay and does not create a parallel audit store. It is distinct from the unresolved EC-08 ToolBroker `FoundationAuditAppendPort` integration.
- PR #1836 exact-head TIA Agent Runtime Tests, Final Enterprise Batch Acceptance, TIA DB2-L AST Census, W1 D05 AST Audit Producer Census and Project Activity Ledger all succeeded.
- **Coverage correction:** review after merge found that the new `tests/test_tia_postgres_runtime_composition.py` file was not yet included in either the focused TIA Agent Runtime test command or the disposable PostgreSQL conformance workflow. Therefore PR #1836's passing checks did not execute that newly added test module or its opt-in relay-construction cases. This is a test-discovery gap, not a claimed test pass.
- Follow-up PR #1837 merged as `59984b7ba6db0cf2575baaf25ca0db0a3b82ea41`; it adds the test module to both focused TIA Agent Runtime and disposable PostgreSQL workflows. Exact-head TIA Agent Runtime Tests `50813502982`, TIA PostgreSQL Persistence Conformance `50813502944`, Final Enterprise Batch Acceptance `50813502930`, and Project Activity Ledger `50813502977` all succeeded. The PostgreSQL conformance workflow uses disposable PostgreSQL 17 services and ran the expanded adapter suite including `tests/test_tia_postgres_runtime_composition.py`.
- Runtime remains `NON_ACTIVATABLE`; no worker loop, provider activation, external side effect, production release or production readiness is authorized. EC-08 remains a hard ToolBroker gate.


## 25. PR #1837 merged — PostgreSQL runtime composition CI coverage — 21 December 2026

- **PR #1837 merged** as `59984b7ba6db0cf2575baaf25ca0db0a3b82ea41`.
- `tests/test_tia_postgres_runtime_composition.py` is now included in both the focused TIA Agent Runtime workflow and the disposable PostgreSQL persistence workflow.
- Exact-head checks all succeeded: TIA Agent Runtime Tests `50813502982`; TIA PostgreSQL Persistence Conformance `50813502944`; Final Enterprise Batch Acceptance `50813502930`; Project Activity Ledger `50813502977`.
- The disposable PostgreSQL workflow ran with PostgreSQL 17 services and executed the expanded adapter suite, including the new runtime composition test module and the existing PostgreSQL model-usage audit relay integration tests.
- This closes the test-discovery gap identified after PR #1836. It validates the composition boundary and existing model-usage relay integration suite, not a live production runtime or a fully governed production task lifecycle.
- **Remaining execution:** extend the synthetic worker integration to a real routed model adapter and verify model invocation + usage reservation/outbox lifecycle, while retaining the non-activatable boundary and no live provider. EC-08 ToolBroker gates remain separate.


## 26. PR #1840 merged — real PostgreSQL governed worker lifecycle — 21 December 2026

- **PR #1840 merged** as `f3ec4a9089dacbbc334c889444955ecdc051820c`.
- Extended `tests/test_tia_postgres_governed_workforce_integration.py` to compose the actual `build_postgres_tia_agent_runtime` with the disposable PostgreSQL Task Store, Foundation Workforce Repository/Port, Group Capability Repository, PostgreSQL Model Invocation Ledger and PostgreSQL Model Usage Guard.
- The integration enqueues and claims a governed task, authenticates the exact worker using synthetic Foundation authorization/credential ports, checks the exact capability and Business scope, runs a synthetic executor, persists SUCCEEDED, releases the employee capacity reservation, and verifies the shared connection returns to IDLE after the caller explicitly closes its read Unit-of-Work.
- No real credential, live model/provider, external side effect, ToolBroker or production worker loop is used. Runtime remains `NON_ACTIVATABLE`.
- Exact-head checks all succeeded: TIA PostgreSQL Persistence Conformance `50814437016`; Final Enterprise Batch Acceptance `50814437205`; TIA DB2-L AST Census `50814436864`; Project Activity Ledger `50814436822`.
- The first integration run exposed a test assertion that expected IDLE before the caller committed a read transaction; the test now explicitly commits its caller-owned read Unit-of-Work and then asserts IDLE. The successful exact-head run includes this correction.
- **Next safe step:** strengthen failure/recovery coverage for the composed routed-model path (reservation failure, pre-entry release, ambiguous provider outcome, and outbox delivery/reconciliation) using synthetic adapters and no live provider. Keep relay delivery separately opt-in and no production activation. EC-08 ToolBroker audit remains blocked pending its cross-domain gates.


## 27. PR #1842 merged — synthetic routed-model and usage lifecycle integration — 21 December 2026

- **PR #1842 merged** as `f4d674a820f8daeff4c524e6cc8e5b4acb69f5ae`.
- Added a disposable PostgreSQL integration test that composes the real PostgreSQL worker with `RoutedLLMRoleExecutor`, a synthetic in-process model adapter, the PostgreSQL model invocation ledger and Business-scoped model usage guard.
- The test exercises exact worker/task/attempt fencing, synthetic Foundation workload authentication and capability authorization, model invocation creation/start/completion, quota reservation and counting, and durable model-usage lifecycle/outbox events.
- It verifies the reservation reaches `COUNTED`, Business quota is committed, both source events are present in the outbox as `PENDING` when no separate Foundation audit repository is injected, and the runtime remains `NON_ACTIVATABLE` without ToolBroker.
- No live model/provider, credentials, network, external side effect, or production worker loop is used. The existing optional FND-079 relay remains opt-in and separate from EC-08 ToolBroker typed audit.
- Exact-head checks all succeeded: TIA PostgreSQL Persistence Conformance `50815666331`; Final Enterprise Batch Acceptance `50815666379`; TIA DB2-L AST Census `50815666658`; Project Activity Ledger `50815666278`.
- Two initial test runs exposed assertion expectation mismatches (first the canonical source event name `reservation_created`, then the corresponding outbox event name). Both expectations were corrected to match the existing persistence contract; the successful exact-head run includes the corrections.
- **Remaining execution:** evaluate whether the composed worker should receive an explicit typed deferred outcome for quota exhaustion (rather than the current fail-to-review behavior) only after the operational owner approves retry/queue semantics. Until then, current fail-to-review is safe and must not be changed. Continue failure/recovery tests for outbox relay delivery on the composed runtime. No real provider, external transfer, paid usage or deployment. EC-08 ToolBroker gates remain separate and closed.


## 28. PR #1844 merged — ambiguous routed-model outcome integration — 21 December 2026

- **PR #1844 merged** as `8b655ed57ffdadc2aea1fad6a62e8f9bbbc53ea1`.
- Added a real disposable-PostgreSQL integration in which the synthetic model adapter raises after entry. The composed worker does not retry; it moves the task to `NEEDS_REVIEW`.
- The model invocation ledger records `outcome_uncertain`; the Business usage reservation remains `OUTCOME_UNCERTAIN` and consumes the full quota; both lifecycle events remain in the durable outbox as `PENDING`.
- Exact-head checks all succeeded: TIA PostgreSQL Persistence Conformance `50816332164`; Final Enterprise Batch Acceptance `50816332022`; TIA DB2-L AST Census `50816332216`; Project Activity Ledger `50816332106`.
- No live provider, network, credentials, external side effect, ToolBroker or production activation is used. Runtime remains `NON_ACTIVATABLE`.
- Existing component-level tests cover pre-entry reservation release and FND-079 append-or-confirm/quarantine behavior. The next targeted worker integration should verify quota-denial before adapter entry, with no provider call and no new usage reservation.


## 29. PR #1846 merged — Business quota denial before model adapter entry — 21 December 2026

- **PR #1846 merged** as `a1accef26b978474b4f86cfd5751708df8f12d94`.
- Added a disposable-PostgreSQL integration that pre-consumes the single allowed Business-scoped LOCAL invocation and then attempts a second routed model task through the composed worker.
- The second attempt is recorded as `failed_before_execution`; the model adapter's `generate` method is never entered; no usage reservation or outbox event is created for the denied attempt; the existing quota remains consumed.
- The task is held in `NEEDS_REVIEW` and is not automatically retried. This is intentionally conservative; changing quota exhaustion into a retry/deferred queue outcome requires a separately accepted operational retry/SLA policy.
- Exact-head checks all succeeded: TIA PostgreSQL Persistence Conformance `50817414500`; Final Enterprise Batch Acceptance `50817414501`; TIA DB2-L AST Census `50817414558`; Project Activity Ledger `50817414641`.
- No live provider, network, credentials, external side effect, ToolBroker or production activation is used. Runtime remains `NON_ACTIVATABLE`.
- **Next safe step:** verify the composed FND-079 relay under append acknowledgement loss, exact read-back recovery, and incomplete/conflicting lookup; existing relay component tests already cover these outcomes, but the composed-runtime path should prove that it preserves the same fail-closed behavior. Keep it separate from EC-08 ToolBroker audit and do not activate a worker process.


## 30. PR #1848 merged — composed FND-079 Foundation relay delivery integration — 21 December 2026

- **PR #1848 merged** as `25300138f518dd63d3dc774e97cefe54dacdbbe6`.
- Added a disposable-PostgreSQL integration that constructs the actual PostgreSQL TIA worker runtime with a real `PostgreSQLFoundationAuditStore` on a separate connection and the opt-in `PostgreSQLModelUsageAuditOutboxRelay`.
- The test creates two durable model-usage lifecycle events, resolves the exact synthetic worker employee through the Foundation actor resolver, performs Foundation append-or-confirm, and verifies both source outbox rows transition to `DELIVERED` with deterministic Foundation event IDs. Foundation audit rows retain the exact employee actor.
- Exact-head checks all succeeded: TIA PostgreSQL Persistence Conformance `50818044223`; Final Enterprise Batch Acceptance `50818045156`; TIA DB2-L AST Census `50818044061`; Project Activity Ledger `50818045139`.
- No real credentials, model/provider, external network, side effect, ToolBroker or production worker loop is used. Runtime remains `NON_ACTIVATABLE`; relay delivery is still opt-in via a separate Foundation repository connection.
- **Remaining validation:** run composed-runtime relay recovery tests for lost append acknowledgement, exact Foundation read-back and conflict/incomplete lookup. Existing component tests cover these cases; the additional test should ensure composition does not weaken their behavior. EC-08 ToolBroker typed-audit gates remain separate and closed.



## 31. PR #1849 merged — composed routed-model and FND-079 delivery integration — 21 December 2026

- **PR #1849 merged** as `131026c2b5d2120c0351fa3dfdd19241ebdebcbe`.
- Extends the earlier PR #1848 relay-only fixture: the integration now runs the actual composed PostgreSQL worker through `RoutedLLMRoleExecutor` and a synthetic in-process model adapter, then delivers the two resulting durable model-usage outbox events through the opt-in FND-079 relay.
- The Foundation audit store uses a distinct PostgreSQL connection and isolated test schema. The relay resolves the exact synthetic worker/role/Business actor, appends or confirms both immutable Foundation events, and only then acknowledges the source rows.
- Assertions verify both source events become `DELIVERED`, each Foundation event ID equals its deterministic source outbox ID, the actor is the exact synthetic worker employee, the action/outcome pairs are `reservation_created/RESERVED` and `invocation_counted/COUNTED`, and the reason retains the bounded `tia.model_usage.audit.v1` representation.
- The first exact-head PostgreSQL run exposed a test-fixture omission: the composed runtime fixture applied migration 0015 but not FND-079 migration 0016, so the relay could not read `hold_code`. The fixture was corrected to apply the existing 0016 migration; no production source behavior was changed.
- Exact corrected-head checks all succeeded: TIA PostgreSQL Persistence Conformance run `50818389513`; Final Enterprise Batch Acceptance run `50818389649`; TIA DB2-L AST Census run `50818389573`; Project Activity Ledger pull-request run `50818390007` and push run `50818382867`.
- No live provider/model, real credential, external network, external side effect, ToolBroker or worker process is used. Runtime remains `NON_ACTIVATABLE`; relay delivery remains opt-in and no scheduler is composed.
- This is integration-test evidence, not D02/D01 operational acceptance. FND-079 append/read-back/recovery and UNKNOWN/conflict/quarantine ownership remain subject to their existing cross-domain decisions. EC-08 ToolBroker typed-audit gates remain separate and closed.
- **Recovery coverage completed in PR #1851:** composed-runtime integration now proves lost Foundation append acknowledgement is recovered by exact same-event read-back without duplicate append, and incomplete read-back quarantines the source outbox without append. Existing component tests continue to cover immutable conflict and other relay failure modes. Do not add automatic scheduling, production activation or a live worker loop.


## 32. PR #1851 merged — composed FND-079 relay recovery and quarantine — 21 December 2026

- **PR #1851 merged** as `6787253bfdae6a2434c04115be652e574c554ed7`.
- Strengthened the composed-runtime PostgreSQL integration with a real Foundation audit store and separate connection. The first append commits but its acknowledgement is deliberately lost; the next relay batch confirms the exact immutable Foundation event and acknowledges the source outbox without a duplicate append.
- A second composed-runtime case returns an incomplete Foundation exact lookup. The relay quarantines the source row with `FOUNDATION_READBACK_INCOMPLETE`; no append is attempted and no Foundation event is fabricated.
- Exact-head checks all succeeded: TIA PostgreSQL Persistence Conformance `50818736647`; Final Enterprise Batch Acceptance `50818736839`; TIA DB2-L AST Census `50818736639`; Project Activity Ledger `50818736683`.
- Existing FND-079 component tests continue to cover immutable conflict and append-or-confirm edge cases. The new tests prove the composed runtime preserves lost-ack recovery and incomplete-readback fail-closed behavior.
- No live provider/model, real credential, external network, external side effect, ToolBroker, scheduler or production worker loop is used. Runtime remains `NON_ACTIVATABLE`; relay delivery remains opt-in. EC-08 ToolBroker typed-audit gates remain separate and closed.
- **Next safe step:** reconcile the newly merged runtime and relay work with the broader W1/DB2-L production readiness gates (#1358/#455/#521), then plan an Owner-reviewed activation proposal only after the remaining operational and domain-owner decisions are accepted. Do not activate or deploy from this engineering evidence alone.


## 33. PR #1853 merged — checkpoint relay recovery and quarantine — 21 December 2026

- **PR #1853 merged** as `fca9e8ca783954ac43be0a5df0be02f71a66c2d0`.
- Canonical checkpoint now records PR #1851's composed FND-079 recovery/quarantine integration and the exact-head successful TIA PostgreSQL Persistence Conformance, Enterprise Acceptance, DB2-L AST Census and Activity Ledger checks.
- PR #1853 documentation checks also succeeded: Final Enterprise Batch Acceptance `50819198148`; Project Activity Ledger `50819198291`.
- Current backend engineering status: PostgreSQL worker-only composition, real governed worker claim/completion, synthetic routed model execution, Business quota accounting, ambiguous outcome quarantine, quota denial before adapter entry, opt-in Foundation model-usage relay delivery, lost-append-ack exact read-back recovery and incomplete-lookup quarantine are implemented and covered by disposable PostgreSQL integration tests.
- **Not accepted / not authorized:** live model/provider activation, paid usage, external data transfer, real credentials, external side effects, production worker loop/scheduler, deployment/release or production readiness. Runtime remains `NON_ACTIVATABLE`. EC-08 ToolBroker typed-audit work remains gated by the D01/D04/D05/Foundation/Architecture-Security acceptance package. #1358/#455/#521 and related AI Group production foundations remain open/gated.
- **Next strategic step:** reconcile this engineering baseline with W1/DB2-L and AI Group production-readiness gates, identify the remaining owner decisions and operational acceptance evidence, then prepare a bounded Owner review proposal. Do not activate or deploy from CI success or synthetic integration evidence alone.


## 34. PR #1855 merged — final continuity baseline — 21 December 2026

- **PR #1855 merged** as `77a5453b28e46ea785edd9615099a976a8858db3`. Exact-head Final Enterprise Batch Acceptance `50819517488` and Project Activity Ledger `50819517427` both succeeded.
- Canonical checkpoint now advances the verified main baseline through PR #1855. It consolidates the PostgreSQL worker/model/usage/audit engineering evidence, the composed FND-079 relay recovery and quarantine results, and the remaining production gates.
- **Current verified engineering state:** worker-only PostgreSQL runtime is implemented and tested through synthetic governed task execution, routed model invocation, quota accounting, ambiguous-outcome quarantine, quota denial before adapter entry, opt-in Foundation audit relay delivery, lost-ack exact read-back recovery and incomplete-readback quarantine.
- **Not authorized / not accepted:** live model/provider activation, paid usage, real credentials, external data transfer/effects, worker scheduling or production process activation, deployment/release, and production readiness. Runtime remains `NON_ACTIVATABLE`. EC-08 ToolBroker typed audit remains gated by D01/D04/D05/Foundation/Architecture-Security acceptance. #1358/#455/#521 and related AI Group foundations remain open/gated.
- Next strategic work must reconcile this engineering baseline against the authoritative W1/DB2-L production-readiness gates and prepare a bounded Owner review; do not infer acceptance from CI or synthetic PostgreSQL integration tests.



## 35. PR #1854 merged — composed relay source-ACK loss recovery — 21 December 2026

- **PR #1854 merged** as `d1b647f0cd6d6589733d2bab6976a3779aa5389c`.
- Supplements PR #1851's Foundation append-acknowledgement-loss scenario with a distinct failure point: Foundation append-or-confirm commits the immutable event, then a PostgreSQL trigger injects failure in the TIA source outbox ACK transaction.
- The integration verifies both source rows remain `PENDING` with their exact worker actor frozen, while the two Foundation events are already durable. After the injected failure is removed and the runtime/relay is reconstructed, exact event-ID read-back delivers both source ACKs.
- Recovery creates no duplicate Foundation event, performs no second model invocation, and does not resolve the already-frozen actor again. Runtime remains `NON_ACTIVATABLE`.
- The first test run exposed a PL/pgSQL trigger-body quoting issue; the corrected run exposed that the test's Foundation read Unit-of-Work had to be explicitly committed before exact lookup. Both were fixed in test code only.
- Exact corrected-head checks all succeeded: TIA PostgreSQL Persistence Conformance `50819754597`; Final Enterprise Batch Acceptance `50819754554`; TIA DB2-L AST Census `50819754537`; Project Activity Ledger pull-request run `50819754485` and push run `50819741049`.
- No live provider/model, real credentials, external network/effect, ToolBroker, scheduler or production worker process is used. This does not change FND-079 D01/D02 operational acceptance or authorize production activation.
- **Current next strategic step remains:** reconcile the verified PostgreSQL runtime and relay engineering baseline against W1/DB2-L and AI Group production-readiness gates (#1358/#455/#521), then prepare an Owner-reviewed activation proposal only after remaining operational and domain-owner decisions are accepted.


## 36. PR #1857 merged — relay source-ACK loss recovery checkpoint — 21 December 2026

- **PR #1857 merged** as `bffa999dce788199013f43d777e037ee0b790b66`.
- It records the corrected PR #1854 composed FND-079 recovery test: Foundation append commits, the TIA source ACK transaction fails, both source rows remain PENDING, then a reconstructed runtime/relay recovers both ACKs by exact event-ID read-back without duplicate Foundation events, second model invocation or actor re-resolution.
- Exact corrected-head PostgreSQL Persistence Conformance, Enterprise Acceptance, DB2-L AST Census and Activity Ledger checks succeeded as recorded in PR #1857.
- No FND-079 D01/D02 operational acceptance or production activation is inferred.

## 37. W1 / DB2-L / Production Gate Reconciliation — 21 December 2026

- Added `docs/implementation/TIA_POSTGRES_RUNTIME_W1_DB2L_PRODUCTION_GATE_RECONCILIATION_2026-12-21.md`.
- The matrix maps bounded current engineering evidence against #1358, #521, #455, #417, #510 and EC-08 ToolBroker gates.
- It distinguishes Implemented/Tested from Designed/Conditional, Operationally Accepted and Production Ready; explicitly states FND-079 model-usage audit relay is not the EC-08 ToolBroker typed-audit contract.
- Recommended order: complete DB2-L inventory; close Foundation/EC-08 domain contracts; close workload identity; define operational recovery; close model-provider trust; run end-to-end acceptance; then prepare a bounded Owner review proposal.
- No live provider, paid usage, real credentials, external transfer/effects, scheduler, deployment, production release or production acceptance is authorized. Runtime remains `NON_ACTIVATABLE`.



## 38. PR #1860 merged — current-main DB2-L runtime reconciliation — 21 December 2026

- **PR #1860 merged** as `7987a72b1d010bf8b4398fab1f4d9fd67dd6761e`.
- Updated three dated DB2-L evidence documents with a current-main addendum: the Agent Runtime Composition Matrix, the DB2-L Current-main Delta Reconciliation, and the Direct SQLite Agent Module Classification.
- Corrected the historical statement that no PostgreSQL Agent Runtime composition root exists: a bounded model-only, non-activatable PostgreSQL worker runtime is now IMPLEMENTED / TESTED. The addendum clearly distinguishes it from the complete #1358 runtime and does not overwrite the historical source snapshots.
- Recorded exclusions and remaining gaps: ToolBroker/EC-08, tool invocation and secret gateway, reconciliation/overrun composition, managed production worker factory/close lifecycle, trusted production credential issuer/verifier, independent Foundation/TIA failure domains, hosted backup/restore/RPO/RTO, and deployment/activation.
- Exact-head documentation checks succeeded: Final Enterprise Batch Acceptance `50820804706`; Project Activity Ledger pull-request run `50820804707` and push run `50820782369`.
- W1/#521, DB2-L/#1358, TIA production/#455, model routing/#417 and AI Group engine/#510 remain OPEN / GATED. Runtime remains `NON_ACTIVATABLE`; no production activation or deployment is authorized.


## 40. DB2-L complete direct-SQLite inventory expansion — 21 December 2026

- Created `docs/implementation/TIA_DB2L_COMPLETE_DIRECT_SQLITE_CONSUMER_INVENTORY_2026-12-21.md` from a bounded current-main source scan.
- Identified 21 direct-SQLite modules under `src/tia/`: 12 business-domain repository modules and nine Agent/Runtime/tool-execution modules. Each maps to an existing PostgreSQL counterpart in source; this does not establish parity, runtime reachability or production acceptance.
- Corrected the earlier eight-module Agent/Runtime subset: `src/tia/discovery/tool_adapter.py` is the ninth direct consumer and maps to `PostgreSQLDiscoveryCandidateToolAdapter`; disposable PostgreSQL integration coverage exists in `tests/test_tia_postgres_discovery_tool_adapter.py`.
- The twelve business-domain PG counterparts have uneven conformance evidence; dedicated PostgreSQL test modules were not identified for every offers/evidence/outreach/company/reporting/verification/risk repository. This is a coverage-verification gap, not a claim that implementations are defective.
- Next bounded work: consolidated disposable-PostgreSQL repository conformance across the twelve domain repositories, reusing existing ports/codecs/migrations. Do not create duplicate adapters.
- Complete dynamic/reflection/external-factory/deployment reachability, transaction-owner acceptance, EC-08 ToolBroker audit, Foundation/W1, hosted DB3 recovery and production gates remain open. #521, #1358, #455, #417 and #510 remain OPEN / GATED. Runtime remains NON_ACTIVATABLE.


## 41. PR #1862 merged — complete direct-SQLite inventory — 21 December 2026

- **PR #1862 merged** as `8c3fed02c5c29c4897842d576df6f3e9c4c25fd6`.
- Added `docs/implementation/TIA_DB2L_COMPLETE_DIRECT_SQLITE_CONSUMER_INVENTORY_2026-12-21.md`, a bounded direct-import census of 21 `src/tia/` modules: 12 business-domain repositories and nine Agent/Runtime/tool-execution consumers.
- Corrected the earlier eight-module Agent/Runtime subset by including `src/tia/discovery/tool_adapter.py` and its PostgreSQL adapter/test evidence. All 21 rows have a PostgreSQL counterpart in source; parity and test coverage remain uneven, particularly across business-domain repositories.
- Updated the direct-SQLite classification, DB2-L current-main reconciliation, Master Execution Plan and Quick Start. Issue #1358 received a factual progress comment; it remains OPEN.
- Exact-head Final Enterprise Batch Acceptance run `50822972302`: SUCCESS. Project Activity Ledger PR run `50822972157` and push run `50822947412`: SUCCESS. This increment was documentation/inventory only; no code/schema/runtime behavior changed.
- **Next:** consolidated disposable-PostgreSQL conformance tests for the twelve existing business-domain repositories, reusing current adapters/ports/codecs/migrations. Full Agent Runtime, EC-08, W1/#521, DB2-L/#1358, production/#455, model routing/#417 and Group engine/#510 remain gated. No production activation or cutover is authorized.


## 42. PR #1864 merged — PostgreSQL request-test schema isolation and conformance evidence correction — 21 December 2026

- **PR #1864 merged** as 9b1eb2547539fa157995df9a0475c9fbfb235f1b.
- Hardened tests/test_tia_trade_request_conformance.py and tests/test_tia_postgres_repository.py: each PostgreSQL suite now creates and drops its own UUID-named schema instead of dropping/truncating tia_trade_requests in the database default schema. The independent writer connection now uses the same isolated schema.
- Exact-head PostgreSQL Persistence Conformance run 50824628830: SUCCESS; Final Enterprise Batch Acceptance run 50824628945: SUCCESS; DB2-L AST Census run 50824628979: SUCCESS; Project Activity Ledger append-event runs 50824629000 and 50824557574: SUCCESS.
- The broader test-tree review corrected Section 40/41's preliminary gap statement: shared SQLite/PostgreSQL conformance suites already exist for all twelve business-domain direct-SQLite modules (eleven conformance files because the analysis suite covers both commercial analysis and risk review), and tests/test_tia_postgres_migrations.py verifies the ordered business migration plan, verification and idempotency. The disposable PostgreSQL workflow runs these suites. This establishes existing test coverage, not complete behavioral parity or production acceptance.
- Updated the DB2-L inventory with the precise suite-to-repository map and limitations. No duplicate adapter or parallel conformance package was created. PR #1864 changes test isolation only; no runtime/schema behavior changed. #1358 remains OPEN / GATED; Agent Runtime remains NON_ACTIVATABLE.


## 43. PR #1865 merged — corrected DB2-L conformance map — 21 December 2026

- **PR #1865 merged** as 66af67ebd54582401ae6546d8497bd1b94d5135c; current main at checkpoint is 66af67ebd54582401ae6546d8497bd1b94d5135c.
- Corrected the complete direct-SQLite inventory: eleven shared SQLite/PostgreSQL conformance suites cover all twelve business-domain direct-SQLite modules, with commercial analysis and risk review sharing one suite. The ordered TIA migration-plan test covers apply/verify/idempotency. The exact per-repository mapping and limits are now recorded in TIA_DB2L_COMPLETE_DIRECT_SQLITE_CONSUMER_INVENTORY_2026-12-21.md.
- Removed the obsolete recommendation to build a duplicate conformance package. Next: targeted gap analysis from existing conformance tests, transaction boundaries, schema verification and complete runtime reachability.
- PR #1865 exact-head Final Enterprise Batch Acceptance run 50825249375: SUCCESS; Project Activity Ledger append-event runs 50825249092 and 50825229583: SUCCESS. PR #1865 was documentation-only; no runtime/schema behavior changed.
- Issue #1358 received the corrected evidence and remains OPEN / GATED. Full Agent Runtime remains NON_ACTIVATABLE; EC-08 and W1/DB2-L/production gates remain open.


## 44. PR #1866 merged — checkpoint for corrected PostgreSQL conformance map — 21 December 2026

- **PR #1866 merged** as f30686b5d7afb76aa2667ad4f6a66e0fb6568973; current main baseline for this section is the same SHA.
- It records PR #1865's corrected business-repository conformance evidence and exact-head Enterprise/Activity Ledger checks. Exact-head Final Enterprise Batch Acceptance run 50825595238 and Project Activity Ledger append-event runs 50825595571 / 50825574361 succeeded.
- A targeted RLS/runtime-role source review found that the TIA business migration enables RLS on thirteen TIA business tables plus the migration ledger, while source search found no CREATE POLICY or FORCE ROW LEVEL SECURITY declarations. Existing migration tests verify relrowsecurity flags only and do not exercise a non-owner application role.
- Added TIA_DB2L_POSTGRES_RLS_RUNTIME_ROLE_ACCEPTANCE_GAP_2026-12-21.md to record the bounded evidence, PostgreSQL role semantics, missing runtime-role/tenant-context acceptance and safe next steps. This is not a claim of a live deployment defect; production role and policy state were not inspected.
- No database policy, role, grant, runtime setting, schema or production behavior changed. Next: Architecture/Security disposition of the intended app database role and tenant policy boundary, followed by disposable non-owner role characterization. Full Agent Runtime remains NON_ACTIVATABLE; #1358 and production gates remain OPEN / GATED.


## 45. PR #1867 merged — PostgreSQL RLS/runtime-role acceptance gap recorded — 21 December 2026

- **PR #1867 merged** as e34e0e4610e53007cd4ec871c20ad8854b328603; current main baseline is the same SHA.
- Added TIA_DB2L_POSTGRES_RLS_RUNTIME_ROLE_ACCEPTANCE_GAP_2026-12-21.md and linked it from the DB2-L inventory. The bounded source review records RLS enabled on thirteen TIA business tables plus the migration ledger, with no CREATE POLICY/FORCE RLS declarations found in the reviewed repository; tests verify RLS flags but do not exercise a non-owner application role.
- Exact-head Final Enterprise Batch Acceptance run 50826182883: SUCCESS; Project Activity Ledger append-event runs 50826182620 and 50826158445: SUCCESS.
- Issue #1358 received the source-bound RLS/runtime-role acceptance finding and remains OPEN. This is not a live deployment defect claim; no production DB, app role, credential or tenant data was inspected.
- Next: Architecture/Security acceptance of exact application DB role, owner/BYPASSRLS posture, tenant-context source/lifecycle and table policy matrix. Only then characterize an approved non-owner role on disposable PostgreSQL. No policy, grant, role or runtime behavior changed. Agent Runtime remains NON_ACTIVATABLE.


## 46. PR #1869 — disposable PostgreSQL RLS non-owner default-deny characterization — 21 December 2026

- Added `test_rls_default_denies_non_owner_role_without_policy` to `tests/test_tia_postgres_migrations.py`. The test uses a UUID-named isolated schema and a uniquely named NOLOGIN role; grants only schema USAGE and table SELECT/INSERT/UPDATE/DELETE; verifies the current table has no row policy; and characterizes the expected PostgreSQL default-deny behavior.
- Expected assertions: the non-owner role sees zero rows, UPDATE/DELETE affect zero rows, INSERT raises `InsufficientPrivilege`, while the table owner still sees its seeded row. The test revokes its temporary grants and drops its temporary role in cleanup.
- This is a disposable CI characterization of current PostgreSQL semantics, not an application-role recommendation, tenant policy design or production role test. No persistent role, policy, grant, tenant context, migration or runtime behavior was changed.
- Added the result and next dependency to `TIA_DB2L_POSTGRES_RLS_RUNTIME_ROLE_ACCEPTANCE_GAP_2026-12-21.md`. Positive tenant-scoped access and cross-tenant tests remain blocked until Architecture/Security accepts the intended role and policy contract.
- PR #1869 exact-head PostgreSQL Persistence Conformance and Final Enterprise Batch Acceptance must pass before merge. Issue #1358 remains OPEN; full Agent Runtime remains NON_ACTIVATABLE.


## 47. PR #1869 merged — PostgreSQL RLS non-owner default-deny characterization — 21 December 2026

- **PR #1869 merged** as `7c1180d0468cc2279bc87386cdf265ed8048f175`; current verified main is the same SHA.
- Added `test_rls_default_denies_non_owner_role_without_policy` to `tests/test_tia_postgres_migrations.py`. It applies the ordered TIA business migrations in its isolated schema, creates a unique NOLOGIN non-owner role, grants schema USAGE and table SELECT/INSERT/UPDATE/DELETE, and verifies RLS default-deny behavior with no row policy.
- Assertions passed: non-owner SELECT sees zero rows; UPDATE/DELETE affect zero rows; INSERT raises `InsufficientPrivilege`; owner sees its seeded row. Test cleanup revokes temporary grants and drops the temporary role.
- Exact-head checks all succeeded: PostgreSQL Persistence Conformance `50831085802`; Final Enterprise Batch Acceptance `50831085804`; DB2-L AST Census `50831085797`; Project Activity Ledger append-event runs `50831085754` / `50831077903`.
- Issue #1358 received the test evidence and remains OPEN / GATED. This is disposable PostgreSQL semantic characterization only; no production role, policy, grant, tenant context, migration or runtime behavior was changed.
- Next: Architecture/Security must accept the exact application role, owner/BYPASSRLS posture, tenant-context lifecycle and policy matrix before positive tenant-policy or cross-tenant tests. Full Agent Runtime remains NON_ACTIVATABLE.


## 48. Architecture/Security RLS runtime-role decision brief prepared — 21 December 2026

- Added `TIA_DB2L_RLS_RUNTIME_ROLE_ARCHSEC_DECISION_BRIEF_2026-12-21.md` against verified main baseline `a25f31cef0409e8286347268689da534a5f04143`.
- The brief consolidates the verified TIA authorization path, exact shared-connection composition, caller-owned transaction constraints, the 13-table relational scope-column matrix, and the passing non-owner default-deny characterization.
- It presents two principal alternatives without selecting either: (A) trusted owner/BYPASSRLS service role with application-enforced scope; (B) non-owner least-privilege role with transaction-local Business context and RLS policies.
- It explicitly surfaces the nonuniform Company relational projection (only a subset of tables has company_id), the migration-ledger access boundary, transaction/pool lifecycle and hierarchy-integrity questions.
- No runtime, role, grant, policy, GUC, migration or production behavior changed. This is a decision brief for Architecture/Security, not an approval.
- Next: Architecture/Security review and explicit disposition. Positive tenant-policy tests and runtime changes remain gated until the role/policy contract is accepted. #1358 remains OPEN; Agent Runtime remains NON_ACTIVATABLE.


## 49. PR #1872 merged — RLS default-deny characterization across all thirteen TIA business tables — 21 December 2026

- **PR #1872 merged** as `371f9e897f0cd9e5e750b53b69e56a76a5e3e935`.
- Expanded `tests/test_tia_postgres_migrations.py::test_rls_default_denies_non_owner_role_without_policy` from one relation to all thirteen TIA business tables.
- In disposable PostgreSQL 17 CI, the test inserts one synthetic owner-visible row per table; verifies RLS enabled and zero row policies on all thirteen; then verifies a temporary NOLOGIN non-owner role with explicit table privileges sees zero rows, UPDATE/DELETE affect zero rows, and INSERT is rejected for every table. Owner visibility is checked after role cleanup.
- Temporary role and grants are revoked/dropped. No policy, FORCE RLS, persistent role/grant, tenant context, migration, repository, runtime or production behavior changed.
- Exact-head test commit `fc582056ffae57d7ab5fa32b66a49228f395ecc1`: PostgreSQL Persistence Conformance `50833929423` — SUCCESS (**584 passed**); Final Enterprise Batch Acceptance `50833929653` — SUCCESS; DB2-L AST Census `50833929827` — SUCCESS; Project Activity Ledger PR/push runs `50833929594` / `50833884033` — SUCCESS.
- This is broader disposable PostgreSQL default-deny characterization, not app-role selection, tenant-policy acceptance or production isolation proof. Architecture/Security RLS runtime-role decision remains outstanding.
- Existing eleven shared SQLite/PostgreSQL conformance suites already cover all twelve business-domain modules; do not create duplicate conformance tests.

## 50. PR #1874 merged — model invocation COMMIT-acknowledgement loss characterization — 21 December 2026

- **PR #1874 merged** as `b1d4e75bb046dbf8542a8705d33cf8f93f711054`.
- Added deterministic fault injection to `tests/test_tia_postgres_model_invocation_ledger.py`: the real PostgreSQL transaction commits, then the test proxy drops the caller-visible COMMIT acknowledgement.
- Test 1: loss of acknowledgement after first attempt creation. Exact task/idempotency read-back finds exactly one durable `created` attempt and its `attempt_created` event; a retry is rejected with `ModelInvocationReconciliationRequired`, so a second attempt is not created.
- Test 2: loss of acknowledgement after transition to `execution_started`. Read-back confirms the committed status and immutable `execution_started` + `reconciliation_required` history; repeating the transition and creating a replacement attempt are both rejected.
- Exact-head commit `568d5a5fece092273910d397cee2d9cbf1382436`: PostgreSQL Persistence Conformance `50839041257` — SUCCESS (**586 passed**); Final Enterprise Batch Acceptance `50839041279` — SUCCESS; DB2-L AST Census `50839041287` — SUCCESS; Project Activity Ledger PR/push runs `50839041197` / `50839014042` — SUCCESS.
- Test-only change. No production ledger behavior, schema, migration, runtime, provider call, credential, external service or production activation changed. The tests characterize durable commit with lost acknowledgement and confirm the existing no-blind-retry guard.
- Issue #1358 remains OPEN / GATED; full PostgreSQL Agent Runtime remains NON_ACTIVATABLE. Next safe increment: continue transaction/recovery gap review across other Agent/Runtime stores; do not alter EC-08 typed audit or RLS runtime role before their explicit gates.


## 51. PR #1877 merged — PostgreSQL Tool Invocation COMMIT-acknowledgement loss characterization — 21 December 2026

- **PR #1877 merged** as `ae4100c5043443bed682c62adee77e3cd6e93f3f`.
- Added deterministic test-only fault injection to `tests/test_tia_postgres_tool_invocation_ledger.py` for post-COMMIT acknowledgement loss during first claim and completed-result persistence.
- First claim: exact read-back confirms one durable `started` invocation and a retry remains blocked by `ToolReconciliationRequired`.
- Completion: exact completed-result replay returns the stored result only when explicitly allowed; ordinary claim remains blocked. No second tool execution is implied.
- Exact-head PostgreSQL Persistence Conformance run `50844366684` — SUCCESS (**588 passed**); Final Enterprise Batch Acceptance `50844366931`, DB2-L AST Census `50844366669`, and Project Activity Ledger `50844366778` — SUCCESS.
- Test-only. No production ledger behavior, schema, migration, runtime, provider call, credentials or activation changed.

## 52. PR #1878 merged — coordinated reconciliation COMMIT-acknowledgement loss characterization — 21 December 2026

- **PR #1878 merged** as `9431cd8ec9d6d5124e4926c157b607c25e4c7e7c`.
- Added deterministic test-only fault injection to `tests/test_tia_postgres_reconciliation.py` for the single transaction coordinating reconciliation case, Business usage reservation, tool invocation state and TIA reconciliation audit outbox.
- After simulated caller-visible acknowledgement loss, exact read-back confirms all three business records and exactly one audit outbox event committed together. Repeating the exact same decision/evidence returns the stored resolution and does not append a duplicate event.
- The first CI attempt exposed a test-fixture connection-identity mismatch; the fixture was corrected to pass the same wrapped connection to the store, invocation ledger and usage guard. No production source was changed.
- Final exact-head PostgreSQL Persistence Conformance run `50849679925` — SUCCESS (**589 passed**); Final Enterprise Batch Acceptance `50849679919`, DB2-L AST Census `50849679972`, and Project Activity Ledger `50849679939` — SUCCESS.
- Test-only. This does not approve financial overrun settlement, bypass Owner/Foundation approval, close DB2-L #1358, select the production RLS role, close W1/#521 or authorize runtime/production activation.

**Current continuation:** continue bounded DB2-L transaction/recovery and operational-acceptance gap review. Do not alter EC-08 typed audit or the RLS runtime-role contract before their explicit Architecture/Security and Foundation gates. W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; #1358 and #455 remain OPEN / GATED; full PostgreSQL Agent Runtime remains NON_ACTIVATABLE.


## 53. PR #1879 merged — reconciliation audit outbox source-ACK COMMIT-loss characterization — 21 December 2026

- **PR #1879 merged** as `5262eac0d587bd0d073bddbcb48a44d10f191bfe`.
- Added deterministic test-only fault injection to `tests/test_tia_postgres_reconciliation.py` for the source-side `delivered_at` acknowledgement transaction.
- After simulated caller-visible COMMIT acknowledgement loss, pending-outbox and health read-back confirm the event is already delivered. Repeating the same acknowledgement is a no-op; no duplicate delivery is created.
- Exact-head PostgreSQL Persistence Conformance run `50850211807` — SUCCESS (**590 passed**); Final Enterprise Batch Acceptance `50850211674`, DB2-L AST Census `50850211688`, and Project Activity Ledger `50850215880` — SUCCESS.
- Test-only. This proves only the TIA source-outbox acknowledgement state; it does not prove Foundation delivery, independent witness durability, EC-08 typed audit acceptance or production relay operation.
- No production source, schema, migration, runtime, Foundation contract, role, provider or activation behavior changed.

**Current continuation:** continue the bounded DB2-L transaction/recovery and operational-acceptance gap review. Preserve the existing EC-08 and RLS Architecture/Security gates. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358 and #455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.


## 54. DB2-L transaction ownership and operational recovery review — 21 December 2026

- Added `docs/implementation/TIA_DB2L_TRANSACTION_OWNERSHIP_AND_OPERATIONAL_RECOVERY_REVIEW_2026-12-21.md` after inspecting the PostgreSQL business/API composition, model-only worker composition, worker runner lifecycle, FND-079 model-usage relay, reconciliation store and fenced Discovery destination adapter.
- The review distinguishes caller-owned connection boundaries from transaction owners and from separate Foundation/TIA commits. It records the tested atomic TIA reconciliation slice, FND-079 append-or-confirm/source-ACK protocol, and the exact limits of PRs #1877–#1879.
- New bounded operational findings: the model-only runtime has no `close()` contract while `worker_runner.py` requires one; FND-079 relay delivery is opt-in with no production scheduler/alert/escalation evidence; quarantined records are intentionally terminal absent separately authorized same-identity resolution; two connections in one disposable database do not prove independent failure domains; Agent/Runtime migration and backup/restore ownership remain unaccepted.
- No source, schema, migration, role, policy, runtime, scheduler, provider or production behavior changed. The review does not authorize quarantine release, EC-08 changes or RLS changes.
- W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358 and #455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.
- Next: use the review as the acceptance-gap baseline; do not implement managed runtime activation, quarantine release, scheduler or database-role behavior until their applicable Foundation/Architecture-Security/Owner gates are satisfied.


## 55. PR #1881 merged — worker runner invalid-runtime cleanup hardening — 21 December 2026

- **PR #1881 merged** as `e54211de6bb9b0dd4f91afacd5db61e95d6d8e23`.
- `run_worker_loop` now performs best-effort cleanup if its managed-runtime contract validation fails, including awaiting asynchronous `close()`. Cleanup errors are logged and do not mask the original `RuntimeConfigurationError`.
- Added tests for direct-loop invalid-runtime cleanup with async close, cleanup failure preserving the original contract error, and awaited async close on normal shutdown.
- Exact-head checks for `9ee86d8f881e5d694623e3e6a24f4efb8eb63e7f`: Portable Runtime lifecycle + OCI build SUCCESS; TIA Agent Runtime SUCCESS; Enterprise Batch Acceptance SUCCESS; Census checks SUCCESS; Project Activity Ledger append-event checks SUCCESS.
- This hardens only the generic worker lifecycle shell. It does **not** create a concrete `AI_GROUP_TIA_WORKER_FACTORY`, add ownership of caller-owned PostgreSQL/Foundation connections to `PostgreSQLTIAAgentRuntime`, or close the DB2-L managed-resource acceptance gap.
- No schema, migration, credential, role, policy, provider, scheduler, runtime activation or production behavior changed. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358 and #455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.
- Next: do not add a nominal production factory until trusted Foundation identity/credential composition, EC-08, full participant graph, connection acquisition/ownership and applicable gates are accepted. Continue with non-activating lifecycle/failure evidence only.



## 56. PR #1883 merged — worker cancellation cleanup characterization — 21 December 2026

- **PR #1883 merged** as `7dffa1ae7f4363ddc003e55478d53b1b5710d59a`.
- Added test-only failure injection to `tests/test_portable_runtime.py`: cancel the worker-loop task while `worker.run_once` is suspended in an active batch; assert `asyncio.CancelledError` propagates and the managed runtime's asynchronous `close()` is awaited.
- Exact-head PR commit `bffd6e8af5355d24eb03aff632425e6ab59655a0`: TIA Portable Runtime SUCCESS (including lifecycle tests and OCI build); TIA DB2-L AST Census SUCCESS; Project Activity Ledger SUCCESS; Final Enterprise Batch Acceptance SUCCESS.
- The test characterizes the runner's existing `finally` cleanup boundary under task cancellation. It does not prove cancellation safety of every concrete worker/provider/driver, transaction rollback semantics across external systems, process-signal delivery in a deployed supervisor, or PostgreSQL/Foundation resource ownership.
- Test-only; no runtime source, schema, migration, credentials, roles, policies, scheduler, provider, deployment or activation behavior changed.
- W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.
- Next: continue non-activating failure-boundary review. Keep factory construction cleanup owned by the factory until it successfully returns a managed runtime; do not add a nominal `close()` to the caller-owned PostgreSQL composition or infer production factory readiness.



## 57. PR #1885 merged — preserve primary worker failure when cleanup fails — 21 December 2026

- **PR #1885 merged** as `826567f1a6e8bf3d12b7438a9294d7c93ba479b1`.
- Corrected `run_worker_loop` cleanup precedence: when batch execution or task cancellation is already failing, a secondary ordinary exception from managed-runtime `close()` is logged and does not replace the primary exception. If the loop exits normally, a `close()` failure still propagates.
- Added failure-injection tests for batch exception + cleanup exception and `CancelledError` + cleanup exception.
- Exact-head commit `aaaffee2ff65bd317c2bdc75630e703be31cfabd`: TIA Portable Runtime SUCCESS (including lifecycle tests and OCI build); TIA Agent Runtime Tests SUCCESS; Final Enterprise Batch Acceptance SUCCESS; TIA DB2-L AST Census SUCCESS; W1 D05 AST Audit Producer Census SUCCESS; Project Activity Ledger SUCCESS.
- This preserves the primary failure signal and logs secondary cleanup failure; it does not guarantee that a failed `close()` released resources. Operational escalation/forced process termination and resource-owner recovery remain separate concerns.
- Bounded runner lifecycle change only. No concrete PostgreSQL factory, connection ownership, schema, migration, credential, role, policy, scheduler, provider or activation behavior changed.
- W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.
- Next: continue bounded worker shutdown/recovery review; explicitly test that a cleanup-only failure remains visible and do not infer resource release merely because cleanup was attempted.



## 58. PR #1887 merged — cleanup-only failure remains visible — 21 December 2026

- **PR #1887 merged** as `08f5346f7a977114a7f12e7755c0b41c758b2e8b`.
- Added a test-only case in `tests/test_portable_runtime.py`: the worker completes a normal batch and requests loop stop, but managed-runtime `close()` raises; the exact cleanup-only exception must propagate to the caller.
- Exact-head commit `1beea08940837502c4a7c0ea7bd12fbc1512b6be`: TIA Portable Runtime SUCCESS (including lifecycle tests and OCI build); TIA DB2-L AST Census SUCCESS; Project Activity Ledger SUCCESS; Final Enterprise Batch Acceptance SUCCESS.
- Together with PR #1885, the bounded contract is characterized on both sides: cleanup failure does not mask a primary batch failure/cancellation, and cleanup failure remains visible when no primary failure exists.
- This does not prove that resources were released when close failed, nor does it establish supervisor escalation, factory resource acquisition/rollback, PostgreSQL/Foundation connection ownership or production readiness.
- Test-only; no production runtime, schema, migration, credentials, roles, policies, scheduler, provider or activation behavior changed.
- W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.
- Next: continue non-activating review of worker factory construction failure and resource acquisition boundaries; keep factory-owned partial cleanup separate from runner-owned returned-runtime cleanup.


## 59. PR #1889 merged — PostgreSQL runtime composition failure leaves injected store unchanged — 21 December 2026

- **PR #1889 merged** as `8b98902e26bcfa26a4c383238b449eb03045d594` (head `90928f5c685f8e2ff79e99555b46809b112998c0`).
- In `src/tia/agents/postgres_runtime.py::build_postgres_tia_agent_runtime`, deferred the only mutation of the caller-injected `PostgreSQLAgentTaskStore` — `configure_workforce_candidate_resolution()` — until after the optional FND-079 Foundation audit relay has completed its validation/construction and the remaining composition objects are ready.
- Added two failure-injection tests in `tests/test_tia_postgres_runtime_composition.py`: (1) reject a Foundation audit repository sharing the source connection; (2) reject a repository missing exact event-ID lookup. Both assert the injected task store retains its original resolver and policy flags after factory failure.
- Exact-head checks all SUCCESS: TIA Agent Runtime Tests run `50859033850`; TIA PostgreSQL Persistence Conformance `50859034056`; Final Enterprise Batch Acceptance `50859033780`; TIA DB2-L AST Census `50859033791`; W1 D05 AST Audit Producer Census `50859033745`; Project Activity Ledger `50859033872`.
- The discovered failure was partial in-memory mutation of an injected store, not a leaked socket/connection. This composition helper receives caller-owned connections and injected participants; it does not open, close, pool, migrate or own them. A deployment/factory that acquires connections before calling it remains responsible for closing its own partially acquired resources if construction fails before returning a managed runtime.
- The runner cannot clean resources from a factory call that raises before returning a runtime. Keep factory acquisition/rollback distinct from runner cleanup of a successfully returned runtime. Do not add a nominal `close()` to `PostgreSQLTIAAgentRuntime` that closes caller-owned shared connections.
- Scope is bounded model-only composition/test hardening. No ToolBroker/EC-08, complete reconciliation runtime, production worker factory, schema, migration, credential, role, policy, scheduler, provider, deployment or activation change.
- W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 OPEN / GATED; TIA Production #455 OPEN / GATED; full PostgreSQL Agent Runtime NON-ACTIVATABLE.
- Next: continue reviewing the future factory contract for explicit acquisition order and rollback ownership without implementing or activating an unapproved production factory. Preserve caller-owned connection semantics and W1/DB2-L gates.


## 60. Outer worker-factory resource-acquisition audit — 21 December 2026

- Revalidated `worker_runner.main`, `load_factory`, `build_postgres_tia_agent_runtime`, the runtime composition tests and repository source search after PR #1889/#1890.
- `worker_runner.main` resolves a synchronous factory and calls it before it receives a runtime object. If that call raises, the runner has no handle to close; any connection, pool or other resource acquired inside the factory remains that factory's cleanup responsibility.
- The current PostgreSQL model-only composition helper accepts a caller-owned psycopg connection and injected participants. It does not call `psycopg.connect`, create a pool, run migrations, or close resources. Its one optional default participant (`PostgreSQLFoundationWorkforcePort`) is constructed over the same injected connection.
- Bounded source searches found no non-test concrete `AI_GROUP_TIA_WORKER_FACTORY` definition/caller, no `psycopg_pool` / `ConnectionPool` usage under the inspected source, and no `ExitStack` / `AsyncExitStack` pattern establishing an existing acquisition owner. Test-only disposable connections are not production resource ownership evidence. External host/deployment wiring remains UNKNOWN.
- **Decision:** do not add a speculative helper or a fake production factory. The future approved outer factory contract must register cleanup immediately after each successful acquisition; unwind acquired resources in reverse order if any later acquisition/composition step fails; distinguish pool ownership from checked-out connection return; preserve the primary exception/cancellation while reporting cleanup failures; and transfer the cleanup stack exactly once to a returned managed wrapper whose `close()` releases only resources that wrapper owns. Injected/shared caller-owned resources must never be closed by the model-only composition object.
- This is a source-audit and contract-definition result, not an implementation or acceptance of a production factory. No code, schema, migration, role, policy, credentials, provider, scheduler, deployment or activation changed. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358 OPEN / GATED; #455 OPEN / GATED; full PostgreSQL Agent Runtime NON-ACTIVATABLE.
- Next: wait for the required Foundation identity/audit and Architecture/Security RLS decisions before any concrete factory implementation; meanwhile continue only source-grounded, non-activating tests of already implemented boundaries.


## 61. PR #1892 merged — PostgreSQL usage-overrun approval settlement conformance — 21 December 2026

- **PR #1892 merged** as `946fdcea04a3bfd91f35866a597c93ba1b300e1b` (head `aa1b61d3e45babed888d26a133619241d9943217`).
- Added PostgreSQL conformance coverage for `PostgreSQLTIAUsageOverrunStore.settle_overrun` using an exact-connection synthetic revalidator. Positive path verifies the usage reservation, tool invocation and overrun case transition together, with one terminal TIA reconciliation outbox event. An identical approval/actor retry is verified idempotent without duplicate outbox emission or repeated live revalidation.
- Fail-closed path verifies a rejecting live revalidator leaves the reservation `RECONCILIATION_REQUIRED`, invocation `outcome_unknown`, overrun case `OPEN`, and writes no terminal `OWNER_APPROVED_USAGE_OVERRUN` event.
- Exact-head checks all SUCCESS: Final Enterprise Batch Acceptance run `50864664925`; Project Activity Ledger `50864664904`; TIA DB2-L AST Census `50864664983`; TIA PostgreSQL Persistence Conformance `50864664884`.
- **Evidence boundary:** the revalidator is a synthetic test double. These tests establish TIA transaction behavior and fail-closed semantics only; they do not prove the authoritative Foundation approval registry/verifier, production owner identity, EC-08 typed audit acceptance, independent failure domains, backup/restore/RPO/RTO or production settlement acceptance.
- Test-only. No source behavior, schema, migration, role, RLS, policy, credentials, provider, scheduler, deployment or activation changed. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 OPEN / GATED; TIA Production #455 OPEN / GATED; full PostgreSQL Agent Runtime NON-ACTIVATABLE.
- Next: continue source-grounded tests of existing transaction boundaries. Do not treat synthetic approval verification as Foundation integration; preserve the identity/audit and Architecture/Security RLS gates before any production factory or activation.


## 62. PR #1893 merged — usage-overrun COMMIT acknowledgement-loss conformance — 21 December 2026

- **PR #1893 merged** as `7e6da543995f360bed69830eb3983c91fc15c737` (head `58778dbdd0db19962500e5494fa53c9a076cda37`).
- Test-only coverage forces COMMIT acknowledgement loss in `PostgreSQLTIAUsageOverrunStore.settle_overrun`, verifies the reservation, invocation, overrun case and exactly one TIA source reconciliation outbox event were committed, then retries the same approval/actor against the real connection and confirms the committed result without repeating revalidation or duplicating the event.
- Exact-head checks all SUCCESS: TIA DB2-L AST Census `50866329028`; Project Activity Ledger `50866328879`; Final Enterprise Batch Acceptance `50866328928`; TIA PostgreSQL Persistence Conformance `50866328971`.
- **Evidence boundary:** synthetic exact-connection revalidator only. This does not prove Foundation destination delivery, independent witness durability, EC-08 typed audit acceptance, production approval identity or production relay operation. No source behavior/schema/role/policy/credential/provider/scheduler/deployment/activation changes.
- W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 OPEN / GATED; TIA Production #455 OPEN / GATED; full PostgreSQL Agent Runtime NON-ACTIVATABLE.
- **Direction checkpoint:** transaction conformance is supporting evidence, not the product destination. Next work must shift from isolated test hardening to closing source-grounded MVP integration/operational blockers: establish the real approved Foundation identity/audit and destination-delivery contracts, resolve Architecture/Security RLS/runtime-role gates, and establish the externally owned worker factory/resource lifecycle. Do not invent or activate missing wiring; implement only once the relevant contracts/approvals exist. Track each item against a concrete end-to-end capability and acceptance evidence.


## 63. EC-08 ToolBroker → Foundation typed-audit integration blocker revalidated — 21 December 2026

- Revalidated current-main `src/tia/agents/audit_sink.py`, `src/group_foundation/audit_contract.py`, the W1 EC-08 D05 decision, and `TIA_FOUNDATION_POSTGRES_TYPED_AUDIT_PORT_GAP_REVIEW_2026-12-21.md`.
- `FoundationRegistryToolAuditSink` remains legacy: fresh UUID per call, legacy `append_audit`, collapsed scope key, free-form reason metadata, and no typed receipt/exact read-back.
- The provider-neutral `FoundationAuditAppendPort` exists, but the current PostgreSQL Foundation audit store does not implement it. The SQLite reference adapter uses a separate contract table and is not the authoritative PostgreSQL system of record.
- D05 has classified `tia.tool.invoke` and recorded the ToolBroker role-ID versus application employee-ID actor distinction; this does not decide producer event identity/preimage, immutable projection, actor binding or cross-domain transaction mapping. The typed-port gap review explicitly prohibits a speculative adapter or parallel table before producer-specific D02/D04/D01 and Foundation/Architecture-Security acceptance.
- A focused closure sequence was recorded on W1/#521 comment `7922422037`: (1) D02 exact ToolBroker transition identity/projection and append/read-back mapping; (2) D04 retained metadata/provenance/lifecycle; (3) D01 UNKNOWN/CONFLICT hold/quarantine/reconciliation; (4) D05 actor/scope attribution; (5) Foundation + Architecture/Security authoritative PostgreSQL store, exact primary lookup/completeness and outer UoW ownership; then (6) implement adapter + TIA sink migration together with PostgreSQL crash/recovery conformance.
- Do not reopen the solved B0 claim-intent slice (#1770/#1774/#1820). Do not add another isolated hardening test as a substitute for this integration package. No source/schema/API/credential/provider/deployment/activation change made in this review.
- W1/#521 remains OPEN/BLOCKING W2; DB2-L/#1358 and production/#455 remain OPEN/GATED; full PostgreSQL Agent Runtime remains NON-ACTIVATABLE.


## 64. Delegated execution posture correction — 21 December 2026

- Reaffirmed the owner-approved delegation in `TIA-DEC-2026-12-10-01_Integrated_Execution_and_Programming_Delegation.md`: the TIA Technical & Programming Lead is authorized to make day-to-day technical/programming decisions, define implementation details within approved architecture/policy, coordinate internal functions, resolve technical conflicts within scope, and execute integrated work packages without asking the Owner to decide routine engineering details.
- **Operating correction:** absence of an active internal department Agent is not, by itself, a reason to pause engineering or wait for an internal response. The delegated lead will make and record technical dispositions as `Approved under Delegation`, implement the portions within scope, and continue independent workstreams.
- Preserve truthful authority labels: do not claim that a specialist department or Owner approved something when it did not. The delegation does not authorize impersonating Finance/Legal/Compliance, changing higher-level architecture or group policy, selecting unapproved external providers/credentials/spend, bypassing repository/security controls, or production activation.
- For a gated work package, separate (a) technical choices and implementation details that can be decided under delegation, (b) safe non-activating work that can proceed now, and (c) genuinely reserved decisions or required independent security/repository reviews. Stop only the affected gated portion; do not freeze unrelated MVP progress.
- Do not use missing department-agent responses as a generic blocker. Where an accepted decision already exists with conditions, discharge conditions within delegated technical scope and escalate only the residual reserved/professional judgment.
- This section changes execution posture only; it does not alter W0/W1/W2 order, D02/D04/D05 dispositions, Foundation's authoritative PostgreSQL contract, Architecture/Security RLS acceptance, DB2-L gates, production gates, or activation authority. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358/#455 OPEN / GATED; full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 65. D03 shared retrieval budget and source-policy verifier regression — 21 December 2026

### Merged implementation

- PR #1901 merged as `6692aa2de7f6e7aa1d6124e0280a7bb9ecc554c2`: D03 automated website retrieval now requires an injected shared reservation limiter when enabled. The PostgreSQL implementation uses per-source transaction-scoped advisory locks, database time, a rolling 60-second request window and expiring concurrency leases. Reservation/release use short independent transactions; no database transaction is held open during HTTP.
- The limiter migration `tia.website-retrieval-runtime` is isolated and was not applied. RLS is enabled on its internal table without a user-facing policy; runtime-role access remains a DB2-L/security gate. The PostgreSQL TIA composition remains disabled by default and requires explicit global enablement, a PostgreSQL shared limiter and a source allowlist. No source was activated.
- PR #1902 merged as `d4f18d8dda85a98cea376ef88c9210a7d3cdb7e6`: D03 grant lifecycle tests now exercise the actual source-policy verifier dependency. The D03 contract workflow passed 202 tests; Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger also succeeded.
- The grant creation service already fails closed unless a callable `source_policy_verifier.verify_source_policy` independently revalidates the exact source locator, terms, license, access-policy and robots-policy references, permitted use and retrieval mode. PR #1902 replaced a placeholder test dependency with a deterministic synthetic verifier and added positive, negative-result and missing-verifier tests.

### Operational gap — do not mark closed

- A repository-wide source search found no concrete production `SourcePolicyVerifier` implementation; only the injected service port and test doubles are present. Therefore synthetic contract tests prove fail-closed wiring, not actual verification of live terms, licenses, access restrictions or robots policy.
- Next bounded implementation: define and integrate a production-grade source-policy verification/evidence contract with verifiable provenance, freshness, exact source/version/scope binding, authorized decision-actor attribution, exact Owner authority and fail-closed unavailable/ambiguous states; no independent-human review prerequisite. Keep all tests synthetic/local. Do not introduce live external policy fetches, paid services or source activation without separate source-specific approval and security/operational gates.
- D03 currently remains SQLite-backed while TIA's shared retrieval limiter is PostgreSQL; do not claim cross-domain atomicity. Runtime-role RLS, PostgreSQL authoritative D03 persistence, production worker composition and source-specific activation remain separate gates.
- Main was verified at PR #1902 merge commit `d4f18d8dda85a98cea376ef88c9210a7d3cdb7e6`; the handover documentation was subsequently updated. No post-merge push workflows were returned at verification time.
- Status unchanged: W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 66. D03 policy attestation v2 and fixture cleanup — 21 December 2026

### Merged

- PR #1903: `b15bf0bc75088f84728b7b4ffbd985e6f7a4df63` — typed source-policy attestation contract v2.
- PR #1904: `7b2db0f632b14de13fa38e0eac786d8fdb6fc1a3` — correct source approval metadata fixture field names and test cleanup.
- Main was verified at `7b2db0f632b14de13fa38e0eac786d8fdb6fc1a3`. No post-merge push workflows were returned at verification time.

### D03 contract v2 behavior

- New `SourcePolicyVerifier` protocol returns immutable `SourcePolicyVerificationReceipt`; boolean results are rejected.
- Receipt binds exact source ID/version, Foundation scope, source locator, permitted use, retrieval mode, exact purpose, terms/license/access/robots policy references, four individual outcomes, four distinct evidence refs, verifier identity, immutable verification ref, verification time and expiry.
- D03 validates exact binding, freshness, all-VERIFIED outcomes and evidence references at source draft and automated grant creation.
- Grant policy outcomes are derived from the trusted receipt; caller-supplied status enums cannot override it. Grant persists `policy_verification_ref`.
- D03 retrieval authorization contract is version 2. Legacy v1 grants and missing policy receipt references cannot authorize automated retrieval.
- Tests explicitly cover missing verifier, legacy Boolean result, negative result, wrong source version, missing receipt reference and caller-supplied status not being authoritative.

### Validation

PR #1903 and PR #1904 applicable checks passed: D03 Research Integration Contract Tests (206 tests), TIA Operational Acceptance, PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, Governed Provider Integration, DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger.

### Remaining gate — do not mark production-ready

- There is still no concrete production `SourcePolicyVerifier` implementation in the repository. The typed port and synthetic fixtures close the ambiguous boolean contract only; they do not validate real terms, licenses, access restrictions or robots policy.
- A trusted production verifier must resolve the exact evidence references, evaluate them for the intended purpose, and issue source/version/scope-bound receipts with freshness and provenance. Do not add legal judgments or live external policy fetches without the appropriate qualified review and separate source-specific authorization.
- No source activation, external HTTP, paid provider, production migration, deployment or credential change occurred.
- D03 remains SQLite-backed; TIA PostgreSQL shared retrieval budgets are separate and do not provide cross-domain atomicity. Runtime-role RLS, PostgreSQL authoritative D03 persistence, production worker composition and pilot activation remain separate gates.
- Status unchanged: W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 67. Owner delegation clarification and D01 trusted operational creation — 21 December 2026

### Operating authority — supersedes conflicting older wording

The Owner has explicitly confirmed that the current project is managed by the Owner and the delegated TIA execution lead; there are no active departmental Agents, separately staffed authority owners or independent reviewers. The execution lead is authorized to decide and implement internal technical, architectural, security-design, operational and programming matters within the agreed project vision. Absence of an unstaffed internal role or independent reviewer is not a blocker for such work. Automated tests and the execution lead's self-review are engineering controls only; they must not be described as independent assurance.

The Owner retains decisions requiring a real external person or commitment, including qualified legal/professional judgment, paid spend, third-party provider/account/credential commitments, external communications, and material production exposure that requires Owner action. Present any such decision to the Owner with plain-language options, recommendation, consequences and risks; continue unaffected internal work.

This section supersedes earlier checkpoint wording that treated an independent departmental/security reviewer as a prerequisite for internal delegated engineering. It does not authorize impersonating a human, claiming a non-existent review, bypassing repository controls or claiming production readiness without the relevant evidence.

### Merged PRs and exact evidence

- **PR #1905** — merged as `1d846afd7e4485af1516beaaad9425d56eb0a9de`. D04/EC-08 source-bounds and canonicalization review only; it records source facts and gaps without approving a production canonicalization contract.
- **PR #1906** — merged as `bd8a7b8971be54dbb869ca8eda781b56bfdcd91e`. D01 delegated operational disposition for UNKNOWN, conflict, quarantine, severity triage and Owner escalation.
- **PR #1907** — merged as `b96afbdeec67467eab86e2b74c71a0369927ff97`. Adds trusted idempotent incident and internal-notification creation through existing services.

PR #1907 exact-head CI passed:
- Final Enterprise Batch Acceptance Tests.
- W1 D05 AST Audit Producer Census (including the explicitly reviewed 201 → 203 test/reference constructor-candidate baseline change).
- TIA DB2-L AST Census.
- Project Activity Ledger.

Main was verified at `b96afbdeec67467eab86e2b74c71a0369927ff97`. No post-merge push workflow runs were returned at verification time. PR reviews were empty; no independent reviewer is staffed or required for this delegated internal change.

### D01 trusted service boundary delivered

- `IncidentApplicationService.open_from_source`: dedicated `operations.incident.create` permission; trusted actor; complete exact Group/Company/Business scope; deterministic identity from source type/event and scope; create-or-confirm semantics; immutable-content conflict rejection; trusted opener recorded in incident event history.
- `InternalNotificationService.create_incident_notification`: dedicated `operations.notification.create` permission; trusted actor; complete exact scope; deterministic source identity shared with the incident; explicitly configured role queue; bounded notification type; idempotent create-or-confirm; immutable-content conflict rejection.
- Existing Platform Incident Registry and internal notification inbox are reused. No parallel queue or new table was added.
- Focused tests cover successful creation, idempotent replay, changed-content conflicts, permission denial, incomplete scope, configured-queue rejection, and actor attribution. The focused test module is wired into the Final Enterprise Batch Acceptance workflow.

### Remaining engineering work — continue without artificial approval waits

1. Wire TIA UNKNOWN/quarantine/reconciliation outcomes to the trusted incident and notification application services, preserving the exact source identity and scope.
2. Add failure-injection and restart/recovery tests for incident creation succeeding while notification creation fails, then replaying safely with the same source identity.
3. Establish the PostgreSQL authoritative implementation and transaction/atomicity contract before claiming production durability; SQLite remains reference/test only.
4. Add a real runtime composition path and source-level permission catalogue/authorization wiring. New permission identifiers do not prove active production catalogue entries or grants.
5. Do not treat configured role queues as staffed recipients, external alert delivery, human acknowledgement or an on-call rota. No external notification provider or SLA is configured.

### Non-claims and status

No source was activated, no live external HTTP or paid provider was used, no credentials or deployments were changed, and no production activation occurred. The merged D01 work is a trusted application-service capability on the existing SQLite reference stores; it is not PostgreSQL production persistence or full operational readiness.

W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE. TIA MVP/backend and AI Group integration remain the priority; no dashboard diversion.

## 68. TIA reconciliation-to-incident projection — PR #1910 — 21 December 2026

### Merged implementation

PR #1910 merged as `e4a5ea8c9c77e518811d18962aecc45049adc71d`.

Added `TIAReconciliationIncidentProjector` in `src/tia/agents/operational_incidents.py`. It maps an OPEN provider `ReconciliationCase` to the existing Platform Incident Registry and internal notification inbox using the trusted application services. It derives stable source identity from exact Group/Company/Business scope plus case ID; no parallel queue/table is introduced.

The projection requires:
- a live Foundation `TrustedRequestContext`;
- exact permissions `operations.incident.read`, `operations.incident.create`, and `operations.notification.create`;
- explicit severity configuration;
- an explicitly configured role queue.

If incident creation succeeds but notification creation fails, replay reads the existing incident and reuses its original occurrence timestamp; the incident is not duplicated and notification creation can be retried idempotently.

### Tests and exact CI evidence

Exact head `75e41ebeada6edf1ff09320f2c23df6b7dd02bbf` passed all seven reported checks:
- Final Enterprise Batch Acceptance Tests.
- TIA Agent Runtime Tests.
- W1 D05 AST Audit Producer Census.
- TIA DB2-L AST Census.
- TIA PostgreSQL Persistence Conformance.
- Project Activity Ledger (two check runs were reported for append-event and both completed successfully).

The D05 reference/test constructor-candidate baseline was explicitly reviewed and updated from 203 to 206 because the new test module adds one incident-service and two notification-service fixtures. No source-side constructor candidates or authorization boundary changed.

Main verified at `e4a5ea8c9c77e518811d18962aecc45049adc71d`. No post-merge push workflow runs were returned at verification time.

### Not yet established

The projection service is not yet automatically invoked by the provider UNKNOWN hook or a recovery worker. A live trusted-context provider and runtime composition are still required; do not pass a fabricated or expired actor context. Severity and queue mappings must be configured from explicit policy, not test fixtures. The current work does not establish human staffing, external delivery or acknowledgement.

SQLite remains reference persistence. PostgreSQL authoritative incident/inbox persistence, cross-store atomicity or durable outbox, restart/recovery execution, and production runtime composition remain open. No source activation, live HTTP, paid provider, credential change or deployment occurred.

### Next work

1. Compose a reauthenticated Foundation workload identity with the projector, checking all three exact permissions and keeping the session valid only for the projection operation.
2. Add a durable pending-projection/recovery path so a notification failure is retried after process restart without repeating provider execution or losing the original source identity.
3. Establish the PostgreSQL authoritative incident/inbox implementation and explicit transaction/outbox boundary.
4. Add process-kill/restart and failure-injection acceptance tests across reconciliation case → incident → notification.

Statuses unchanged: W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## Latest verified continuation — PR #1912 merged (21 December 2026)

- **Current `main`:** `caf3124316f2ccf61a74f2b3f17ed40707932161`.
- **PR #1912:** merged. Exact PR head `b0ffff67129ad164bc51f9fd954f0b00639638a0`; merge commit `caf3124316f2ccf61a74f2b3f17ed40707932161`.
- **Exact-head CI:** all eight runs succeeded: TIA PostgreSQL Persistence Conformance, TIA Agent Runtime Tests, TIA DB2-L AST Census, TIA Governed Provider Integration Tests, Project Activity Ledger, W1 D05 AST Audit Producer Census, TIA Reconciliation Tests, and Final Enterprise Batch Acceptance Tests.
- **Delivered:** Foundation-authenticated `FoundationTIAIncidentProjectionInvoker`; exact task/case/role/scope checks; fixed incident/notification permissions; short-lived trusted session revoked after invocation; optional provider-adapter composition hook after durable OPEN reconciliation-case creation.
- **Failure behavior:** a failed projection leaves the durable reconciliation case available. No scheduled retry worker or process-restart recovery is included yet. Overrun cases are not projected by this port.
- **Not established:** live Foundation credentials/grants, severity/queue configuration, runtime auto-composition, PostgreSQL authoritative incident/inbox persistence, cross-store atomicity/outbox, restart recovery, external alert delivery, human acknowledgement, or production readiness. SQLite remains reference persistence.
- **Next implementation package:** build idempotent recovery/replay by enumerating eligible durable reconciliation cases under authorized scope, preserving original case/source identity and timestamps and never repeating provider execution. Follow with a source-grounded PostgreSQL incident/inbox transaction/outbox design and crash/restart conformance using existing contracts; do not create a speculative parallel queue/table.
- No source activation, live external HTTP, paid provider, credential change, deployment or production release occurred. Statuses unchanged: W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 66. PR #1914 merge and recovery-runtime continuation — 22 December 2026

- PR #1914 merged successfully by squash as `e8d3cbf8607b215255f879c6a598d8ce149e1be1`; verified `main` HEAD matches. Exact PR head `4ce176a1af44fc0307684cf92c0f0e572fa3c30d` passed all six required checks: Final Enterprise Batch Acceptance, TIA Agent Runtime, append-event / Project Activity Ledger, W1 D05 Census, DB2-L Census and PostgreSQL Conformance.
- Post-merge push inspection found Project Activity Ledger run `50914401846` QUEUED; no post-merge acceptance success is claimed.
- The merged `TIAIncidentProjectionRecoveryWorker` replays OPEN standard reconciliation cases within one exact Business scope, resolves a fresh execution context per case and delegates Foundation authentication/permission checks to the existing invoker. It has no scheduler, scope enumerator, concrete context resolver, persistence migration or runtime composition.
- Source audit confirms `worker_runner.py` already provides the portable worker lifecycle (bounded batches, poll interval, SIGTERM/SIGINT and managed cleanup). Reuse it; do not add a parallel scheduler or daemon. `TIAAgentTaskWorker` remains one-batch and caller-scheduled.
- Critical context-resolution gap: standard `ReconciliationCase` persists task ID and executor role but not exact policy-bound worker/attempt provenance. The Foundation incident invoker requires a verified exact worker identity for policy-bound tasks. Provider adapter currently has the originating `AgentExecutionContext` but does not persist that identity into the case. Do not reconstruct it from role alone or an unbound mutable task attempt.
- Scope-authority gap: Foundation's workload authorization port checks permissions for a supplied exact scope but does not enumerate Business scopes authorized for the recovery workload. Do not infer authorization from database visibility or enumerate all tenant scopes without an authoritative scope provider.
- Next package, approved under delegation: (1) persist immutable originating role/worker/attempt provenance in standard reconciliation cases across SQLite reference and PostgreSQL; fail closed for legacy/missing policy-bound identity; (2) provide a trusted exact Business-scope enumerator; (3) resolve and reauthenticate the exact task/role/worker through Foundation; (4) compose recovery after each normal bounded task batch through the existing worker lifecycle; (5) add crash/restart, cancellation, missing-identity, wrong-scope and notification-failure replay acceptance.
- PostgreSQL incident/inbox authoritative persistence and cross-store outbox remain separate gates. No source activation, live HTTP, paid provider, credential change, deployment or production release occurred. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 67. PRs #1915–#1916 merged — execution provenance for recovery — 22 December 2026

- Latest verified main HEAD: `d16346843c091f88c8444c659d2e7cb77a121b79`.
- PR #1915 handover refresh merged as `1f2701027b4a4cc7e9d609dd975b33f95c331f54`; all three exact-head checks succeeded.
- PR #1916 merged as `d16346843c091f88c8444c659d2e7cb77a121b79` from exact head `39de47dafe968ac1ff12f00aea3b07db48a7d582`; all eight exact-head checks succeeded: TIA Agent Runtime, TIA Reconciliation, Final Enterprise Batch Acceptance, W1 D05 Census, TIA Governed Provider Integration, DB2-L Census, Project Activity Ledger and TIA PostgreSQL Persistence Conformance.
- Standard reconciliation cases now persist optional immutable originating `executor_worker_id` + `executor_attempt_id`. PostgreSQL migration 0019 adds both columns and a paired-value constraint; SQLite reference persistence upgrades existing tables and enforces the pair with triggers. Provider adapter records the originating verified context when available. Missing identity is retained as NULL and fails closed during policy-bound recovery; legacy rows are not backfilled or guessed.
- `FoundationTIAIncidentProjectionInvoker` enforces exact case/context worker+attempt equality for policy-bound tasks. `TIAReconciliationCaseExecutionContextResolver` rebuilds task, role, scope and worker identity from the durable case, then the existing invoker performs fresh Foundation authentication and fixed incident/notification permission checks.
- PR #1914's restart-safe recovery worker remains a component only. No concrete Foundation-authorized Business-scope enumerator or runtime composition exists yet. Existing `worker_runner.py` polling, graceful stop and cleanup lifecycle is the approved integration point; do not add a second scheduler/daemon/queue.
- Post-merge push evidence for PR #1916: Project Activity Ledger run `50915802381` SUCCESS and W1 D05 Census run `50915802490` SUCCESS. No separate post-merge Enterprise Acceptance result is claimed.
- Next: inspect/establish Foundation-owned exact Business-scope enumeration, implement a fail-closed scope provider with cross-tenant/revocation tests, then compose recovery after bounded task batches in the existing portable worker loop. PostgreSQL incident/inbox authoritative persistence and cross-store outbox remain separate acceptance gates.
- No source activation, live external HTTP, paid provider, credential change, deployment or production release. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 68. PRs #1918–#1919 merged — recovery scope, worker loop and PostgreSQL incident/inbox — 22 December 2026

- Verified code baseline: `861fb48d7fbc3c0afe6fc8cde6ea04997223c3fb`.
- PR #1918 merged as `8f5c999442133d1713bca9a017be5f66d8bdcc48` from exact head `0a8c9834b29346bd75138643ed7850735dd05c31`; all eight exact-head checks succeeded. It adds exact Foundation workforce Business-scope enumeration, active virtual-agent identity validation, per-scope assignment revalidation, a recovery runner and a hook after each bounded task batch in the existing worker loop. It adds no second scheduler/queue.
- PR #1919 merged as `861fb48d7fbc3c0afe6fc8cde6ea04997223c3fb` from exact head `be857df90fbc248da9f9af646c5d7b6f154a8e07`; all five exact-head checks succeeded. It adds PostgreSQL incident and internal notification adapters, migration 0002, generic service repository contracts and disposable PostgreSQL tests for idempotency, exact scope, versioned actions and partial projection replay.
- PR #1918 post-merge evidence: Project Activity Ledger `50917625951` SUCCESS; W1 D05 Census `50917626012` SUCCESS; TIA Portable Runtime `50917625965` SUCCESS; additional ledger run `50918133902` SUCCESS.
- PR #1919 post-merge evidence: Project Activity Ledger `50919883261` SUCCESS; W1 D05 Census `50919883405` SUCCESS.
- The TIA reconciliation case remains the durable retry source. No second queue/outbox or mutable processed marker was added. PostgreSQL incident/inbox adapters are tested but are not yet composed into the PostgreSQL TIA runtime; full runtime remains NON_ACTIVATABLE.
- Next: compose PostgreSQL reconciliation, incident and inbox stores with the exact task/workforce connection, context resolver, Foundation invoker, scope provider and recovery runner. Require explicit configuration for recovery role, recipient role mapping and severity; do not choose a human queue or production role implicitly. Add crash/restart, partial-failure, cancellation, revoked assignment and per-case reauthentication tests.
- Cross-store delivery acknowledgement/outbox, W1/DB2-L gates and production activation remain separate gates. No live sources, external HTTP, paid provider, credential change, deployment or production release. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED.


## 69. PR #1921 — PostgreSQL incident recovery runtime composition — 22 December 2026

### Merge and CI evidence

- PR #1921 (`feat(tia): wire PostgreSQL incident recovery into worker runtime`) merged by squash as `fc5ce267bbba62e244e9a6f7e6c5809e6a21d071` from exact head `a55e7834cd6c4d219e7521a1e051071098f21cb2`.
- Verified live `main` HEAD equals `fc5ce267bbba62e244e9a6f7e6c5809e6a21d071`; PR state is closed and `merged=true`.
- All six exact-head checks succeeded: TIA Agent Runtime `50942381622`; W1 D05 Census `50942381542`; DB2-L Census `50942381565`; Project Activity Ledger `50942381524`; TIA PostgreSQL Persistence Conformance `50942381532`; Final Enterprise Batch Acceptance `50942381676`.
- No post-merge push workflow runs were returned at verification time; do not claim post-merge workflow acceptance.

### Delivered

- `PostgreSQLTIAIncidentProjectionComponents` and `build_postgres_tia_incident_projection_components` compose PostgreSQL reconciliation persistence, exact task execution context resolution, Foundation-authenticated incident projection, exact Business-scope enumeration and recovery runner.
- `build_postgres_tia_agent_runtime` optionally accepts the validated component graph and injects its runner into the existing `TIAAgentTaskWorker` loop.
- Composition rejects split PostgreSQL connections and mismatched object identities across task store, invocation ledger, usage guard, workforce port, reconciliation store, incident registry and notification inbox.
- Caller must explicitly compose the incident/notification services and projector. Severity, recipient queue, trusted-context verifier and scoped authorizer are not inferred. Both services must share the exact Foundation context verifier and scoped authorizer; notification queue membership must use the exact workforce port.
- Runtime activation remains `NON_ACTIVATABLE`. No second scheduler, daemon, queue or processed marker was added.
- Source inspection of `worker_runner.py` confirms the exact configured `worker_id` is passed to every `run_once`. Recovery-enabled worker rejects missing worker identity and runs recovery after every bounded batch, including empty batches.

### Not yet proven / not activated

- Exact-head tests validate composition, shared dependencies, split-connection rejection and unmapped queue rejection. They do not yet execute the fully composed PostgreSQL recovery runtime against a disposable database through process termination/restart.
- No live PostgreSQL runtime, workload credentials, production severity/recipient mapping, queue staffing, external alert delivery or human acknowledgement is configured.
- No source activation, external HTTP, paid provider, credential change, deployment or production release occurred.
- W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.

### Next engineering package

1. Integrate `PostgreSQLTIAToolAuditOutbox` with `PostgreSQLTIAToolInvocationLedger`, enforcing exact shared connection-object identity and using `persist_in_current_transaction` inside the ledger's caller-owned transaction.
2. Persist the selected source intent atomically with the corresponding invocation transition: started/claim, completed, not-executed-before-provider, outcome-unknown, idempotent replay, and the three selected fence-unavailable/stale-lease denial outcomes. Do not add generic pre-entry denials or claim-conflict/reconciliation rows beyond the D02 selection.
3. Build the real ToolBroker envelope from trusted execution context: fixed `producer_event_name="tia.tool.invoke"`; selected semantic row in `outcome`; deterministic source identity; exact actor/scope/policy references; no raw payload, serialized task, provider response or free-form exception metadata.
4. Replace the current legacy ToolBroker audit sink only through the typed source-outbox → Foundation relay path. Started-event delivery must be confirmed before provider entry; terminal audit uncertainty must preserve the provider/business result and must never authorize provider replay.
5. Add end-to-end PostgreSQL tests for source transition + outbox atomicity, lost COMMIT acknowledgement, exact Foundation append/read-back, conflict/UNKNOWN quarantine, worker restart, repeated replay observation identity, and no provider re-execution.
6. Reconcile D04 field minimization/size/retention/export and D05 actor/effect/witness requirements with Foundation/Architecture-Security acceptance before any runtime activation. Keep the accepted interim Owner-only operations and cached READ_ONLY Option A unchanged.
7. Preserve `NON_ACTIVATABLE`, #521, #1358 and #455 gates; no production DB migration, live source, external delivery, credential change, deployment or release without the reserved approval.



## 10. PR #1923 — PostgreSQL incident projection restart recovery — 22 December 2026

- PR #1923 merged by squash as `0dea02672ceb22bfeadee350ddb0f34d62e2d6d8`; exact tested head `a2b5696f16d1f0fc258ec360b7599547d710721f`.
- All four exact-head workflows succeeded: TIA DB2-L AST Census (`50944719719`), TIA PostgreSQL Persistence Conformance (`50944719856`), Final Enterprise Batch Acceptance Tests (`50944719658`), Project Activity Ledger (`50944719654`).
- Added disposable-PostgreSQL restart recovery coverage: incident transaction commits while its COMMIT acknowledgement is lost before notification persistence; recreated adapters/worker retry the same OPEN case; incident and notification remain unique; stable source and incident IDs are preserved; original provider invocation remains `outcome_unknown` and is not repeated. A third scan reprojects the OPEN case idempotently; no processed marker is intended.
- The test uses a controlled invoker and proves PostgreSQL persistence/replay semantics, not real Foundation authentication. No provider execution, external delivery, production activation or deployment was added.
- Next: test Foundation authorization revocation between authorized scope enumeration and per-case processing. Require fresh context resolution and Foundation reauthentication to reject; case remains OPEN and no incident/notification is projected. Keep this proof separate from the PostgreSQL persistence restart test.
- Latest merged code baseline: `0dea02672ceb22bfeadee350ddb0f34d62e2d6d8`. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 11. PR #1925 — Foundation assignment revocation during recovery — 22 December 2026

- PR #1925 merged by squash as `3f1233d20267d8c1b3368e90b2cf999f666d24e6`; exact tested head `7674ee553651e77f2e87850ad3324acae3d3d7d7`.
- All four exact-head workflows succeeded: TIA DB2-L AST Census (`50945222833`), TIA Agent Runtime Tests (`50945222839`), Project Activity Ledger (`50945222855`), Final Enterprise Batch Acceptance Tests (`50945222976`).
- Added integrated recovery revocation coverage: the Foundation-backed scope provider and recovery runner enumerate/revalidate the recovery worker scope; the controlled workforce port revokes the originating task executor's assignment before per-case projection; fresh context resolution runs; the Foundation authorization test double denies the exact-scope check; its temporary session is revoked; the case remains OPEN; no projector/incident/notification write occurs.
- The test uses controlled Foundation/workforce doubles; it does not prove behavior against a live Foundation database or production credentials/assignments. It is not runtime activation or production acceptance.
- PR #1924 documentation refresh merged as `6c7e039c1bfde2a2b825dc50a1094c452e42a3bb`; Project Activity Ledger and Final Enterprise Batch Acceptance succeeded.
- Next: combine revocation with the disposable-PostgreSQL composed recovery path, proving durable OPEN-case retention/no incident or notification after denial. Keep this separate from restart replay and preserve all production gates.
- Latest verified merged code baseline: `3f1233d20267d8c1b3368e90b2cf999f666d24e6`. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 12. PR #1927 — PostgreSQL case retention after Foundation revocation — 22 December 2026

- PR #1927 merged by squash as `029165e63c03dd54cf8d81c3f59f3d6530a5f982`; exact tested head `aa25ecbf31ea8f826dfdd7c494cf78b1120a7af1`.
- All four exact-head workflows succeeded: TIA PostgreSQL Persistence Conformance (`50945578685`), TIA DB2-L AST Census (`50945578719`), Final Enterprise Batch Acceptance Tests (`50945578704`), Project Activity Ledger (`50945578769`).
- Added disposable-PostgreSQL revocation coverage through the actual PostgreSQL reconciliation store, Incident Registry and Notification Inbox plus Foundation-backed scope provider, recovery runner/worker and incident-projection invoker. Controlled workforce/Foundation ports revoke the originating executor assignment after scope enumeration and reject per-case permission authorization.
- Verified: case remains OPEN; no incident or notification is persisted; projector is not called; temporary Foundation session is revoked; original provider invocation remains `outcome_unknown` and is not re-executed.
- Authorization/workforce use controlled test doubles; no live Foundation DB, credentials, production assignments, external provider or delivery. PostgreSQL persistence uses the disposable conformance database. This is not production acceptance.
- Next: audit service/transaction composition and cross-store audit delivery boundaries against accepted Foundation/EC-08 contracts; do not invent a production composition or treat conformance as runtime activation.
- Latest verified merged code baseline: `029165e63c03dd54cf8d81c3f59f3d6530a5f982`. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 13. PR #1932 — PostgreSQL recovery dependencies and worker-loop integration — 22 December 2026

- PR #1932 merged by squash as `560e4418d048f5dcf3562367fa5656821fda60a8`; exact tested head `b25d33cd3342451fc4395f5659770c39629912b2`.
- Exact-head workflows all succeeded: TIA PostgreSQL Persistence Conformance `50948646801`; TIA Agent Runtime `50948646297`; TIA DB2-L AST Census `50948646888`; W1 D05 Census `50948646634`; Project Activity Ledger `50948646316`; Final Enterprise Batch Acceptance `50948646376`.
- Fixed a composition mismatch: PostgreSQL reconciliation now receives the PostgreSQL TIA tool-invocation ledger and Group provider-usage guard, not the unrelated model invocation ledger/model usage guard. Runtime composition verifies exact object identity and exact shared PostgreSQL connection.
- Fixed PostgreSQL task-store `get` and `list_attempt_events`: standalone reads own and close a short transaction; reads inside an existing caller-owned transaction join it without committing the outer transaction. Added tests for both behaviors.
- Added an end-to-end disposable-PostgreSQL worker-loop integration journey: an existing `NEEDS_REVIEW` task with an `outcome_unknown` provider invocation and durable OPEN reconciliation case is recovered through `TIAAgentTaskWorker.run_once`; actual PostgreSQL task/reconciliation/incident/notification stores and Foundation workforce enumeration are used.
- Verified the incident and notification are created exactly once, temporary Foundation session is revoked, task remains `NEEDS_REVIEW`, provider invocation remains `outcome_unknown`, provider reservation remains `RESERVED`, and no provider execution occurs.
- Foundation workload authorization and the synthetic recipient queue remain controlled test dependencies. No live Foundation credentials/database, external alert delivery, ToolBroker activation, independent audit witness, deployment or production release is established. Runtime remains `NON_ACTIVATABLE`.
- Next: EC-08 typed-audit decision reconciliation and required cross-domain acceptance; only then consider the PostgreSQL typed-audit adapter and legacy sink migration.



## 14. PR #1934 — D01 EC-08 Owner operational decision brief — 22 December 2026

- PR #1934 merged by squash as `037a54427b2093e15c28279ecdff21736d522531`; documentation only.
- Added `docs/implementation/D01_EC08_OWNER_OPERATIONAL_DECISION_BRIEF_2026-12-22.md`, grounded in the 21 Dec EC-08 cross-domain package, the D01 current-main closure matrix and the D01 UNKNOWN state-model draft.
- Recommended interim posture: Owner-only manual case ownership; no assumed staffed queue, external alert transport, numeric SLA or automatic escalation; exact-scope read-only inspection; no blind replay, reservation release, settlement, approval override or permission change; existing worker-loop recovery remains bounded and unscheduled.
- Owner accepted both interim choices on 22 Dec 2026: Owner-only fail-closed operations and cached READ_ONLY replay Option A (fresh exact actor/scope authorization, cached result only, no provider re-entry, distinct replay observation identity; earlier terminal append remains UNKNOWN until same-identity authoritative resolution).
- This brief is not D01 acceptance, Foundation/Architecture-Security acceptance or runtime authorization. No code, schema, API, staffing, alert channel, SLA or production behavior changed.
- Owner decision is recorded and accepted in PR #1936. Next: reconcile the candidate envelope mapping and close the D04/D05 actor/scope and Foundation same-store acceptance gaps; preserve #521, #1358 and #455 gates.



## 15. Owner acceptance — interim D01 operating disposition — 22 December 2026

- Owner accepted the temporary Owner-only fail-closed operating model in `D01_EC08_OWNER_OPERATIONAL_DECISION_BRIEF_2026-12-22.md`: sole human case owner is the Owner; no staffed queue, external alert transport, numeric SLA or on-call coverage is assumed.
- Owner selected cached READ_ONLY replay Option A: fresh exact actor/scope authorization; return only the already-cached completed READ_ONLY result; no adapter/provider re-entry; record a distinct replay observation with stable identity; keep the earlier terminal append UNKNOWN until authoritative resolution of that same append identity.
- Status is **interim Owner disposition accepted**, not independent D01 acceptance, Foundation acceptance or Architecture/Security acceptance. It does not authorize runtime changes or production activation.
- Next: finalize the D02 durable source-transition identity and immutable envelope against D04/D05, then the Foundation same-store typed append/read-back/UoW/failure-domain contract. Keep #521, #1358 and #455 open/gated.



## 16. D02 EC-08 durable source-transition identity design — 22 December 2026

- Added `D02_EC08_TIA_SOURCE_TRANSITION_IDENTITY_DESIGN_2026-12-22.md` as an internal technical design direction.
- Selected design direction: `source_system="tia.tool_broker"`; `source_event_id="tia.tool.invoke:v1:<intent_uuid>"`; generate once per semantic transition, persist with the exact canonical immutable envelope and source occurrence time before append, and reuse unchanged across retry/read-back/restart.
- Each `idempotent_replay` is a distinct observation with a new durable intent ID; the original invocation key is not reused as the observation identity. Task, attempt, idempotency, payload digest and correlation remain context/provenance, not event identity.
- The source outbox is limited to delivery intent and recovery; Foundation remains the only authoritative audit system of record. No parallel Foundation audit table.
- This is not cross-domain acceptance or implementation authorization. D04 immutable fields/bounds/lifecycle, D05 actor/effect/scope/witness, Foundation same-store API/schema/read-back/completeness/UoW and Architecture/Security remain open. No code or schema changed.
- Next: finalize the D04/D05 envelope mapping and additive same-store Foundation migration/compatibility contract before integrated implementation.



## 17. EC-08 immutable envelope projection — 22 December 2026

- Added `D02_EC08_TIA_IMMUTABLE_ENVELOPE_PROJECTION_2026-12-22.md` as a candidate field mapping for the provider-neutral `FoundationAuditEnvelopeV1`.
- Candidate: source namespace/intent ID; fixed `tia.tool.invoke` producer action; task ID once as resource; exact opaque source scope; eight selected source outcomes; frozen source occurrence time; correlation only as correlation; trusted actor/effect policy reference.
- Candidate provenance: canonical tool ID, exact contract-qualified `tool_ref` where needed for invocation-ledger join, idempotency key as an operation reference, governed attempt ID, verified approval reference only. Recommend omit duplicate payload digest by default because the invocation ledger/verified approval record already binds it; reintroduce only if a distinct cross-source need is demonstrated and D04 accepts.
- PR #1940 closes the policy-bound representation gap: `AgentExecutionContext` now carries a typed Foundation-authenticated principal ID, employee ID, worker ID, role ID, exact task Scope and authentication timestamp. This is not yet persisted into the audit envelope and still needs D04 reference-grammar acceptance. Role-only actor remains UNKNOWN / NOT_PROVABLE.
- Open scope gap: preserve exact opaque source scope; do not infer ancestry. Any historical scope proof must be trusted/versioned.
- PR #1942 implements the same-table typed append port and new migration-component identity; old v1 history/checksum is preserved. The code is exact-head tested, but no production database migration was applied and TIA ToolBroker is not yet wired.
- PR #1940 implements typed policy-bound actor provenance. PR #1942 implements the generic PostgreSQL typed append port on the existing Foundation `audit_events` table. Exact-head PostgreSQL Conformance passed 675 tests; TIA Runtime, Final Enterprise Batch Acceptance including D01-D09, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger passed. The TIA source outbox and ToolBroker sink remain unwired. Next: integrate the source intent/outbox with this port and test end-to-end ambiguity/recovery.



## 18. Foundation audit_events typed compatibility migration design — 22 December 2026

- Added `D02_EC08_FOUNDATION_AUDIT_EVENTS_COMPATIBILITY_MIGRATION_DESIGN_2026-12-22.md`.
- Source review found the old `group_foundation.audit_events` migration v1 verifies exactly ten columns, and `PostgresSchemaMigrationRunner` re-verifies applied migrations on every subsequent apply/verify. Its stored checksum is immutable; simply adding columns or editing v1 would break future verification/history.
- Preferred design: retain the same `audit_events` table and legacy columns; use a new migration-component identity to add nullable source namespace/event ID/schema version/full canonical immutable bytes, preserve old migration history, and update the store constructor to use the new component. No parallel Foundation audit table.
- Legacy rows remain unchanged and are not backfilled with invented identities. Typed rows keep the source identity pair and full canonical content; the legacy event_id is a stable compatibility key.
- This is a design direction only. Legacy reader/export compatibility, `reason` behavior, D04/D05 field acceptance, Foundation/Architecture-Security transaction/read-back/restore acceptance remain open. No code/schema/runtime change.



## 19. PR #1940 — Foundation-authenticated actor provenance snapshot — 22 December 2026

- Merged as `38c82f7f1cc97bf63873e6a90ab5c7510891eb1d`.
- Policy-bound Foundation authorization now returns a typed `AgentActorProvenance` with distinct principal ID, principal type, employee ID, worker ID, role ID, exact task Scope and Foundation authentication timestamp.
- `AgentExecutionService` validates that proof against the exact claimed worker, task role and task scope before exposing it in `AgentExecutionContext`.
- The principal type is `virtual_agent` because Foundation's `authenticate_virtual_agent` verifies the registered active identity type; no caller-supplied type is accepted.
- If a Foundation port omits typed principal/authentication fields, authorization may still succeed under the existing worker checks, but the execution context carries no actor proof; no proof is fabricated. The temporary session is still revoked. Role-only context has no worker provenance and remains UNKNOWN / NOT_PROVABLE.
- Exact-head checks passed: TIA Agent Runtime Tests (287 tests), Final Enterprise Batch Acceptance including D01-D09, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- This is a preparatory execution-context contract only; ToolBroker audit sink and Foundation envelope are unchanged. D04/D05 acceptance and scope-proof limits remain open.



## 20. PR #1942 — PostgreSQL Foundation typed audit append port — 22 December 2026

- Merged as `76d015021540a5a7f82fe676cc0202c9cdda6cc8`.
- Implemented `FoundationAuditAppendPort` on `PostgreSQLFoundationAuditStore`, using the existing `audit_events` table.
- New migration component `group_foundation.audit_events.typed_contract` adds nullable source namespace, source event ID, schema version and full canonical immutable bytes. The old exact-ten-column v1 migration history/checksum is retained and is not re-verified against the expanded table; no parallel audit table.
- Added partial unique source-pair index, all-or-none typed-field constraint, stable legacy event_id mapping, full-byte equality, primary-only exact lookup with identity advisory locking, standalone commit-ack recovery and caller-owned STAGED/resolve semantics.
- Added compatibility tests for legacy row preservation/projection and the old migration history. Typed rows leave free-form legacy `reason` empty.
- Exact-head PostgreSQL Conformance: **675 passed**. Exact-head TIA Agent Runtime, Final Enterprise Batch Acceptance including D01-D09, W1 D05 AST Census, TIA DB2-L AST Census and Project Activity Ledger all succeeded.
- This is code-level implementation only: no production DB migration, no TIA ToolBroker/source outbox integration, no external delivery, no deployment or production release. D04/D05 final acceptance, legacy export census, restore/failover and witness boundaries remain open.



## 21. PR #1944 — PostgreSQL TIA ToolBroker source outbox and Foundation relay — 22 December 2026

- Merged as `8c204f56ccc6d774459b42c0a9f9699f1ae33cf2`.
- Added migration `db/migrations/tia/0020_create_tia_tool_audit_outbox.sql` and `PostgreSQLTIAToolAuditOutbox` / `PostgreSQLTIAFoundationAuditOutboxRelay`.
- The outbox stores immutable canonical typed envelope bytes, deterministic semantic transition identity and separate delivery metadata. It guards source preimage immutability, terminal state, delete and bounded quarantine codes.
- The relay acknowledges only an exact Foundation typed `COMMITTED` receipt and serializes concurrent relay attempts without holding a TIA transaction across Foundation I/O.
- Initial 675-test PostgreSQL run did not include the new outbox test module because the workflow's explicit test list omitted it; PR #1945 fixes this.

## 22. PR #1945 and #1946 — exact event contract and outbox conformance — 22 December 2026

- PR #1945 merged as `659257eac8f6f2cd1ab4219626ab7b30a0ee5c30`: exact eight D02-selected `outcome` values; deferred generic pre-entry denials and claim-conflict/reconciliation rows remain excluded; the new outbox test module is included in the PostgreSQL conformance workflow.
- PR #1946 merged as `bb884f6a72a85b87111dd6e1015848a6786d839a`: `producer_event_name` is fixed to `tia.tool.invoke`, while the selected semantic row is carried in `outcome`.
- Exact-head PostgreSQL Conformance passed **687 tests** on PR #1946, including the outbox tests; TIA Runtime, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger succeeded.
- The outbox is not yet wired into the invocation ledger or ToolBroker. This is the next implementation package; no production DB migration or runtime activation is claimed.



## 23. PR #1948 — atomic PostgreSQL ToolBroker source-intent ledger integration — 22 December 2026

- Merged as `0c521f89df8dcde00bdaa8f0f4e9b56fe655deee`.
- The PostgreSQL invocation ledger accepts a typed source intent/outbox participant only on the exact same psycopg connection. `started`, cached READ_ONLY replay, completed, trusted pre-provider non-execution and UNKNOWN transitions persist the corresponding source intent in the same transaction.
- Exact repeated-UNKNOWN and commit-ack-loss behavior is guarded by full immutable intent equality. SQLite reference storage rejects typed intents rather than silently ignoring them.
- Exact-head validation: PostgreSQL Conformance **695 passed**; TIA Runtime, Tool Broker, Provider Integration, Final Enterprise Batch Acceptance, D02-L, W1 D05, DB2-L and Project Activity Ledger succeeded.
- ToolBroker event construction and Foundation relay-before-effect remain unimplemented; legacy sink remains. No production migration or runtime activation.
- Added `D04_EC08_TIA_TYPED_ENVELOPE_PROVENANCE_OWNER_DECISION_2026-12-22.md`. Owner decision required: Option A bounded provenance (recommended) or Option B minimal envelope. D04 size/lifecycle and D05/foundation acceptance gates remain open.




## 24. EC-08 Owner Option A and typed ToolBroker relay — 22 December 2026

- Owner accepted Option A bounded provenance from `D04_EC08_TIA_TYPED_ENVELOPE_PROVENANCE_OWNER_DECISION_2026-12-22.md`.
- PR #1950 merged as `e943e96c6f24de1ef8b014ee35f239ef66ef18d0`: bounded typed envelope intent factory, exact source-native scope mapping, role-only fallback unless typed Foundation actor provenance matches exact scope/role/worker/employee, replay observation identity and strict provenance grammar.
- PR #1951 merged as `5483bf696bd6b7829ac6690b96cece69bfde46b0`: optional ToolBroker typed relay wiring. Start and cached READ_ONLY replay intents are atomically stored with invocation claim; Foundation COMMITTED is required before adapter entry or cached return. Terminal state transitions are atomically paired with their typed intents.
- Exact-head workflows passed: TIA Governed Tool Broker, PostgreSQL Persistence Conformance, TIA Agent Runtime, Governed Provider Integration, TIA Reconciliation, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- Runtime composition is still caller-opt-in and not included in `build_postgres_tia_agent_runtime`; no Foundation live endpoint or production relay was activated. The legacy sink remains the default where no typed relay is injected.
- Remaining: caller-owned PostgreSQL composition factory; real PostgreSQL integration of the full ToolBroker relay-before-effect journey; typed Foundation authoritative read-back and complete-absence proof; independent witness durability; failure-domain/restore evidence; remaining D04 lifecycle and cross-domain acceptance. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.



## 25. Explicit PostgreSQL ToolBroker typed-audit composition — 22 December 2026

- PR #1953 merged as `0818b1ad6437b563c78f1cc906a1fae71fef7823`.
- Added `build_postgres_tia_tool_broker` and immutable composition record. It requires a caller-owned transaction-capable PostgreSQL connection, exact shared ledger/outbox/relay object identity, explicit Foundation typed append port, and existing payload-free denial sink.
- The factory performs no schema migration, transaction, Foundation append or provider call during construction. Tests verify these boundaries and component identities.
- Exact-head CI passed: TIA Agent Runtime, Final Enterprise Batch Acceptance, DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger.
- The factory is not automatically wired into `build_postgres_tia_agent_runtime`; runtime composition and production remain gated.
- Next proof: actual PostgreSQL ToolBroker integration journey with synthetic Foundation append outcomes, process reconstruction and exact outbox/ledger assertions. Keep live Foundation read-back/complete-absence and independent witness durability as separate open gates.



## 26. EC-08 exact Foundation read-back recovery and PostgreSQL ToolBroker journey — 22 December 2026

- PR #1955 merged as `20f084d64375b3814098d2b925f80b78eaf7847d`.
- Relay now requires typed append + authoritative exact read-back. It checks exact immutable event identity before append; after append exception or UNKNOWN/STAGED it resolves only through exact lookup. Match → DELIVERED; conflict → QUARANTINED; incomplete/UNKNOWN → PENDING; complete absence permits a later append using the same identity.
- Added disposable PostgreSQL end-to-end ToolBroker integration using a deterministic Foundation test port. Proven: atomic invocation claim/source intent, Foundation COMMITTED before Discovery adapter entry, atomic terminal state/source intent and delivery, and fail-closed adapter suppression when exact read-back is UNKNOWN.
- Append-then-ack-loss and later exact-match recovery are tested without duplicate append. Exact conflict is quarantined.
- Exact-head workflows passed: TIA PostgreSQL Persistence Conformance, TIA Agent Runtime, Final Enterprise Batch Acceptance, DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger.
- Not proven: live Foundation primary read-back/complete-absence behavior, independent witness durability, Foundation transaction ownership/restore/failover, or production composition. The typed test port is not a live Foundation adapter. Runtime remains `NON_ACTIVATABLE`.
- Next: close the real Foundation append/read-back adapter contract and failure-domain evidence, then prove witness-required path separately; keep Owner-only operational boundary and Option A provenance unchanged.



## 27. Real PostgreSQL Foundation store full ToolBroker journey — 22 December 2026

- PR #1958 merged as `57a70944804e02af7205fd2d916d95f1c24acfc8`.
- Added an isolated-schema PostgreSQL end-to-end test using the real `PostgreSQLFoundationAuditStore`, not only a deterministic fake port. TIA start and completed audit intents are both delivered and independently read back as exact matches; the Discovery Candidate destination and invocation complete.
- Exact-head TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger passed.
- This establishes the typed Foundation store contract against disposable PostgreSQL in CI. It does not establish independent failure domains, production service deployment, restore/failover or witness durability.



## 28. D05 effect-class classification and witness-required gate — 22 December 2026

- PR #1959 merged as `b17c94224add2ad1ebcb7b1edfaf4859ffaedae2`.
- `policy_class_ref` now binds the exact D05 FND061 decision from trusted ToolSpec effect + authenticated worker provenance, with a finite four-value allowlist. Role-only actor remains `UNKNOWN_NOT_PROVABLE/ROLE_ONLY`.
- Typed relay refuses to treat Foundation append/read-back as sufficient for `WITNESS_REQUIRED`; source row stays PENDING and ToolBroker blocks adapter entry. READ_ONLY remains Foundation-only.
- Tests cover READ_ONLY, INTERNAL_WRITE, EXTERNAL_SIDE_EFFECT, role-only unknown, outbox policy allowlist, PostgreSQL internal-write blocking and real PostgreSQL Foundation READ_ONLY journey.
- Exact-head workflows passed: TIA PostgreSQL Persistence Conformance, TIA Agent Runtime, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- Independent durable witness adapter, authenticated witness receipt, history completeness and anti-rollback remain unimplemented. No WITNESS_REQUIRED execution can proceed through the typed relay until that separate proof path exists.



## 29. TIA independent witness bridge — Owner decision boundary

- The D05 gate is implemented and merged in PR #1959. Foundation-only delivery is insufficient for WITNESS_REQUIRED effects.
- Existing Group Tool EC-10 witness coordinator is coupled to Group Tool event and SQLite reference sink models; its five-operation point-read port does not establish production history completeness or cryptographic receipt authenticity.
- Owner decision brief: `D02_EC08_TIA_INDEPENDENT_WITNESS_BRIDGE_OWNER_DECISION_2026-12-22.md`. Options A (reuse generic Group Tool port/types), B (dedicated TIA port/types), C (defer and keep gate). Technical recommendation B.
- No further bridge/API/schema implementation until the Owner selects the contract direction. Provider, trust root, independent failure domain, keys and production service remain separate reserved decisions.
\n\n
## 30. Owner accepted Option B — TIA EC-08 independent witness contract v1 — 22 December 2026

- Owner accepted Option B for a dedicated TIA-owned witness port and records; Group Tool EC-10 identities, stream, event models and stores remain separate.
- PR #1962 opened with `TIAAuditWitnessIntent`, `TIAAuditWitnessReceipt`, `TIAAuditWitnessStore`, TIA v1 domain-separated hash framing and `TIAAuditWitnessCoordinator`.
- Required lifecycle is PREPARED → exact Foundation append/read-back → exact COMMITTED TIA receipt → source outbox DELIVERED. Lost acknowledgements resolve against the same identity. Conflict quarantines; UNKNOWN/unavailable remains PENDING and blocks adapter entry.
- Optional witness-store injection is available in PostgreSQL ToolBroker composition. No witness store/provider is configured by default; READ_ONLY remains Foundation-only.
- Reference tests cover coordinator recovery and PostgreSQL relay integration. The in-memory adapter is test-only and does not prove durability or independent custody.
- Production provider, trust root, keys, independent failure domain, cryptographic receipt/history proof, checkpoint/anti-rollback, restore/failover and operations remain open. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.



## 31. TIA EC-08 independent witness contract v1 merged — 22 December 2026

- PR #1962 merged as `0aea4ba49c5543fab04640beedb57212798bffe3`; Owner accepted Option B.
- Dedicated TIA-owned witness records/port/coordinator and domain-separated v1 hash framing are implemented; EC-10 Group Tool witness event types, identities, stream and stores remain separate.
- WITNESS_REQUIRED source outbox acknowledgement now requires PREPARED → exact Foundation append/read-back → COMMITTED TIA witness receipt. Missing provider/unresolved result remains PENDING and blocks adapter entry; conflict is quarantined through migration 0021. READ_ONLY behavior is unchanged.
- Exact-head validation: 297 TIA Agent Runtime unit tests, TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger passed.
- Production adapter is not selected or configured. In-memory store is test-only. Independent durability, receipt authenticity, complete-history proof, checkpoint/anti-rollback and restore/failover remain open. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.



## 32. Exact D05 witness coordinator allowlist — 22 December 2026

- PR #1964 merged as `86a7caf35c3b8643d1a62bc41b730da8ee6a90ac`.
- Coordinator now enforces exact WITNESS_REQUIRED policy references, fixed TIA source/action, eight D02 outcomes and worker actor kind; malformed references and role actors are rejected at coordinator boundary.
- Tests verify external-side-effect policy, malformed policy, role-only rejection and optional caller-supplied witness composition.
- Exact-head validation passed 305 TIA Agent Runtime tests, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- Provider, durable independent custody, authenticated receipt/full-history proof, checkpoint/anti-rollback and restore/failover remain open. Default runtime remains fail-closed and NON_ACTIVATABLE.


## 33. TIA EC-08 full-history integrity verifier — 22 December 2026

- PR #1966 merged as `6a6e8bd4e3c32ee6859327a38fc7d9068a86ea27`.
- Added TIA witness full-history enumeration and verifier for canonical event content, D05 allowlist, identity, contiguous hash chain, PREPARED tail and exact head agreement.
- Exact-head CI passed 310 TIA Agent Runtime tests, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- The report is intentionally local integrity only, not authenticated proof of completeness or anti-rollback. Independent checkpoint custody, signing/authentication, durable adapter, failure-domain and restore/failover evidence remain open. Production runtime remains NON_ACTIVATABLE.


## 34. TIA signed EC-08 history proof reference implementation — 22 December 2026

- PR #1968 merged as `c1481c10b65bc09106d0f812e01256b5af57ef7d`: isolated TIA cryptographic proof primitives (JCS, SHA-256 domain separation, Ed25519).
- PR #1969 merged as `fc493b6265569b2bb635374658360a9085dceb4e`: signed manifest/page/receipt verifier with strict scope, checkpoint, pagination, count, page-root, sequence and event-chain validation.
- Exact-head PR #1969 validation passed 329 TIA Agent Runtime tests, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- Trust root/delegation, key custody, independent checkpoint persistence/CAS, anti-rollback, provider durability/snapshot guarantees and failure-domain evidence remain open. No production activation.


## 35. TIA EC-08 trust delegation and monotonic checkpoint reference — 22 December 2026

- PR #1971 merged as `8f7e86a9dbea6fc68a8dc888400b4e3d4d5336d0`: root-signed TIA key delegation/revocation/epoch-transition verification; exact scope/purpose/sequence and compromise-boundary enforcement.
- PR #1972 merged as `f69d40490944c913019e3a2da130166803bb04fc`: signed checkpoint candidate, verified-history binding, delegated checkpoint-signing key and provider-neutral atomic CAS contract with in-memory test adapter.
- Validation: #1971 338 TIA Agent Runtime tests + Final Enterprise Batch Acceptance + Project Activity Ledger; #1972 347 TIA Agent Runtime tests + Final Enterprise Batch Acceptance + W1 D05 AST Census + DB2-L AST Census + Project Activity Ledger.
- No production root/key custody, durable revocation store, independent checkpoint service, production CAS/anti-rollback or epoch-transition persistence. Production remains NON_ACTIVATABLE.


## 36. TIA checkpoint proof-boundary correction — 22 December 2026

- PR #1974 merged as `9f9eb1c6fdd6953edec60306a4baaab3cd030236`.
- Checkpoint coordinator now verifies signed manifest/pages itself using a root-delegated history-signing key, then verifies the candidate with a distinct checkpoint-signing key. No caller-constructible verified-history object is accepted as proof.
- Exact-head CI passed 347 TIA Agent Runtime tests, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- Durable independent checkpoint provider, root trust bootstrap/custody and production anti-rollback remain open.


## 37. EC-08 checkpoint key identity/read-back hardening — 22 December 2026

- PR #1976 merged as `447ac590e96dcc29b3790ba987c50c430b0b0904`.
- The attested checkpoint key ID must match the exact delegated verifier key. Post-CAS read-back outage is typed UNKNOWN.
- Validation: 349 TIA Agent Runtime tests + TIA DB2-L AST Census + W1 D05 AST Census + Final Enterprise Batch Acceptance + Project Activity Ledger; all passed.
- Production independent checkpoint provider, root custody and durable anti-rollback remain open.


## 38. EC-08 epoch transition CAS reference — 22 December 2026

- PR #1978 merged as `a0dd9e1f7ea60171067032b465f53c44eb4b3384`.
- Root-signed epoch transition now composes with checkpoint CAS: exact prior checkpoint, one-step epoch increment, sequence-zero start and inherited terminal hash; stable transition identity, idempotency and unknown-response recovery.
- Validation: 354 TIA Agent Runtime tests + TIA DB2-L AST Census + W1 D05 AST Census + Final Enterprise Batch Acceptance + Project Activity Ledger; all passed.
- Production durable checkpoint/epoch persistence, independent anti-rollback domain, root custody and restore/failover remain open.


## 23. Durable checkpoint provider conformance boundary — 22 December 2026

- PR #1980 merged as `a1f6f3c2851c839a94da7d18999cf167899bb599`.
- Added `docs/implementation/TIA_EC08_DURABLE_CHECKPOINT_PROVIDER_CONFORMANCE_2026-12-22.md`, a provider-neutral technical acceptance contract.
- Defines durable CAS, exact authoritative read-back, stable identity/idempotency, typed UNKNOWN, authenticated history and monotonic independent anchor requirements.
- Defines separate witness-history, checkpoint-authority, signing-trust and backup/restore domains. A PostgreSQL adapter sharing the same effective administration/credentials/restore domain is not independent anti-rollback evidence.
- Adds CP-01–CP-24 for concurrency, same-identity replay, conflict, lost acknowledgement, restart, failover, restore rollback, split-brain, anchor unavailability, caller transaction ownership and provider evidence.
- This is documentation-only; no provider, schema, runtime, credential, key custody, spend, deployment or production release changed. No CI workflow run was returned for the exact merge commit; no test result is claimed.
- Next: build a reusable deterministic adapter conformance/fault harness against the provider-neutral port. Actual provider restore/failover/independence claims require a separately authorized provider and observed drills.
- Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; EC-08 cross-domain acceptance remains open.


## 24. EC-08 checkpoint fault harness — 22 December 2026

- PR #1981 merged as `767bde469a0d8cf3ea9cea73eafc0880ce3288f7`.
- Deterministic reference-store tests cover lost checkpoint/epoch acknowledgements after commit, failures before commit, one-shot authoritative read failure, concurrent competing checkpoint successors, and same-identity content conflict.
- The TIA Agent Runtime workflow was corrected to include the new test file explicitly. Exact PR-head CI: **361 TIA Agent Runtime tests passed**; Final Enterprise Batch Acceptance, TIA DB2-L AST Census and Project Activity Ledger all succeeded.
- Scope boundary: in-memory/reference behavior only. No durable provider restore, independent anchor, failover, anti-rollback or provider conformance is proven.
- Next: synthetic restore/anchor fault model for CP-14–CP-18/CP-23/CP-24, with explicit non-provider status; concrete provider drills only after Owner authorization.
- Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; EC-08 cross-domain acceptance remains open.


## 25. EC-08 synthetic restore/anchor fault model — 22 December 2026

- PR #1982 merged as `fbbb08340f14082048891aab409ac1f40ac3be2a`.
- Added synthetic-only restore/anchor tests for CP-14/15/16, CP-17, CP-18 and CP-23: restore one/both local domains behind the anchor, anchor unavailability, divergent heads, competing anchor CAS and refusal to roll back/rewrite the same generation.
- Exact PR-head CI: **368 TIA Agent Runtime tests passed**; Final Enterprise Batch Acceptance, TIA DB2-L AST Census and Project Activity Ledger all succeeded.
- This is a deterministic model, not proof of real backup/restore, failover, independent administration, anchor custody, RPO/RTO or CP-24 provider drills.
- Next: deterministic model coverage for CP-19–CP-22 and CP-24 evidence-template definition. Provider-level tests remain gated on Owner-authorized infrastructure.
- Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; EC-08 cross-domain acceptance remains open.


## 26. EC-08 CP-19–CP-22 synthetic coverage and CP-24 evidence template

- Added synthetic CP-19 omitted-history-suffix detection against the trusted anchor; CP-20 stale/unavailable/revoked trust-state fail-closed behavior; CP-22 replica/stale read-back rejection.
- CP-21 is documented as not modeled against the current checkpoint port because it exposes no caller-owned transaction API. No API was invented; any concrete adapter must state transaction support and prove ownership semantics where supported.
- Added a CP-24 provider drill template covering Owner authorization, provider topology, identity separation, backup/restore/failover, anchor continuity, observed RPO/RTO against pre-approved targets and evidence retention.
- Synthetic tests/template only: no provider selected, no real provider drill, and no RPO/RTO result. Exact-head CI and merge pending.
- Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; EC-08 cross-domain acceptance remains open.


## 27. PostgreSQL incident projection recovery — PR #1984

- Merged as `6f959f542ee6212b14d64cf5a68c0d1f7927f57c`; stale PR #1929 was closed as superseded after its test was ported to current main.
- Disposable PostgreSQL test injects notification transaction failure after incident commit, then proves retry creates exactly one notification linked to the same incident identity. The reconciliation case remains OPEN and the original `outcome_unknown` invocation remains unchanged; no provider re-execution occurs.
- Exact-head PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger all succeeded.
- This is controlled integration-test evidence, not live Foundation authorization, queue delivery or operational staffing.

## 28. PostgreSQL ToolBroker graph composed into Agent Runtime — PR #1985

- Merged as `aeccab5b7fe961fa5acd3f30730e28ed2a246448`.
- Runtime may now receive optional `PostgreSQLTIAToolBrokerComponents` and exposes the typed ToolBroker surface. It requires the exact runtime PostgreSQL connection and same `FoundationAgentCapabilityAuthorizer` instance for Worker and ToolBroker.
- When incident projection is enabled, its reconciliation store must share the exact ToolBroker invocation ledger. This prevents parallel invocation state.
- Exact-head TIA Agent Runtime, PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger all succeeded.
- Optional composition only; caller owns all connections/schema/adapters/ports. Full worker runner resource cleanup contract, live Foundation workload identity, durable independent Witness provider, W1/#521 and DB2-L/#1358 acceptance remain open. Runtime remains `NON_ACTIVATABLE`.


## 29. Managed PostgreSQL worker lifecycle adapter — PR #1987

- Merged as `22cc90657095a45a9a59a7a478c1ac4f018f24f5`.
- Added `manage_postgres_tia_agent_runtime` so a caller-composed runtime can satisfy the worker runner's `worker.run_once` and `close()` interface.
- Requires an explicit caller cleanup callback; no implicit close of injected connections/resources. Sync and awaitable callbacks are supported; repeated close is idempotent.
- Exact-head TIA Agent Runtime, PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, W1 D05 AST Audit Producer Census, DB2-L AST Census and Project Activity Ledger succeeded.
- The host/deployment factory still must define and test actual ownership and cleanup ordering for its resources. No production runtime activation, live credentials, external effects or deployment. Full DB2-L/W1/#521/#455 gates remain open.

## 30. PR #1989 — unified PostgreSQL Agent Runtime composition conformance

- Merged: `d417d9344b7fd35afd31dacc624e7f8381fb290f`.
- Added a composition-level test for the PostgreSQL worker + typed EC-08 ToolBroker + incident/reconciliation recovery graph.
- Verified exact shared Foundation agent authorizer, caller-owned connection identity, and shared ToolBroker invocation ledger for reconciliation. The composition remains `NON_ACTIVATABLE`.
- Exact-head TIA Agent Runtime, PostgreSQL Persistence Conformance, DB2-L AST Census, Final Enterprise Batch Acceptance, and Project Activity Ledger all succeeded.
- Construction-only test; no live Foundation operation, provider effect, migration, deployment, or production activation. Production host resource ownership/cleanup, live identity, independent witness, RLS app-role acceptance, cross-domain acceptance and operational recovery remain open.


## 31. PostgreSQL request-to-report vertical slice — PR #1991

- Merged as `43949ebdd3dff8fa13e9fe8b53a2d9b82055278d`.
- Added a disposable-PostgreSQL integration journey through the composed TIA business repositories/services: request creation and lifecycle, deterministic synthetic discovery, candidate/counterparty, evidence/verification, RFQ draft, offer intake, commercial analysis, manual risk review, and persisted report traceability.
- The report preserves incomplete ranking rather than inventing missing landed-cost values: freight, insurance, customs and inland delivery are required; the fixture intentionally leaves customs/inland delivery missing and asserts `ranking complete: False` plus explicit missing fields. Synthetic provenance is present in the rendered report.
- Final exact PR-head `d3f363a02e05dd812e7ac5b451724cd5f19502fc`: PostgreSQL Conformance, Final Enterprise Batch Acceptance, TIA DB2-L AST Census, Project Activity Ledger and Push Activity Ledger all succeeded.
- Synthetic/disposable integration evidence only. No live retrieval/outreach/provider call, trusted HTTP authentication, positive RLS tenant acceptance, migration/policy/permission change, deployment or runtime activation.
- This is not production acceptance; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`, and W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.
- Next: extend the vertical slice to the remaining optional analyses with explicit partial/blocked states and source provenance; never fabricate absent commercial or regulatory inputs. Then reconcile provider/model routing and the free-first usage guard (#417), without paid calls or external activation.


## 32. Seven operational analyses in PostgreSQL vertical slice — PR #1993

- Merged to main as `a6b214da286846c1bc9c265128298e199ad7ccd9`; exact validated PR head: `5c84ead357f9b6db5582217672c8750c12222e2e`.
- Extended the disposable-PostgreSQL request-to-report integration test to select and assess all seven operational modules.
- Expected persisted statuses: shipping feasibility `READY_FOR_ANALYST`; landed cost, profitability and freight/insurance `INCOMPLETE`; licensing/compliance, customs/trade and tax `REVIEW_REQUIRED`.
- The test reads back the persisted assessment and verifies synthetic official-rule, tariff and tax provenance references. It also verifies all seven status lines in the report and the explicit disclaimer that no legal/customs/tax clearance is implied.
- Exact-head PostgreSQL Conformance, Enterprise Batch Tests, Census and Append Event checks succeeded.
- Synthetic/disposable PostgreSQL only. No live source/provider activity or production activation. Incomplete commercial/regulatory inputs remain incomplete/review-required; no prices, tariffs, tax, freight, insurance or clearances are inferred. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.
- Next: reconcile #417 model/provider usage governance against current main; retain LOCAL/FREE-only enforcement and existing usage outbox, with paid targets and live provider activation disabled.


## 33. D03 model-processing transfer authorization composition — PR #1998

- Merged to main as `703112ff146176ebb5e2bc6553dc6eb5bb706b24`; exact validated PR head `0859dce013c30fe8d7bea12280c7504e31497b43`.
- Added `ResearchService.authorize_model_processing_transfer(...)` with trusted-context/read-scope validation, dedicated permission check, exact current approved D03 source/version/scope, independently VERIFIED evidence records, exact active project and scope, D03 model-processing policy receipt, and typed exact-destination transfer authorization.
- The injected trusted authorizer receives the exact `evidence_ids` tuple; the synthetic positive-path test asserts the exact tuple is propagated. Missing authorizer/permission and mismatched or unproven typed decisions fail closed.
- Updated the W1 D05 census for the one additional D03 `require_scope` call (44 → 45; injected authorizer port 38 → 39). Both census checks passed.
- Exact-head Enterprise Batch Tests, Contract Tests, both Census checks and both Append Event checks all succeeded.
- Synthetic authorizer only. No production Foundation-backed authorizer, actual evidence-byte read-back or immutable digest verification, Intake Provenance Manifest, TIA classification resolver/runtime wiring, provider call, external transfer, credentials, paid usage, deployment or activation.
- This does not close W1/DB2-L/TIA Production gates and does not make the PostgreSQL Agent Runtime activatable.
- Next: per-field Intake Provenance Manifest; trusted evidence object read-back/integrity; Foundation-backed permission/evidence authorizer if an authoritative API exists; resolver-to-runtime integration and pre-provider denial tests. Maintain fail-closed behavior and no external transfer without Owner approval.


## 34. TIA per-field Intake Provenance Manifest and canonical D03 evidence correction — PRs #2000/#2002

- PR #2000 merged as `df77b9cdc8277dec426a051a6b247dfd0698c07c`; exact validated head `44d59681b1dc5602e7c3f72907a79377765fd011`.
- PR #2002 corrected evidence ownership and merged as `361e15bc5473dde6e8f7df85cbbb461c8712b2e3`; exact validated head `dbfedd2bfb70f5cc6c5eb8f537f211362c9f3859`.
- Per-field JSON-pointer manifest binds task payload leaves to exact D03 source record/version/project, evidence, policy receipt, purpose, destination, explicit transfer authorization and classification. Resolver adapts this manifest to the existing TIA classification port and fails closed.
- Canonical owner is D03 ResearchEvidence and its approved document-storage contract. Do not duplicate evidence bytes or create a second Foundation evidence master; do not assume cross-domain evidence IDs are equivalent.
- PR #2002 adds `D03EvidenceIntegrityReceipt` and `D03EvidenceObjectReadBackVerifier` contracts bound to D03 `document_ref`, `content_hash`, actual byte size, exact scope, verifier identity, verification ref and timestamp. Receipt must match the exact D03 evidence metadata and be fresh within the manifest attestation window.
- The new test module is explicitly run by the TIA Agent Runtime workflow. Exact-head TIA Agent Runtime, Enterprise Batch Tests, both Census checks and both Append Event checks succeeded on #2002.
- Synthetic contract tests only. No concrete implementation of the typed D03 read-back verifier; the existing D03 boolean `verify_evidence_object` interface does not produce an auditable typed receipt. No production manifest attestor, actual D03 byte read-back, concrete transfer authorizer, provider/runtime wiring, external transfer, credentials, paid usage, deployment or activation.
- Next: implement the typed verifier against the real approved D03 document-storage adapter; compose it with D03 policy/transfer authorization; inject the manifest resolver into PostgreSQL runtime composition; prove pre-provider blocking on missing, stale, mismatched or denied evidence.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 35. D03 authorized evidence byte read-back — PR #2004

- PR #2004 merged as `6351e3ec4716b403683a0533d9b748448694362b`; exact validated head `590378e39dd6e3ec83017a35ce54a85fc7985144`.
- D03 now has a typed `ResearchEvidenceObjectReadReceipt` and an application-service method that re-authorizes exact model-processing transfer, verifies current source/project/evidence records, reads actual immutable bytes through an injected storage reader, computes SHA-256 and compares it with the canonical D03 evidence hash.
- Receipt binds evidence ID/version, project, source/source-record version, document ref, hash, size, exact scope, verifier ID, verification ref and timestamp. Success is audited. Missing reader or mismatch fails closed. Per-object read bound: 25 MiB.
- Exact-head Contract Tests, Enterprise Batch Tests, both Census and both Append Event checks succeeded.
- No concrete production object-storage reader exists in repository; tests use a synthetic byte reader. This is not yet real evidence read-back or production transfer.
- Next: TIA adapter for exact D03 receipt translation; compose trusted manifest attestor; runtime resolver injection and pre-provider denial tests. Real storage adapter remains a separate dependency.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 36. TIA adapter for exact D03 evidence read-back — PR #2006

- PR #2006 merged as `87a996c4479a4b5edf31ecd422743db47ea2a2c1`; exact validated head `139458a4e87bbcf5e7c5cf6d3f9e2f708781c297`.
- Added TIA `D03ResearchEvidenceReadBackAdapter` to call the D03 application service with exact evidence ID/version, source/version, project, document/hash, scope, trusted context and correlation ID. It validates the typed D03 receipt and translates it to TIA's provenance receipt.
- TIA receipt and binding now require matching D03 evidence ID/version, project, source/source-record version, document ref, hash, size, scope, verifier, verification ref and timestamp. D03 rejects stale evidence record versions before byte read.
- Exact-head TIA Agent Runtime (390 focused tests), Contract Tests, Enterprise Batch Tests, both Census and both Append Event checks succeeded.
- No complete trusted manifest attestor, payload-to-evidence builder, concrete production object storage reader or runtime resolver injection yet. Synthetic storage only; no provider call/transfer/deployment.
- Next: compose trusted D03 manifest attestor and exact per-leaf provenance, then runtime resolver injection with pre-provider denial tests.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 37. Batched D03 read-back and TIA receipt binding — PRs #2008/#2009

- PR #2008 merged as `15ccc5fc16e5e3f24bd3fe45c4fd3503dd3d5ef2`; exact validated head `774c8fc6f451aa0c6faf6ad3ba22504278aa8ab0`.
- PR #2009 merged as `2ebb929b09966b742fe56b1a87144157376c1e04`; exact validated head `43554492a4058bdb4cc47aa65313b2924498fd17`.
- D03 batch read-back authorizes an exact set of up to 50 evidence IDs/versions under one fresh transfer decision and emits receipts sharing policy/transfer refs. Single-object API delegates to batch API.
- TIA receipt binds D03 evidence identity/version, source/source-record version, project, document/hash/size/scope, verifier, read-back ref/time and exact policy/transfer refs, purpose and destination. TIA adapter rejects mixed source/project requests and mismatched or incomplete receipts.
- Exact-head checks passed for both PRs: #2008 Contract Tests + Enterprise Batch + Census x2 + Append Event x2; #2009 TIA Agent Runtime + Enterprise Batch + Census x2 + Append Event x2.
- Still missing: real production storage reader, trusted task/field-to-evidence plan provider, complete manifest attestor and PostgreSQL runtime resolver injection. No production data read/provider transfer.
- Next: trusted Intake/D03 manifest attestor and field-coverage proof; then runtime resolver injection with explicit pre-provider denial tests.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 38. Trusted TIA D03 task-payload attestor and pre-provider gate proof — PRs #2011/#2012

- PR #2011 merged as `ac477e9de81accdb45bcaa4836405e2fccb0c674`; exact validated head `065c6ece30ff092dd8221cc4d7193bcdbbd9e44b`.
- PR #2012 merged as `a3060d2bc550d4d15eea35539800822248da866d`; exact validated head `ce84069db5f8e7e518279662d8b09b0a205b1c83`.
- Added typed trusted Intake plan contracts and `D03TaskPayloadProvenanceAttestor`. It binds to exact task identity/scope/payload digest, requires full unique JSON-leaf coverage, enforces max five-minute plan lifetime, obtains exact D03 batch read-back receipts, reconciles policy/transfer refs, and issues the TIA manifest only after validation.
- Fixed canonical payload handling for actual `AgentTaskEnvelope` immutable MappingProxy/tuple input. Canonical digest and leaf paths are now consistent with equivalent JSON dict/list values.
- Exact-head checks for #2012 all succeeded: TIA Agent Runtime, Enterprise Batch, Census x2, Append Event x3. Pre-provider test proves synthetic D03 denial occurs before adapter invocation and before a model invocation ledger record.
- No production Intake plan provider, Foundation context provider, or concrete D03 object-storage reader. No real evidence bytes read or provider transfer.
- Next: bind plan provider to actual trusted Intake records, verify Foundation context resolver, obtain the approved D03 storage reader, then test composed D03+PostgreSQL worker runtime with pre-provider denial.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 39. PostgreSQL task-to-D03 provenance plan persistence — PR #2015

- PR #2015 merged as `77c178edc08a77480069a2313c33376450802d79`; exact validated head `12690494929d3fce6a8000121cc24960a83e18ea`.
- Added migration 0022 for immutable task provenance plans, exact task FK/scope/payload digest and UPDATE/DELETE rejection.
- Added `PostgreSQLTaskPayloadProvenancePlanStore` to persist only task-to-D03 field/evidence refs and classifications. Reads rebind to exact task identity/scope/payload and verify indexed columns against JSON.
- Added `enqueue_with_provenance` to `PostgreSQLAgentTaskStore`; task + plan writes share the exact caller-owned connection and one outer transaction. Failure of either rolls back both.
- Exact-head TIA Agent Runtime, Enterprise Batch, PostgreSQL Persistence Conformance, Census x2 and Append Event x2 all succeeded.
- No trusted Intake plan builder, Foundation context provider or concrete D03 object-storage reader yet. This is durable mapping storage, not production provenance attestation.
- Next: bind resolver composition to the exact PostgreSQL task-store connection, then host executor injection; production gaps remain at Intake plan construction, Foundation context and D03 storage.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 40. PostgreSQL D03 provenance composition root — PR #2017

- PR #2017 merged as `4805851b86afb345d97142bde1a474c018c731b2`; exact validated head `04c53eab5ff9b9193978c7db87a727b3af82a1cc`.
- Added a typed PostgreSQL composition root that binds the immutable provenance plan store to the exact task-store connection and composes the D03 read-back adapter, trusted Foundation context provider, attestor and manifest classification resolver.
- Host flow: build composition from `PostgreSQLAgentTaskStore`; atomically enqueue task + plan using the returned `plan_store`; inject returned `classification_resolver` into `RoutedLLMRoleExecutor`.
- Exact-head TIA Agent Runtime, Enterprise Batch, PostgreSQL Persistence Conformance, Census x2 and Append Event x2 succeeded.
- Still missing: real trusted Intake plan builder and task-intake integration, exact Foundation context provider, and concrete approved D03 storage reader. No production model transfer.
- Next: connect trusted task intake and Foundation context acquisition, then implement approved D03 byte reader and run composed PostgreSQL worker pre-provider denial/positive acceptance.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 41. Foundation-authenticated D03 task provenance context — PR #2020

- PR #2020 merged as `2587b1d180c5486b8fce6b78c0618484917e6b0d`; exact validated head `9da9b8d83dd81a891d5e7d687065ef9faad71f80`.
- Added a Foundation task-context provider requiring the exact verified worker, role, execution policy and scope. It authenticates a fresh short-lived context and checks the returned principal/employee against the verified actor provenance; mismatches fail closed and revoke the session.
- D03 attestation receives the exact AgentExecutionContext and closes the temporary Foundation session after evidence reads. The manifest resolver exposes `resolve_for_execution`, and routed model execution now resolves before target selection using the same execution context.
- Exact-head TIA Agent Runtime, PostgreSQL Conformance, Enterprise Batch Acceptance, Census x2 and Append Event x2 all succeeded.
- No provider transfer or activation. Foundation credential issuer and concrete D03 evidence-byte reader are still injected dependencies; no production instance has been established.
- Next: integrate the trusted Intake planner into actual PostgreSQL task creation and add composed-worker pre-provider tests. Then implement/verify the concrete D03 byte reader and Foundation runtime composition.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 42. Trusted Intake-to-D03 task provenance plan builder — PR #2022

- PR #2022 merged as `6a6bf065da6451bf7f589d5ed07b27145fc913f7`; exact validated head `a7862c9dd7500a656832fe4a66a53cf6ffb727b0`.
- Added a strict builder mapping every task payload leaf to one exact Intake hypothesis, TIA evidence set and D03 evidence set. Requires verified D03 evidence, approved current D03 source metadata, exact project/scope/task/signal binding, complete field coverage and worker-bound execution policy.
- Plan identity binds the payload digest, signal version, D03 source/evidence versions, object refs and hashes; plan lifetime is at most five minutes.
- Exact-head TIA Agent Runtime, PostgreSQL Conformance, Enterprise Batch, Census x2 and Append Event x2 all succeeded.
- This is not yet the authenticated Intake orchestrator or production task factory. It validates records supplied by the trusted caller; the caller must obtain them through authenticated Intake/D03 services and atomically enqueue task + plan.
- Next: build that authenticated orchestration and a composed PostgreSQL worker pre-provider denial/positive test.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 43. PostgreSQL trusted Intake task enqueue — PR #2024

- PR #2024 merged as `0775947c3c97e4210102d7029427cc4cab041b3a`; exact validated head `cc94b2b8fae84a1a4381a90651f38d1e177a1765`.
- Added `enqueue_trusted_intake_task` to the PostgreSQL D03 composition. It validates the trusted Intake/D03 mapping through the new plan builder, then atomically persists task + immutable plan on the same connection.
- Exact duplicate submission is idempotent; altered mappings remain subject to immutable plan conflict checks.
- Exact-head TIA Agent Runtime, PostgreSQL Conformance, Enterprise Batch, Census x2 and Append Event x2 all succeeded.
- This is not yet an authenticated Intake API/host or configured production task creator. The host must retrieve records through authenticated Intake/D03 services and supply them to the method.
- Next: build the authenticated Intake host adapter and connect the real task creation path, then test the composed PostgreSQL worker's pre-provider fail-closed behavior.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.

## 44. Authenticated Intake host boundary — PR #2026

- PR [#2026](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2026) merged as `10c53c4ef9b1c0462b6b4112117042213b275eb4`.
- The host orchestration resolves Foundation context internally and performs scoped Intake/D03 reads, explicit evidence byte read-back verification, task construction and atomic PostgreSQL task+provenance enqueue. Callers cannot supply actor, role, scope or authorization claims.
- This is a host adapter contract, not a concrete Foundation auth issuer, Intake persistence service, D03 object-store verifier or configured production task factory. No live provider invocation or external data transfer.
- Exact-head TIA Agent Runtime, Enterprise Batch Tests, Census x2 and Append Event x2 succeeded.
- Security follow-up: context revocation must be mandatory on every path, including validation/read failures; a dedicated test and implementation hardening are in progress.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.

## 45. Authenticated Intake request-boundary correction — PR #2027

- Corrected PR #2027 after inspecting the actual Foundation request implementation. Ordinary request completion must not revoke the human's authenticated session.
- The host now consumes Foundation's AuthenticatedRequest, binds/revalidates it with RequestAuthenticationGuard.bind(), and uses the resulting TrustedRequestContext.
- A minimal Intake scope reader resolves only the persisted Business scope for the signal selector. FoundationApplication.check_scope_access_as() must approve that exact scope before any Intake detail, payload mapping or D03 evidence read.
- The permission is explicit configuration. The repository does not yet prove a dedicated approved Intake-task-enqueue permission grant, a concrete authenticated request provider, persisted Intake repository, D03 object-store reader/verifier or production task factory.
- Added fail-closed tests for expired/revoked sessions, scope denial before detail reads and no per-request session revocation. Exact-head CI pending; merge remains blocked pending all required checks.
- PostgreSQL Agent Runtime remains NON_ACTIVATABLE; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 46. PostgreSQL Intake persistence — PR #2028 (open)

- Added `PostgreSQLIntakeSignalRepository` with typed snapshot codec, exact Business-scope lookup, scope-only pre-authorization lookup, compare-and-set lifecycle transitions and transition persistence using the caller-owned PostgreSQL connection.
- Added migration plan and focused repository contract tests. Exact-head disposable PostgreSQL CI and full acceptance checks are pending; do not merge until final-head results are green.
- PR #2027 is merged as `ba44f01cee86b801a0b32c5df1ec14623319cb31`; request-boundary semantics now use the actual Foundation request context without revoking the human session.
- Owner approved a dedicated `tia.intake.task.enqueue` permission and narrow Business-scoped grant after beneficiary identification. The beneficiary, role and exact target Business must be resolved from trusted Foundation records before granting; no speculative role or scope assignment.
- Next: complete PostgreSQL test coverage, then resolve the beneficiary from Foundation's authoritative principal/role records and execute the approved permission lifecycle only after exact identity/scope are established.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


### PR #2028 follow-up — ordered migrations and authenticated reader

- Registered `POSTGRES_INTAKE_SIGNAL_MIGRATIONS` in `TIA_BUSINESS_POSTGRES_MIGRATION_PLAN` and added both Intake tables to the business RLS baseline and disposable PostgreSQL RLS acceptance inventory.
- Added `PostgreSQLAuthenticatedIntakeSignalReader`, which separates scope-only resolution from Business-filtered signal detail reads and delegates payload mappings to an explicit authenticated repository port.
- Added RLS probe parent-row setup for the transition FK. No RLS policy was widened and no live identity/permission grant has been seeded.
- Revalidate exact-head PostgreSQL conformance, operational acceptance, censuses, append-event and enterprise batch before merge.


- #2028 latest follow-up: corrected PostgreSQL RLS probe transition version values to satisfy the database invariant; host now rejects a PostgreSQL Intake reader whose connection is not the exact task/provenance connection. Updated boundary test fixture. Re-run all required checks on current head `af432c56af105656b2d0ea59e8932b9314c9b9df` before merge.


### PR #2028 — PostgreSQL TIA Intake signal persistence (MERGED)
- Merged by squash as `0375a633ebb503ffd3a5f9c76ca2ff84fe73901b` after exact-head checks all succeeded on `76a2f31d223587950b2f922ca4d9bcd3429112b7`.
- Adds caller-managed PostgreSQL persistence for TIA Intake signal snapshots and versioned lifecycle transitions; scope-only lookup supports authorization before detail reads.
- Registers Intake migrations in ordered TIA PostgreSQL migration plan and RLS inventory.
- Adds PostgreSQL-backed authenticated Intake signal reader and enforces that its connection is object-identical to the task/provenance store connection.
- RLS probe fixture now seeds exactly one Intake parent row and reuses it for transition FK validation.
- Exact-head CI succeeded: TIA Agent Runtime, Enterprise Batch Tests, PostgreSQL Conformance, Append Event, Census (both), Operational Acceptance.
- Scope remains limited: no concrete production Foundation request provider, persisted Intake payload-mapping reader, production D03 provenance host adapter/task factory, permission grant/beneficiary activation, live model transfer, or production runtime activation. TIA Production #455 and related gates remain open.


### PR work in progress — PostgreSQL Intake payload field mappings
- New branch `feat/tia-postgres-intake-payload-mappings` adds `PostgreSQLIntakePayloadMappingRepository` for exact signal/request/payload-path mapping records, idempotent identical inserts, changed-content conflict, exact persisted Business parent check, typed reads, and database UPDATE/DELETE rejection.
- Adds ordered migration and includes the table in the TIA Business RLS inventory.
- `PostgreSQLAuthenticatedIntakeSignalReader` now rejects a mapping reader on a different connection from the signal repository; tests cover the shared-connection invariant.
- Exact-head CI is pending. The repository is a persistence adapter, not a public authorization boundary; a trusted application caller must perform Foundation scope authorization before writing mappings.
- Remaining after this slice: compose a concrete D03 provenance reader around the authorized D03 application service and actual evidence-byte read-back, then integrate with the host and end-to-end worker journey. No live model provider transfer or production activation.


## 47. PostgreSQL Intake payload field mappings — PR #2029 (MERGED)

- Merged by squash as `9fcc5e2ba848eea83e1b643f02cc525cf11b1c2c` from final validated head `7ea1d0e3aba6079f4a96365891391f04612aa761`.
- Persists immutable exact signal/request/payload-path mapping records, checks the persisted parent Business, supports identical retry and rejects changed-content reuse; database trigger blocks UPDATE/DELETE.
- Registers the migration and table in the ordered PostgreSQL plan and default-deny business RLS inventory. Signal and mapping readers must share the exact same connection.
- Initial PostgreSQL Conformance failure exposed a stale test inventory count; corrected the inventory to include the new mapping table. All final-head required checks passed: TIA Agent Runtime, Enterprise Batch, PostgreSQL Conformance, two Census and two Append Event checks.
- Adapter is not a public authorization boundary. It does not establish concrete Foundation request authentication, approved beneficiary/Business permission grant, D03 evidence byte integrity, production task factory, provider transfer or runtime activation.
- Next: implement an authorized D03 provenance/evidence reader against actual application APIs, including exact source/evidence version/scope and byte read-back integrity; compose it into the authenticated Intake host and prove the complete disposable PostgreSQL request-to-worker path with fail-closed pre-provider behavior.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 48. Authenticated PostgreSQL Intake-to-D03 provenance reader — PR #2031

- PR #2031 merged as `d2edc54055110c87702dece7f4ac73ddaa555abd`; final validated head `46e9aa8628ea73008ea7e26c71edcba45d6d0e0f`.
- Added a PostgreSQL-backed D03 provenance reader and bound the authenticated Intake host to the exact TradeRequest selector. It verifies the exact request version, immutable request↔D03 project/version link, Business scope, ACTIVE D03 project version, complete snapshot-consistent D03 evidence pages, and exact TIA evidence references.
- Reads current APPROVED D03 sources and pins that source-version snapshot through the typed D03 object-byte read-back requests; exact evidence identity/version/project/source/document/hash and scope are checked. Pagination is bounded and rejects unknown/denied outcomes, missing continuation, snapshot drift and exhaustion.
- Exact final-head CI succeeded: TIA Agent Runtime, Enterprise Batch Tests, Census x2 and Append Event x2.
- Tests cover shared PostgreSQL connection identity and D03 page collection/snapshot failure boundaries. No provider transfer or live model call.
- Remaining: concrete Foundation request provider and permission/grant target; authenticated persisted Intake mapping reader; concrete D03 object-storage verifier and host factory; full disposable PostgreSQL Intake→provenance→task+plan→worker integration journey with pre-provider negative cases. The reader is not production activation evidence.
- Owner-approved permission `tia.intake.task.enqueue` still has no identified trusted beneficiary/role and exact Business target; do not grant by role-name or opaque-scope inference.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 49. D03 model-processing composition hardening — PR #2034 (MERGED)

- PR #2034 merged as `20975b12ba929c5491e31f0119ea30936c089c30` from exact validated head `d7e91bdc97122e47c163f4f774cb906363f2904a`.
- The authenticated D03 Intake reader composition now fails closed if trusted-context verification, Foundation scoped authorization, D03 source-policy verification, dedicated model-processing transfer permission, typed transfer authorizer, or required D03 read APIs are missing. Exact document-storage reader/verifier identity remains required.
- Exact-head checks all passed: TIA Agent Runtime, Enterprise Batch Tests, Census x2, Append Event x2.
- No permission was created/activated, no beneficiary grant was issued, no evidence was transferred, and no production runtime was activated.
- Next: full disposable PostgreSQL Intake-to-worker composition journey with positive and pre-provider negative cases. Independently assess the D03 system-of-record persistence and concrete Foundation/object-storage adapters; no production readiness inference from composition-time guards.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.



## 50. D03 PostgreSQL persistence and Foundation evidence read-back — PR #2036 / #2037 / #2039

- PR #2036 merged as `3dc8ed5e0c62f3de2fd649226edd883684ff096c`; all seven exact-head checks passed.
- PR #2037 merged as `f51f7699b719b67786f35927318e354f7b14c595`; it added the PostgreSQL D03 service acceptance harness. Its initial PostgreSQL workflow did not explicitly include the service acceptance file, so its 728-test result is repository/persistence evidence only, not proof of the nine service scenarios.
- PR #2039 merged as `601785471401e5c5c95617743f2e890da132cba8` from exact validated head `521661161ae3ceb0735f0135034991ce96dd89fa`; all seven exact-head checks passed.
- D03 now has a caller-managed PostgreSQL research repository adapter and explicit schema migration for research records and retrieval grants. The SQLite reference adapter and shared ResearchRepository application-service contract remain intact. RLS is enabled without permissive policies; this is fail-closed schema groundwork only.
- PR #2039 adds a read-only `FoundationBusinessEvidenceObjectReader` that checks exact Group/Company/Business identity, Foundation evidence metadata status `INTEGRITY_VERIFIED`, scoped byte retrieval, byte size, and SHA-256 before allowing D03 capture/read-back.
- The PostgreSQL workflow now explicitly runs the D03 repository tests, Foundation read-back tests, and the full D03 Research Intelligence service acceptance file against SQLite and disposable PostgreSQL. Exact PostgreSQL result: **753 passed in 24.69s**.
- The service composition test passed on both SQLite and PostgreSQL. The five Foundation reader tests cover valid reads, scope mismatch, unverified evidence, non-Business evidence, and tampered/missing bytes.
- Remaining evidence-storage boundary: tests use synthetic Foundation metadata and `InMemoryEvidenceContentStore`. A direct integration test against the actual PostgreSQL Foundation metadata repository and a production-capable object store is still outstanding. No encryption-at-rest or retention guarantee is established by this adapter alone.
- Next: add actual PostgreSQL Foundation metadata repository composition coverage, evaluate a concrete scoped content store with required encryption/retention properties, then prove authenticated Intake → D03 provenance → task+plan enqueue → worker with pre-provider negative cases.
- No production database was selected or migrated; no live source retrieval, provider transfer, external model call, Foundation permission activation/grant, or runtime activation occurred.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 51. PostgreSQL Foundation evidence metadata integration — PR #2041

- PR #2041 merged as `86f415f4af66bfc436e2926a1e37cb43260063f2` from exact validated head `8bbe854d1d1cceb01d79c95000c6e02256ef7b59`; all five exact-head checks passed.
- Added a disposable-PostgreSQL integration test using the actual `PostgreSQLFoundationWorkforceRepository` and `EvidenceRegistryService`. It registers Business-scoped evidence, performs Foundation integrity verification, and reads it back through `FoundationBusinessEvidenceObjectReader`.
- Exact PostgreSQL conformance: **754 passed in 37.95s**.
- This proves the adapter's integration with Foundation's actual PostgreSQL metadata repository and its exact Business resource lookup. The content store in this test is still `InMemoryEvidenceContentStore`.
- Remaining: no production object-storage provider, durable cross-process content store, encryption-at-rest, retention enforcement, restore/failover, or live evidence transfer has been proven. Do not label the evidence-storage path production-ready.
- Next: select/approve a production-capable scoped content store with verified encryption/key custody/retention and test it against this adapter. In parallel, implement the Owner-approved `tia.intake.task.enqueue` permission definition/activation; do not grant it until Foundation identifies the trusted beneficiary principal, role/assignment, and exact Business scope.
- No provider credentials, external transfer, permission beneficiary grant, production deployment, or runtime activation occurred.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 52. Owner-approved TIA Intake enqueue permission operation — PR #2043

- PR #2043 merged as `c7cebe8d93d36c9d330bb774bd59131b768d26d5`; all six exact-head checks passed.
- Added `ensure_tia_intake_task_enqueue_permission_active(...)`. It requires a Foundation-issued trusted Owner context and creates/activates only `tia.intake.task.enqueue` with the approved narrow description. It is idempotent and fails closed on conflicts or retired definitions.
- The helper does not grant any role or Business access, does not identify a beneficiary, and does not authorize task execution, model processing, evidence transfer, or provider invocation.
- Six focused lifecycle tests passed. No actual permission definition/activation was executed in a live Foundation database because a current Foundation-issued Owner request context is not available in this session.
- The Owner's prior approval covers definition/activation; no new approval is required. The grant remains gated until Foundation records resolve the exact beneficiary principal/employee, role and active assignment, and Business scope.
- Evidence read-back is integrated with actual PostgreSQL Foundation metadata, but the content store remains in-memory in tests. Production storage provider, encryption/key custody and retention are still unselected/unproven.
- No live data transfer, provider credential, external model call, production deployment, or runtime activation occurred.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 53. Foundation authenticated Intake request provider — PR #2045

- PR #2045 merged as `69e7143cb139ac1adac340618e6ad99bb8bae79b` from exact validated head `dc5fb45d2d9baec0b861f219a2575725045ebca1`; all six exact-head checks passed.
- Added a provider-neutral credential-source adapter that passes only an opaque credential to Foundation's RequestAuthenticationGuard and returns an AuthenticatedRequest after Foundation verification.
- No actor, employee, role, scope, Business, permission, or task claims are accepted from the transport. Provider errors are sanitized.
- Pinned AuthenticatedIntakeTaskHost to `tia.intake.task.enqueue`; broader permission overrides fail closed. Integration tests prove no Intake/D03 details are read before Foundation exact-scope authorization.
- No real API gateway credential source, OIDC/JWT verifier, external identity provider, production identity binding, Owner session, role mapping, or Business grant has been configured.
- The permission definition activation helper exists but has not been executed against live Foundation because no Foundation-issued trusted Owner context is available. Beneficiary/role/Business grant remains unresolved.
- Next: Owner-approved identity-provider/request-source configuration and trusted Foundation identity binding; then resolve exact beneficiary/Business grant from Foundation records. No production activation or external transfer until those gates are satisfied.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 54. Positive authenticated Intake-to-task host journey — PR #2047

- PR #2047 merged as `8be214eb71d55c185f8cea12054b45d926efad8c` from exact validated head `8459d999d5b67d85d129df9ae45971cbc3617596`; all five exact-head checks passed.
- Added a positive-path authenticated host test covering exact Business authorization, persisted Intake signal and payload mappings, exact D03 provenance, approved source metadata, verified evidence read-back, valid task envelope, and final atomic-composition handoff.
- TIA Agent Runtime and Final Enterprise Batch Acceptance passed. The test uses synthetic ports and a recording composition subclass; no live PostgreSQL task enqueue is claimed.
- Existing PostgreSQL tests continue to prove task+immutable provenance-plan persistence on the exact shared connection.
- Remaining: real identity provider/credential verifier and trusted Owner context; activation of the dedicated permission in Foundation; exact beneficiary/role/Business grant; actual PostgreSQL host positive journey; production content-store provider with encryption/key custody/retention.
- No live provider transfer, model call, deployment, permission beneficiary grant, or runtime activation.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 55. Configurable authenticated Intake task factory — PR #2049

- PR #2049 merged as `58416776727d32a7e16dd1c197983c819246d022` from exact validated head `e7c763c0907df20b6ff79f845e06cab06779f579`; all six exact-head checks passed.
- Added `AuthenticatedIntakeAgentTaskFactory` with explicit role/contracts/payload builder/capabilities. It validates trusted Foundation employee context, RESEARCH/EVIDENCE_REVIEW status, exact Group/Company/Business scope, JSON-safe payload, bounded attempts and deadline; BUSINESS_CONFIDENTIAL is default.
- Deterministic task/idempotency identity derives from signal ID/version, request ID, role and input contract. No role or task data is inferred from missing fields.
- Positive host orchestration test now uses the real task factory and verifies ordered handoff of task + exact D03 provenance inputs to the composition boundary. The composition is a recording test subclass; no real PostgreSQL enqueue is claimed.
- TIA Agent Runtime, Enterprise Batch Acceptance, W1 D05 Census, DB2-L Census, Project Activity Ledger and Append Event all passed.
- Remaining: actual disposable-PostgreSQL end-to-end host journey; production identity provider and credential verifier; live Foundation permission definition activation and exact beneficiary/Business grant; production content store with encryption/key custody/retention.
- No live data transfer, provider call, worker assignment, deployment or runtime activation occurred.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## 56. Authenticated Intake PostgreSQL host enqueue — PR #2051

- PR #2051 merged as `b22636d8009df356f2db653b9ded11cc03f00fb7` from exact validated head `832fbf9cf5fa93eb4c6c6023dc94c00f83c5e2fc`.
- Added a disposable-PostgreSQL positive journey composing the authenticated Intake host, actual configurable task factory, PostgreSQL D03 task/provenance composition and task/plan stores on the exact same connection.
- Verified exact-scope authorization call, persisted task envelope, exact payload-field provenance paths, atomic task+plan persistence, and same-request idempotent retry (one task row).
- Corrected one test assertion to read task fields through `StoredAgentTask.task`. Final exact-head PostgreSQL Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Append Event checks passed.
- Existing tests cover rollback if provenance persistence fails, immutable-plan conflict, plan/task mismatch rejection before enqueue, and cross-connection rejection.
- The positive host test uses synthetic Foundation authorization, Intake/D03 readers and evidence-readback fixture. It does not establish production identity, real evidence object storage, permission activation/grant, or external data transfer.
- PR #2050 documentation update for PR #2049 also merged as `e611611c519356c35e4c8264fe0b4bbabed06197`.
- Remaining: production Foundation authenticated request provider and trusted workforce context; dedicated permission definition activation and exact beneficiary/Business grant; production evidence content store with encryption/key custody/retention and verified read-back; end-to-end composed runtime and operational acceptance.
- No live transfer/provider call, worker assignment, deployment, runtime activation or production gate closure.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 remain open/gated as previously recorded.


## 57. Persisted PostgreSQL Intake readers in authenticated host journey — PR #2053

- PR #2053 merged as `a4eba3341517f0863d770dac779018f2129dabeb` from exact validated head `dd863fa133d007fbd959f381ee4658ad8d46b701`.
- Replaced the synthetic Intake scope/detail/mapping readers in the authenticated host test with `PostgreSQLIntakeSignalRepository`, `PostgreSQLIntakePayloadMappingRepository` and `PostgreSQLAuthenticatedIntakeSignalReader`.
- The test persists an actual Intake signal and immutable request field mappings, then drives the authenticated host through scope-only lookup, Foundation scope authorization call, Business-filtered signal read, mapping retrieval, task factory and exact shared-connection task+plan persistence.
- Exact-head PostgreSQL Conformance, Enterprise Batch Acceptance, DB2-L AST Census, Append Event and Project Activity Ledger passed. One test assertion was corrected from Python object identity to value equality because the PostgreSQL reader deserializes a new signal instance.
- D03 provenance reader, Foundation authorization/request guard and evidence read-back remain synthetic in this particular end-to-end host test. Do not describe it as production identity, real D03 read-back, or a fully live Foundation/D03/TIA composition.
- Remaining: integrated D03/Foundation PostgreSQL reader journey; real credential source and trusted workforce provider; Owner-context permission activation and exact beneficiary/Business grant; production storage with encryption, key custody, retention and monitoring; composed runtime activation and operational acceptance.
- No live data transfer/provider call, worker assignment, deployment, runtime activation or production gate closure.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 remain open/gated.


## 58. D03 PostgreSQL service → Foundation evidence byte read-back — PR #2055

- PR #2055 merged as `e7b5ce8cae6c328d4afb34f1985772e6d3bc98a1` from exact validated head `848e370de19ae7253932fd853a822d0f563346ed`.
- New disposable-PostgreSQL journey uses the real `PostgreSQLResearchRepository` and `ResearchIntelligenceApplicationService` to create/review/approve a source, create/activate a project, capture/verify evidence, and perform model-processing byte read-back.
- D03's document-storage verifier is `FoundationBusinessEvidenceObjectReader`, validating exact Business scope, integrity-verified Foundation metadata, stored byte length and SHA-256. The test asserts the complete typed D03 receipt identity and policy fields.
- Exact-head PostgreSQL Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Append Event passed.
- This cross-domain test uses synthetic Foundation metadata/business and scoped in-memory content fixtures; it is not a production storage provider or a joint Foundation+D03 PostgreSQL repository proof. Separate Foundation PostgreSQL tests remain the evidence for the Foundation metadata repository.
- Next integrated package: actual TIA authenticated D03 reader + actual D03 PostgreSQL service/repository + Foundation PostgreSQL evidence metadata repository in one disposable journey. Preserve domain ownership, avoid shared cross-domain DB ownership, and test missing/out-of-scope/corrupt bytes and retry semantics.
- No production object storage/key custody/retention, live model/provider transfer, Foundation identity/permission activation, deployment, runtime activation or production gate closure.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 remain open/gated.


## 59. Joint D03 PostgreSQL ↔ Foundation PostgreSQL evidence registry journey — PR #2057

- PR #2057 merged as `2a190a3f170ebd8450ec46ce3e3bdcf3488f54ea` from exact validated head `414a5dc8f27c09a3ddcf9a5ad129a4355bafca65`.
- New disposable integration journey uses separate D03 and Foundation PostgreSQL schemas/connections and their real repositories/services: D03 `PostgreSQLResearchRepository` / `ResearchIntelligenceApplicationService`; Foundation `PostgreSQLFoundationWorkforceRepository` / `EvidenceRegistryService`.
- Registers a scoped Business evidence object in Foundation, verifies its integrity, then persists the exact Foundation evidence reference on D03 evidence and performs D03 model-processing byte read-back via `FoundationBusinessEvidenceObjectReader`.
- Typed D03 receipt asserts exact evidence identity/version, Foundation ref, digest, size, verifier identity and exact Group/Company/Business scope.
- Exact-head PostgreSQL Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Append Event passed.
- Actual PostgreSQL metadata/repositories are exercised; content bytes use the in-memory reference store, and trusted identity/source policy/transfer authorizer remain synthetic test ports. No production object storage durability, encryption/key custody, retention, live model call or external transfer.
- Next integrated bundle: compose the above with the actual TIA authenticated D03 provenance reader and PostgreSQL Intake/request/project-link/evidence repositories, then prove authenticated Intake → exact D03 provenance → Foundation byte read-back → immutable Agent Task/plan. Add scope-denial, missing/altered evidence, version-drift and idempotency/rollback cases.
- No production identity provider, permission beneficiary grant, production object-store activation, provider transfer, deployment or runtime activation.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 remain open/gated.


## 60. Authenticated D03 provenance reader backed by TIA PostgreSQL repositories — PR #2062

- PR #2062 merged as `40689baaa4ae4052ff804cffaa993e908e1938e4` from exact validated head `9164f247ce3cc72a161d8afc206aceb4f11610a8`.
- Authenticated D03 reader journey now uses actual PostgreSQL TIA repositories for Intake signal, TradeRequest, request↔D03 project link, TIA evidence association and payload mapping; D03 research remains in its own PostgreSQL repository/service, and Foundation evidence registry/read-back remains independently scoped.
- Negative assertions cover wrong Business, request-version drift and missing request selector. Missing TradeRequest is normalized to typed fail-closed reader error.
- Exact-head PostgreSQL Conformance, Enterprise Batch Acceptance, Census and Append Event passed.
- Boundary: synthetic/reference Foundation content bytes and trusted identity/policy/transfer adapters remain; no production identity, storage durability, permission activation or external transfer.
- Not yet proven as one test: authenticated Intake host → real D03 reader → Foundation byte read-back → atomic Agent Task + immutable provenance plan. Existing host PostgreSQL test still injects a synthetic D03 reader; separate D03 reader test covers the actual TIA/D03/Foundation repository path. Do not conflate these.
- Atomic task/plan unit/integration coverage already includes exact shared connection, rollback on provenance persistence failure, immutable plan conflict, payload mismatch rejection and host idempotent retry; integrate these in the single cross-domain acceptance journey.
- Next integrated bundle: replace the synthetic D03 reader in the PostgreSQL authenticated-host test with the actual reader composed against separate TIA/D03/Foundation connections; pass the exact verified packet into task payload provenance; add scope denial, missing/corrupt byte read-back, version drift, rollback and idempotency/concurrency checks.
- No production identity provider, permission beneficiary grant, production object-store activation/key custody, live model/provider call, external transfer, deployment or runtime activation.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 remain open/gated.


## 61. Concurrent PostgreSQL task/provenance enqueue — PR #2065 (MERGED)

- PR #2065 merged as `e8196c3fe30445bb7a5c23a9be3bbfbc9202d03a` after exact-head Enterprise Batch, PostgreSQL Conformance, Census and Append Event checks passed.
- Added a concurrency test that races the same immutable task and provenance plan through two independent PostgreSQL connections and separate task/plan stores. The assertions require exactly one inserted task, one persisted plan, one idempotent outcome, and exact plan read-back.
- This supplements existing same-connection atomicity, conflict, rollback and idempotency coverage. It does not establish a distributed production runtime or external delivery semantics.

## 62. Composed Foundation filesystem evidence restart journey — PR #2066 (MERGED)

- PR #2066 merged as `32512c5872b886429814d84ebbd74790740efaeb` from exact validated head `5c50631c5ea434328c7be70857731190f10b84f7`; exact-head Enterprise Batch, PostgreSQL Conformance, Census and Append Event checks all passed.
- The composed journey in `tests/test_research_intelligence_workflows.py` covers authenticated Intake host, actual TIA PostgreSQL Intake/request/project-link/evidence repositories, actual D03 PostgreSQL read-back, Foundation PostgreSQL evidence metadata registry, and atomic Agent Task + immutable provenance plan. Separate domain connections remain explicit; trusted identity/policy/transfer ports remain synthetic.
- The separate D03-service → Foundation-PostgreSQL evidence-registry journey now uses `FileSystemEvidenceContentStore`, closes/recreates the adapter and confirms exact byte read-back. The fully composed authenticated Intake → task/provenance journey still used the in-memory store; PR #2067 is open to prove filesystem restart recovery inside that complete journey.
- This proves local filesystem persistence across adapter recreation only. It does not prove production object storage, multi-host durability, independent backup/restore, encryption at rest, retention enforcement, malware scanning, or production monitoring. Adapter capability flags explicitly report encryption and retention as unavailable.
- Remaining: missing/altered bytes, digest mismatch, wrong-scope, file loss/corruption and compensation/retry negative assertions in the same composed journey; production storage/identity/permission configuration remains gated and requires Owner decisions where spend, keys, credentials or live activation are involved.
- No live transfer/provider call, paid service, credential change, deployment, runtime activation or production gate closure. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 remain open/gated.


## 64. Full composed Foundation evidence negative conformance — PR #2068 (MERGED)

- PR #2068 merged as `04532ea20200ab8030caf0cbe3aa6517161a9162` from exact validated head `5c8d728a8ae93a500fb86f994ce48b41087bc4f5`.
- Added exact-scope rejection, missing-object, altered-byte/digest-mismatch and read-back failure assertions to the full authenticated Intake → TIA PostgreSQL → D03 PostgreSQL → Foundation PostgreSQL → task/provenance journey.
- The authenticated host refuses enqueue with missing Foundation bytes and leaves no task row; after restoring the exact bytes, the same deterministic task identity retries successfully.
- Exact-head PostgreSQL Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger passed. PostgreSQL conformance rerun: 759 passed; the first run's only failure was a test assertion expecting one authorization check instead of the two expected checks (failed attempt + successful retry); corrected exact-head rerun passed.
- No production object storage, independent backup/restore, multi-host durability, encryption/retention, production identity/policy or live transfer is proven.

## 65. Operational input provenance and reporting — PR #2069 (OPEN)

- PR #2069 head `5cb07265eaf0727c4532991a4cab86bdf0612979` extends immutable operational inputs with origin, appraisal/verification state, evidence refs, separate source publication/observation/collection/validity timestamps, narrative confidence note and explicit assumption rationale.
- The metadata is included in module-local fingerprints, persisted in existing JSON snapshots, surfaced by authenticated API and unified report; historical JSON without the fields remains readable with `unclassified/unassessed` defaults. No new DB table/migration.
- A recorded verification label/source ref is descriptive metadata only; it does not prove D03 approval, evidence integrity, independent corroboration, source rights or legal clearance. Confidence note is narrative, not numeric.
- Exact-head CI pending. Continue only after required checks pass; do not merge prematurely.


## 66. Operational input provenance/reporting — PR #2069 (MERGED)

- PR #2069 merged as `6113cbdd78cf7cc826cfab902f6134d39518d7d5` from exact validated head `f8516d917e5aab0a654fa19803fcbef9a5811f72`.
- Immutable operational inputs now store declared origin, appraisal state, exact evidence references, separate source publication/observation/collection/validity times, narrative confidence note and explicit assumption rationale.
- Provenance fields participate in module-local fingerprints; a provenance-only change re-runs only affected selected modules. Authenticated API and unified report expose the stored metadata.
- Historical JSON remains readable with `unclassified/unassessed` defaults. No new table or migration.
- Exact-head PostgreSQL Conformance, TIA Operational Acceptance, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger all passed.
- Verification labels and references remain descriptive only; no source rights, D03 approval, evidence integrity, independent corroboration or legal clearance are implied. Confidence note is narrative, not a score. No live external transfer/provider/deployment or production gate change.

### Next integrated execution

1. Add report resumption/open-item assertions where only one module's value or provenance changes: verify exact changed-module set, unchanged module carry-forward, latest assessment version and source metadata in the generated report.
2. Add a composed authenticated PostgreSQL API journey covering request creation, assessment submission, persisted provenance, report generation and Business-scope isolation on the same caller-owned connection.
3. Continue production-boundary closure only with existing Owner approvals: concrete Foundation identity/permission wiring, authoritative evidence object storage/restore evidence, D03 policy verifier and operational recovery acceptance. Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 remain open/gated.


## 67. Operational provenance-only resumption and report open-item recomputation — PR #2070 (MERGED)

- PR #2070 merged as `18dbed67e0a6d95af8e854724faa54e59403f686` from exact validated head `648c56b66348cdbfc5877c29b81c2c1d457eb38e`.
- Authenticated API acceptance covers four immutable versions: initial assessment; cargo quantity change; provenance-only re-appraisal with value unchanged; tax-only completion.
- Provenance-only change advances version and re-runs only shipping. Tax-only completion re-runs only tax and moves it from `INCOMPLETE` to `REVIEW_REQUIRED`, while shipping result is carried forward.
- Unified report includes all four exact assessment versions and provenance snapshots, and derives open items from the latest record so stale `tax incomplete` open item is removed.
- Exact-head TIA Operational Acceptance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger passed.
- Scope boundary: authenticated API test harness with SQLite reference adapters. PostgreSQL report/provenance persistence is covered separately by the PostgreSQL request-to-report vertical slice; this PR does not prove a production authenticated PostgreSQL HTTP host.

### Next integrated acceptance

1. Compose authenticated TIA application/API with caller-managed PostgreSQL Foundation/TIA connection and verify request → operational assessment → report → audit in one Business scope.
2. Verify cross-Business denial, no split connection/transaction ownership, immutable assessment history and report snapshot references.
3. Keep W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 open/gated; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`. No live transfer/provider/deployment/production activation without Owner approval.


## 68. Authenticated PostgreSQL request → assessment → report API journey — PR #2071 (MERGED)

- PR #2071 merged as `223fe5604e806a48bbf892ba8f15a7e15fb6f065` from exact validated head `b9ca14eca7f867ad3bbcab8faf499a98c3fe8007`.
- Composed HTTP acceptance now exercises idempotent request creation, operational assessment with source/appraisal metadata, report generation, PostgreSQL read-back and exact Business-scope denial using the actual PostgreSQL TIA repositories.
- The test proves all TIA repositories share the same caller-owned PostgreSQL connection and asserts create/assessment/report audit append calls.
- Exact-head PostgreSQL Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger passed.
- Foundation identity/session, authorization and audit append are represented by a narrow synthetic test adapter. This does not prove production Foundation identity, live authorization policy, persisted Foundation audit or positive production RLS acceptance.

### Next integrated work

1. Inspect and compose the actual Foundation PostgreSQL identity/authorization/audit stores with TIA API/runtime, retaining exact connection and transaction ownership. Identify missing production adapters without pretending the synthetic adapter is authoritative.
2. Add a fail-closed production composition factory that refuses activation when any authoritative Foundation/D03/evidence port is absent; preserve `NON_ACTIVATABLE` until all dependencies and gates are satisfied.
3. Continue authoritative evidence object storage, backup/restore and D03 policy verifier closure. No credentials, live source transfer, provider spend, deployment or production gate changes without Owner approval.


## 69. Real Foundation PostgreSQL identity/session/authorization + TIA API composition — PR #2072 (MERGED)

- PR #2072 merged as `a39c66cd6bde1884e7a436badf14f7716b7c033b` from exact validated head `f30d7a0b712faf9e74e15d365eb0c2fb38d3e3b7`.
- Integration acceptance uses actual `FoundationApplication`, `PostgreSQLFoundationWorkforceRepository`, PostgreSQL identity/session/authorization stores, synthetic scoped human principal, exact Business assignment, three TIA permissions and a CSRF-bound session.
- Exercises authenticated request creation, operational assessment, report generation, cross-Business denial, TIA PostgreSQL read-back and Foundation audit read-back; asserts caller-owned PostgreSQL connection sharing and persisted identity session.
- Fixed `PostgreSQLIdentitySessionStore`: standalone read operations own their read transaction, while operations inside a caller-owned transaction join it.
- Exact-head TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census, W1 D05 AST Audit Producer Census and Project Activity Ledger all passed.
- Boundary: synthetic integration fixture against real Foundation PostgreSQL stores; not production credentials/identity or live production policy activation. No production permission configuration, independent acceptance, live transfer, provider use, deployment or production readiness is implied.

### Next integrated execution

1. Add explicit transaction-boundary/failure-atomicity assertions to the composed Foundation/TIA journey: rollback, audit append failure, retry/idempotency and session revocation, preserving fail-closed behavior.
2. Close the seven-analysis PostgreSQL orchestration/resumption and unified commercial-report path: independent selection, module-local recalculation, provenance snapshots, exact assessment versions and missing-data/open-item recomputation.
3. Continue production-boundary closure separately: authoritative evidence object storage/backup/restore, D03 production policy verifier, Foundation production identity/permission configuration, independent witness/failure-domain proof and operational recovery acceptance. Keep W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 open/gated; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## Foundation/TIA PostgreSQL audit-failure atomic rollback — PR #2073 (MERGED)

- PR #2073 merged as `283d527a15d2882c99c46cfde07e16162fcb0ed7` from exact validated head `b72c70e59707c17780b3c0813915bf5022149a86`.
- Added failure injection at the real `PostgreSQLFoundationWorkforceRepository.append_audit` boundary for `tia.request.create` in the composed Foundation/TIA PostgreSQL API journey.
- Verified that the request row is absent after the Foundation action-audit append raises, establishing rollback of the protected TIA write in the shared caller-owned PostgreSQL transaction. The test explicitly commits its verification read before subsequent standalone scoped authorization; no authorization policy was relaxed.
- Exact-head required checks all passed: TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance Tests, TIA DB2-L AST Census and Project Activity Ledger.
- Boundary: disposable PostgreSQL and synthetic scoped Foundation identity/permissions. This is transaction-atomicity conformance, not production identity/configuration, independent audit acceptance, live delivery or production readiness.

## Next integrated focus — operational assessment/report recomputation

- Existing service/repository conformance already covers same-input idempotency, concurrent version creation, version ordering and preservation of unchanged module results. Extend the composed PostgreSQL/API/report journey to prove that a changed input creates the next immutable assessment version, the report includes ordered assessment history and updated latest-state missing items, and an unchanged-input retry creates no duplicate version.
- Preserve current readiness-only semantics: the seven modules do not yet perform authoritative live calculations. Do not infer tariffs, taxes, freight, insurance, licensing or customs clearance. Recompute only affected module outputs when real calculators are introduced.
- Keep W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 open/gated; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## Operational resumption acceptance — PR #2075 (MERGED)

- Merged to `main` as `750d4ff9e11a53aad1e2c408e24553f5793a9c51` from validated head `d6b2d8324d5cb62e5d80c96703e71b57bd97d7a8`.
- Exact-head PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger all passed.
- Real Foundation PostgreSQL identity/session/authorization stores are composed with the authenticated TIA PostgreSQL API journey. Operational assessment version 1 is persisted; identical retry reuses the same assessment identity/version and creates no duplicate; cargo-only change to `750 MT` creates version 2 and reports only `shipping_feasibility` as changed.
- Unchanged TAX output is carried forward exactly. Unified report includes both immutable assessment versions and both cargo provenance snapshots; PostgreSQL latest read-back returns version 2.
- This verifies output reuse/carry-forward and persisted version/report behavior, not module-local execution of future expensive calculators: current engine readiness computation remains global before unchanged outputs are replaced with prior results.
- Next: add tax-only completion in the same composed PostgreSQL journey, verify TAX-only change, shipping carry-forward and latest open-item recomputation; then review independent selection/partial completion across all seven analyses.
- Production identity/policy activation, authoritative live inputs/calculators, storage/restore and all production gates remain outstanding. W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 remain open/gated; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## TAX-only PostgreSQL resumption acceptance — PR #2077 (MERGED)

- Merged as `8ce2bd786623c5a08065097b7cf51bf74115fef8` from exact validated head `f684c82aec745dc47605386d8b3ab881f07a8774`.
- Exact-head PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger all passed.
- Composed Foundation PostgreSQL + authenticated TIA PostgreSQL journey now verifies three immutable versions: initial assessment; cargo-only change with only shipping changed; then TAX-only input completion with only TAX changed.
- Version 3 preserves the version-2 shipping result exactly; TAX transitions from INCOMPLETE to REVIEW_REQUIRED. The report retains all three historical versions and updates latest open items to remove stale TAX-incomplete status while preserving historical snapshots.
- TAX evidence/review values are synthetic fixtures only. No tax calculation, rate, liability, authoritative evidence or professional approval is claimed.
- This verifies persisted output carry-forward and report/version semantics, not module-local execution of future expensive calculators; current readiness engine still computes globally before replacing unchanged results with prior outputs.
- Next integrated focus: composed seven-module independent selection, partial completion and later resumption, provenance freshness/expiry, immutable history and latest open-item refresh. Keep missing values explicit; never infer commercial/regulatory values.
- Production Foundation identity/policy, authoritative evidence/object storage and restore, D03/EC-08 typed audit/witness acceptance and production activation remain outstanding. W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 remain open/gated; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## Operational freshness and time-driven resumption — PRs #2079/#2080 (MERGED)

- PR #2079 merged as `28c084653234ce7159ab149898ed369041ba3ab2`; PR #2080 merged as `f615ab32e5fb945102cfd71f7c8d6ca6eaf0506d`.
- Selected operational modules now report explicit `STALE_INPUTS` when required evidence is marked STALE or its declared `valid_until` has elapsed. API/report expose stale keys and latest report open items call for refresh.
- Critical idempotency correction: fingerprints include the derived expiry-boundary state, not the assessment timestamp itself. Same inputs reuse before expiry; crossing expiry creates a new immutable version for only the affected selected module; subsequent expired-state retries reuse that version. Unaffected module results are carried forward.
- Exact-head PR #2080 checks passed: PostgreSQL Persistence Conformance, TIA Operational Acceptance, Final Enterprise Batch Acceptance, DB2-L AST Census, W1 D05 AST Audit Producer Census and Project Activity Ledger.
- This enforces declared local freshness metadata; it is not an authoritative source verifier or automatic refresh. No live source, external provider, regulatory/commercial calculation or production activation.
- Next: composed seven-module independent selection and partial completion/later resumption; preserve exact input provenance, immutable history and latest open-item semantics. Keep W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 open/gated; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## PostgreSQL independent selection and partial completion — PR #2081 (MERGED)

- PR #2081 merged as `21e0949e0a2b89b1f1f235ac02ed63db00c71d57`; exact-head PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger passed.
- Disposable PostgreSQL acceptance selects only SHIPPING_FEASIBILITY. The other six modules stay `NOT_SELECTED`. Partial origin/quantity inputs produce `INCOMPLETE` plus a report open item; later completion of the shipping inputs advances only SHIPPING_FEASIBILITY to `READY_FOR_ANALYST` in immutable version 2.
- Latest report removes the obsolete shipping-incomplete open item but retains both historical assessment versions/statuses; PostgreSQL read-back returns versions 2 and 1.
- This is synthetic readiness only, not a live carrier feasibility result or regulatory/commercial approval.
- Next: inspect authenticated request lifecycle for versioned selection changes; if selection is immutable per request, document the supported path to initiate additional analyses. Continue seven-module partial-completion/report acceptance. Keep W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 open/gated; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## Seven-module independent PostgreSQL resumption — PR #2082 (MERGED)

- PR #2082 merged to `main` as `e00d1edf10ed5959562e466157ade13d23a797a1` from exact validated head `e143c0ea995f4f4134656785590757ee1e8eb18c`.
- Composed PostgreSQL request-to-report acceptance selects all seven operational modules with explicit synthetic inputs. Initial statuses: four `READY_FOR_ANALYST` (shipping, landed cost, profitability, freight/insurance) and three `REVIEW_REQUIRED` (licensing, customs, tax); no legal/customs/tax clearance is implied.
- Seven sequential module-exclusive input changes create immutable versions 2–8. Each reports only its corresponding module in `changed_modules`; all six unaffected result records are preserved. PostgreSQL history read-back verifies versions 8 through 1 and the latest persisted report carries all seven statuses and the no-clearance limitation.
- Exact-head PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger passed.
- Synthetic readiness/persistence only. No live calculation, authoritative evidence, tariff, tax, duty, freight quote, insurance quote or regulatory/commercial decision is established. The current readiness engine still computes globally before carrying unchanged outputs forward; true module-local execution for future expensive calculators remains outstanding.
- Selection remains immutable within a request; no mutation endpoint or permission expansion was added.

### Next integrated work

1. Define the unified commercial-report contract: per-module outcome/status, provenance, dependencies, missing-data impact, source freshness and explicit limitations.
2. Map real dependency edges (e.g. landed cost → profitability) and test selective invalidation: upstream changes should recompute dependent modules only, while independent modules remain reusable.
3. Keep immutable report history and latest-state open-item recomputation; do not invent missing commercial or regulatory values.
4. Add true module-local calculator dispatch when calculators are introduced; global readiness evaluation plus carry-forward is not compute isolation.
5. Foundation production identity/permissions, authoritative evidence storage/restore, D03 policy verifier, EC-08 typed audit/witness and recovery/production gates remain open. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; no live provider, external transfer, deployment or release is authorized.


## 75. Dependency-aware operational analysis invalidation — PR #2084 (MERGED)

- PR #2084 merged to `main` as `3043165561486664dc646f80419a966e83e0cb8e` from exact validated head `36d64867e9ab402890c44c5b92329e243c65b35e`.
- Adds an explicit conservative dependency graph: selected PROFITABILITY depends on selected LANDED_COST. Dependent fingerprints include upstream fingerprints, with cycle detection.
- A change to landed-cost inputs/provenance/freshness invalidates LANDED_COST and PROFITABILITY; a selling-price-only change invalidates PROFITABILITY only. SHIPPING_FEASIBILITY remains reusable.
- The composed PostgreSQL seven-module journey was updated to assert this dependency behavior.
- Exact-head checks passed: TIA Operational Acceptance, W1 D05 AST Census, TIA DB2-L AST Census, TIA PostgreSQL Persistence Conformance and Final Enterprise Batch Acceptance. Project Activity Ledger initially hit a GitHub 409 followed by transient GitHub HTML/502 response; the failed job was rerun and then passed before merge.
- Boundary: invalidation metadata/readiness only. No live calculator or module-local execution avoidance is proven; engine still computes readiness globally before carry-forward. Only the landed-cost → profitability edge is declared; no other cross-module edges inferred.

### Next integrated execution

1. Extend the report with a concise latest-state operational summary: each selected module's status, missing/stale inputs, qualified-review requirement, and source/provenance references; preserve full assessment history separately.
2. Make dependency impact explicit in the report: show that upstream changes can invalidate downstream readiness and identify the declared edge, without implying numeric recalculation.
3. Ensure open items are derived from the latest assessment only while prior reports/assessments remain immutable historical snapshots.
4. Add focused report tests for incomplete→completed and stale-input transitions, including removal of obsolete open items from the latest report.
5. Keep the dependency graph conservative; only add edges when a domain contract explicitly establishes them.
6. Production Foundation identity/permissions, authoritative evidence storage/restore, D03 policy verifier, EC-08 typed audit/witness and recovery gates remain open; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 76. Latest operational state in commercial report — PR #2086 (MERGED)

- PR #2086 merged to `main` as `0701490f4db010ab42375d954d5fbf865ac61dce` from exact validated head `13bd42e80e3e128f7ac18e7d543df1e10deda071`.
- Adds report section `7B. Latest Operational State & Dependency Impact`, separate from the existing operational assessment history section.
- Latest-state summary reports selected modules only, their status, missing and stale inputs, qualified-review requirement, and supplied input origin, verification state, source reference and evidence references.
- When both LANDED_COST and PROFITABILITY are selected, the report states the explicit dependency and explains readiness invalidation without claiming numeric recalculation.
- Focused report test covers selected module statuses, provenance fields and dependency disclosure.
- Exact-head CI passed: TIA Operational Acceptance (run 405), TIA PostgreSQL Persistence Conformance (707), TIA DB2-L AST Census (803), W1 D05 AST Audit Producer Census (906), Project Activity Ledger (21382), Final Enterprise Batch Acceptance (4899).
- Initial run exposed a missing `dataclasses.replace` test import; fixed on branch, and all six workflows passed on the final exact head before merge.
- Boundary: report summary is a projection of stored assessments and input metadata, not a calculator, live source verifier or qualified professional approval. Existing assessment history remains separately preserved.

### Next integrated execution

1. Add regression coverage proving latest open items are recalculated from the latest assessment only, while historical report/assessment versions remain unchanged.
2. Add stale-input transition coverage: stale source becomes visible in latest status/open items, and a later refreshed input clears only the current stale condition without rewriting history.
3. Verify partial completion and affected-module-only updates remain consistent with dependency-aware invalidation and latest report projection.
4. Keep the only declared cross-module edge as LANDED_COST → PROFITABILITY until a further dependency is explicitly justified.
5. Continue to distinguish readiness from numeric analysis, external verification, and qualified clearance. Production gates remain open; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 77. Latest open-item refresh with immutable report history — PR #2088 (MERGED)

- PR #2088 merged to `main` as `2970d33af77cf5fc97e7b706247e64bdbc9cb6a1` from exact validated head `30cb380e1c410fcd3b1cb74d7e986febb1438d61`.
- Added a composed reporting-service regression: selected SHIPPING_FEASIBILITY begins INCOMPLETE with missing `cargo_quantity`; supplying that input creates assessment v2, marks only Shipping changed and reaches `READY_FOR_ANALYST`.
- First report retains the missing-quantity open item and its original generated timestamp. Second report clears that obsolete operational open item. Operational history reads back versions 2 and 1.
- Exact-head workflows passed: TIA Operational Acceptance (406), TIA DB2-L AST Census (804), Project Activity Ledger (21395), Final Enterprise Batch Acceptance (4901).
- This is a synthetic readiness/report-history regression. It does not prove carrier confirmation, numeric shipping calculation, module-local expensive calculator dispatch or production readiness.

### Next integrated execution

1. Add a stale-input refresh journey: v1 carries an expired input and stale open item; a later refreshed input creates a new immutable assessment and clears only the latest stale condition.
2. Verify unrelated selected modules remain carried forward when only the expired input's module changes; verify dependency fan-out where the changed module is an explicit upstream dependency.
3. Keep prior report snapshots immutable and preserve exact source/verification/provenance snapshots for each assessment version.
4. Continue with real calculator dispatch only when concrete calculators exist; do not treat readiness status as a calculated result.
5. Production identity/permissions, D03 authoritative evidence/policy, EC-08 typed audit/witness, restore/failover evidence and runtime activation remain gated; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 78. Stale-input refresh and report-history acceptance — PR #2090 (MERGED)

- PR #2090 merged to `main` as `23a175a37b350044ce24617279df7eb33bf02395` from exact validated head `28eb5a592719f5cf4f440bc2f2f6914f6aeb393c`.
- Composed reporting regression starts with expired `cargo_quantity`, confirms SHIPPING_FEASIBILITY is `STALE_INPUTS`, and projects the stale field into the first report's open items.
- A refreshed `cargo_quantity` with a future `valid_until` creates assessment v2, changes only Shipping, returns `READY_FOR_ANALYST`, and clears the stale item from the latest report while the first report and both immutable assessment versions remain intact.
- The first CI run exposed a test assertion that assumed the input tuple's last element was cargo_quantity. The assertion now locates the input by key; no production codec defect was found.
- Exact-head workflows passed: TIA Operational Acceptance (408), TIA DB2-L AST Census (806), Project Activity Ledger (21416), Final Enterprise Batch Acceptance (4904). The operational acceptance suite passed after the correction; enterprise batch and all required workflows passed on the same final head.
- Synthetic freshness/readiness only: no external source refresh, carrier confirmation, numeric calculation, or production readiness is claimed.

### Closeout and next major package

The current readiness/orchestration/reporting sub-scope is closed for the covered behavior: module-local readiness, explicit LANDED_COST → PROFITABILITY invalidation, affected-module carry-forward, latest-state reporting, stale/open-item refresh, and immutable assessment/report history have regression coverage. Do not continue adding isolated cosmetic tests here.

Next major package: move from readiness-only orchestration to the Operational Calculation Engine. Establish typed calculator contracts and deterministic calculation execution for modules whose inputs and formulas are explicit (starting with landed cost and profitability), preserve missing-input and qualified-review gates, and keep shipping, customs, licensing, freight/insurance and tax outputs explicitly non-calculated until authoritative data and domain rules exist. Build one composed acceptance journey across request → input provenance → dependency-aware calculation → persisted versions → unified report. Do not invent tariffs, taxes, freight premiums, insurance rates, customs decisions, or legal clearance.

Production Foundation identity/permission setup, authoritative D03/evidence integration, EC-08 typed audit/witness acceptance, independent durability/restore/failover evidence and runtime activation remain separate blocking gates. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 79. Persisted Landed Cost → Profitability calculation integration — PR #2093 (MERGED)

- PR #2093 merged to `main` as `af9c1a6984ae020215d9d88b11cbc21006172b67` from exact validated head `b02c5d275445394e26a616a5d60daa00e0396e6d`.
- The operational Profitability guard now requires the linked stored Landed Cost analysis to be Business/request/scope exact, ranking-complete, and to contain per-offer landed-cost and gross-margin outputs in one base currency.
- When selling inputs are supplied, operational selling price, currency and FX must exactly match every persisted scenario snapshot. Missing required readiness inputs remain `INCOMPLETE`; a supplied unknown, mismatched, incomplete or conflicting reference fails closed.
- The unified report adds section `7C. Persisted Landed Cost & Profitability Outputs`, projecting only a persisted, exact-scope linked analysis whose calculated outputs are present. It displays per-tonne landed cost, gross margin, gross-margin percentage, assumptions and excluded costs.
- Added acceptance coverage for selling-term mismatch, persisted output reporting, and a composed PostgreSQL journey that persists an offer and Landed Cost analysis, validates Profitability readiness against the stored analysis, generates the report and reads assessment/report state back from PostgreSQL.
- Exact-head checks on `b02c5d275445394e26a616a5d60daa00e0396e6d` passed: PostgreSQL Conformance (run 51724490529), Final Enterprise Batch Acceptance (run 51724490624), TIA Operational Acceptance, DB2-L Census, W1 D05 Census and Project Activity Ledger.
- The first test pass identified fixture and test-contract issues; these were corrected on the same branch without weakening production validation. Final exact-head CI was green before merge.
- Calculation boundary: reuses the existing deterministic Decimal Landed Cost calculator and its stored per-tonne gross-margin result. It does not implement new tariff, tax, freight, insurance, FX or regulatory calculations. It does not project total-deal profit because the persisted contract does not establish the saleable-quantity unit or all commercial deductions. Readiness is not professional approval.
- This is a calculation integration and report projection milestone, not proof of complete seven-module numeric execution or production readiness.

### Next integrated execution

1. Establish a typed, versioned calculator-result contract and module-local dispatch so only changed modules and declared dependents execute calculations; keep independent module results reusable.
2. Add deterministic calculation versioning, provenance and immutable result history linked to exact request, Business, scope, input fingerprint and calculator version.
3. Expand profitability only after saleable quantity units, currency normalization, included/excluded cost treatment and any required deductions are explicitly represented; otherwise retain per-tonne outputs and a clear limitation.
4. Keep shipping, customs, licensing, freight/insurance and tax explicitly non-calculated until their authoritative data and domain formulas are established.
5. Preserve exact-scope fail-closed validation, source freshness and historical report immutability.
6. Production Foundation identity/permissions, authoritative D03/evidence storage and policy verification, EC-08 typed audit/witness, independent durability/restore/failover evidence and runtime activation remain blocking gates. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; no live provider, external transfer, deployment or release is authorized.


## 80. Atomic commercial calculation and operational assessment — PR #2095 (MERGED)

- PR #2095 merged to `main` as `efc5a8650dd7f2c9f9d86a514616ef876015c87d` from exact validated head `1195b533f4f3d0defe61c8146f39b2c206c03284`.
- Adds authenticated `analyze_offers_and_assess_as(...)`, atomically combining the existing deterministic Landed Cost/gross-margin analysis with operational assessment and exact persisted analysis-reference binding.
- The operation checks exact request/Business scope, requires LANDED_COST selected on the stored request, validates typed unique operational input keys, rejects a conflicting caller-provided analysis reference, and writes commercial plus operational audit events inside the shared transaction.
- The PostgreSQL/Foundation journey now verifies Shipping, Landed Cost and Profitability readiness, exact persisted analysis reference and report section 7C numeric output projection.
- First exact-head CI exposed a transaction-ordering defect: request lookup opened a PostgreSQL transaction before standalone Foundation authorization. The fix performs standalone authorization first and moves request read plus exact-scope/module validation into the shared transaction. No authorization/audit guard was weakened.
- All six required workflows passed on final exact head: PostgreSQL Conformance run 51725808537; Final Enterprise Batch run 51725808535; TIA Operational Acceptance run 51725808629; DB2-L Census run 51725808604; W1 D05 Census run 51725808558; Project Activity Ledger run 51725808547.
- Boundary: this atomically integrates the existing deterministic calculator; it does not yet provide a general typed/versioned calculator-result envelope, immutable calculation-run history or true module-local numeric dispatch. No total-deal profit, quantity-unit conversion, tariff, tax, freight/insurance rate, FX inference or regulatory determination was added.

### Next major implementation package — Operational Calculation Engine

1. Define a typed, versioned calculator-result contract with exact request, Business/scope, module, input fingerprint, calculator identity/version, units/currency, status, provenance and explicit limitations.
2. Persist immutable calculation-run/result history with idempotent identity and exact read-back; do not overwrite prior results.
3. Add module-local dispatch for the existing Landed Cost calculator and only explicitly supported profitability derivations. Reuse unchanged module results; execute declared dependent modules only when their upstream calculation fingerprint changes.
4. Keep Profitability per-tonne until saleable quantity units, currency normalization, cost inclusion/exclusion and required deductions are explicit. Do not infer total-deal profit.
5. Keep Shipping, Customs, Licensing, Freight/Insurance and Tax non-calculated until authoritative data and domain formulas exist; readiness and analyst review must remain distinct from a numeric result or professional approval.
6. Add one composed PostgreSQL acceptance journey covering input provenance → dependency-aware calculation → immutable result versions → report projection and history read-back.
7. Production Foundation identity/permissions, authoritative D03/evidence storage and policy verification, EC-08 typed audit/witness, independent durability/restore/failover evidence and runtime activation remain separate blocking gates. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; no live provider, external transfer, deployment or release is authorized.


## 81. Versioned module-local commercial calculation engine — PR #2097 (MERGED)

- PR #2097 merged to `main` as `2f2ce0714b2b2752cd06b891ff7b159bd858055b` from exact validated head `83e8cdf599adeb0a17d070188a9fc2ac17504814`.
- The existing append-only `CommercialAnalysisRecord` remains the canonical result snapshot; no duplicate calculation store or database migration was introduced.
- New records carry result contract v1, explicit calculator IDs/versions (`tia.landed_cost@1.0.0`, `tia.profitability@1.0.0`), separate SHA-256 input fingerprints, typed per-offer `ProfitabilityResult` records and explicit prior-result reuse references. Legacy JSON remains readable as contract v0 with unknown calculator identity/version.
- Landed Cost calculation is now separate from per-tonne Profitability calculation. A selling-term-only change reuses prior Landed Cost outputs and recalculates Profitability; unchanged Profitability fingerprints reuse typed results; a Landed Cost input change invalidates both modules through the explicit dependency fingerprint.
- Commercial report section 7C reads typed Profitability outputs and reports contract/calculator versions, fingerprints and reuse evidence. No total-deal profit or saleable-quantity unit inference is introduced.
- The composed PostgreSQL/Foundation acceptance journey proves selling-only recalculation, exact source provenance preservation, immutable prior analysis read-back, new analysis read-back and report projection.
- Exact-head CI passed on `83e8cdf599adeb0a17d070188a9fc2ac17504814`: PostgreSQL Conformance run 51727509464 (780 passed, 1 warning); Final Enterprise Batch run 51727509490; TIA Operational Acceptance run 51727509426; DB2-L Census run 51727509475; W1 D05 Census run 51727509413; Project Activity Ledger PR run 51727509412 and push run 51727503524.
- First PostgreSQL pass found one integration-test fixture defect: the selling-only recalculation did not carry forward the exact original provenance, so the cost fingerprint correctly changed. The test now passes the same persisted provenance snapshot; final PostgreSQL suite passed 780 tests.
- Boundaries: per-tonne only; no total-deal profit, new tariffs, taxes, freight/insurance quotes, regulatory outputs or qualified professional approval. No live provider, paid usage, external transfer, deployment or production release.

### Next integrated work

1. Reconcile the typed commercial calculation result with the seven-module operational result contract, using exact result references and no duplicated numeric payload.
2. Ensure readiness remains separate from calculation completeness and professional review; a selected module may have a numeric result while its operational status still requires missing data or qualified review.
3. Preserve exact request/Business/scope, input fingerprints, source provenance/freshness, calculator versions and immutable history through report generation.
4. Keep only LANDED_COST → PROFITABILITY as the declared dependency unless another domain contract explicitly establishes an edge.
5. Keep Shipping, Customs, Licensing, Freight/Insurance and Tax non-calculated until authoritative data and formulas exist. No tariff, tax, insurance, freight, FX or legal/regulatory assumptions are to be invented.
6. Production Foundation identity/permissions, authoritative D03/evidence storage and policy verification, EC-08 typed audit/witness, independent durability/restore/failover evidence and runtime activation remain blocking gates. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 82. Operational calculation state distinct from readiness — PR #2099 (MERGED)

- PR #2099 merged to `main` as `0762e98529e3cdac6ca54a909329694998f5bd57` from exact validated head `e4e8641e31e72047b9f5d28cb5bdc0782efab512`.
- Immutable `OperationalAnalysisResult` now carries a separate `OperationalCalculationStatus`: `NOT_CALCULATED`, `COMPLETE`, `INCOMPLETE` or `UNVERSIONED`, plus exact calculation reference, calculator ID/version, input fingerprint and dependency references.
- OperationalAssessmentService resolves the exact Business/request-scoped commercial analysis and projects its existing typed Landed Cost/Profitability result metadata. It does not execute calculators again or duplicate numeric result payloads.
- Profitability selling price/currency/FX are validated against the exact persisted scenario snapshot even when saleable quantity is absent. Saleable quantity remains an operational-readiness input; it is not needed for the per-tonne margin calculation.
- Reports 7A/7B show readiness and calculation state separately. Section 7C can display a complete persisted per-tonne result even while operational readiness is incomplete because an unrelated input such as saleable quantity is missing.
- Legacy linked analysis records are marked `UNVERSIONED`; readiness-only compositions remain `NOT_CALCULATED`. No parallel result store or database migration was added.
- Composed PostgreSQL/Foundation acceptance proves exact calculation reference, dependency reference, PostgreSQL codec/read-back and report projection with Profitability readiness `INCOMPLETE` while the per-tonne result is `COMPLETE`.
- Initial PostgreSQL run exposed a test-isolation defect: a readiness-only fixture disabled the commercial-analysis repository on a shared composition and did not restore it. Added unittest cleanup to restore the original repository service. Final exact-head workflows passed: PostgreSQL Conformance run 51728622497 (780 passed, 1 warning); TIA Operational Acceptance run 51728622519; DB2-L Census run 51728622528; W1 D05 Census run 51728622524; Final Enterprise Batch run 51728622498; Project Activity Ledger run 51728622561.
- Boundary: per-tonne result only; no total-deal profit, saleable-quantity unit inference, external data, tariff/tax/insurance/freight calculation or professional approval.

### Next integrated package — freshness-aware calculation validity

1. Apply the existing `AnalysisInputProvenance.valid_until` and source observation/verification metadata to calculation validity, not only fingerprints.
2. Include offer quote validity (`quoted_at`, `valid_until`) as source lineage for commercial calculations; do not silently assume a quote remains current.
3. Distinguish a historically complete result from a currently fresh result. Preserve the immutable historical output and project `STALE_INPUTS` when its declared source validity has expired.
4. A refreshed source must create a new immutable analysis result with a new fingerprint; never rewrite the prior result or fabricate replacement values.
5. Keep operational readiness, calculation completeness, calculation freshness and qualified review as separate dimensions.
6. Add boundary-time tests for before/at/after expiry, refreshed-source invalidation and PostgreSQL report/read-back. No live source refresh or external provider call is authorized.
7. Production Foundation identity/permissions, authoritative D03/evidence storage and policy verification, EC-08 typed audit/witness, independent durability/restore/failover evidence and runtime activation remain blocking gates. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 83. Freshness-aware commercial calculation validity — PR #2101 (MERGED)

- PR #2101 merged to `main` as `be37de36764e4d0f7f8d173c8ffe27daa0cfd684` from exact validated head `28bf4a431c327583ae0ccbd9efa5cfb9837a21f2`.
- Commercial result contract advanced to v2. Immutable scenario snapshots now preserve offer source reference, quote timestamp, optional validity boundary, source evidence IDs and offer version; those fields participate in the Landed Cost input fingerprint.
- Contract v1 analysis records remain readable. Because v1 snapshots do not carry quote validity metadata, their freshness is UNKNOWN rather than implicitly fresh.
- Calculation freshness is separate from numeric completion and operational readiness. FRESH requires explicit offer source/evidence, a future offer validity boundary, and source-stated provenance with future `valid_until` for every relevant calculation input. STALE_INPUTS is set when any declared expiry is at or before the assessment time. UNKNOWN is used when validity/evidence is missing or cannot be interpreted. No age threshold is inferred from quoted/observed timestamps.
- Freshness state is part of the operational module fingerprint. Crossing an expiry creates a new immutable operational assessment version; it does not rewrite the historical commercial result or previous assessments. A refreshed offer/provenance snapshot changes the analysis fingerprint and can produce a new result.
- Reports 7A/7B/7C show freshness, stale/unknown input keys and checked-at time. Complete historical numeric outputs remain visible but are clearly marked stale/unknown.
- Pre-freshness operational assessment JSON remains readable; prior calculated records decode as freshness UNKNOWN, never FRESH by default.
- No new database migration, source refresh, live provider call, external transfer, paid usage or production activation.
- Exact-head CI passed on `28bf4a431c327583ae0ccbd9efa5cfb9837a21f2`: PostgreSQL Conformance run 51730098921 (783 passed, 1 warning); TIA Operational Acceptance run 51730099016; DB2-L Census run 51730098937; W1 D05 Census run 51730098993; Project Activity Ledger run 51730098922; Final Enterprise Batch run 51730098991.

### Next integrated package — evidence-backed calculation provenance

1. Connect `AnalysisInputProvenance` to the existing TIA evidence repository and `OfferFactEvidenceLink` records; caller-supplied evidence IDs/source references alone are not independent verification.
2. Require exact Business scope, offer ID/version, fact key/value snapshot, source evidence ID and immutable source locator alignment for each source-stated material input.
3. Distinguish source-stated, analyst-assumed, evidence-linked, independently verified, conflicting and unknown states. Do not upgrade `SOURCE_STATED` to VERIFIED merely because an evidence ID is present.
4. Verify that referenced TIA evidence records exist in the exact Business and that authorized content integrity/read-back evidence supports the exact bytes/digest before using them as verified calculation provenance.
5. Preserve existing per-module fingerprints and immutable calculation/assessment history; provenance-only changes invalidate only the affected module and declared dependents.
6. No live website/provider retrieval, external data transfer, paid provider usage, or authoritative D03/production verifier is implied. If a required verification port is unavailable, remain UNVERIFIED/UNKNOWN and proceed with bounded partial analysis.
7. Production Foundation identity/permissions, authoritative D03/evidence storage and policy verification, EC-08 typed audit/witness, independent durability/restore/failover evidence and runtime activation remain blocking gates. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 84. Persisted Offer fact/evidence provenance — PR #2103 (MERGED)

- PR #2103 merged to `main` as `498ad93c158774d9c70d767b1d9e4dc32dc02c1c` from exact validated head `dbda9ebc64d9aba27cf7d3d3d61b19b8547c3e9e`.
- Added provider-neutral append-only `OfferFactEvidenceLinkRepository`, SQLite reference adapter and PostgreSQL adapter. Supports exact Business/Offer/version listing, deterministic ordering, duplicate link-ID rejection and caller-owned transactions.
- Added PostgreSQL component migration `tia.offer-fact-evidence-links`; RLS enablement is security migration v2, preserving the already accepted security migration v1 checksum. The new table is included in default-deny RLS inventory and the ordered TIA business migration plan.
- PostgreSQL TIA runtime composes the mapping repository on the exact same connection as Foundation, Offers and TIA Evidence.
- New Foundation-authorized application operations: record one mapping after exact current Offer + Business-scoped EvidenceItem readback; bind linked/review actor to authenticated principal; append Foundation audit; validate complete reviewed coverage for exact current Offer version.
- The composed PostgreSQL request-to-report journey persisted and read back ten material Offer fact mappings (price, currency, quantity bounds, Incoterm, delivery port, quote time, validity, payment terms and quality specification). A mismatched price snapshot is rejected before persistence.
- Exact-head CI on `dbda9ebc64d9aba27cf7d3d3d61b19b8547c3e9`: PostgreSQL Conformance run 51731762921 (783 passed, 1 warning); TIA Operational Acceptance run 51731763027; DB2-L Census run 51731762914; W1 D05 Census run 51731762905; Project Activity Ledger run 51731763033; Final Enterprise Batch run 51731762897.

### Explicit limits

- `MAPPING_REVIEWED` means the authenticated actor reviewed the association between one exact Offer field snapshot and a source EvidenceItem. It is not independent claim confirmation or a second-person review.
- TIA EvidenceItem remains source metadata/observation; this PR does not prove original source authenticity, evidence-byte digest/integrity, Foundation object-store read-back, D03 authoritative verification or live-source freshness.
- `validate_offer_evidence_coverage_as` validates exact current Offer version only. Historical mappings remain immutable and separately addressable by version.
- Commercial analysis still does not enforce exact mapping for every SOURCE_STATED `AnalysisInputProvenance` item. The explicit persistence/coverage operations are available, but the analysis transaction has not yet made those bindings a mandatory calculation gate.
- No external retrieval/transfer, paid provider, source refresh, production activation or deployment.

### Next integrated package — source-stated calculation input evidence binding

1. Extend exact-snapshot provenance validation to cover offer price/currency, selling price/currency, FX and all cost-component keys; current pure validation is strongest for cost components and FX.
2. Require every `SOURCE_STATED` input to read back each referenced TIA EvidenceItem in the exact Business scope. Preserve evidence source/claim metadata and reject missing, cross-scope or conflicting references.
3. For Offer facts, require the matching `MAPPING_REVIEWED` OfferFactEvidenceLink for the exact Offer ID/version/fact key/value snapshot and one of the provenance evidence IDs.
4. For non-Offer cost/FX inputs, add a typed immutable analysis-input-to-evidence mapping contract (input key, value/unit/currency snapshot, evidence ID, locator, actor/time and mapping state); do not overload OfferFactEvidenceLink.
5. Validate all source-stated bindings inside the same Foundation/TIA analysis unit of work before commit; any mismatch rolls back both analysis and Foundation audit. Assumptions remain explicitly ASSUMPTION and unknown inputs remain UNKNOWN.
6. Expose mapping/evidence state in immutable analysis snapshots and report projection. Evidence presence or mapping review must never become VERIFIED without an authoritative verifier/receipt.
7. No live provider retrieval, byte transfer, new paid services, or production identity/policy activation is implied. If an authoritative evidence verifier is unavailable, keep the claim SOURCE_STATED/UNVERIFIED and continue only within bounded partial-analysis rules.

W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING; DB2-L #1358, TIA Production #455 and Group shared engine #521 remain OPEN / GATED; PostgreSQL Agent Runtime remains NON_ACTIVATABLE.


## 85. Source-stated calculation input evidence binding — PR #2105 (MERGED)

- PR #2105 merged to `main` as `983faff3d96822f3aa7e937ab8d3b3eb104bc3eb` from exact validated head `5898fe208129fd75bd443e390f7cad599f567491`.
- Added immutable `AnalysisInputEvidenceLink` model, provider-neutral repository port, SQLite reference adapter and PostgreSQL adapter. Exact Business/Offer/version/input-key lookup; unique mapping identity per input/evidence/Offer version; duplicate and caller-transaction behavior covered.
- Added PostgreSQL component migration `tia.analysis-input-evidence-links` and default-deny RLS security migration v3. Existing security migration v1/v2 checksums remain unchanged.
- Added authenticated application and API operations to record Offer fact mappings and non-Offer calculation-input mappings. Linked/review actor and timestamps are bound by the authenticated application/server.
- Before calculation, each SOURCE_STATED input is resolved to exactly one MAPPING_REVIEWED mapping per source EvidenceItem. Offer price/currency/quoted-at/valid-until map to exact `OfferFactEvidenceLink`; non-Offer cost/FX/selling inputs map to exact `AnalysisInputEvidenceLink` with input key, kind, value, unit, currency, base currency, evidence ID and Offer version.
- Mapping IDs are bound into immutable `AnalysisInputProvenance.source_mapping_refs` before calculation; they participate in the calculation input fingerprint, survive commercial codec persistence/read-back, appear in the analysis API and UI, and are projected in report section 7C.
- The mapping is validated again inside the shared Foundation/TIA unit of work before commit. Missing, wrong-scope, wrong-version, unreviewed or mismatched mappings prevent calculation/audit commit.
- Legacy commercial records without `source_mapping_refs` remain readable with an empty tuple; no historical record is rewritten.
- Exact-head CI passed on `5898fe208129fd75bd443e390f7cad599f567491`: PostgreSQL Conformance run 51734292333; TIA Operational Acceptance run 51734292359; DB2-L Census run 51734292358; W1 D05 Census run 51734292323; Final Enterprise Batch run 51734292334; Project Activity Ledger run 51734292375; Owner Dashboard Web Build run 51734292419; Owner Dashboard Playwright E2E run 51734292338.

### Explicit limits

- `MAPPING_REVIEWED` records the authenticated actor's review of a field-to-source association. It is not independent claim confirmation or second-person review.
- This package does not prove original source authenticity, evidence-byte digest/integrity, Foundation object-store read-back, D03 authoritative verification, or external-source freshness.
- The analysis UI displays mapping references but does not yet provide a complete interactive mapping-capture/review form. API endpoints and typed client calls are available.
- SOURCE_STATED remains SOURCE_STATED; no transition to VERIFIED is inferred from an evidence ID or mapping review.
- No live source retrieval/refresh, external transfer, paid provider, production activation, deployment or release.

### Next integrated package — interactive evidence mapping and authoritative evidence verification

1. Add an interactive Offer fact and calculation-input evidence mapping panel to the analysis UI, using the new typed API endpoints and exact current Offer version.
2. Present source evidence metadata and locator, current value snapshot, mapping state, actor and review time; show conflicts and stale Offer versions explicitly. Do not allow silent overwrites; a corrected Offer version or new evidence ID is required where immutable mappings conflict.
3. Add exact read/list/coverage endpoints for persisted mapping history and mapping status so the UI can refresh and display immutable link identities.
4. Connect TIA EvidenceItem references to authoritative evidence bytes/content metadata where available; require exact scope, content digest, size and read-back receipt before any future independent verification state.
5. Integrate D03 typed evidence/claim verifier only when a concrete authoritative verifier and policy receipt are available. Until then, source claims remain SOURCE_STATED/UNVERIFIED.
6. Keep all analysis snapshots, mapping links and report versions immutable; mapping-only changes must invalidate only the affected input/module and declared dependents.
7. No live provider retrieval, data transfer, credential use, deployment or production activation is implied.

W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING; DB2-L #1358, TIA Production #455 and Group shared engine #521 remain OPEN / GATED; PostgreSQL Agent Runtime remains NON_ACTIVATABLE.


## 86. PostgreSQL-backed D03 evidence byte read-back hardening — PR #2108 (MERGED)

- PR #2108 merged to `main` as `d1200c74df268ebd1014ad8c31c318805a1cabaa` from exact validated head `9482103c429458d556db056b209ddc0c64318d29`.
- The PostgreSQL Foundation evidence read-back integration test now uses the existing filesystem-backed content store instead of an in-memory content adapter, while retaining the actual PostgreSQL Foundation metadata repository.
- The test closes and recreates the storage adapter/reader against the same temporary storage root and reads back the exact original bytes.
- Tampered bytes and missing bytes are rejected even when PostgreSQL metadata still records `INTEGRITY_VERIFIED`; exact Business-scope mismatch remains covered.
- Exact-head workflows passed: PostgreSQL Persistence Conformance run 51776637037; Final Enterprise Batch run 51776637052; DB2-L AST Census run 51776637015; Project Activity Ledger run 51776637014.
- This proves local filesystem adapter restart/read-back and fail-closed content integrity checks only. It does not prove multi-host durability, production object storage, encryption/key custody, retention/deletion, backup/restore/failover, independent witness durability, D03 authoritative policy verification or source authenticity.
- No production storage configuration, live retrieval/transfer, paid provider, credential change, deployment or release occurred.

### Next integrated execution

1. Compose one end-to-end TIA → Foundation → D03 evidence journey using the exact TIA evidence reference, Foundation PostgreSQL metadata, filesystem-backed content bytes, digest/size verification and D03 reader.
2. Exercise tampered/missing bytes, wrong Business scope, wrong evidence reference and stale/replaced metadata; reject all invalid cases without upgrading source claims to VERIFIED.
3. Preserve the boundary between local filesystem tests and production object storage, encryption, retention, independent backup/restore/failover and witness durability.
4. Keep production identity/policy, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine gates open; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 87. D03 byte-read receipt preservation and fail-closed identity guards — PRs #2110/#2111 (MERGED)

- PR #2110 merged as `f25587dde01c648e9dfe2c327655c1fa990aa433`; wrong evidence references and stale/replaced Foundation metadata digest are now explicit negative read-back tests.
- PR #2111 merged as `e69862c8dcff48c04d631eb1ce675ada9c496fde` from exact validated head `bb4ad514521c7049d5f113d4b7ab2b78a3e68abd`.
- Added `PostgreSQLAuthenticatedD03TaskProvenanceReader.read_evidence_readback_receipts()`. It preserves the exact immutable D03 byte-read receipts (evidence and versions, project/source, document reference, digest, size, storage verifier, verification reference, policy reference and transfer authorization reference). Existing boolean verification remains a compatibility wrapper.
- Receipt assembly rejects duplicate/incomplete sets, packet project/scope drift and receipt metadata that differs from the exact D03 evidence snapshot.
- Exact-head CI for #2111 passed: Project Activity Ledger push `51778702264`, PR `51778723965`, DB2-L Census `51778723972`, W1 D05 Census `51778724006`, Final Enterprise Batch `51778724032`. The D03/TIA research contract tests, authorized D03 read tests and D01-D09 one-shot suite all passed in the final batch.
- Scope remains an authorized byte-read receipt only, not source authenticity or independent witness durability. No live provider call, external transfer, production activation, deployment or release.

### Next major package — D03 receipt to calculation/report provenance

1. Add an explicit typed binding from TIA EvidenceItem to the exact D03 evidence ID/version and byte-read receipt; preserve document reference, digest, byte size, verifier, verification, policy and transfer references.
2. Require exact Business/project/source/source-version alignment and reject missing, duplicate, stale, cross-scope or mismatched receipts.
3. Bind receipt identities to existing immutable calculation-input mapping/provenance records and calculation fingerprints; receipt or mapping changes must invalidate only affected inputs/modules and declared dependents.
4. Prove one composed request → TIA evidence → Foundation PostgreSQL metadata/filesystem bytes → D03 receipt → reviewed input mapping → calculation → report journey, with tamper/missing/wrong-ref/wrong-scope/stale-version/value-conflict negative cases.
5. Preserve SOURCE_STATED vs VERIFIED semantics. A byte-read receipt proves object read-back integrity for its scope, not source-claim truth or legal approval. No live model/provider transfer is implied.
6. Production object storage, encryption/key custody, retention/deletion, independent backup/restore/failover and witness durability, production Foundation identity/policy, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine gates remain open; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 88. Exact TIA ↔ D03 byte-read receipt binding contract — PR #2113 (MERGED)

- PR #2113 merged as `2b59c338f0148547230f0a0846ae2b5be29c836c` from exact validated head `0b24237609a94b5187e492e96bb07546debc3980`.
- Added immutable `TIAEvidenceD03ReceiptBinding` and builder. The contract does not equate TIA and D03 evidence IDs; it requires exact source URL, Business scope, D03 evidence ID/version, current approved D03 source ID/version and typed byte-read receipt alignment.
- The binding preserves D03 evidence status and source-version label, source record version, project/source, document ref, digest, byte size, verifier, verification/policy/transfer references and verified time.
- Negative tests cover URL mismatch, cross-Business scope, evidence-version drift, digest drift, document-reference drift and stale approved-source version.
- Exact-head CI passed: Project Activity Ledger push `51779248249`, PR `51779261997`; DB2-L Census `51779262029`; W1 D05 Census `51779262004`; TIA Operational Acceptance `51779262146`; Final Enterprise Batch `51779262037`.
- The contract is pure and not yet persisted in AnalysisInputProvenance/report snapshots. It does not establish original source authenticity or legal truth, and does not duplicate D03 bytes. No live retrieval, external transfer, model call, production activation, deployment or release.

### Next major package — trusted binding persistence and calculation provenance

1. Add a trusted application boundary to construct/verify bindings from authenticated D03 read-back receipts; never trust caller-supplied receipt IDs or constructed snapshots.
2. Persist binding snapshots append-only, Business-scoped and linked to exact TIA EvidenceItem and D03 evidence/source versions.
3. Bind only matching SOURCE_STATED calculation inputs after exact OfferFactEvidenceLink / AnalysisInputEvidenceLink checks; do not attach receipt refs to assumptions or UNKNOWN inputs.
4. Persist binding references in AnalysisInputProvenance, include them in fingerprints and immutable codec snapshots, and expose the references in report section 7C.
5. Compose PostgreSQL acceptance across D03 receipt, binding, analysis calculation, audit and report. Prove rollback and fail-closed missing/duplicate/stale/cross-scope/digest/value mismatch.
6. Keep D03 authoritative for source/evidence policy and byte custody. Production object storage, encryption/key custody, retention/deletion, independent restore/failover/witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine gates remain open; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 89. PostgreSQL D03 receipt binding persistence and calculation provenance — PR #2115 (MERGED)

- PR #2115 merged as `3f7f58be23f7766e288d3e516aa9eb8a2617e0d3` from exact validated head `b86eb8c5d2d0d589fe3526efae1061a94ea6d897`.
- Added append-only `TIAEvidenceD03ReceiptBinding` storage with SQLite reference and PostgreSQL adapters, a new table migration and additive RLS migration v4. Existing security migration v1-v3 remain unchanged.
- PostgreSQL repository is composed on the exact caller-owned Foundation/TIA connection. It supports exact Business-scoped reads, immutable history and caller-owned transaction semantics.
- `AnalysisInputProvenance.d03_receipt_binding_refs` is persisted by the commercial-analysis codec, included in non-empty calculation fingerprints, exposed in API read output and report section 7C. Empty D03 refs preserve historical fingerprint bytes; legacy records default to empty.
- D03 refs require SOURCE_STATED, exact TIA source evidence IDs and reviewed calculation-input mapping refs. Assumption/UNKNOWN states cannot claim bindings. Authenticated analysis strips caller-supplied D03 refs; no trusted binding acquisition/write operation is implemented yet.
- Exact-head CI passed: Project Activity Ledger push `51781292830`, PR `51781298863`; TIA Operational Acceptance `51781298928`; PostgreSQL Persistence Conformance `51781298871`; Final Enterprise Batch `51781298868`; Web Build `51781298913`; Playwright E2E `51781298866`; DB2-L Census `51781298870`; W1 D05 Census `51781298874`.
- This is persistence/provenance representation and test acceptance only, not production deployment, production storage durability, live D03 read/transfer, source authenticity or external model authorization. D03 remains canonical for evidence metadata and bytes.

### Next major package — trusted receipt acquisition and composed analysis/report

1. Add a TIA-authenticated application operation that obtains current D03 evidence/source snapshots and typed byte-read receipts from the authorized D03 path; reject caller-created binding objects/IDs.
2. Require exact TIA evidence ↔ D03 evidence/version ↔ current approved source version ↔ receipt identity, including Business/project/source/document/digest/size/verifier/policy/transfer references.
3. Persist the binding append-only and Business-scoped with Foundation audit in the same TIA transaction; injected audit failure must roll back the binding.
4. Resolve persisted binding refs server-side for SOURCE_STATED inputs only after exact OfferFactEvidenceLink and AnalysisInputEvidenceLink/value validation. Revalidate current D03 freshness before attaching refs; preserve historical snapshots without silently reusing stale approvals.
5. Prove receipt/mapping changes invalidate only the affected calculation and declared dependents; expose exact refs in immutable calculation/report history.
6. Add one PostgreSQL composed journey with tampered/missing/duplicate/wrong-scope/wrong-version/stale-source/digest/size/value-mismatch and rollback tests.
7. Do not upgrade SOURCE_STATED to VERIFIED based on byte-read integrity. No source authenticity, legal truth, regulatory approval or external model permission is inferred. Production source verifier, storage/key custody/retention, independent restore/failover/witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine gates remain open; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 90. Trusted D03 receipt acquisition and commercial-analysis binding — PR #2117 (MERGED)

- PR #2117 merged as `2f0780630849eebc3c119711e6d97e6c2a2b45f8` from exact validated head `25fbe94f48304ad480bb5e28c4a393812bccfbda`.
- Added trusted `TIAEvidenceD03ReceiptBindingReadService`: it reads the exact TIA request/project link, active D03 project, complete paginated D03 evidence and approved-source snapshots, then obtains typed byte-read receipts through the existing D03 adapter. It requires exact Business, request/version, project-link/project version, source URL, unambiguous D03 evidence/version, current APPROVED source record and receipt metadata.
- The service re-reads active project, selected evidence metadata and approved-source versions after byte verification; any replacement/drift fails closed. Stale request-version project links are detected through new ordered `list_for_request()` support in SQLite and PostgreSQL repositories.
- Binding snapshots now preserve D03 project version and exact TIA request ID/version/project-link ID. PostgreSQL D03 binding migrations v2/v3 add the fields without rewriting prior migration checksums; legacy rows remain readable but cannot be used as current bindings without exact identities.
- The PostgreSQL TIA factory composes the reader from the existing D03 application service. If a request has D03 project-link history but no trusted byte-read adapter, SOURCE_STATED analysis fails closed.
- Authenticated analysis discards caller-supplied D03 refs, resolves bindings only from the trusted read service, persists append-only bindings and attaches refs only to SOURCE_STATED provenance after exact TIA evidence and reviewed input-mapping checks. Request/project-link identity is revalidated. Binding, commercial analysis and existing Foundation audit append share the caller-owned TIA/Foundation PostgreSQL transaction.
- D03 binding refs are included in calculation fingerprints and report section 7C. PostgreSQL composed acceptance verifies persistence, exact request/project-link identity, analysis provenance, report reference and idempotent repeat. Service adversarial tests cover ambiguous evidence, stale request link, active project drift, approved-source drift and tampered digest.
- Exact-head CI passed: Project Activity Ledger push `51785771007`, PR `51785776211`; DB2-L Census `51785776221`; TIA Operational Acceptance `51785776230`; D03 Contract Tests `51785776247`; W1 D05 Census `51785776294`; Final Enterprise Batch `51785776251`; PostgreSQL Persistence Conformance `51785776243`.
- Historical boundary at the exact #2117 head: the composed journey used a deterministic typed reader stub. PR #2119 superseded it with the concrete D03 `ResearchIntelligenceApplicationService` and adapters using synthetic authorization/policy/transfer/storage ports; PR #2130 moved the D03 repository to a separate PostgreSQL schema/connection. Production Foundation identity, D03 source-policy/transfer authorization and production object storage remain unproven.
- D03 remains canonical for evidence metadata and bytes. TIA stores immutable binding metadata/references only. The internal D03 read-back returns receipt metadata; no external model/provider call or external byte transfer occurred. Byte integrity does not establish source authenticity, legal truth or claim approval. SOURCE_STATED remains SOURCE_STATED, not VERIFIED. No permission/credential changes, deployment, production activation or release.
- W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next major package — concrete D03 service exercise and report snapshot detail

1. Exercise the actual D03 application-service/read-back adapter composition against a controlled synthetic D03 service with an explicitly authorized test source; no external provider call or byte transfer.
2. Add immutable report snapshot detail for referenced bindings: TIA/D03 evidence IDs/versions, request/project-link/project versions, approved-source version, document reference, digest, byte size, verifier and verification/policy/transfer refs. Do not copy evidence content or replace D03 as system of record.
3. Prove receipt changes invalidate only affected input/module fingerprints and declared dependents; preserve unrelated calculation reuse and historical report snapshots.
4. Add PostgreSQL audit-append failure injection proving new binding and analysis roll back together in the caller-owned UoW.
5. Keep production source-policy verifier, object storage/key custody/retention/deletion, independent restore/failover/witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine gates open pending their existing evidence and Owner decisions.


## 91. Concrete D03 receipt path, report detail and atomic rollback — PR #2119 (MERGED)

- PR #2119 merged as `e4784654d6960b417cb5f881285b72b791a05661` from exact validated head `1653260d9394191f4b46d703d788b61bb839bac5`.
- Replaced the PostgreSQL journey's fake binding reader with the factory-composed D03 application-service adapter, typed evidence read-back adapter and trusted TIA receipt-binding reader. The journey uses an actual `ResearchIntelligenceApplicationService` backed by a controlled synthetic D03 repository.
- The D03 fixture follows real record lifecycle rules: approved source v3; project DRAFT v1 → ACTIVE v2; evidence CAPTURED v1 → VERIFIED v2. The test-only byte reader returns deterministic bytes and the D03 service checks SHA-256, exact scope/source/project/evidence versions and typed receipt fields.
- The test uses explicit synthetic D03 permission, source-policy and model-processing authorization ports. D03 authorized read, approved-source and byte-read audit events are exercised. Production Foundation identity, source-policy authorizer, live transfer permission and production object storage remain unproven.
- PostgreSQL composition injects the append-only D03 binding repository into `TIAReportService`. Report section 7C now resolves persisted bindings and renders the exact TIA/D03 evidence identity, versions/status, request/project-link/project identity, approved-source version, document ref, digest, byte size, verifier and verification/policy/transfer refs, purpose/destination and verified time. Missing, cross-scope or evidence-mismatched binding refs fail closed. No evidence bytes are copied.
- Audit fault injection rejects Foundation `tia.analysis.run` append after binding and analysis writes. The same PostgreSQL UoW rolls back both records; the same operation then succeeds on retry. D03's read-only audit remains a separate D03 record stream.
- Exact-head CI all passed: Project Activity Ledger push `51789145628`, PR `51789150890`; DB2-L `51789150888`; W1 D05 `51789150893`; TIA Operational Acceptance `51789150897`; PostgreSQL Persistence Conformance `51789150901`; Final Enterprise Batch `51789150960`.
- No live HTTP, external byte transfer, model/provider call, paid usage, credentials/permission changes, deployment or production activation. The synthetic transfer authorization is not production permission. Integrity does not prove source authenticity or legal truth; SOURCE_STATED is not VERIFIED.
- W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next package — receipt-sensitive invalidation and immutable history

1. Mutate only one exact D03 evidence/source/project/receipt version for one mapped SOURCE_STATED input; prove binding identity and that input fingerprint change while unrelated inputs remain stable/reusable.
2. Prove only the affected calculation and declared dependents invalidate (PROFITABILITY depends on LANDED_COST); do not recalculate unrelated modules.
3. Preserve previous immutable analysis and report snapshots. A newly generated report reflects the new binding while prior reports retain the old snapshot.
4. Add PostgreSQL adversarial cases for stale/replaced receipt, evidence/source/project version drift, stale project link, missing/duplicate binding and cross-Business binding.
5. Production D03 authorizer, Foundation identity/permission activation, object storage/key custody/retention, restore/failover/independent witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine remain gated.


## 92. Receipt-sensitive calculation invalidation and immutable report history — PR #2121 (MERGED)

- PR #2121 merged as `a25b3ce77b5073964a792d87b615cf8591b223cb` from exact validated head `af2befad725e83ba26228d8b8f27895b38530cc0`.
- The PostgreSQL D03/TIA journey advances only the APPROVED D03 source-record version v3 → v4. D03 evidence content/version (v2), bytes/digest/document ref, active project, request, immutable project link, mapping and numeric values are unchanged.
- New typed receipt identity creates a new append-only TIA binding. Both commercial Landed Cost and Profitability calculation fingerprints change and both calculators recalculate; the prior binding and analysis remain persisted.
- Added the exact calculator input fingerprint to operational module fingerprinting. Only `LANDED_COST` and declared dependent `PROFITABILITY` invalidate on this receipt change; `SHIPPING_FEASIBILITY` remains reusable. Readiness fields stay stable where readiness inputs did not change, while calculator refs/fingerprints refresh.
- Calculator-state attachment now occurs after readiness carry-forward, avoiding stale calculation references on otherwise reusable readiness results.
- New report section 7C contains the v4 source/binding detail; the prior report remains unchanged with its v3 binding. Analysis and binding history retain both snapshots.
- Exact-head CI all passed: Project Activity Ledger push `51791245838`, PR `51791251412`; W1 D05 `51791251376`; DB2-L `51791251492`; TIA Operational Acceptance `51791251399`; PostgreSQL Persistence Conformance `51791251382`; Final Enterprise Batch `51791251385`.
- All source and authorization changes are controlled synthetic fixtures. No live retrieval, external byte transfer, model/provider invocation, credential/permission change, deployment or production activation. Production D03 authorizer remains unproven.
- W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next package — PostgreSQL adversarial binding acceptance

1. Test missing, duplicate, cross-Business, stale request/project-link and stale D03 project/source/evidence/receipt binding cases through authenticated TIA application boundary.
2. Inject D03 read-back TOCTOU changes between initial snapshot and post-read verification; prove no TIA binding, analysis or report is committed.
3. Prove exact current receipt retries are idempotent; replaced receipts create new append-only bindings and do not rewrite history.
4. Keep D03 read-back audit separate from TIA/Foundation UoW; retain existing proof that binding + analysis + Foundation audit roll back atomically on audit failure.
5. Production D03 authorizer, Foundation identity/permission activation, object storage/key custody/retention, restore/failover/independent witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine remain gated.


## 93. D03 read-back TOCTOU rejection and stable retry — PR #2123 (MERGED)

- PR #2123 merged as `06c2e202338fe7bc4e06f35cb12e219dbd6b5ef9` from exact validated head `9a22f211e956602695d30dbe2504227c102012ec`.
- In the PostgreSQL TIA journey, a controlled document reader advances the current APPROVED D03 source from v4 to v5 during byte read-back. The typed receipt reflects the pre-read v4 snapshot; TIA's mandatory post-read approved-source re-read sees v5 and rejects the binding with `TIAEvidenceD03ReceiptBindingReadError`.
- No new TIA binding, commercial analysis or report is persisted for the rejected attempt. The Foundation authorization attempt is still durably audited; D03's read-back/authorization audit remains separate. This is correct fail-closed behavior, not a no-audit claim.
- Stable retry at source v5 succeeds with a new append-only binding/analysis/report. The earlier v3/v4 bindings, analyses and reports remain immutable and readable; the new transfer/policy refs bind to v5.
- Exact-head CI passed: Project Activity Ledger push `51792564152`, PR `51792568199`; DB2-L `51792568205`; PostgreSQL Conformance `51792568192`; Final Enterprise Batch `51792568204`.
- Synthetic D03 data and in-memory document bytes only. No live retrieval, external byte transfer, model/provider call, credentials/permissions, deployment or production activation. Production Foundation identity and D03 authorizer remain unproven.
- W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next package — binding repository and scope adversarial acceptance

1. Conflicting duplicate binding ID must fail; exact same-snapshot retry remains idempotent.
2. Missing persisted binding must fail report generation closed without creating a report.
3. Cross-Business bindings must not resolve or attach through authenticated TIA analysis/report paths.
4. Extend read-back TOCTOU injection to active project-version and evidence-version replacement (approved-source version drift already proven).
5. Prove stale request/project-link mismatch and receipt replacement preserve prior immutable history.
6. Keep production D03 authorizer, Foundation identity/permission activation, object storage/key custody/retention, restore/failover/independent witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine gated.


## 94. D03 evidence/project TOCTOU and binding-scope adversarial acceptance — PR #2125 (MERGED)

- PR #2125 merged as `a1400b82657e4802483ff50cc130d32c3ed46381` from exact validated head `962d3104d37acef521ceb99fb4ce1cbad886a3c4`.
- PostgreSQL acceptance now injects evidence v2→v3 replacement during byte read-back. The post-read metadata re-read rejects the receipt; no binding, analysis or report is committed. A stable v3 retry creates a new immutable binding/report and retains prior history.
- Project v2→v3 replacement during byte read-back is also rejected by the post-read active-project re-read. No binding/analysis/report is committed. The immutable TIA project link still points to v2; the v3 project requires a fresh exact request-version/project-link before later use.
- Report generation fails closed for missing persisted binding and cross-Business binding snapshots, with no report append. Conflicting duplicate binding ID cannot overwrite the existing immutable record.
- Exact-head CI all passed: Project Activity Ledger push `51793428945`, PR `51793434439`; DB2-L `51793434357`; PostgreSQL Conformance `51793434354`; Final Enterprise Batch `51793434402`.
- Synthetic D03 repository and in-memory bytes only. No live retrieval, external byte transfer, provider/model call, credential/permission change, deployment or production activation.
- W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next package — exact project-link renewal and final binding contract

1. Establish a new immutable TIA request version/project link for the current D03 project after project replacement; retain prior request/link/report history.
2. Prove authenticated exact same-receipt retry reuses the existing binding snapshot without duplicate rows; conflicting same-ID snapshots remain rejected.
3. Prove stale request-version/project-link rejection occurs before TIA binding persistence.
4. Consolidate positive, negative, TOCTOU, rollback, selective invalidation and report history into one-shot PostgreSQL conformance.
5. Production D03 authorizer, Foundation identity/permission activation, object storage/key custody/retention, restore/failover/independent witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine remain gated.


## 95. Exact TIA request/project-link renewal and same-receipt retry — PR #2127 (MERGED)

- PR #2127 merged as `cc4b73482d50d9da9eabd151da587bbbf0d45153` from exact validated head `f07ba02f7db1c78fb19b877ecf470754561820d9`.
- After D03 project v2→v3 replacement, old TIA request/project link remains v2 and fails closed. The same request is transitioned IN_DISCOVERY → ON_HOLD → IN_DISCOVERY to advance its immutable version; a new exact link binds that version to active D03 project v3.
- New binding/report records exact request version, `TIA-D03-LINK-PG-002`, project v3, evidence v3 and approved source v5. Both old and new project-link versions remain in history.
- Exact same-receipt retry resolves to the same binding ID and adds no duplicate binding row. Conflicting same-ID snapshots remain rejected by PR #2125.
- Exact-head CI passed: Project Activity Ledger push `51794045652`, PR `51794068344`; DB2-L `51794068517`; PostgreSQL Conformance `51794068462`; Final Enterprise Batch `51794068399`.
- Synthetic fixtures only. No live retrieval, external byte transfer, provider/model invocation, credential/permission changes, deployment or production activation.
- W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next package — integrated binding contract closure and Owner gate preparation

1. Consolidate all D03 binding positive/negative, duplicate/missing/cross-Business, TOCTOU, request-link renewal, exact retry, rollback, selective invalidation and immutable report history into the existing one-shot PostgreSQL acceptance workflow.
2. Produce one evidence-index/traceability matrix linking assertions to CI runs, persisted TIA bindings, D03 receipts, analysis fingerprints, report snapshots and audit events without copying evidence bytes.
3. List production-only Owner decisions explicitly: Foundation identity/permission activation; production D03 source-policy authorizer; production object storage/key custody/retention; independent restore/failover/witness; external transfer/provider activation; production release gates.
4. No production activation or gate closure until Owner decisions and supporting evidence are satisfied.


## 96. Consolidated TIA↔D03 receipt binding acceptance matrix

- Added `docs/implementation/TIA_D03_RECEIPT_BINDING_ACCEPTANCE_MATRIX_2026-12-25.md`, mapping PRs #2117–#2128 to concrete assertions, implementation/test artifacts and exact-head CI runs.
- Matrix includes trusted read-back, immutable Business/request/project/source/evidence binding, actual D03 service exercise, audit rollback, report 7C, selective calculator invalidation, source/evidence/project TOCTOU, missing/cross-Business report rejection, duplicate identity, request-link renewal and same-receipt retry.
- It separates synthetic test adapters from production identity, source-policy, storage/key custody, durability/recovery, external transfer/provider and deployment/release decisions.
- Matrix is evidence indexing only; it does not close W0/W1, DB2-L #1358, TIA Production #455 or Group shared-engine #521. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 97. Production authority gap confirmation and Owner decision packet

- Added `docs/implementation/TIA_D03_PRODUCTION_AUTHORITY_GAP_AND_OWNER_DECISION_PACKET_2026-12-25.md`. It records the protocol-only state of D03 source-policy and model-processing authorizers, exact production decisions and required evidence.
- Decisions cover Foundation identity/scope, source-policy evidence and freshness, model/provider transfer permission, object storage/key custody/retention, independent durability/recovery, provider credentials/spend and deployment/release.
- The packet preserves the separation between source read authorization and external model/provider transfer authorization. No live transfer, model/provider call, paid usage, credential/permission change or deployment is authorized.
- Production gates remain open; safe synthetic/provider-neutral work may continue.


## 98. D03 PostgreSQL repository and stale request-link acceptance — PR #2130 (MERGED)

- PR #2130 merged as `1b144ad1642a60c1bd7a9c78c0141d5181650336` from exact validated head `3ba9f468a8a30507eabded268e37e925592054d2`.
- The integrated journey uses the concrete D03 `PostgreSQLResearchRepository` on a separate disposable schema/connection with migration v1 applied and verified. TIA/Foundation still share their own PostgreSQL connection/UoW; D03 is not part of that atomic transaction.
- A new TIA request version without a matching exact project link fails before D03 reads; D03 audit count and TIA binding/analysis/report histories remain unchanged. The renewed exact link to current D03 project v3 then succeeds.
- Same-receipt retry preserves the same binding ID and full binding history; report snapshots from before renewal remain unchanged.
- Exact-head CI: Project Activity Ledger push `51794593234`, PR `51794615703`; PostgreSQL Persistence Conformance `51794615690`; Final Enterprise Batch `51794615658`; DB2-L AST Census `51794615677`. D03 contract/read and one-shot enterprise acceptance steps passed within Final Enterprise Batch. Separate TIA Operational Acceptance and W1 D05 census were not triggered.
- Synthetic D03 source/policy/transfer/identity fixtures and in-memory bytes only. No live retrieval, external transfer, provider/model call, credential/permission change, deployment or production activation.
- The consolidated matrix now records PR #2130 and D03 PostgreSQL RLS runtime policy as an open blocker; the #2133 Owner packet records the production source-policy/model-transfer authority gaps.
- W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 OPEN; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next execution

- Use the consolidated acceptance matrix and production-authority packet as the single index for TIA/Group gate evidence.
- Design the production D03 PostgreSQL role/RLS policy boundary without enabling broad access; default-deny remains until exact authorized roles/policies exist.
- Prepare Owner decisions/evidence for production Foundation identity/permissions, D03 source-policy and model-transfer authorizers, object storage/key custody/retention, independent restore/failover/witness, EC-08, external provider/transfer and production release.


## 99. D03 PostgreSQL non-owner RLS default-deny proof — PR #2136 (MERGED)

- PR #2136 merged as `5ac5576b29c041678ff0a10f9d1e0c146157da56` from exact validated head `533f118e01fd87c38bdd067d3ae0e6974d90ebea`.
- A disposable non-owner role with ordinary SELECT/INSERT privileges is tested against the RLS-enabled D03 research table. With no policies, SELECT returns zero rows and INSERT fails. The test cleans up the role/grants.
- Exact-head CI passed: PostgreSQL Conformance `51795706769`; Final Enterprise Batch `51795706789`; DB2-L AST Census `51795706900`; Project Activity Ledger push/PR `51795657259` / `51795706738`.
- This proves default deny only; no production tenant policy or role is configured or activated. The acceptance matrix and production authority packet now record the proof and Owner RLS decision.
- W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 OPEN; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next execution

- Prepare a provider-neutral D03 PostgreSQL runtime role/RLS policy design with exact Group/Company/Business scope, read/write actions, revocation and migration rollback constraints; keep it documentation/test-fixture only.
- Do not enable production roles or policies before Owner approval and exact same-scope/cross-scope tests.
- Continue provider-neutral source-policy and model-transfer contract work without live retrieval or external transfer.


## 100. D03 PostgreSQL runtime RLS policy design — documentation package

- PR #2137 merged as `7d3fcf63219e95b3e07b688951103c8adb8390b0` from exact validated head `35b66cd3eba378b87c2fd5644830bb1700827592`.
- Added `TIA_D03_POSTGRES_RLS_RUNTIME_POLICY_DESIGN_2026-12-25.md` with role separation, exact table/action/scope matrix, update `USING/WITH CHECK` requirements, deny-by-default semantics, revocation, migration/rollback and adversarial tests.
- The design treats custom GUC values as untrusted unless bound by an independent trusted mechanism. It leaves three context patterns for Owner selection: per-scope database identity, signed Foundation context, or trusted connection broker.
- No production roles/policies/grants/credentials were created or changed. Default deny remains the only proven production-safe state; no tenant policy is configured.
- Documentation CI passed: Project Activity Ledger push/PR `51795998339` / `51796010952`; Final Enterprise Batch `51796011050`.
- W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 OPEN; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Owner decisions before any RLS implementation

- Select the trusted scope-context mechanism.
- Define exact Group/Company/Business/project scope semantics; NULL is never wildcard.
- Approve runtime role topology, allowed operations, revocation/expiry and connection-pool reset.
- Approve versioned migration and rollback plan.
- Keep production RLS policies disabled until same-scope and cross-scope acceptance tests pass.


## 101. Exact D03 model-processing transfer snapshot binding — PR #2139 (MERGED)

- PR #2139 merged as `c6b7f59299a2b6afde735748442e4839f7c48c4f` from exact head `fa515cbc52f47ec2fc961de0e09b0dd998afe5e2`.
- The typed transfer authorization now binds source ID/version/scope, project ID/version, ordered evidence IDs/versions/SHA-256 digests, purpose, destination, policy receipt and expiry.
- Each evidence byte read rechecks that its exact project/evidence version/digest is covered by the same typed authorization. Wrong project/evidence/version/hash decisions fail before storage read and transfer-authorized audit.
- Exact-head CI passed: D03 Contract `51797600357`; PostgreSQL Conformance `51797600356`; Final Enterprise Batch `51797600379`; DB2-L `51797600406`; W1 D05 `51797600344`; Project Activity Ledger push/PR `51797595226` / `51797600375`.
- Production SourcePolicyVerifier and ModelProcessingSourceAuthorizer remain unimplemented; synthetic tests only, no external transfer/provider invocation or production activation.
- W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 OPEN; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next execution

- Add an append-only D03 model-transfer approval/attestation record and verifier against this exact snapshot contract, but only as a test-only/provider-neutral implementation until Owner selects the trusted identity/approval authority.
- Add expiry, revocation and evidence-version replacement tests.
- Do not enable production source-policy or model-transfer authorizers, external provider transfer or credentials without Owner authorization.


## 95. Exact D03 project-link renewal and same-receipt retry — PR #2127 (MERGED)

- PR #2127 merged as `cc4b73482d50d9da9eabd151da587bbbf0d45153` from exact validated head `f07ba02f7db1c78fb19b877ecf470754561820d9`.
- After D03 project v2→v3 replacement, the original TIA request/project link remains immutable at v2. The test advances the request through `ON_HOLD`→`IN_DISCOVERY`, creates a new immutable request version, then creates a new exact project link to D03 project v3.
- The persisted TIA binding and report section 7C record the renewed request version, new link ID, D03 project v3, evidence v3 and approved source v5.
- An exact same-receipt retry reuses the existing binding ID and does not add a duplicate row; persisted report read-back is unchanged.
- Exact-head CI: Project Activity Ledger push `51794045652`, PR `51794068344` (later PR event `51794271757`); DB2-L `51794068517`; PostgreSQL Conformance `51794068462`; Final Enterprise Batch `51794068399`. All completed successfully.
- Synthetic D03 data and in-memory bytes only. No live retrieval, external transfer, provider/model call, credentials/permissions, deployment or production activation.
- W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next package — consolidated TIA↔D03 provenance acceptance

1. One named acceptance journey across Foundation-authenticated context → D03 exact byte receipt → TIA immutable binding → calculation fingerprint/provenance → report 7C/history → exact retry.
2. Explicit stale request-version/project-link rejection before binding persistence, with no binding/analysis/report append.
3. Same-receipt idempotency and conflicting same-ID snapshot rejection in the same journey.
4. Preserve source/evidence/project TOCTOU races and stable recovery, with Foundation authorization and D03 read-back audits kept distinct.
5. Batch all compatible PostgreSQL, SQLite, DB2-L, W1 D05, TIA Operational Acceptance and Final Enterprise Batch gates.
6. Production D03 authorizer, Foundation identity/permission activation, object storage/key custody/retention, restore/failover/independent witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine remain gated.


## 96. Current-main reconciliation — consolidated TIA↔D03 acceptance and production authority boundary (2026-12-25)

This section supersedes the overlapping "Next package" checklist in §95; the consolidated consumer-side acceptance is already merged.

- PR #2130 merged `1b144ad1642a60c1bd7a9c78c0141d5181650336` (head `3ba9f468a8a30507eabded268e37e925592054d2`). Separate disposable D03 PostgreSQL schema/connection; stale request-version/project-link rejection before D03 read; no D03 audit or TIA binding/analysis/report append on rejection; exact link renewal, same-receipt retry and immutable report history. Exact CI: PostgreSQL `51794615690`, Final Batch `51794615658`, DB2-L `51794615677`, Ledger push/PR `51794593234` / `51794615703`.
- PR #2136 merged `5ac5576b29c041678ff0a10f9d1e0c146157da56`: non-owner PostgreSQL role with ordinary SELECT/INSERT grants remains default-denied by D03 RLS when no policies exist. This is not production tenant-policy acceptance. Exact CI: PostgreSQL `51795706769`, Final Batch `51795706789`, DB2-L `51795706900`.
- PR #2139 merged `c6b7f59299a2b6afde735748442e4839f7c48c4f`: typed model-processing transfer authorization binds exact source/version/scope, project/version, evidence IDs/versions/digests, purpose, destination, policy receipt and validity; project/evidence snapshots are rechecked before each read. Synthetic authorizer only. Exact CI: D03 Contract `51797600357`, PostgreSQL `51797600356`, Final Batch `51797600379`, DB2-L `51797600406`, W1 D05 `51797600344`.
- PRs #2140/#2141 record the exact transfer snapshot contract and project-link renewal closeout. See `TIA_D03_RECEIPT_BINDING_ACCEPTANCE_MATRIX_2026-12-25.md` for the full traceability index and `TIA_D03_PRODUCTION_AUTHORITY_GAP_AND_OWNER_DECISION_PACKET_2026-12-25.md` for Owner decisions.

### Current boundary and next execution

- Consumer-side TIA↔D03 binding, immutable persistence, calculator/report provenance, TOCTOU rejection/recovery, stale-link rejection, exact project-link renewal, idempotent retry, conflicting duplicate rejection and report scope guards are covered by merged synthetic PostgreSQL acceptance.
- D03 remains canonical owner of evidence metadata, policy and bytes. No source authenticity or legal truth is inferred from byte integrity.
- Production Foundation identity/scope, concrete D03 source-policy and model-transfer authorizers, RLS trusted-context/tenant policy, object storage/key custody/retention, independent restore/failover/witness, provider/spend and deployment remain Owner-gated.
- Continue only bounded provider-neutral/synthetic work and disposable migration rehearsals. Do not repeat the consolidated acceptance package or activate production roles/policies, live retrieval, external transfer, provider usage, credentials or deployment without explicit Owner authorization.
- The next production-boundary input is an explicit Owner decision on the authoritative Foundation scope-context pattern and Group/Company/Business/project isolation level. The current provider-neutral RLS design deliberately leaves both unresolved; a caller-set custom GUC is not sufficient.
- PR #2074 was closed as superseded: its test-only patch is covered by the stronger current-main authenticated PostgreSQL assessment/report journey with no-op retry, three immutable versions, selective module invalidation, historical reports, current open items, Business isolation and actual Foundation PostgreSQL session/audit composition. Historical exact-head CI had passed.


## 97. D03 transfer authorization point-of-use expiry — PR #2143 (MERGED)

- PR #2143 merged as `96647478c42cfcb95a8bd46c3ccc74a209feb5a7` from exact validated head `3e5a4af7c168eaf82d146c82fd0130970e82c4f7`.
- Transfer authorization and the exact source-policy receipt must both remain valid at the current UTC time. The batch reader rechecks both immediately before and after each byte read; expiry during the batch stops before the next object and prevents an expired read-back receipt/audit.
- Controlled-clock tests cover transfer-authorization expiry and source-policy receipt expiry between the first and second object reads. Only the first object is read; no evidence read-back verified event is emitted after expiry.
- Exact-head CI all passed: D03 Contract `51816268738`; PostgreSQL `51816268729`; Final Batch `51816268708`; DB2-L `51816268687`; W1 D05 `51816268829`; Project Activity Ledger `51816268681`.
- Synthetic authorizers/receipts and in-memory bytes only. No live retrieval, external transfer, provider/model call, credential/permission change, deployment or production activation.
- PR #2142 merged as `f1e65a16827f6d88d2aa493cb8d3693ca5ea1fc0` and reconciles the earlier checklist against current-main PRs #2130/#2136/#2139.
- Production Foundation identity/scope, D03 source-policy and model-transfer authorizers, RLS tenant policy, object storage/key custody/retention, independent recovery/witness, provider/spend and deployment remain Owner-gated. W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next boundary

Consumer-side D03 receipt-binding and synthetic transfer-authorization conformance are complete for the currently selected contracts. Continue only provider-neutral tests, migration rehearsal and runbook preparation. Production activation requires explicit Owner decisions in the 2026-12-25 authority packet; CI success does not authorize live source reads, external byte transfer, provider usage, production roles/policies or deployment.


## 102. D03 immutable model-processing transfer attestation — PR #2145 (MERGED)

- PR #2145 merged to `main` as `6c8c55fcceed837925ca4dda0ebf131cfef32cd5` from exact validated head `2ff4b86248176f0172629aaf54d0fdc7b2c358ec`.
- Exact-head CI passed all six workflows: TIA PostgreSQL Persistence Conformance run `51833346836`; Final Enterprise Batch Acceptance run `51833346838`; W1 D05 AST Census run `51833346875`; D03 Research Integration Contract Tests run `51833347016`; DB2-L AST Census run `51833346825`; Project Activity Ledger run `51833346890`.
- Added immutable version-1 `ModelProcessingTransferAttestation`, bound to exact authorization ref/authorizer, source ID/version/scope, project ID/version, ordered evidence IDs/versions/SHA-256 digests, purpose, destination class, ALLOW disposition, policy verification ref, issue/expiry times, attesting principal/employee refs and correlation ID.
- Added a pure verifier against the exact typed authorization and current policy receipt. Persisted via existing D03 research-record repositories in SQLite and PostgreSQL; no parallel store or schema migration. Repository save/update rejects attestation mutation.
- Exact retry with stable authorization/correlation identity preserves the first immutable timestamp and accepts only an otherwise exact decision/actor snapshot; conflicting snapshots fail closed.
- Boundary: this records a typed decision snapshot only. It is not a cryptographic signature, independent witness, Owner approval, production authorizer, or permission to transfer bytes. Audit sink and attestation persistence remain distinct commit boundaries; no cross-store atomicity is claimed. Synthetic policy/identity adapters only; no live transfer, provider/model invocation, paid usage, credentials, permission changes, deployment or production activation.
- PR #2096 documentation closeout is confirmed merged as `bf9c54f05f3e0e3dbaeb76ae599fddfe39cdd023`.
- Production Foundation identity/scope, concrete D03 source-policy and model-transfer authorizers, trusted-context RLS policy, object storage/key custody/retention, independent restore/failover/witness, provider/spend and deployment remain Owner-gated. W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 OPEN; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next execution

1. Extend D03 attestation lifecycle conformance with explicit expiry, revocation/current-policy change, source/project/evidence replacement, exact retry and conflicting duplicate cases; preserve append-only history.
2. Add a single composed PostgreSQL acceptance journey that proves the attestation read-back and its relationship to the exact D03 byte-read receipt and TIA binding without conflating their authorities or transaction boundaries.
3. Keep production authorizer, identity, object storage/key custody/retention, independent witness/recovery, external transfer/provider activation and release as explicit Owner gates. Do not activate them based on synthetic CI.


## 103. D03 transfer-attestation lifecycle conformance — PR #2147 (MERGED)

- PR #2147 merged to `main` as `15d858c10646dbf9a27ef132a3232fbd417bc31e` from exact validated head `ec74a4b90bc17b3e53fd8dcf6ece0aa2e69f60a4`.
- All six exact-head workflows passed: D03 Research Integration Contract Tests run `51833856069`; Project Activity Ledger `51833856042`; DB2-L AST Census `51833856035`; W1 D05 AST Audit Producer Census `51833856047`; Final Enterprise Batch Acceptance `51833856026`; PostgreSQL Persistence Conformance `51833856030`.
- The pure attestation verifier now checks that `attested_at` falls within the exact authorization issuance/expiry window and is not later than the verification's current time. Malformed timestamps fail closed.
- Batched D03 lifecycle tests reject authorizer/source/source-version/scope/project/project-version/evidence-ID/evidence-version/evidence-digest/purpose/destination/policy-reference snapshot drift; a revoked/unknown policy receipt; expired authorization; and attestation timestamps before issuance or after verification time.
- This strengthens verification of an immutable historical decision snapshot. It does not add a revocation registry, current production policy lookup, cryptographic signature, independent witness, Owner approval, or production transfer authorization. Synthetic fixtures remain the only exercised identity/policy authority.
- PostgreSQL conformance, D03 contracts, enterprise batch and both AST censuses plus ledger passed on the exact PR head. This is conformance evidence, not production readiness.

### Next execution

1. Build one composed PostgreSQL acceptance journey connecting the exact TIA payload/evidence binding, D03 source/project/evidence versions, Foundation evidence byte-read receipt, authorization, persisted immutable attestation and exact read-back. Assert each identity/version/hash/scope boundary independently and avoid claiming cross-store atomicity.
2. Add changed-byte/content-hash and read-receipt mismatch negative cases, including missing/duplicate/stale receipt and exact same-identity retry versus conflicting retry.
3. Keep production identity and policy authorities, object storage/key custody/retention, independent witness/restore/failover, external byte transfer/provider activation and deployment as Owner-gated work. W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 OPEN; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 104. Composed PostgreSQL D03 attestation and byte-read receipt journey — PR #2149 (MERGED)

- PR #2149 merged to `main` as `c1f0e692922d2c39574098ecb4dea6f2dcb896e3` from exact validated head `7ae816678cde92d90610f96744df74f637a93620`.
- Exact-head CI passed all six required workflows: PostgreSQL Persistence Conformance `51834853663`; Final Enterprise Batch Acceptance `51834853617`; W1 D05 AST Audit Producer Census `51834853644`; D03 Research Integration Contract Tests `51834853670`; DB2-L AST Census `51834853643`; Project Activity Ledger `51834853630`.
- Extended the composed authenticated TIA → D03 → Foundation PostgreSQL journey to perform the exact Foundation byte read, persist/read back the immutable D03 transfer attestation, and verify the receipt against the attestation's evidence ID/version/hash, source ID/version, project, exact Group/Company/Business scope, authorization and policy references, purpose, destination and UTC validity window.
- The journey repeats the same correlation identity and proves the immutable attestation collection is unchanged. Receipt mismatch cases reject evidence/source versions, project, scope, content hash, authorization/policy refs, purpose, destination and timestamps before issue, after expiry or in the future.
- The initial PostgreSQL run exposed a test assertion that incorrectly assumed the scope contained no prior attestations. The test now selects the single attestation by its exact correlation ID and compares the full scope collection before/after retry. The corrected exact-head run passed; 796 PostgreSQL tests passed in the original run before the single assertion correction.
- Boundary: this is composed conformance using synthetic identity/policy adapters and a filesystem-backed local content store. It does not establish production object storage, independent failure domains, key custody/retention, a production authorizer, independent witness, cross-store atomicity, live provider/model calls, outbound byte transfer, paid usage, credentials, permission widening, deployment or release.
- Production Foundation identity/scope, concrete D03 source-policy and model-transfer authorizers, trusted-context RLS policy, production evidence storage/key custody/retention, independent restore/failover/witness, provider/spend and deployment remain Owner-gated. W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 OPEN; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.

### Next execution

1. Continue with provider-neutral recovery and independent-failure-domain evidence gaps only; keep local filesystem conformance separate from production durability claims.
2. Prepare bounded acceptance contracts for production evidence storage/key custody/retention and independent witness/read-back without activating providers, credentials or live transfers.
3. Keep all production policy, identity, role/RLS, key custody, provider/spend, deployment and release decisions explicit Owner gates. CI success is not production readiness.


## 105. EC-08 epoch-transition CAS concurrency conformance — PR #2151 (MERGED)

- PR #2151 merged to `main` as `160685d5556b3d36e6a3c1df24af58885ae6a580` from exact validated head `1a3f6d02ac5cfcc5554f1e8398e2d90b882c29e7`.
- Added deterministic concurrent distinct epoch-transition CAS coverage against the in-memory reference: two transitions race from the same exact prior checkpoint; exactly one commits, the other returns typed CONFLICT, and the stored head equals the winning target.
- Added stable transition-ID conflict coverage: replaying the same transition identity with altered immutable transition content is rejected and leaves the committed head unchanged.
- All four exact-head workflows passed: TIA Agent Runtime `51835278971`; Final Enterprise Batch Acceptance `51835278983`; TIA DB2-L AST Census `51835278990`; Project Activity Ledger `51835278969`.
- Boundary: this closes two additional synthetic reference-model cases for CP-11 and conflicting same-identity retry. It does not establish multi-process/provider concurrency, durable storage, independent anchor, split-brain safety, production key custody, backup/restore/failover, CP-24, or operational acceptance. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 OPEN.

### Next execution

1. Continue only provider-neutral conformance and evidence preparation. Distinguish synthetic CAS concurrency from real provider multi-process and failover guarantees.
2. Keep CP-21 explicitly unmodeled while the checkpoint port has no transaction API; do not invent transaction ownership semantics.
3. Keep independent anchor, production key custody, restore/failover, RPO/RTO targets, provider/spend, credentials, deployment and release behind explicit Owner authorization.

## Historical 21 December — PR #1824 merge and EC-08 decision boundary

- PR #1824 merged as `38d983c86aae435650282062199bfa89fe7343d8`. Exact-head Project Activity Ledger and Final Enterprise Batch Acceptance succeeded.
- The candidate EC-08 Owner decision brief is `docs/implementation/W1_D02_EC08_OWNER_DECISION_BRIEF_CANDIDATES_2026-12-21.md`; it is recommendations-only, not an Owner decision or accepted D02 contract.
- The 21 December boundary remains historical: no producer identity, event mapping, Foundation typed adapter or runtime gating may be implemented until the applicable Owner D02 selection and D04/D05/D01 plus Foundation / Architecture-Security acceptance are explicit.
- This historical entry does not override the 25 December current status at the top of this checkpoint.
## 2026-12-26 — PR #2167 merged

- PR #2167 squash-merged to `main`: `3afd87b3d1bb2c58079fbd76891aa2bed7425731`; validated head `d9bffea6d888e53a058cfb9eb2e483fcfb8c0394`.
- All six exact-head workflows passed: TIA Agent Runtime, PostgreSQL Persistence Conformance, W1 D05 Census, DB2-L Census, Project Activity Ledger and Final Enterprise Batch Acceptance.
- Intake enqueue host and routed runtime now fail closed unless they share the exact D03 provenance composition object. The change is bounded to composition identity and tests.
- Remaining D03 gap: concrete trusted source-policy verifier and model-processing transfer authorizer are absent/injected prerequisites. Do not infer PUBLIC or authorize provider transfer from caller claims, URLs, or evidence references.
- No live provider/model calls, external transfer, paid use, credentials, migrations, deployment or production activation. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.
- W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED.

### Next execution

1. Inventory trusted Group-owned sources of truth that could implement D03 source-policy verification and point-of-use model-transfer authorization; document revocation, freshness, scope, destination and audit guarantees before coding.
2. If no existing authoritative Group service satisfies the contracts, present the missing capability as a governance/design gap rather than creating caller-asserted policy.
3. Build one synthetic acceptance matrix across source-policy receipt, evidence byte read-back, exact payload classification, task/runtime identity and provider destination; keep all provider transfer disabled.
4. Continue independent W1/#521, DB2-L/#1358 and TIA Production/#455 closure work without treating these code checks as production acceptance.


## 2026-12-26 — PR #2168 merged: D03 production authority gap inventory

- PR #2168 merged to `main`: `07adec149d4e7e0c334893dc1ca3210892d23e4d`; exact-head Project Activity Ledger and Final Enterprise Batch Acceptance passed.
- Canonical inventory: `docs/implementation/TIA_D03_PRODUCTION_AUTHORITY_GAP_INVENTORY_2026-12-26.md`.
- Current-main repository evidence did not identify concrete production implementations of D03 `SourcePolicyVerifier` or `ModelProcessingSourceAuthorizer`; synthetic test doubles and injected ports are not production authorities.
- Foundation identity/permission is reusable for principal/scope authorization only. It does not determine source terms/license/robots, legal basis, data classification, model destination or consent to transfer.
- D03 source/evidence repositories remain canonical for source/project/evidence facts; evidence hash integrity does not prove truth, legal permission or external model-transfer permission.
- D05 must own/approve legal/source-policy semantics; Group must identify the authoritative classification and external destination policy. If no service exists, record a Group capability/governance gap rather than create local TIA policy.
- D03 remains manual-only; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`. No provider calls, credentials, external transfer, paid usage, deployment or production activation.
- Production gates remain: W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED.

### Next execution (after authority inventory)

1. Reconcile the inventory against authoritative Group/D05 policy decisions and service contracts; identify actual owner/source-of-truth for classification, destination allowlisting, legal/terms verification, revocation and audit.
2. Where an approved authoritative service exists, design a thin D03 adapter that consumes its signed/versioned decisions; do not duplicate its policy logic.
3. If authority is absent, raise a bounded Group capability decision with options, owner, acceptance evidence and explicit non-authorization; do not code a permissive substitute.
4. Implement the single synthetic negative/positive acceptance matrix only after those contracts are confirmed; no external bytes/provider calls.
5. Continue W1/#521, DB2-L/#1358 and TIA Production/#455 closure work independently.


## 2026-12-26 — PR #2169 merged: classification trust reconciliation

- PR #2169 merged: `57eeb9f362966cc3f01112355a86e423af613fdd`; exact-head Project Activity Ledger and Final Enterprise Batch Acceptance passed.
- Existing Owner-approved source-based TIA classification policy is `DEC-TIA-MVP-OPERATING-001`; bounded WP-2/WP-3 application is `DEC-TIA-WP2-WP3-CLASSIFICATION-001`. Do not create a second taxonomy.
- Current code includes per-field payload provenance manifests, exact task/payload/scope digest binding, full leaf coverage, restrictive classification merge, model-runtime classification floor checks and exact resolver composition identity through PRs #2166/#2167.
- Important remaining gap: `build_intake_task_payload_provenance_plan` accepts typed `IntakeTaskPayloadFieldMapping.classification` and carries it into the manifest; it does not independently derive classification from source rights or D03 policy receipts. `PostgreSQLIntakePayloadMappingRepository.save_for_request` has no trusted Foundation context or permission check. Scope-authorized later reads and immutability do not prove the mapping writer or classification decision is authoritative.
- Concrete production D03 `SourcePolicyVerifier` and `ModelProcessingSourceAuthorizer` remain absent. D03 authorizer binds source/project/evidence/destination, while TIA's resolver separately enforces payload classification; the end-to-end proof needs trusted mapping provenance and exact same-task/runtime/transfer binding.
- No policy/runtime code was added by PR #2169. No live provider invocation, external transfer, credentials, paid use, deployment or production activation. D03 remains manual-only; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.
- W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED; #417 OPEN.

### Next execution

1. Trace every producer/writer of `IntakeTaskPayloadFieldMapping` and identify whether a trusted application service exists; if not, design a Foundation-authorized write boundary before implementation.
2. Define the source-to-classification derivation contract using the existing approved source-based policy, including paid/licensed/private/unknown/derived commercial context. Do not trust caller-supplied enums.
3. Identify concrete D05/D03 authoritative source-policy evidence and implement only a thin verifier adapter after policy ownership and evidence semantics are confirmed.
4. Define model-processing authorizer composition against exact manifest digest, effective classification, destination/provider class, source-policy receipt and immediate pre-transfer revalidation.
5. Run one consolidated synthetic matrix: unauthenticated mapping writer, classification downgrade, public-source/confidential-derived payload, incomplete leaf coverage, changed evidence/hash/version, stale/revoked policy, destination mismatch, resolver identity mismatch and no-transfer on uncertainty.
6. Continue W1/#521, DB2-L/#1358, TIA Production/#455 and #417 closure independently; never interpret code/CI success as gate acceptance.


## 2026-12-26 — Issue #2170 opened: trusted Intake mapping writer

- Issue #2170 tracks the concrete Intake classification trust gap: `PostgreSQLIntakePayloadMappingRepository.save_for_request` accepts typed mapping/classification values without Foundation trusted context or permission. Repository search found test call sites but no production application-service writer.
- Scope is to identify the canonical Intake service, use an existing approved mapping-write permission, authenticate exact scope, re-read parent/evidence facts, derive classification from approved policy/trusted source facts, preserve immutable versioned mapping sets and audit, and bind verified mapping provenance through the exact task/runtime manifest.
- No new permission, schema or production path is authorized. If an existing permission cannot be shown to cover mapping creation, request the Owner/D05/Foundation decision before implementing.
- D03 concrete production source-policy verifier and model-processing transfer authorizer remain separate blockers. Keep manual-only / `NON_ACTIVATABLE`.


### Permission boundary clarification — 2026-12-26

- Permission search found only `tia.intake.task.enqueue` for the TIA Intake path. Its contract covers enqueueing a task with immutable D03 provenance and explicitly excludes model processing, evidence transfer, provider invocation and task execution; it does not expressly define payload-mapping creation.
- No dedicated payload-mapping write permission was found. Do not infer that enqueue permission covers the prior mapping write. If no existing approved permission/action explicitly applies, pause for Owner/D05/Foundation decision before defining or activating a new permission. No grant is authorized.


## 2026-12-26 — PR #2176 merged: Intake mapping D02/D01 audit-delivery decision packet

- PR #2176 merged to `main`: `090d9f4043acee9501ac61e59e4409d0151cfd7c`.
- Added `docs/implementation/TIA_INTAKE_MAPPING_D02_D01_AUDIT_DELIVERY_DECISION_PACKET_2026-12-26.md`, a documentation-only request for Intake-specific D02 producer identity/projection/append/read-back/transaction decisions and D01 UNKNOWN/quarantine/reconciliation/caller-visible status decisions.
- Candidate boundary: immutable mapping-set revision + immutable source-audit intent in one caller-owned TIA transaction, then post-commit delivery through existing Foundation typed append and exact primary read-back. No cross-store atomicity is claimed; no direct same-UoW append is assumed because the current transaction-reference formats differ.
- ToolBroker's fixed `tia.tool.invoke` adapter is explicitly not reused; no parallel Foundation audit store is proposed.
- Exact-head checks: Final Enterprise Batch Acceptance run `51868849212` SUCCESS; Project Activity Ledger run `51868849220` SUCCESS; append-event run `51868839416` SUCCESS. Documentation-only validation; no code test suite or production gate acceptance is implied.
- No application code, schema, migration, permission catalogue change, grant, outbox, relay, producer, persistent write, provider invocation, external transfer, deployment or production activation.
- Issue #2170 remains OPEN/BLOCKED. D05 permission/event disposition, Intake-specific D02, D01, D04 and Foundation/Architecture-Security decisions remain explicit prerequisites. D03 production source-policy verifier and model-processing transfer authorizer remain separate prerequisites. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED.

### Next execution

1. Re-check live D05 decision records and issue #2170 for exact permission, EC-04 lifecycle and producer-event disposition.
2. Obtain D02/D01/D04 and Foundation/Architecture-Security decisions against the merged packet; preserve PENDING/UNKNOWN semantics and do not imply delivery from source commit.
3. Keep code/schema/outbox/relay blocked until authority and Owner implementation scope are explicit; then batch the authenticated writer, immutable mapping revisions, source intent/outbox, Foundation relay/read-back and verified task-host consumption with one consolidated acceptance run.


## 2026-12-26 — PR #2177 merged: handover/checkpoint post-merge reconciliation

- PR #2177 merged to `main` as `85c912bd460210dd66a4f0f4545627955ac348b1` from exact head `369d68b7a3a04734e9e20cdda87869752adf0da1`.
- Exact-head validation: Final Enterprise Batch Acceptance `51869056372` SUCCESS; Project Activity Ledger `51869056391` SUCCESS; append-event `51869056391` SUCCESS (an earlier append-event run `51869048821` also SUCCESS).
- Main now contains the PR #2176 and #2177 documentation updates. This entry records the #2177 merge itself; no application behavior or production authority changed.
- Rechecked D05 records: EC-08's approved TIA action list does not include `tia.intake.payload_mapping.create`; the candidate producer remains UNKNOWN / NOT_PROVABLE. The separately approved `tia.request.requirements.update` action is exact and does not extend to payload mapping.
- `tia.intake.payload_mapping.write` remains a proposed permission only. It is not in the catalogue by verified evidence, not activated, not role-mapped and not granted. EC-04 permission-catalogue lifecycle and EC-02 authorization/grants remain separate; existing `tia.intake.task.enqueue` does not cover mapping writes.
- Issue #2170 remains OPEN/BLOCKED pending D05, Intake-specific D02/D01, D04 and Foundation/Architecture-Security dispositions. No writer, source outbox, relay, producer or mapping persistent-write path is authorized or implemented.
- W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.

### Updated next actions

1. Secure formal D05 disposition for the exact permission action/resource and business producer action/resource/event class, including Owner-reserved status and lifecycle boundaries.
2. Secure D02 producer identity/projection/append/read-back/transaction/recovery decisions and D01 operational/caller-visible state decisions for Intake.
3. Secure D04 metadata minimization/retention/lifecycle and Foundation/Architecture-Security trust-boundary acceptance.
4. Only after those decisions and explicit Owner implementation scope, implement and test the integrated authenticated mapping writer, immutable revision, source intent/outbox, Foundation relay/read-back and verified task-host consumption in one consolidated batch.
5. Continue W1/#521, DB2-L/#1358, TIA Production/#455 and D03 authority closure independently. No production activation, provider use, external transfer or deployment is implied.


## 2026-12-26 delegated execution update — current authority and code status

### Intake Mapping authority disposition

- PR #2179 merged to main as 27b0ca64613244eb02e7897a662e5a6b8f59b6b7. Exact-head Project Activity Ledger run 51870671041 and Final Enterprise Batch Acceptance run 51870671072 succeeded; append-event checks 51870669033 and 51870671041 succeeded.
- The canonical delegated decision is docs/implementation/TIA_INTAKE_MAPPING_DELEGATED_AUTHORITY_DECISIONS_2026-12-26.md. D05 approves only the exact Business-scoped tia.intake.payload_mapping.write capability and tia.intake.payload_mapping.create EC-08 action/resource. D02 approves the source-owned mapping+audit-intent transaction followed by post-commit typed Foundation append and exact primary read-back. D01 defines PENDING/DELIVERED/UNKNOWN/QUARANTINED semantics and DELIVERED-only verified consumption. D04 accepts the minimized projection without inventing retention or numeric bounds.
- These decisions close the internal design-disposition blockers for #2170. Issue #2170 remains OPEN for implementation evidence: authenticated TIAApplication writer, trusted classification derivation from D03 evidence/policy (never caller-supplied labels), immutable mapping revisions + source outbox, dedicated Foundation relay/read-back and DELIVERED-only task-host consumption.
- No permission catalogue registration, activation, role mapping or grant was performed. No production migration application, persistent production write, deployment, external transfer or provider invocation occurred.

### FND-079 / Model Usage typed Foundation relay

- PR #2180 is OPEN. It introduces a typed FoundationAuditEnvelopeV1 / FoundationAuditAppendPort relay for FND-079, using the stable source identity (tia.model_usage, outbox_id), frozen Foundation actor, exact Group/Company/Business scope, D04-minimized reason projection, typed append receipt, exact primary read-back and source ACK only after FOUND_MATCH.
- The relay is deliberately limited to D05 FOUNDATION_ONLY actions reservation_created and released_before_invocation. D05 WITNESS_REQUIRED actions invocation_counted and invocation_outcome_uncertain remain PENDING, are exposed through a read-only witness_required inventory, and cannot be appended or ACKed by the Foundation-only relay. No EC-10 witness coverage is claimed.
- The relay is opt-in in the PostgreSQL Agent Runtime composition. No hidden scheduler or worker is started. The legacy filtered-list adapter is compatibility-test-only and is not runtime-wired.
- The SQLite reference SQLiteModelUsageAuditOutboxRelay now enforces the same D05 action boundary: only reservation_created/released_before_invocation enter its ordinary batch; invocation_counted/invocation_outcome_uncertain remain pending and are exposed via a payload-free witness-required inventory. It still uses the legacy local Foundation list/append interface and is not an EC-10 witness implementation or production audit path.
- The FND-079 D02/D04 decision is docs/implementation/D02_D04_W1_EC09_FND079_TYPED_APPEND_DECISION_2026-12-26.md. It is bounded to the two FOUNDATION_ONLY outcomes and does not close global D02 or W1.

### Gates and next execution

- W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; DB2-L/#1358 and TIA Production/#455 remain OPEN/GATED. D03 concrete production SourcePolicyVerifier and ModelProcessingSourceAuthorizer remain absent. PostgreSQL Agent Runtime remains NON_ACTIVATABLE.
- Next implementation package: complete #2170's non-production writer/outbox/relay/verified-consumption path under the merged authority decisions, with disposable PostgreSQL conformance tests. In parallel, close the missing EC-10 witness path for the two WITNESS_REQUIRED model-usage outcomes only after exact witness/history proof is available. Continue #521, #1358, #455 and D03 production-authority work independently.
- Never infer production readiness from merged non-production code or successful CI. No paid usage, external communication, external transfer, live provider call, deployment or production activation is authorized by these updates.


## 2026-12-26 PR #2180 merged — exact-head verification

- PR #2180 merged to main as `575969d0798ed8db281bfb29bd8d146db689ee0a`; main HEAD was verified to equal the merge commit.
- Exact PR-head checks all succeeded for head `17830184691cf59a23debf8729c035df6877f0bb`: Project Activity Ledger run `51873062680`; TIA DB2-L AST Census `51873062623`; W1 D05 AST Audit Producer Census `51873062707`; TIA Agent Runtime Tests `51873062703`; Final Enterprise Batch Acceptance Tests `51873062660`; TIA PostgreSQL Persistence Conformance `51873062691`; Audit Witness Conformance Tests `51873062664`. Required append-event, census and persistence check-runs were successful.
- The PostgreSQL FND-079 relay uses typed FoundationAuditEnvelopeV1 / FoundationAuditAppendPort append and exact primary read-back, freezes the Foundation actor, preserves source identity `(tia.model_usage, outbox_id)`, and ACKs only after FOUND_MATCH. It is opt-in and caller-scheduled; no hidden worker exists.
- Both SQLite reference and PostgreSQL typed model-usage relays enforce the D05 action boundary. Only `reservation_created` and `released_before_invocation` are eligible for Foundation-only relay. `invocation_counted` and `invocation_outcome_uncertain` remain PENDING, appear in a payload-free witness-required inventory and cannot be appended/ACKed without EC-10 witness coverage.
- Issue #417 remains OPEN for EC-10 witness/commit-history coverage, independent production failure-domain and recovery evidence, D03 production SourcePolicyVerifier/ModelProcessingSourceAuthorizer, and W1/#521, DB2-L/#1358 and TIA Production/#455 gates. No production activation, deployment, paid use, external transfer or external communication is authorized.

### Next integrated execution package

Proceed with #2170 Intake Mapping implementation under the merged D05/D02/D01/D04 decisions: authenticated canonical TIAApplication writer; trusted D03 source-policy receipt port with fail-closed behavior while the concrete D03 verifier is absent; immutable mapping-set revisions and source-owned audit outbox in one caller-owned TIA transaction; post-commit typed Foundation relay; and DELIVERED-only task-host consumption bound to exact mapping-set identity/digest. Keep #2170 open until the trusted D03 source-policy dependency is available and the end-to-end non-production conformance evidence is complete.


## 2026-12-26 — DEC-TIA-PROD-2027-001 approved: TIA Production 2027 operating posture

- Owner explicitly directed that TIA be built as the actual operational, production-intended product from day one, not a mock-only/theoretical prototype. Canonical decision: `docs/implementation/DEC-TIA-PROD-2027-001_TIA_PRODUCTION_2027_OPERATIONAL_PRODUCT_FROM_DAY_ONE.md`.
- Effective immediately for engineering: exercise real app/API/worker/PostgreSQL/provider-adapter paths, bounded read-only public-source retrieval, hosted free-tier services where already authorized, and Playwright against the real running application. Keep deterministic fixture tests separately labelled; they are not live integration evidence.
- Owner states there are currently no customers or customer data. Use public-source information and synthetic/internal test records; do not send secrets, credentials or confidential internal content to public services.
- DEC-ARCH-002 provider independence is mandatory: platform-owned contracts, adapters, dynamic provider selection/capability routing, data portability and controlled switching. A provider/tier replacement may require an adapter or data migration, not a rewrite of TIA business logic.
- This changes the engineering posture but does not authorize paid services, billing, supplier outreach or other external side effects, production writes/migrations/deployment/cutover/activation, or changes to protected hosted resources. Public retrieval remains bounded/read-only with SSRF, redirect, private-network, response-size, timeout, rate and source-policy controls.
- W0/W1, DB2-L, D03, TIA Production and other applicable acceptance/security/authorization gates remain in force; no gate is declared accepted. No production readiness or activation is claimed by this documentation decision.
- Consolidate work into meaningful end-to-end increments; continue current implementation in parallel and use real runtime evidence to drive fixes. PR created for review; merge and CI status are not yet claimed.


## 2026-12-26 — PR #2182 merged: TIA Production 2027 operating decision

- PR #2182 merged to `main` as `7d9462e37f0d8015f60407e69bdf8ee90bbeec82` after Project Activity Ledger and Final Enterprise Batch Acceptance checks succeeded on exact head `63a1974365d4d4471e6b60436d51fe09a0a14fc2`.
- Canonical decision: `docs/implementation/DEC-TIA-PROD-2027-001_TIA_PRODUCTION_2027_OPERATIONAL_PRODUCT_FROM_DAY_ONE.md`. TIA is to be built as the actual operational, production-intended product from day one, using real runtime paths, authorized free-tier services and bounded public read-only sources; provider-neutral adapters, dynamic configuration and data portability are mandatory.
- Owner stated there are currently no customers or customer data. Use public information and synthetic/internal test records; secrets, credentials and confidential internal content remain protected.
- This changes the development posture; it does not waive source-specific D03 grants, source terms, classification/transfer authorization, W0/W1/W2/W7, DB2-L/#1358, TIA Production/#455, or any protected production/paid/external-side-effect gate.
- Next review uses the 2026-12-25 cross-repository conflict/MVP audit as the nearest baseline and refreshes it against current main, #417/#510/#455/#521/#1358/#1529/#1053/#2170/#2181 and the D03 source-retrieval contracts. Do not claim live search/browser provider activation or full PostgreSQL Agent Runtime acceptance.


## 2026-12-26 — TIA discovery and adaptive country intelligence integration checkpoint

- Mainline integrations completed:
  - PR #2198 → `76cd8f0ba757c99067df60ef5e5221458a63c309`: Group search contract → TIA lead projection → entity resolution → bounded acquisition plan → fetch-integrity validation → D03 evidence capture → TIA claim/D03 finding adapter.
  - PR #2186 → `356b06806455b0e8596cc3229f42b4bb74b1f9ad`: descriptive D03 source-catalogue metadata projection.
  - PR #2199 → `8663696b2046aa6e9fab470acb5737b206f54319`: adaptive country map, D03 country evidence projection, country/source discovery, sparse localized query handoff and explicit coverage gaps.
- Verified evidence: PR #2198 integrated discovery/evidence batch 125 tests (109 pass, 16 PostgreSQL-only skipped in the targeted batch); its full acceptance PostgreSQL conformance and other required observed checks passed. PR #2186 source-catalogue projection: 11 tests passed. PR #2199 adaptive country intelligence: 56 tests passed; full acceptance, PostgreSQL conformance, enterprise batch, provider contracts, census and ledger checks passed.
- State boundaries remain enforced: search leads are LEAD_ONLY; captured D03 evidence is CAPTURED, not VERIFIED; source catalogue metadata matching is not retrieval authorization; country-market claims require reviewed D03 findings; entity links remain proposals requiring review.
- Not accepted/activated: production D03 policy verifier and reviewer authority, real source grants/policy decisions and retention, live search provider credentials/activation, live authorized retrieval, model-processing authorization, supplier outreach, current stock/offer facts, production deployment or cutover.
- Next execution focus: close the real D03 source-policy authority and source-grant/retention prerequisites, then run one non-production product-led country desk end-to-end with an authorized live search adapter, authorized bounded fetch, D03 evidence verification and PostgreSQL read-back. Add the real API/UI/worker and Playwright live profile after the backend path is proven. No paid or external side-effect action without Owner approval.


## 2026-12-26 — TIA Production 2027 integration review refreshed

- PR #2200 merged to `main` as `faefe02ef35941efbdf65e38d4365628854c2a14` after Final Enterprise Batch Acceptance and Project Activity Ledger checks succeeded.
- The canonical review `docs/implementation/TIA_PRODUCTION_2027_AI_GROUP_TIA_INTEGRATION_AND_EXTERNAL_INPUTS_REVIEW_2026-12-26.md` now records sections 8A–8G, the accepted #2186/#2198/#2199 implementation seams, exact test evidence, trust boundaries and remaining prerequisites for live operation.
- The former stacked PRs #2187–#2189 were closed as superseded by consolidated mainline PR #2199. No source-policy approvals, grants, provider activations or production permissions were created by closing them.


## 2026-12-26 — PR #2202 merged: catalogue-independent TIA discovery planning

- PR #2202 merged to `main`: `3bdc603c22b63fccb5af7bd41f1be52d2b70e166` (squash; exact tested head `a72161659f8132af3b71f0f5d462fbf47638199d`).
- Country Desk search planning now runs across the explicitly declared research frontier even when D03 has no eligible source target in a cell. The discovery plan's coverage cells constrain the frontier; catalogue matches are reported as separate coverage metadata, not a search prerequisite.
- Added a regression proving that zero catalogue targets still yields a search query, with `catalogue_covered_query_cell_count=0`.
- Exact-head CI passed: provider contracts, adaptive country intelligence, trade discovery evidence chain, enterprise batch, PostgreSQL conformance, census and append-event / activity-ledger checks. No human review/self-approval was recorded or represented as having occurred.
- This does not authorize retrieval, source-specific D03 policy decisions/grants, external model processing, supplier communications, provider activation or production deployment.
- Next execution focus: wire this planning behavior into the actual country-desk orchestration and preserve partial provider/query successes, source-level failures, lead visibility and explicit searched/unsearched coverage. Keep retrieval-policy enforcement scoped to the individual target-site retrieval/capture operation.


## 2026-12-26 — PR #2203 merged: Country Desk search execution composition

- PR #2203 merged to `main` as `d3c40c2e7a1090a7a3fa38a197d5b3603cd86883` (squash; exact tested head `5a42e1efb9ab60ed7b0ecaa6c34e64e1aaadb09a`).
- The new `execute_country_desk_search` seam composes Country Intelligence query handoff → Group SearchRequest → injected Group SearchProviderAdapter → TIA lead-only projection.
- Execution coverage retains planned/attempted/successful/failed/completed-empty/lead counts and partial completion. Query failures coexist with successful leads; provider-level exceptions propagate. Invoked provider identity is validated.
- Exact-head checks all succeeded: Project Activity Ledger #51997536012; Adaptive Country Intelligence #51997536005; Discovery and Website Provider Tests #51997536002; Trade Discovery Evidence Chain #51997535985; DB2-L AST Census #51997536021; W1 D05 AST Audit Producer Census #51997536017; PostgreSQL Persistence Conformance #51997535999; Final Enterprise Batch Acceptance #51997536000.
- No live provider registration/activation, target retrieval, evidence persistence/verification, model transfer, supplier outreach, paid usage or production deployment resulted from this merge.
- Next engineering action: inspect Group's provider registry and runtime composition to identify the actual non-activated integration seam. Keep search-result lead discovery productive even when D03 target-source policy is unknown; apply policy only to the protected target retrieval/capture operation. Keep model-processing and supplier-contact authorization separate.

## 2026-12-26 — PR #2204 merged: explicit search query execution outcomes

- PR #2204 merged to `main` as squash commit `ce9c154f378ce535b3a16596c3a124f50da6462f`, from exact tested head `bfa5946ee284a2a7aa4f17f72f207da0fcea5b7d`.
- Group `SearchResponse` now carries explicit immutable query ID sets for attempted, completed and incomplete queries; failures are separately represented. Validation enforces that every attempted query has exactly one terminal state, status IDs belong to the request plan, results belong only to attempted queries, and incomplete/failed/not-started outcomes require partial completion.
- TIA search projection preserves attempted/completed/incomplete/not-started states. Country Desk coverage no longer counts unattempted queries as successful empty results; it reports planned, attempted, successful, failed, completed-empty, incomplete and not-started counts and IDs.
- Regression tests cover early stop, completed-empty, interrupted, overlapping terminal states, unattempted results and partial-flag consistency.
- Exact-head checks all succeeded: enterprise-batch-tests, TIA discovery provider contracts, PostgreSQL conformance, both census checks, trade discovery evidence chain, contract tests, append-event checks, evidence-capture integration and adaptive-country intelligence.
- No provider registration/activation, credentials, external search calls, target-page retrieval, evidence persistence, model transfer, supplier communication, paid usage or deployment was introduced.
- Next: integrate the executable Country Desk path through the existing Group-owned provider runtime/broker boundary without creating a TIA-local duplicate registry. Keep provider activation and credentials separately authorized, and preserve query-level partial outcomes and coverage.


## 2026-12-26 — PR #2220 merged: PostgreSQL Research Desk composition

- PR #2220 merged to `main` by squash as `72b1feac74040a9b69be25a048be064a624ffd41`, from exact tested head `da648dedfd35bc0ec5354e9e49f52a3f279c3acc`.
- Added the canonical `build_d03_backed_research_desk_service` composition helper and optional PostgreSQL runtime composition input. It joins the trusted TIA reference-data provider, TIA-owned exact request/project links and the authorized D03 read port into one `TIAResearchDeskService`; ambiguous injection and missing required dependencies fail closed.
- All 11 exact-head checks succeeded: TIA discovery provider contracts, Enterprise Batch, contract tests, both Census checks, Trade Discovery Evidence Chain, Adaptive Country Intelligence, PostgreSQL Conformance, Operational Acceptance and both append-event checks.
- This composes a service only. The reference-data provider is still a required deployment input with no concrete governed dataset/provider in main. The D03-backed inputs provider still returns empty catalogue profile/source tuples. No D03 reads happen during composition; no live search, target-site retrieval, provider activation, supplier communication, paid usage, model transfer or deployment occurred.
- Added `docs/architecture/TIA_D03_SOURCE_CATALOGUE_PROFILE_LIFECYCLE_DESIGN_2026-12-26.md` (commit `bf573ef850a5c2e7ce5b915afce1975a2cdfcd93`). It records why approved source coverage assertions cannot be converted into catalogue profiles, and defines the D03-owned profile persistence/review/read lifecycle needed before TIA can consume real catalogue profiles.
- Next: implement the D03 catalogue-profile lifecycle and read DTO through the D03 application service, with exact evidence/version/scope binding and real audit/review semantics; separately implement the versioned trusted TIA country/language/product reference-data provider. Preserve catalogue-independent query discovery and lead visibility. Do not invent reviewer approvals, country translations, taxonomy identifiers, or source profiles.


## 2026-12-26 — PR #2221 merged: versioned TIA Research Desk reference-data provider

- PR #2221 merged to `main` by squash as `c5b762658f23c0bbef0ce971f62733cbb8dd94d6`, from exact tested head `6bf95ebcbeece28bb815261a569145fb8b2a2d89`.
- Added `SnapshotTIAResearchDeskReferenceDataProvider`, consuming an injected immutable local snapshot with snapshot ID/version, status, source references, approver/approval reference and review expiry. The adapter exact-matches product aliases and country codes/names after Unicode/whitespace normalization; it does not fuzzy-match, infer ISO codes, translate, or access the network.
- Typed TradeRequest fields map only to their declared roles: origin, supplier market, buyer market, destination and transit. Generic `target_countries` remains a reason-coded ambiguity; unresolved country names and missing official-language term packs remain visible without suppressing other usable cells.
- Reference snapshot ID/version and reference-resolution issues flow through the D03-backed input provider into the final Research Desk plan. A product without an exact approved alias fails closed.
- Exact-head checks all succeeded (10/10): Enterprise Batch, TIA Discovery Provider Contracts, contract tests, Adaptive Country Intelligence, PostgreSQL Conformance, Trade Discovery Evidence Chain, both Census checks and both append-event checks.
- Important trust limit: `approved_by` / `approval_ref` are deployment-supplied attestations in this adapter; the module does not cryptographically validate approval authority. No production country/product dataset is bundled. No live search, provider activation, source retrieval, model transfer, supplier communication, paid usage or deployment occurred.
- Next: provision a real, Owner-approved, versioned reference snapshot from traceable authoritative country/language and product/commodity/lexicon sources; then design/implement the D03 source-catalogue profile lifecycle and read DTO described in `docs/architecture/TIA_D03_SOURCE_CATALOGUE_PROFILE_LIFECYCLE_DESIGN_2026-12-26.md`. Preserve broad catalogue-independent query discovery. Do not treat coverage assertions as catalogue profiles or profile metadata as retrieval grants.


## 2026-12-26 — PR #2222 merged: authenticated Research Desk planning API

- PR #2222 merged to `main` by squash as `fa9f3770e4afdb46582a790121fd9796b8bc8f90`, from exact tested head `09806fb682e922c3984e382b670086f0331405ac`.
- Added authenticated `POST /api/v1/tia/requests/{request_id}/research-desk/plan`. The route accepts only request ID and Business scope; callers cannot submit country maps, query handoffs, evidence claims, or provider identities. It uses CSRF/session authorization, request correlation, the TIAApplication `tia.discovery.run` authorization, exact current request version/status and audit path.
- Response serializes the adaptive country map, D03 catalogue coverage, localized query handoff, reference snapshot identity and reason-coded input issues. Unconfigured Research Desk service returns 503; the route performs planning only and makes no network call.
- Exact-head checks all succeeded (6/6): Enterprise Batch (1,082 tests, 16 skipped, zero failures/errors), Operational Acceptance (373 passed, 14 skipped), both Census checks and both append-event checks. The two new HTTP tests passed in Operational Acceptance: authenticated request-bound plan response/audit and fail-closed unconfigured service.
- No live search, target retrieval, evidence capture, supplier communication, model transfer, paid usage, provider activation or deployment occurred. The runtime remains optional and no production reference snapshot/provider credentials are installed.
- Next: wire an actual Owner-approved versioned reference snapshot into the deployment composition, then continue the D03 source-catalogue profile lifecycle design/implementation. Once the Research Desk has trusted inputs and a Group search provider approved for invocation, add the separate authenticated search-execution route; do not merge planning and external execution into one implicit side effect.


## 2026-12-26 — PR #2223 merged: explicit authenticated Research Desk run API

- PR #2223 merged to `main` by squash as `bc9ed61d6a2c1738edb8dc42550c53ecccacbbb6`, from exact tested head `08406ba5fd3c181cb7a3559b29fd3c59f863b6b2`.
- Added authenticated `POST /api/v1/tia/requests/{request_id}/research-desk/run`, requiring CSRF/session, exact Business scope and `Idempotency-Key`. The API accepts no caller-supplied country map, query handoff, evidence claims or provider ID. It delegates to `TIAApplication.run_research_desk_as` and the Group-governed runtime.
- Response preserves lead-only search results, provider/query provenance, failures, attempted/completed/incomplete/not-started query coverage, partial status and usage status. It does not persist evidence or promote leads into verified suppliers. A no-frontier plan returns `execution: null`; unconfigured service/runtime fails closed.
- Exact-head checks all succeeded (6/6): Enterprise Batch (1,082 tests, 16 skipped, zero failures/errors), Operational Acceptance (374 passed, 14 skipped), both Census checks and both append-event checks. New API test confirms missing idempotency is rejected and unconfigured runtime returns 503.
- No live search was invoked, no provider was activated, no credentials or paid services were added, and no target-site retrieval, evidence capture, supplier communication, model transfer or deployment occurred.
- The end-to-end HTTP surfaces now exist for authenticated Research Desk planning and explicit governed search execution, but the default PostgreSQL composition remains unconfigured until an Owner-approved reference snapshot and an authorized/activated Group search provider are supplied.
- Next: populate the versioned reference snapshot from traceable authoritative country/language/product sources; continue D03 catalogue profile lifecycle design and implementation. After actual deployment configuration, test the complete authenticated request → plan → explicit search → lead projection path with provider fixtures and, only when authorized, controlled live validation. Preserve the separate retrieval, model-transfer and AD-058 communication gates.

## 2026-12-26 — Dynamic Knowledge Acquisition direction

- Reviewed current mainline `a79d5ad51f371c629b714d1be6958bd533cfe22f` after #2223. Current Research Desk has an exact snapshot-backed provider, but unknown product aliases currently stop reference loading; unresolved typed country names are issue-only; generic target countries remain ambiguous; missing localized source-category terms can remove query cells or fail planning. The snapshot is therefore a hard dependency for the only current Research Desk planning path.
- Added architecture decision direction in `docs/architecture/TIA_DYNAMIC_KNOWLEDGE_ACQUISITION_AND_NON_BLOCKING_REFERENCE_DATA_2026-12-26.md` (branch `tia/dynamic-knowledge-acquisition-20261226`). Trusted reference data becomes optional enrichment; raw user terms survive; model/Agent proposals are exploratory and provenance-bearing; exact verified facts remain separately gated.
- Gemini adapter/registration code exists but no default runtime composition, live credential or live provider request is evidenced. Existing default TIA prompts are BUSINESS_CONFIDENTIAL and rejected by Gemini Free; captured source content remains barred from external model transfer absent the separate authorizer.
- Next implementation: raw-input-preserving non-blocking reference composition, then a distinct exploratory query planner that supports unresolved country text and generic source categories without inventing canonical IDs. Keep strict canonical planner unchanged for verified roles. No live provider, model transfer, source retrieval, paid usage, supplier communication or production action is authorized.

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
- The workflow stores the immutable case JSON as Foundation evidence scoped to the approval request, requires integrity verification before attaching/submitting, and by default requires a durable Foundation evidence store. [SUPERSEDED BY DEC-AUTH-005] It reuses Foundation permission/authority and approval workflow: exact evidence plus direct final Owner approval; no independent reviewer is required.
- Foundation evidence now exposes `read_verified_content`, which re-reads scoped bytes and verifies exact size and SHA-256 before returning content.
- Group's `FoundationSearchDisclosureAuthorizationAdapter` implements the disclosure reader/verifier boundary. On every search invocation it re-reads the Foundation approval snapshot and evidence bytes, checks the approved state, exact Business/Company/Group, requester, final configured Owner, active owner-reserved permission, exact Owner-only authority rule, evidence metadata and live digest, canonical case encoding, exact payload/provider/service/lineage bindings and expiry. Missing or invalid facts fail closed.
- Owner can revoke an individual approved disclosure through the Foundation workflow. Revocation changes the request to REJECTED and appends a dedicated `search_disclosure_approval.revoke` audit event; subsequent runtime verification rejects the prior authorization. Retiring the authority rule or permission also invalidates it.
- D03 Research Integration CI now explicitly runs the two pytest modules for the exact Group disclosure resolver and Foundation approval lifecycle. The exact-head acceptance checks all SUCCESS: Final Enterprise Batch Acceptance (1,082 passed, 0 failures, 0 errors, 16 skipped), TIA D03 Research Integration Contract Tests, PostgreSQL Persistence Conformance, TIA Trade Discovery Evidence Chain, TIA D03 Evidence Capture Integration, DB2-L AST Census, W1 D05 AST Census, both append-event checks and Project Activity Ledger.
- **Trust/activation boundary:** no actual Owner approval case was created for a live request; no search provider was enabled or invoked; no outbound data was transferred; no credentials, paid usage, supplier communications or deployment occurred. Production use still requires the durable Foundation store and authenticated Foundation/TIA composition to be wired into the deployed Research Desk runtime, an explicit Owner-approved case for the exact query/provider/service, and an independently approved provider contract/usage setup. The deterministic ID is never an approval. This disclosure authorization remains separate from D03 target-site retrieval grants and ModelProcessingSourceAuthorizer model-transfer permissions.
- **Next implementation:** wire the authenticated TIA Research Desk preparation/approval lifecycle to this Foundation workflow, expose the exact outbound query payload for Owner decision, with optional internal functional assessment, and then implement a provider-specific adapter with governed usage evidence. Keep external invocation disabled until those production dependencies and Owner authorization exist.


## 2026-12-27 — Integrated Search Disclosure & Research Desk package (in progress)

- Branch: `tia/integrated-search-disclosure-research-desk`; mainline baseline `e1dcc7a91c5140596f9da2b6568c8207768c5942`.
- Package includes TIA application preparation, reviewer-readable exact query payload, Foundation immutable evidence, stable execution task identity, idempotency-key digest binding, authenticated preparation API, CI registration and documentation.
- Acceptance remains pending. Required proof includes same-key replay, key rotation conflict, no provider/usage activity during preparation, exact Group execution binding, Foundation approval/revocation/expiry behavior, authenticated API/CSRF/scope tests, PostgreSQL conformance, operational acceptance, Enterprise Batch, census and activity ledger.
- No live provider, credentials, external transfer, paid usage, supplier communication or deployment.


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


## 2026-12-27 — Owner-approved dual search provider decision (PR #2242)

Owner approved You.com Web Search API as default Primary and Exa Search Lite as default Fallback, with reversible order configuration, and accepted both providers' published terms for bounded PUBLIC-only search. This is not a blanket authorization for confidential or mixed commercial data, supplier communication, target-site retrieval, full-page extraction, model transfer, auto-recharge, paid upgrades or production activation.

The implementation package is disabled by default. Every provider attempt must pass its own exact Search Disclosure authorization, trusted PUBLIC classification, provider-specific usage policy/reservation, provider receipt verification and immutable audit path. Fallback is limited to definitive quota/budget exhaustion before invocation or definitive rate-limit/credits-exhausted responses. Do not fall back on auth/scope/classification/disclosure/paid-usage denials, ambiguous outcomes or accounting failures.

No provider accounts, credentials, registrations, activation, outbound search, free-credit consumption, paid billing or deployment are included in this approval/batch.


## 2026-12-27 — PR #2242 merged: dual search-provider core

Merge commit `38151c36b0a29072ec453a3efb26a48a48b9484d`; exact tested head `b23c86cc4f58578d741d8d9a0b693b4b3568d73b`. Owner approved You.com Primary / Exa Lite Fallback with reversible order and accepted both providers' published terms for bounded PUBLIC-only search.

Delivered a disabled-by-default You.com snippet-only adapter, provider-estimate cost-basis support, and a Group failover router that delegates to separately governed provider runtimes. Failover is limited to definitive quota/budget exhaustion before invocation or definitive rate-limit/credits-exhausted responses. Authentication/scope, classification, disclosure, paid-usage denial, ambiguous outcome and accounting failures never trigger failover.

Exact-head CI: Async Provider Usage #52158018377 (53 passed); PostgreSQL Conformance #52158018404; Enterprise Batch #52158018350 (1,082 passed, 16 skipped, zero failures/errors); D03 Research #52158018375; D03 Evidence Capture #52158018360; Trade Discovery Evidence Chain #52158018373; Governed Provider Integration #52158018365; Reconciliation #52158018548; DB2-L #52158018407; W1 D05 #52158018432; Project Activity Ledger #52158018357 — all SUCCESS.

The reusable dual-provider core is merged, but the TIA Research Desk deployment composition is not yet wired. Both adapters remain disabled by default. No credentials, provider registration/activation, outbound calls, free-credit consumption, paid billing, auto-recharge or deployment occurred.


## 2026-12-28 — PR #2243 merged: dual-provider Research Desk integration

Merge commit `f4b49a0b74a8e5307f5880e5fc25c7734960ae5c`; exact tested head `5d4fda8826a14bbeb0448c17a3ed0dd334f99603`. Owner-approved default is You.com Primary / Exa Lite Fallback, reversible by configuration; both providers' published terms accepted for bounded PUBLIC-only search.

TIA now executes the Group failover router through separate governed runtimes, usage guards, provider-specific disclosure resolvers and receipt verifiers. It prepares two distinct exact-payload Foundation disclosure cases and returns provider-attributed executions plus a consolidated deduplicated lead summary. Fallback is permitted only on definitive pre-invocation quota/budget exhaustion or definitive 429/402 provider responses. Fallback replays the full approved SearchRequest and can repeat successful primary queries.

Exact-head acceptance: Enterprise Batch 1,082 passed/16 skipped; Operational Acceptance 375 passed/14 skipped; Async Provider Usage 53 passed; PostgreSQL Conformance, D03 Research, DB2-L Census, W1 D05 Census and Project Activity Ledger all SUCCESS.

No live provider call, provider activation, credential/account creation, free-credit use, paid billing, auto-recharge, target-page retrieval, model transfer, supplier communication or deployment. Both adapters remain disabled by default. Each provider requires a current exact disclosure case and final Owner approval; no independent reviewer is required under DEC-AUTH-005. Research Lead persistence is still blocked on classification/retention/freshness decisions.


## 2026-12-28 — Owner decision DEC-AUTH-005 (Group-wide)

The Owner confirmed that no separate independent human reviewer, reviewer identity, committee or second human approval is a mandatory project-wide prerequisite across AI Group and TIA. The assistant performs integrated functional analysis, internal challenge and automated verification under the existing delegation. The Owner remains the sole human authority and gives final decisions for reserved actions.

This supersedes older entries in this historical checkpoint that describe independent review as a mandatory gate. The implementation must preserve evidence integrity, provenance, qualification where an actual regulated/professional act requires it, exact scope, permissions, audit, security, non-self-certification by the subject, and explicit Owner approvals. It must not fabricate reviewers, signatures or independent assurance. See docs/governance/DEC-AUTH-005_OWNER_ONLY_NO_MANDATORY_INDEPENDENT_HUMAN_REVIEW.md.

Implementation PR #2244 is MERGED (squash commit ce5aa4b335e521f01ccc18076b7bc844acb7b160; exact tested head e9def89677d98fc429ad18fabd3b5fb81af80051).

Exact-head checks all succeeded: Final Enterprise Batch #52350909282 (1,079 passed, 16 skipped, zero failures/errors); TIA D03 Research Integration #52350909220; PostgreSQL Persistence Conformance #52350909272; TIA Trade Claim D03 Integration #52350909241; TIA Trade Discovery Evidence Chain #52350909346; TIA D03 Evidence Capture #52350909345; Group Operating Systems Reference Persistence #52350909289; W1 EC-06 #52350909236; W1 EC-07 #52350909735; W1 FND-039-042 #52350909244; W1 D05 AST Census #52350909226; DB2-L AST Census #52350909311; Project Activity Ledger #52350909213. No independent reviewer was fabricated, no self-approval or branch-protection bypass occurred. No provider activation, external data transfer, free-credit use, paid billing, credential creation, target retrieval, supplier communication or production deployment is implied.


## 2026-12-28 — Health-aware Primary/Fallback failover (PR #2245)

PR #2245 is MERGED at `39c0abf37f875f42222afad4276f5294cee993f0` from exact tested head `b4ed8b113213ea9ee00f2687078c84dcd70efb74`. It adds a typed `SearchProviderTemporarilyUnavailable` registry outcome when a provider is enabled, ready and contract-conformant but its known health is `degraded` or `unhealthy`. The existing governed router now switches to the configured fallback on this definitive pre-invocation signal. Unknown health remains fail-closed; disabled, unready, non-conformant, authorization/disclosure/classification denial, accounting failure, paid-use denial and ambiguous post-invocation outcomes do not authorize fallback. This avoids retrying a request that may already have been billed.

This is health-state-aware routing based on the registry's known health value; it does not add a live active-probing/health-monitor service. Quota/budget exhaustion and definitive provider 429/402 handling remain as previously implemented. Provider order remains configurable (You.com Primary / Exa Fallback by default; reversible).

Exact-head checks all succeeded on `b4ed8b113213ea9ee00f2687078c84dcd70efb74`: Final Enterprise Batch #52361839222 (1,079 passed, 16 skipped, zero failures/errors); TIA PostgreSQL Persistence Conformance #52361839282; TIA D03 Research Integration #52361839218; TIA D03 Evidence Capture #52361839439; TIA Trade Discovery Evidence Chain #52361839169; TIA Async Provider Usage #52361839314; TIA DB2-L AST Census #52361839188; W1 D05 AST Census #52361839217; Project Activity Ledger #52361839171. All nine checks succeeded. The cleanup after the first green run removed a duplicate test/import; all nine checks were rerun and passed on the final exact head.

No provider credentials were added, no provider was activated, no live request or health probe was sent, no credits were consumed, no paid billing or auto-recharge was initiated, and no production deployment occurred. Each exact outbound payload still requires its own current Foundation authorization and final Owner approval; acceptance of provider terms is not a blanket payload authorization. Research Lead persistence remains blocked on its separate classification/retention/freshness decision.


## 2026-12-28 — PR #2246: TIA application-level dual-provider failover acceptance

- PR #2246 merged by squash at `c7211529730bc72584ebe8eb8c86827e24412ed3` from exact tested head `5a0ed77516c5d0ccd451f2112851502cf533e34a`.
- Added an application-level Research Desk acceptance test for a definitive primary HTTP 429/rate-limit response. It proves that the primary governed runtime is invoked once, the separately governed fallback runtime is invoked once, both provider-attributed executions remain available, the primary failure is preserved, the fallback lead is attributed to Exa, and the result remains LEAD_ONLY.
- Exact-head CI checks all succeeded: Final Enterprise Batch #52363677800; TIA D03 Research Integration Contract Tests #52363677672; TIA DB2-L AST Census #52363677811; Project Activity Ledger #52363677690.
- This is test-only; no runtime behavior changed. It verifies the TIA application boundary but does not establish a live provider request, external health probe, account-wide shared rate limit, provider balance polling, or production activation.
- Both adapters remain disabled by default. No credentials, external calls, free-credit use, paid billing, auto-recharge, target retrieval, model transfer, supplier communication or deployment occurred.

## Remaining account-level quota and health work

- Current You.com/Exa adapter QPS controls are local to each adapter instance; they do not coordinate one provider account across multiple TIA worker processes/replicas.
- Current provider usage reservations enforce configured Business-scoped unit/spend policies. They do not automatically aggregate consumption across multiple Businesses sharing one provider account.
- Provider balance/free-credit exhaustion is discovered from definitive provider responses (e.g. HTTP 402) unless a separately documented account/balance API is integrated. No such live balance poller is currently configured.
- Next implementation slice: a provider-account-scoped shared limiter/quota ledger (opaque account reference, not credential), atomically reserved across workers, with separate minute/day windows and conservative handling of unknown invocation outcomes. The configured limits must come from the actual account/provider contract and must not be invented. A live balance poller remains separate and must not be added unless provider API terms and Owner-approved account credentials permit it.


## 2026-12-28 — PR #2247: shared provider-account rate limiter primitive

PR #2247 merged at `a10625713ebe048cc9abc2a250141bfc3acfd982` from exact tested head `7dab9fca3e7d8ad297d5eae52571bdb4a36b9f6c`.

- Added `PostgreSQLProviderAccountRateLimiter` and platform migration `0002_create_provider_account_rate_limits.sql`.
- Scope is opaque provider account reference + provider ID + service ID, shared across Business contexts and worker processes using the same PostgreSQL database.
- Configured fixed UTC minute and day request windows are atomically reserved under a PostgreSQL row lock. Limits must be explicitly supplied from the actual provider/account contract; no provider quotas are hard-coded or inferred.
- Attempt lifecycle is RESERVED → INVOKED or RELEASED. Only a proven pre-invocation RESERVED attempt can release capacity. Invoked/uncertain attempts are never refunded. Missing/disabled configuration fails closed.
- Disposable PostgreSQL tests cover cross-Business sharing, concurrent connections, minute/day rollover, idempotency, disabled/missing configuration, and pre-invocation release semantics.
- Exact-head CI all succeeded: TIA PostgreSQL Persistence Conformance #52368828548; Final Enterprise Batch Acceptance #52368828885; TIA DB2-L AST Census #52368828481; W1 D05 AST Census #52368829067; Project Activity Ledger #52368828780.

IMPORTANT SCOPE LIMIT: This PR delivers the durable shared limiter primitive and tests only. It is NOT yet injected into `GovernedResearchSearchRuntime`, the primary/fallback router, or TIA PostgreSQL search composition. Therefore account-wide RPM/day enforcement is not active on search invocations yet. Do not represent this as live quota protection until the runtime integration batch and its end-to-end tests merge. The provider adapters remain disabled by default; no credentials, provider activation, external calls, balance polling, credit consumption, paid billing, auto-recharge or production deployment occurred.

Next implementation batch: inject the same connection-bound account limiter into both primary and fallback provider runtimes; reserve before any provider invocation; mark INVOKED immediately before network I/O; release only if execution is proven not to have started; route an account-limit denial to the alternate provider only if that alternate has its own valid account reservation and authorization. Add TIA API/application acceptance for minute/day exhaustion, concurrent Business requests and ambiguous post-invocation outcomes. Keep balance/credit polling separate until a documented provider account API and Owner-authorized credentials are available.


## 2026-12-28 — PR #2248 merged: shared provider-account quota enforcement connected

- Merge commit: `c4a6919391b13a1a922e8feac6aae8c5269065c7` (PR #2248).
- `build_postgres_tia_research_search_runtime` and the full PostgreSQL TIA composition now accept independent primary/fallback account references, bind each to the same caller-managed PostgreSQL connection, and expose the configured account limiters.
- Exact enabled/ready provider registration requires an existing account/provider/service limit row; the composition fails closed when the row or account reference is absent. Precomposed enabled runtimes must declare their account guard; disabled test registrations do not require a live account limit.
- The executor runs the account guard after reserving Business usage but before adapter I/O. A quota denial releases the Business reservation; only the exact typed account-limit cause wrapped by `ProviderInvocationNotStarted` authorizes failover. Other pre-invocation failures and all ambiguous outcomes remain non-fallback.
- Exact final-head checks passed on `91010e6ba9e425e2d0a220328cbd0f6b007149ed`: Enterprise Batch, PostgreSQL Conformance, Operational Acceptance, Governed Provider Integration, Async Provider Usage, Research Desk Contract Tests, Reconciliation, D03 Evidence Capture, Trade Discovery Evidence Chain, both Census checks and Project Activity Ledger.
- Supersedes the earlier “IMPORTANT SCOPE LIMIT” below stating that the limiter was not injected. The implementation is now wired. It is not yet active for any external provider until deployment provisions exact account refs and limits and separately enables the adapters under the existing Owner/disclosure/cost gates.
- No account, API key, provider activation, external request, credit consumption, payment method, paid billing, auto-recharge or production deployment was performed. Adapter defaults remain disabled.


## 2026-12-28 — PR #2249 merged: partial search failover safety

PR #2249 merged at `3c236a7cccfde2925d3c03c0f790545f530ea2bf` from exact tested head `7c1d1e56beea41c95facf026cabc821a9e9e8c00`.

- The Group search failover router preserves primary query cells that completed successfully and blocks full-request fallback when the same primary response reports rate-limit/credit exhaustion for other cells. The API exposes the exact blocked reason `partial_primary_completion_requires_exact_subset_disclosure`.
- Full-request fallback is still allowed for a definitive primary exhaustion before any query completed. A future failed-cell retry must be a separately prepared exact subset request with its own exact disclosure authorization, usage reservation, idempotency and provider evidence; the original full-request approval cannot be reused.
- All exact-head acceptance checks succeeded: Enterprise Batch #52372132791, PostgreSQL Persistence Conformance #52372132720, Operational Acceptance #52372132639, Async Provider Usage #52372132740, Research Integration Contract Tests #52372132645, D03 Evidence Capture #52372132634, Trade Discovery Evidence Chain #52372132702, both DB2-L/W1 census checks #52372132760/#52372132781, and Project Activity Ledger #52372132663.
- Remaining pre-live engineering: durable adaptive circuit breaker (shared provider/account state, rolling failure windows, OPEN/HALF_OPEN/CLOSED transitions, bounded recovery and concurrency tests); exact subset disclosure workflow for partial retries; provider usage estimate/invoice reconciliation; end-to-end deployment configuration validation and live smoke-test runbook.
- Registry health is currently a static/externally supplied readiness value, not a dynamic circuit breaker. No live health probes are authorized or required to implement the state machine and its deterministic tests.
- No credentials/accounts were provisioned, no adapters enabled, no external requests or balance probes were sent, no credits consumed, no paid service activated and no production deployment occurred.


## 2026-12-28 — PR #2250 merged: provider deployment wiring

PR #2250 merged at `34977b42eefd848170e89fd6c829fdbfd4d67f20` from exact tested head `aeb6317db9e57f8f174686046c89269065dd9467`.

- Added a Group-owned default provider registry factory for You.com Primary and Exa Lite Fallback. Both stay disabled by default and require explicit deployment-injected secrets plus positive readiness/health/conformance to enable.
- No account, secret, provider policy, disclosure, account quota, external request, credit use, paid billing or deployment was provisioned by this change.
- Exact-head Enterprise Batch, Async Provider Usage, Contract Tests, PostgreSQL Conformance, D03 Evidence Capture, Trade Discovery Evidence Chain, Census and Project Activity Ledger checks succeeded.
- This closes the missing adapter-to-registry deployment wiring seam; dynamic circuit breaker and partial-subset disclosure remain separate work.


## 2026-12-28 — PR #2251 merged: durable adaptive provider circuit breaker

PR #2251 merged at `5c1195a17189512f8c92feeefdc125ca8fd9d890` from exact tested head `1f1e5fb10305cbeb2fefe480e8a000c4f110318a`.

- Added durable account/provider/service-scoped CLOSED/OPEN/HALF_OPEN state with PostgreSQL row locks and migration `0003_create_provider_search_circuit_states.sql`.
- Governed Search blocks an open circuit before usage reservation/provider I/O, increments only on verified provider rate-limit responses, and resets on successful verified responses. Half-open recovery is a single bounded lease on a real authorized request; no health probes.
- TIA PostgreSQL Search composition wires the circuit store for configured provider account references. No provider credentials, activation, external calls, credits, paid usage or deployment.
- Exact-head Async Provider Usage, Enterprise Batch, PostgreSQL Conformance, Contract, Operational Acceptance, D03 Evidence, Trade Discovery, Census and Activity Ledger checks passed.
- Remaining pre-live: exact subset disclosure/retry, usage estimate/invoice reconciliation, deployment configuration validation and smoke-test runbook.


## 2026-12-28 — PR #2252 merged: exact fallback subset disclosure preparation

PR #2252 merged at `dc57efdcba9b6d04f84c68d27b1c309b5cfaca47` from exact tested head `8341d03e24f09a3bfed86b7d572d938cc95466bc`.

- Added a fallback-only exact subset disclosure preparation path and authenticated API endpoint. Its distinct plan digest binds original plan identity plus exact selected query IDs and complete query payloads; unknown/duplicate IDs and changed query content are rejected.
- Foundation approval and evidence are prepared for the exact fallback provider/service and subset task. Preparation itself performs no provider invocation and no usage reservation.
- The subset run endpoint is deliberately not implemented: the prior run/query coverage is ephemeral, so there is no server-verifiable evidence that client-selected query IDs are incomplete. A future execution path must bind to an attested prior-run coverage record and its exact incomplete query IDs.
- Exact-head Enterprise Batch, PostgreSQL Conformance, Operational Acceptance, D03 Research Integration, DB2-L Census, W1 D05 Census and Project Activity Ledger checks all succeeded (#52375338659, #52375338793, #52375338712, #52375338745, #52375338663, #52375338634, #52375338703 and #52375329537).
- No credentials, provider activation, external calls, usage reservation, credit consumption, paid usage or production deployment occurred.

## 2026-12-28 — PR #2253 merged: You.com cost-basis persistence and billing reconciliation review

- Merge commit: `4d3e54889535007a0bad6735ea1f12b0b601aff2`; documentation-only review.
- Identified an end-to-end provenance gap: You.com adapter/verifier labels X-YDC-Usage estimated_cost_usd as `PROVIDER_ESTIMATE`, but the governed executor passes only amount/units to usage settlement. PostgreSQL/SQLite reservation records and provider-usage outbox store `actual_cost` without preserving `cost_basis`; Foundation usage projection/digest likewise omits the basis.
- Consequence: after persistence/restart/reporting, a consumer cannot reliably distinguish a provider estimate from provider-reported final cost. This does not establish any actual overcharge or final invoice amount.
- Review defines the next implementation slice: preserve immutable cost basis through receipt → usage reservation → outbox → Foundation audit digest and internal reporting; keep later authenticated account-period invoice/billing evidence as separate append-only evidence. No aggregate invoice should be arbitrarily allocated to requests.
- No You.com balance/invoice API is assumed to exist; exact provider source, granularity, authentication, terms and semantics must be verified before integration. No account access, credentials, live API, credit use, paid billing, auto-recharge or deployment occurred.
- Project Activity Ledger for the docs PR #52377394839 — success.


## 2026-12-28 — PR #2254 merged: provider usage cost-basis persistence

PR #2254 merged at `8870bc7aca7fb9c224df2984aa93d771de238db3` from exact tested head `63ec849c1fd3f095208839a6d34d118a4b91f88a`.

- Preserved `ProviderUsageReceipt.cost_basis` through governed settlement, SQLite/PostgreSQL reservation persistence, provider-usage audit outbox and Foundation audit v3 digest/projection; TIA provider-tool settlement audit also binds the basis.
- Added PostgreSQL migration `0004_add_provider_usage_cost_basis.sql` and SQLite additive initialization migration. Legacy records remain NULL/UNKNOWN; no historical cost is relabelled. Supported values: PROVIDER_REPORTED, PROVIDER_ESTIMATE, FIXED_RATE_ESTIMATE, ZERO_COST, UNKNOWN.
- Exact-head 13/13 checks passed, including dedicated PostgreSQL conformance, Enterprise Batch, Operational Acceptance, provider integration, async usage, reconciliation/outbox, contract tests, both censuses and both append-event checks.
- You.com request-time `estimated_cost_usd` remains PROVIDER_ESTIMATE. Invoice/balance reconciliation is not implemented and must use separate authoritative account-period evidence; never overwrite a request estimate or arbitrarily allocate an aggregate invoice.
- Remaining pre-live engineering: durable Research Run Coverage sufficient to prove exact incomplete query IDs for subset retry; provider estimate-to-authoritative-billing reconciliation; end-to-end deployment configuration validation and bounded live smoke-test runbook. Research Lead persistence remains separately gated by classification, retention, freshness and source-rights decisions.
- No account/credential provisioning, provider activation, live calls, balance/invoice retrieval, credit use, paid usage, auto-recharge or production deployment.


## 2026-12-28 — PR #2256 merged: Research Run Coverage persistence decision packet

PR #2256 merged at `aa584bab2c5d15cef3800291525628d964c432de` from exact tested head `5912f53731ed3417dd6df7a488da0221101b44de`.

- Added a decision packet for a minimal payload-free `TIAResearchRunCoverage` record so a future subset retry can be based on server-verifiable prior-run incomplete query IDs, not a client-supplied failure list.
- Separates operational coverage from Research Lead history and D03 evidence. Proposed lineage includes exact scope/request version, plan/payload digest, provider/service, disclosure evidence, query-ID state sets, bounded failure codes, usage references and timestamps. No raw query text, result content, snippets, titles or URLs.
- Owner decisions remain open: classification, audience/purpose, retention/legal hold, freshness and provider/source metadata-storage rights. BUSINESS_CONFIDENTIAL is a proposal only. No TTL, retention or deletion rule is inferred.
- Keep current ephemeral discovery active and productive. Durable coverage persistence and exact subset execution remain blocked pending the decisions and subsequent D02 implementation/acceptance.
- Exact-head Enterprise Batch and both append-event checks passed. No runtime/schema/API/provider/production behavior changed.


## 2026-12-28 — PR #2257 merged: provider billing reconciliation evidence review

PR #2257 merged at `a3413c71814f280bccb2906715f82887cd72efeb` from exact tested head `7fcd2bd36a46628e7580dd26ec8819087dc8227b`.

- Added current official-doc review for provider-period billing evidence. You.com exposes per-request estimated SKU usage, account balance snapshots and rate-card list prices; the reviewed public docs do not document historical per-key usage/invoice retrieval APIs. Exa documents a gated Team Management API for per-key period usage totals and breakdown, with a 180-day lookback and dedicated service key.
- Exa's Team Management response field `api_key_id` is the API key secret despite its name; future ingestion must redact it and use the stable public ID.
- Keep evidence types separate: per-request receipt, provider-key period report, account balance snapshot, rate card and invoice/statement. Aggregates do not settle or overwrite individual requests.
- Exact-head Enterprise Batch and both append-event checks passed. Documentation only; no provider/account access or billing call occurred.
- Next implementation requires approved read-only billing source/access and policy for account/key metadata. No credentials, Team Management enablement, billing API calls, credit consumption, paid usage or production change.


## 2026-12-28 — PR #2258 merged: provider decision-record refresh

PR #2258 merged at `2faea0c23b87bd7e0cead6d69a2d212d2a6c668e` from exact tested head `c590b03541b144bf82e2bfa7de8773bdea6471bd`.

- Marked the You.com cost-basis implementation gap closed by #2254 and updated the source qualification path for period billing evidence.
- Refreshed the provider comparison decision: You.com Web Search Primary / Exa Search Lite Fallback is Owner-approved and reversible; no provider activation or account setup is implied.
- Exact-head Enterprise Batch and both append-event checks passed. Documentation only; no provider billing access, credentials, live calls, credits, paid usage or deployment.
