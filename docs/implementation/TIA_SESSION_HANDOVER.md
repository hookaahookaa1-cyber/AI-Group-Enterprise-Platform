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

- PR #2175 merged to `main` as `2fdb3e5f0dd7d5b2edd41b85623af3ccbac03260`; exact validated head `85ffbf56878684ec45a9ab6111aef8c45f67c91a`.
- Updated the canonical Intake mapping-writer crosswalk and write-authority contract with current typed-audit/source-outbox findings.
- Current code includes `FoundationAuditAppendPort` and `PostgreSQLFoundationAuditStore` on the existing authoritative `audit_events` table. Do not create a parallel Foundation audit store.
- TIA ToolBroker has a source-owned outbox + post-commit typed Foundation relay + exact read-back pattern, but its code is fixed to `tia.tool.invoke` and is not a drop-in Intake adapter.
- Direct staged append through generic `PostgresRepositoryUnitOfWorkFactory` is not established: its `postgres-uow:<uuid>` reference differs from Foundation's connection/XID-bound `pg-uow:<connection-id>:<xid>`.
- Candidate Intake path for D02/W1 review: atomically persist mapping revision + immutable source audit intent in one TIA transaction, then relay via exact Foundation typed append/read-back; preserve PENDING/DELIVERED/QUARANTINED and UNKNOWN. This is a candidate only; no cross-store atomicity or W1 acceptance is claimed.
- Exact-head Project Activity Ledger run `51868444123` succeeded. No code tests or Enterprise Batch Acceptance are claimed; documentation-only.
- Issue #2170 remains OPEN/BLOCKED; proposed permission and producer action remain unregistered/unapproved. W0/W1, DB2-L, D03 and TIA Production gates unchanged; runtime remains `NON_ACTIVATABLE`.

## 2026-12-26 — PR #2174 merged: separate mapping permission and producer event

- PR #2174 merged to `main` as `cb7e574af33de7376261734a19cbd41636384349`; documentation-only amendment to `docs/implementation/TIA_INTAKE_PAYLOAD_MAPPING_PERMISSION_D05_DECISION_REQUEST_2026-12-26.md`.
- Reconciled exact current D05 action lists: D05-W1-EC08-001 and D05-W1-FND062-001 enumerate bounded TIA actions only; unlisted actions remain UNKNOWN / NOT_PROVABLE.
- Clarified that `tia.intake.payload_mapping.write` is the proposed permission capability, not an approved audit producer action. Recommended separate candidate business event `tia.intake.payload_mapping.create`, resource `tia_intake_payload_mapping_set`, for explicit D05 confirmation/amendment/rejection.
- Authorization denial remains a Foundation EC-02 outcome; a TIA business producer event is only emitted after the canonical application's terminal write outcome, and only after exact D05 disposition.
- Exact-head Project Activity Ledger run `51868309325` succeeded. No code tests or Enterprise Batch Acceptance are claimed; documentation-only.
- Issue #2170 remains OPEN/BLOCKED. No permission catalogue registration, activation, role mapping, grant, audit producer, code/schema/API, persistent write, provider transfer or production activation occurred. W0/W1, DB2-L, D03 and TIA Production gates unchanged.

## 2026-12-26 — PR #2173 merged: canonical Intake mapping-writer boundary

- PR #2173 merged to `main` as `8d6e95c810c25efe07092c3173c9f5e3ea48c3fa`; documentation-only source crosswalk: `docs/implementation/TIA_INTAKE_MAPPING_WRITER_CANONICAL_APPLICATION_BOUNDARY_CROSSWALK_2026-12-26.md`.
- Current-main source review identifies existing `TIAApplication` in `src/tia/application.py` as the canonical authenticated TIA facade. Extend it for narrowly scoped Intake operations; do not create a parallel TIA application service.
- Intake signal and payload-mapping PostgreSQL repositories currently sit outside the facade. No production mapping writer was identified; `save_for_request` accepts caller-supplied classifications and does not authenticate the writer.
- Existing `TIAApplication._audit` is legacy UUID-based audit and lacks typed append acknowledgement/read-back/correlation receipt. Do not claim same-UoW atomicity by reusing it. W1/D02 transaction-reference and typed-audit acceptance remain prerequisites.
- Proposed mapping permission `tia.intake.payload_mapping.write` remains unregistered, inactive and ungranted. D05 must disposition exact EC-02 authorization action, EC-04 catalogue lifecycle and EC-08 mapping-set producer event. EC-03 Owner approval remains separate.
- PR #2173 Project Activity Ledger passed on exact head `ea7f304951e189a813fa25200e5e2f15c3edb2d3`; no full Enterprise Batch Acceptance or code tests are claimed. Documentation-only merge; no code/schema/migration/API/permission/producer/persistent write changed.
- Issue #2170 remains OPEN/BLOCKED pending D05 and independent W1/#521, DB2-L/#1358, D03 source-policy/transfer-authority and TIA Production/#455 prerequisites. Runtime remains `NON_ACTIVATABLE`.

## 2026-12-26 — PR #2172 merged: D05 mapping permission decision request

- PR #2172 merged to `main` as `e9747e959946759897c88eefb13b53d7479f6fee`; documentation-only decision request: `docs/implementation/TIA_INTAKE_PAYLOAD_MAPPING_PERMISSION_D05_DECISION_REQUEST_2026-12-26.md`.
- It asks D05 to disposition proposed `tia.intake.payload_mapping.write`, exact Business scope/resource semantics, EC-02 authorization evaluation, EC-04 catalogue lifecycle, EC-08 mapping-set producer classification, Owner-reserved status, later role/grant prerequisites and audit/transaction behavior.
- This is a prepared request, not a D05 decision. EC-02/EC-04 class boundaries do not approve the individual permission or a grant; EC-08 event classification remains explicitly open.
- PR #2171 contract remains merged at `69cf5e57bddc3cc3ce91e68fa8744e05da2844d1`. The proposed action remains unregistered, inactive and ungranted. Existing `tia.intake.task.enqueue` remains unchanged and separate.
- Issue #2170 updated with both merged artifacts and remains OPEN/BLOCKED pending formal D05 disposition. No source code, schema, migration, permission catalogue state, role mapping, grant, production write, provider call or external transfer changed.
- Next: D05 decision on the exact action and audit mapping; then only the separately governed catalogue DRAFT/Owner activation/role mapping/grant sequence as applicable. After authority is resolved, resume canonical Intake writer implementation planning.
- Production gates unchanged: W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

## 2026-12-26 — PR #2171 merged: dedicated Intake payload-mapping write-authority contract

- Owner approved preparing a dedicated mapping-write permission design, separate from `tia.intake.task.enqueue`, with contract review before any activation or grant.
- PR #2171 merged to `main` as `69cf5e57bddc3cc3ce91e68fa8744e05da2844d1`; documentation-only, one new contract: `docs/implementation/TIA_INTAKE_PAYLOAD_MAPPING_WRITE_AUTHORITY_CONTRACT_2026-12-26.md`.
- Proposed identifier: `tia.intake.payload_mapping.write`. It is not registered, activated or granted. The PR does not change source code, schema, migration, API, permissions, runtime or production data.
- Contract defines exact Business-scope authorization with fresh Foundation `TrustedRequestContext`, canonical Intake application ownership, parent/request/evidence readback, source-policy-derived per-leaf classification, immutable mapping-set versions, idempotency, caller-owned transaction + append-only audit, and verified task-host consumption.
- Reconciled Foundation/D05 boundaries: permission catalogue definition lifecycle is EC-04; role-permission mapping and individual grants are EC-02; Owner approval evidence remains EC-03. Existing EC-02/EC-04 class decisions do not approve this individual permission or a grant. The proposed action requires exact D05 disposition before catalogue registration; Owner-only activation and later role/grant steps remain separate.
- Existing `tia.intake.task.enqueue` permission remains unchanged and cannot substitute for mapping-write authority. Existing enqueue activation helper must not be copied to auto-activate the new action.
- No tests were run for this documentation-only PR; PR #2171 was merged after mergeability confirmation. No production permission catalogue readback, registration, activation, grant, mapping writer, schema, migration, provider call, external transfer or production activation occurred.
- Issue #2170 remains OPEN/BLOCKED pending formal Foundation/D05 action disposition and subsequent implementation gates. D03 production `SourcePolicyVerifier` and `ModelProcessingSourceAuthorizer` remain separate prerequisites.
- W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.

## 2026-12-26 — Issue #2170 opened: trusted Intake mapping writer

- Opened issue #2170: `https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/2170`.
- Current repository search found `PostgreSQLIntakePayloadMappingRepository.save_for_request` called from tests only; no production application-service writer was identified in the search. The repository method accepts field classification without Foundation trusted context/permission, while the downstream planner carries that classification through.
- Permission inventory: the only specific TIA Intake permission found is `tia.intake.task.enqueue`, which covers enqueueing an Intake request/task with D03 provenance; it does not explicitly cover mapping creation and expressly excludes model processing, evidence transfer, provider invocation and task execution. No dedicated mapping-write permission was found. Do not reuse enqueue permission by inference; #2170 requires a separate Owner/D05/Foundation decision if no existing action covers mapping writes.
- #2170 scopes the next implementation: identify canonical Intake service, authenticate mapping writes under an explicitly approved action, re-read exact scoped parent/evidence records, derive classification from approved policy/trusted facts, preserve immutable mapping revisions and audit in caller-owned transaction, and bind mapping provenance to task manifest/runtime.
- No new permission or schema is authorized by the issue. If no existing permission applies, stop for the required governance decision. D03 SourcePolicyVerifier and ModelProcessingSourceAuthorizer remain separate prerequisites.
- No provider calls, external transfer, credentials, paid use, deployment or production activation. Runtime remains `NON_ACTIVATABLE`.

## 2026-12-26 — PR #2169 merged: classification enforcement reconciliation

- PR #2169 merged to `main`: `57eeb9f362966cc3f01112355a86e423af613fdd`; exact-head Enterprise Batch Acceptance and Project Activity Ledger succeeded.
- Updated `docs/implementation/TIA_D03_PRODUCTION_AUTHORITY_GAP_INVENTORY_2026-12-26.md` to reflect Owner-approved classification policy `DEC-TIA-MVP-OPERATING-001` and WP-2/WP-3 application `DEC-TIA-WP2-WP3-CLASSIFICATION-001`.
- Current TIA code includes field-level `TaskPayloadProvenanceManifest`, complete payload-leaf coverage, payload digest binding, most-restrictive classification resolver and model-runtime classification floor. PRs #2166/#2167 bind the exact same D03 resolver composition to the routed runtime and authenticated Intake host.
- Remaining trust gap: `IntakeTaskPayloadFieldMapping.classification` is passed through by the planner; it is not independently derived there from source rights/D03 policy evidence. `PostgreSQLIntakePayloadMappingRepository.save_for_request` accepts mappings/classification without a `TrustedRequestContext` or permission check. A later scope-authorized read and immutable stored row do not authenticate the writer or prove classification correctness.
- D03 `SourcePolicyVerifier` and `ModelProcessingSourceAuthorizer` still lack concrete production implementations. D03 transfer authorizer does not itself receive effective whole-payload class; end-to-end guarantee relies on exact task manifest/resolver, trusted mapping producer and runtime route floor. Composition identity is closed; policy authority is not.
- No source-code change was made in PR #2169; documentation only. No live Gemini invocation, external data transfer, credentials, paid usage, deployment or production activation.
- W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED; #417 remains OPEN.

## 2026-12-26 — PR #2168 merged: D03 production authority gap inventory

- PR #2168 documentation-only inventory merged to `main`: `07adec149d4e7e0c334893dc1ca3210892d23e4d`.
- Canonical report: `docs/implementation/TIA_D03_PRODUCTION_AUTHORITY_GAP_INVENTORY_2026-12-26.md`.
- It records that no concrete production `SourcePolicyVerifier` or `ModelProcessingSourceAuthorizer` was found; existing protocols/service paths and synthetic test doubles do not constitute production authority.
- It separates Foundation identity/scope authorization, D03 source/evidence authority, D05 legal/source-policy ownership, Group classification/destination policy, evidence storage guarantees and audit durability.
- It defines one synthetic acceptance matrix and required point-of-use freshness/revocation/destination checks. No policy implementation, runtime behavior, permission, schema, provider, credential, external transfer, paid use, deployment or production activation was added.
- PR #2168 exact-head Project Activity Ledger and Final Enterprise Batch Acceptance both passed.
- D03 remains manual-only; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`. W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED.

## 2026-12-26 — PR #2167 merged

- PR #2167 merged to `main` via squash commit `3afd87b3d1bb2c58079fbd76891aa2bed7425731` from exact validated head `d9bffea6d888e53a058cfb9eb2e483fcfb8c0394`.
- Exact-head CI passed all six workflows: TIA Agent Runtime Tests, TIA PostgreSQL Persistence Conformance, W1 D05 AST Audit Producer Census, TIA DB2-L AST Census, Project Activity Ledger and Final Enterprise Batch Acceptance.
- `AuthenticatedIntakeTaskHost` now requires the exact same `PostgreSQLD03TaskProvenanceComposition` object held by the routed runtime; mismatched enqueue provenance vs execution resolver fails closed. Two missed positive/permission test fixtures were updated after CI exposed the missing runtime argument; rerun exact-head suite passed.
- No D03 production SourcePolicyVerifier or ModelProcessingSourceAuthorizer was implemented. No live Gemini call, external transfer, credentials, paid use, deployment or production activation. Runtime remains `NON_ACTIVATABLE`.
- Production gates remain separate: W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 26 December 2026 (Intake/runtime D03 identity):** PR #2166 merged at `c19383e697758418e127390f1d2caa9fe6b950fe`; exact-head runtime, PostgreSQL conformance, Enterprise Batch, DB2-L census, W1 D05 census and Project Activity Ledger checks passed. Follow-up PR `feat/tia-intake-runtime-provenance-identity-guard-2026-12-26` requires AuthenticatedIntakeTaskHost to share the exact `PostgreSQLD03TaskProvenanceComposition` held by the routed runtime, closing the enqueue-plan vs execution-resolver composition seam. Runtime remains NON_ACTIVATABLE. D03 concrete SourcePolicyVerifier and model-processing transfer authorizer remain unimplemented/injected prerequisites; no live Gemini request or provider transfer. See `docs/implementation/TIA_INTAKE_RUNTIME_D03_PROVENANCE_IDENTITY_GUARD_2026-12-26.md`.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 26 December 2026 (D03 provenance/runtime composition):** PR #2165 merged at `d5322a6dc330b3022f90630f7d2f9c0199c42fe3`; Enterprise Batch Acceptance, Project Activity Ledger and append-event checks all succeeded on its exact head. Current-main source review found the authenticated Intake/D03 provenance pipeline already includes immutable PostgreSQL task provenance plans, D03 byte-readback and exact-task classification attestation, but PostgreSQL runtime composition did not enforce that the routed executor used the same provenance resolver. PR in progress: `feat/tia-postgres-d03-provenance-runtime-binding-2026-12-26`; it adds exact composition identity checks and focused tests, retaining NON_ACTIVATABLE. See `docs/implementation/TIA_D03_PROVENANCE_POSTGRES_RUNTIME_BINDING_2026-12-26.md`. Concrete production D03 SourcePolicyVerifier and production byte reader remain absent/gated; W0 ACTIVE, W1/#521 OPEN/BLOCKING W2, DB2-L/#1358 and TIA Production/#455 OPEN/GATED.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 26 December 2026 (RFQ transaction / approval / typed-audit design):** PR #2164 merged as `32b7a3e24594e56e04a02c0ddfe61a3e21614c96`. Exact-head Project Activity Ledger and Final Enterprise Batch Acceptance succeeded; the enterprise batch included the D01-D09 acceptance suite. New docs-only design proposal: `docs/implementation/TIA_RFQ_TRANSACTION_APPROVAL_TYPED_AUDIT_CONTRACT_2026-12-26.md`. It defines (a) an explicit canonical PostgreSQL UoW ↔ Foundation connection/XID transaction-reference binding, (b) EC-03 approval binding to exact RFQ version + lineage + digest, and (c) a stable TIA EC-08 typed RFQ audit producer with D04/D05 acceptance still open. No code/schema/API/permission/persistent write/audit producer/approval behavior/external dispatch/production activation was changed or authorized. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN / GATED; PostgreSQL Agent Runtime NON_ACTIVATABLE.

**Updated:** 2026-12-26, after RFQ lineage current-main compatibility crosswalk  
**Current main baseline:** b09a0087dba4d26e9309a8920bfbfb64f713c99b  
**Latest merged PR:** #2163 — handover/checkpoint refresh after PR #2162

## 0. Latest continuation override — RFQ lineage crosswalk prepared

- PR #2163 merged to main as `b09a0087dba4d26e9309a8920bfbfb64f713c99b`; its Project Activity Ledger and all Final Enterprise Batch Acceptance steps succeeded.
- Added design/source review `docs/implementation/TIA_RFQ_MATCH_LINEAGE_CURRENT_MAIN_COMPATIBILITY_CROSSWALK_2026-12-26.md` on a documentation-only branch/PR.
- Key correction to earlier review: PostgreSQL `FoundationAuditAppendPort` implementation now exists on the existing Foundation `audit_events` system-of-record table; do not rely on the stale 21-Dec gap review's statement that no PostgreSQL typed implementation exists.
- New concrete integration gap: generic `PostgresRepositoryUnitOfWorkFactory` emits `postgres-uow:<uuid>`, while `PostgreSQLFoundationAuditStore.current_transaction_ref()` emits a connection/XID-bound `pg-uow:...` reference and validates it. A common transaction-reference bridge/owner contract is needed before typed audit can join the future RFQ UoW.
- RFQ handoff still uses legacy `_audit`; no RFQ-specific typed envelope identity/field mapping is established. Current `APR-RFQ-{rfq_id}` approval request does not bind exact RFQ version + lineage ID + content digest. RFQ persistence remains a versioned current projection, not append-only revision history.
- Crosswalk is design-only. No schema/repository/API/audit/approval changes or persistent writes. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN / GATED; Agent Runtime NON_ACTIVATABLE.
- Next: review the transaction-reference bridge and RFQ EC-03 approval binding as two explicit contracts; then update the bounded implementation plan only after D01/D04/D05/Foundation/Architecture-Security and DB2-L conditions are evidenced. No implementation before gates and separate Owner authorization.

---

**Updated:** 2026-12-26, after PR #2162 RFQ match-lineage contract proposal merged
**Current main baseline:** f3db5bf12962a5bb13d7cdb7cf187ae55e3052ef
**Latest merge:** PR #2162 — design-only RFQ match-lineage persistence contract

## 0. Latest continuation override — PR #2162 merged

- PR #2162 merged to main as `f3db5bf12962a5bb13d7cdb7cf187ae55e3052ef` from exact validated head `8417132d80f5a84e3b1f2ebc967bd6388a7d6153`.
- Exact-head Project Activity Ledger run `51853621443` and Final Enterprise Batch Acceptance run `51853621536` completed successfully. The enterprise batch job completed all listed steps successfully.
- Added `docs/implementation/TIA_RFQ_MATCH_LINEAGE_PERSISTENCE_CONTRACT_PROPOSAL_2026-12-25.md`: immutable RFQ-version lineage, exact match/evidence snapshots, approval binding to RFQ version + lineage + digest, one caller-owned transaction for RFQ/lineage/audit, CAS/idempotency/recovery, and explicit legacy no-fabrication handling.
- Design only. No schema, migration, repository, persistent write, API, permission, audit producer, approval dispatch, supplier messaging, RFQ dispatch or production activation. W1/#521, DB2-L/#1358 and TIA Production/#455 remain blocking/gated; W0 remains ACTIVE / NOT CLOSED; PostgreSQL Agent Runtime remains NON_ACTIVATABLE.
- Next: review the proposal against the actual current Group D05/W1 audit contract, Foundation identity/scope authorization, DB2-L transaction/migration conventions and existing approval binding before any implementation proposal. Build a bounded contract crosswalk with exact source references, confirmed reusable primitives, gaps, and acceptance evidence. Do not implement persistence until all gates are accepted and the Owner explicitly authorizes the scoped change.

---

**Updated:** 2026-12-25, after PR #2161 documentation sync  
**Current main baseline:** 95943ca0c301c06688ce6c7364e049b32369528c  
**Latest feature merge:** PR #2160 — exact match/evidence-preserving RFQ preparation composition

## 0. Latest continuation override — PR #2161 and RFQ lineage proposal

- PR #2161 merged to `main` as `95943ca0c301c06688ce6c7364e049b32369528c`; documentation-only sync after PR #2160. Exact-head Project Activity Ledger and Final Enterprise Batch Acceptance succeeded.
- PR #2160 remains the latest feature implementation: pure `RFQDraftPreparationPacket` composition; deliberately non-persistable because existing RFQDraft storage drops match/evidence lineage.
- New design proposal: `docs/implementation/TIA_RFQ_MATCH_LINEAGE_PERSISTENCE_CONTRACT_PROPOSAL_2026-12-25.md`. It specifies immutable RFQ-version-to-lineage binding, exact match/evidence snapshots, atomic RFQ+lineage+audit write, approval binding to exact version/digest, CAS/idempotency/recovery and legacy no-fabrication handling.
- The proposal is DESIGN ONLY and authorizes no schema, repository, persistent write, API, permission, audit producer, approval dispatch or production activation. It closes no gate.
- Continue with review against W1/D05, DB2-L and current approval/audit primitives; do not implement persistence until W1/#521, DB2-L/#1358 and TIA Production/#455 are accepted and Owner authorization is explicit.

**Updated:** 2026-12-25, after PR #2160 (match-to-RFQ preparation composition)  
**Current main baseline:** aa88924b9b7a5535b32e794999901a015ed6a604  
**Latest feature merge:** PR #2160 — exact match/evidence-preserving internal RFQ preparation packet

## 0. Latest continuation override — PR #2160 merged

- PR #2160 merged to `main` as `aa88924b9b7a5535b32e794999901a015ed6a604`, from exact validated head `a1f51b8e11d1548acfd33bdddff5af1a20842c78`.
- Added `RFQDraftPreparationPacket` / `build_rfq_draft_preparation_packet` as a pure composition of an exact-scope `TradeMatchPacket`, the matching `CounterpartyProfile`, a human-authored new `RFQDraft`, and all referenced evidence records.
- Enforces exact request/scope/counterparty identity, request buyer/seller direction, potential-match state, active counterparty status, new unsubmitted draft state and complete same-scope evidence references. Preserves the full match packet, product identity reference, capability assertion IDs and evidence references.
- Exact-head CI all succeeded: TIA Operational Acceptance, TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, W1 D05 AST Census, TIA DB2-L AST Census and Project Activity Ledger.
- Important limit: packet is deliberately non-persistable. Existing `RFQDraft` storage does not retain match/evidence lineage; no repository/schema/API/permission/audit/UI integration, approval submission or dispatch was added. Functional assessment is performed under DEC-AUTH-005 without an independent-human gate; Owner approval remains where reserved. No commercial terms are inferred.
- Next: prepare the bounded persistence/API/audit contract for durable RFQ match lineage only after W1/#521, DB2-L/#1358 and TIA Production/#455 gates are accepted. In parallel, continue the D07 association implementation contract and AD-058 gateway boundary design without runtime activation.

**Updated:** 2026-12-25, after PR #2158 (negotiation proposal/event domain)  
**Current main baseline:** 93c61b3d42c34340c7d5e6debea348e929e579f7  
**Latest feature merge:** PR #2158 — non-binding NegotiationProposal / NegotiationEvent pure domain

## 0. Latest continuation override — PR #2158 merged

- PR #2158 merged to `main` as `93c61b3d42c34340c7d5e6debea348e929e579f7`, from exact validated head `453fc378d2c00eae70707ef37010b9fb8b7201c1`.
- Added immutable `NegotiationProposal` / `NegotiationTerm`, append-only `NegotiationEvent` timeline, exact immutable OfferRevision ID linkage, and strict identity/scope, event-order, clarification/counterproposal linkage and lifecycle validation.
- Supplier quote revisions remain distinct from buyer/TIA/supplier counterproposals. `PROPOSAL_ACCEPTED_FOR_NEXT_STEP` is workflow-only and is not legal acceptance, contract, order, payment or shipment authority.
- Exact-head checks all succeeded: TIA Operational Acceptance, TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, W1 D05 AST Census, TIA DB2-L AST Census and Project Activity Ledger. PostgreSQL Conformance run #51851561122 completed successfully. This is code/test evidence, not production acceptance.
- Scope remains pure non-persistent domain: no repository, schema/migration, authenticated API, permission/audit producer, UI, external message, RFQ dispatch, expiry enforcement or production write behavior.
- Current main baseline is now `93c61b3d42c34340c7d5e6debea348e929e579f7`.

**Updated:** 2026-12-25, after PR #2156  
**Repository:** hookaahookaa1-cyber/AI-Group-Enterprise-Platform  
**Current main baseline at handover:** 5bced0918bd775c848e28028e068aed2a0d54d71  
**Latest feature merge:** PR #2156 — feat(tia): add immutable supplier offer revision domain  
**Architecture authority:** AI Group is the shared enterprise intelligence/orchestration engine; TIA is the trade-domain application. Do not duplicate Group capabilities in TIA.

## 1. Owner's outcome

Deliver one operative import/export/cross-trade commercial journey:

1. Create a request from buyer or seller perspective.
2. Understand the request and clarify only what is needed at the current stage.
3. Research approved sources through AI Group D03 and preserve evidence/provenance.
4. Discover and assess the opposite commercial party.
5. Match buyer and seller with transparent fit, evidence and open questions.
6. Prepare RFQ/inquiry, obtain required approval, send only through an explicitly approved transport.
7. Receive supplier/buyer responses and attachments, correlate them to the request/RFQ/counterparty, and capture offers and revisions.
8. Compare offers and terms, support negotiation, and record the selected opportunity using canonical Group D07.
9. Route legal, finance, customs, tax and operational reviews to their authoritative Group owners.
10. Keep agreement, purchase/sale commitment, payment, shipment and fulfillment as separate authorized states.

The three pilot archetypes remain:
- Polish apples import into Egypt.
- Egyptian coal export.
- Crude fish oil cross-trade with a China buyer and supplier search in Peru, Morocco and Mauritania.

Cross-trade geography must always keep supplier country, goods origin, buyer country, destination and transit countries separate. Never infer an Egypt transit leg.

## 2. Current verified implementation

### Merged PR #2153 — operating capability matrix
- Added docs/implementation/AI_GROUP_TIA_OPERATIVE_TRADE_LIFECYCLE_GAP_MATRIX_2026-12-25.md.
- Separates AI Group shared capabilities from TIA trade-domain ownership.
- Records existing implementation, partial composition, missing capabilities and hard gates.
- Corrected the audit after deeper source inspection: TIA↔D03 project linking, layered research planning, read-only coverage, receipt binding and synthetic evidence composition already exist. Do not rebuild them.

### Merged PR #2154 — evidence-led buyer/seller matching
- Added pure immutable match packets and a deterministic match assessment.
- Buyer-first requests assess supplier-side capability signals.
- Seller-first requests assess buyer-side market-gap signals with explicit buyer/importer/distributor role and evidence-backed demand/segment hypotheses.
- Balanced mode evaluates both sides separately.
- Uses exact product identity or explicitly confirmed aliases only.
- Outputs POTENTIAL_MATCH, INSUFFICIENT_EVIDENCE or REJECTED, with rationale, evidence references, warnings and unresolved gaps.
- No numeric score, ranking, qualification, verified availability, legal clearance, offer acceptance or deal commitment.
- TIA workspace now allows buyer_first, seller_first and balanced request direction; backend already supported these values.

### Merged PR #2155 — cross-repository conflict audit
- Added `AI_GROUP_TIA_CROSS_REPOSITORY_CONFLICT_AND_MVP_READINESS_AUDIT_2026-12-25.md` and reconciled provider scope, current status records, TIA/D07 ownership and AD-037 vs AD-058 communication boundaries.
- Updated DECISION_REGISTER, Master Execution Plan, Phase Tracker, README, data ownership register and historical TIA baseline labels.
- Issue #1053 now records the pure-domain implementation status. Superseded draft PRs #1793 and #1825 were closed; their relevant decision/history is retained.

### Merged PR #2156 — immutable supplier OfferRevision domain
- DEC-TIA-OFR-003 resolves OFR-03 for pure domain semantics under DEC-AUTH-004.
- Added immutable OfferRevision / OfferRevisionChain with explicit linear supersession, exact scope/identity, source evidence and timezone-aware capture metadata.
- Supplier revision_number is independent of Offer.version (optimistic record version); existing OfferFactEvidenceLink.offer_version is a record-version reference, not a supplier revision ID.
- Counter-offers remain separate future NegotiationProposal/NegotiationEvent records. No persistence, API, expiry enforcement, external communication or production write activation was added.

### CI evidence at PR #2156 exact head
- TIA Operational Acceptance: **355 passed, 14 skipped, 1 warning**.
- TIA PostgreSQL Persistence Conformance: **797 passed, 1 warning**.
- Final Enterprise Batch Acceptance: **1,082 passed, 0 failures, 0 errors, 16 skipped**.
- W1 D05 AST Audit Producer Census, TIA DB2-L AST Census and Project Activity Ledger: success.
- PR #2156 merged as `5bced0918bd775c848e28028e068aed2a0d54d71`.

These are code/test results, not production acceptance.
### Existing TIA commercial workflow
The TIA workspace already connects:
- request creation and progressive product-requirement assessment;
- discovery candidate review and counterparty promotion;
- evidence intake and verification;
- RFQ draft and approval handoff;
- manual structured offer intake;
- commercial analysis, risk review and persisted reporting.

Do not create a second commercial workflow or duplicate these engines. The match assessment from PR #2154 is currently pure/in-memory and is **not yet persisted, exposed through an authenticated API or surfaced in the workspace**.

### CI evidence at PR #2154 exact head
- TIA Operational Acceptance: **320 passed, 1 warning**; includes all 7 tests/test_tia_matching.py tests.
- Final Enterprise Batch Acceptance: **1,082 passed, 0 failures, 0 errors, 16 skipped**.
- Owner Dashboard Web Build: success.
- Owner Dashboard Playwright E2E: success.
- W1 D05 AST Audit Producer Census: success.
- TIA DB2-L AST Census: success.
- Project Activity Ledger: success.
- PR #2154 merged as 26d2e77b0464c9ca84067028122cb51cbe6d4064.

These are code/test results, not production acceptance.

## 3. Current boundaries and blockers

- W0 ACTIVE / NOT CLOSED; W1 / Issue #521 OPEN / BLOCKING W2; W2 BLOCKED / NOT ACCEPTED; W3–W7 NOT ACCEPTED.
- DB2-L / Issue #1358 OPEN / GATED; full PostgreSQL Agent Runtime remains NON_ACTIVATABLE.
- TIA Production / Issue #455 OPEN / GATED; parent program #510 OPEN; TIA model-provider adapter execution #417 OPEN; TIA DB3 resilience design #1529 OPEN.
- D03 effective retrieval posture is MANUAL-ONLY. DEC-TIA-2026-12-20-04 permits contract implementation and synthetic conformance only; no live HTTP retrieval, source activation, external transfer or production release.
- ProductServiceIdentity, CounterpartyCapabilityAssertion, TIAIntakeSignal, commercial-context records and the buyer/seller matcher are pure non-persistent domains. Persistence/API/integration and package acceptance remain open.
- TIA RFQ drafts and approval handoff exist; external dispatch and automated inbound mailbox/attachment ingestion do not. AD-037 is internal collaboration; external supplier/customer interaction must respect the separate AD-058 boundary. Telegram is not a supplier messaging gateway.
- Offer records have a version field and valid_until; current persistence still updates the same offer record. DEC-TIA-OFR-003 selects pure immutable supplier revision semantics, and PR #2156 merged the non-persistent OfferRevision/OfferRevisionChain domain. Offer.version is the optimistic record version, separate from supplier revision_number; current OfferFactEvidenceLink.offer_version is not a supplier revision ID. Persistent revision history, revision-aware evidence links, expiry evaluation and negotiation lifecycle remain unimplemented/gated.
- DEC-TIA-D07-LINKAGE-001 selects a conceptual many-to-many, non-authorizing TIA signal ↔ D07 opportunity association. Runtime association, exact-scope authorization and immutable link history remain unimplemented.
- Product/service identity has a TIA-scoped pure reference decision; AD-023 Group-wide product/service portfolio ownership and future shared identity/reuse remain an unresolved boundary before persistence or cross-Business reuse.
- Provider decisions are scoped: Cloud Run is the approved initial runtime target; Supabase PostgreSQL is the first TIA MVP DB target; Gemini Free is PUBLIC-only under DEC-TIA-WPA-002. Neon secondary is design-only under #1529. None authorizes deployment, live migration, paid use or production cutover.

## 4. Next execution sequence

1. **Reconcile status/authority records** using `AI_GROUP_TIA_CROSS_REPOSITORY_CONFLICT_AND_MVP_READINESS_AUDIT_2026-12-25.md`. Keep historical evidence but ensure DECISION_REGISTER, Master Plan, Phase Tracker, README and Issue #1053 describe the current code and scoped provider decisions.
2. **Complete the Offer revision package:** PR #2156 merged the pure immutable revision chain and tests. Next, design a separate non-binding NegotiationProposal/NegotiationEvent domain linked to exact offer revisions. Persistent revision history, expiry enforcement, repository/API and same-UoW current-projection updates remain gated; do not change the existing Offer persistence until W1/DB2-L/TIA Production acceptance.
3. **Connect match assessment to existing candidate review and RFQ draft flow** using current TIA request, product, capability, counterparty and evidence records. Keep it non-binding and non-persistent until the exact persistence/API/audit authorization contract is accepted.
4. **Prepare the D07 association implementation contract** from DEC-TIA-D07-LINKAGE-001; do not create a duplicate opportunity master, auto-promote a capability signal, or synchronize D07 lifecycle into TIA.
5. **Define the AD-058 external interaction gateway boundary** as a shared Group capability, with TIA owning trade-specific RFQ/offer content and correlation. Draft and synthetic-test only; live send/receive requires separate Owner approval and transport activation.
6. **Continue W1/#521, W2 entry, DB2-L/#1358, D03 authority and TIA Production/#455 closure in parallel.** Persistent/runtime production composition and external actions remain blocked until their respective gates and Owner approvals are satisfied.
## 5. Architecture and execution rules

- AI Group owns shared identity, authorization, audit, service catalogue, task/handoff/runtime, AI Gateway, ToolBroker, D03 research/evidence, communications gateway and shared decision primitives.
- TIA owns trade request semantics, product specifications, counterparty/trade roles, buyer/supplier matching criteria, RFQ/offer/negotiation semantics, commercial analysis and trade-specific logistics/customs calculations.
- Do not build a second Group task engine, source registry, evidence store, communications platform, audit store, Finance ledger or D07 opportunity master in TIA.
- Preserve provenance and distinguish USER_PROVIDED, SOURCE_VERIFIED, AI_INFERRED, SUPPLIER_CONFIRMED and UNKNOWN.
- Missing data may remain UNKNOWN while independent work continues. Never invent price, FX, freight, insurance, tariffs, taxes, customs or regulatory facts.
- Run compatible tests together and batch related changes in one PR. Never claim tests or production readiness without exact workflow evidence.
- Update this handover and docs/implementation/OWNER_EXECUTION_CHECKPOINT_2026-12-21.md after material merges.
- Owner approval remains required for paid spend/providers, credentials/key custody, live external data retrieval/transfer, sensitive permission widening, external correspondence/commitments, contracts/ownership changes, deployment/cutover/release and formal production gate acceptance.

## 6. Required resume procedure

At the beginning of the next TIA session:
1. Read this handover and the current OWNER_EXECUTION_CHECKPOINT_2026-12-21.md.
2. Read docs/implementation/AI_GROUP_TIA_OPERATIVE_TRADE_LIFECYCLE_GAP_MATRIX_2026-12-25.md and the relevant DEC/issue records.
3. Fetch live main, open PRs, issues #521/#1358/#455 and exact CI evidence; this handover is not a substitute for live state.
4. Continue from the next execution sequence above. Do not restart the architecture discussion or rebuild already-implemented D03/TIA links.


## 2026-12-26 — PR #2176 merged: Intake mapping D02/D01 audit-delivery decision packet

- PR #2176 merged to `main` as `090d9f4043acee9501ac61e59e4409d0151cfd7c`.
- Added `docs/implementation/TIA_INTAKE_MAPPING_D02_D01_AUDIT_DELIVERY_DECISION_PACKET_2026-12-26.md`.
- The packet requests producer-specific D02 decisions for Intake event identity, immutable projection, typed Foundation append receipt, exact primary read-back, transaction ownership, retry/restart and producer isolation; it requests D01 decisions for UNKNOWN/quarantine/reconciliation, operational ownership and caller-visible PENDING/DELIVERED semantics.
- It records the candidate source-owned mapping revision + immutable audit intent in one caller-owned TIA transaction, followed by a post-commit relay through the existing Foundation typed audit port. It does not claim cross-store atomicity or direct same-UoW Foundation append.
- It explicitly does not reuse ToolBroker's fixed `tia.tool.invoke` adapter and does not create a parallel audit store.
- Exact-head Final Enterprise Batch Acceptance passed (run `51868849212`); Project Activity Ledger passed (run `51868849220`); the additional append-event run `51868839416` passed. These are documentation/CI checks, not D02/D01/production acceptance.
- No application code, schema, migration, outbox, relay, audit producer, permission registration/activation/grant, persistent write, provider call, external transfer, deployment or production activation was performed.
- Issue #2170 remains OPEN/BLOCKED pending explicit D05/D02/D01/D04 and Foundation/Architecture-Security dispositions. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; D03 retrieval remains manual-only. W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED.

### Next execution after PR #2176

1. Capture exact D05 decisions for permission definition/lifecycle and the candidate EC-08 producer event/action/resource; do not treat the proposed permission as registered, active or granted.
2. Obtain D02's exact Intake producer identity/projection/append/read-back/transaction decision and D01's operational/caller-visible pending/unknown/quarantine decision; obtain D04 and Foundation/Architecture-Security acceptance.
3. Reconcile any formal decisions against the packet and #2170. If an authority is absent, keep the writer/outbox/relay unimplemented and raise the precise unresolved decision.
4. Once all applicable authorities and Owner implementation scope are explicit, implement one integrated authenticated mapping-writer/outbox/relay/verified-read package and run the consolidated negative/positive acceptance matrix. Do not implement a permissive interim writer.


## 2026-12-26 — PR #2177 merged: post-merge handover verification

- PR #2177 merged to `main` as `85c912bd460210dd66a4f0f4545627955ac348b1`; the exact head was `369d68b7a3a04734e9e20cdda87869752adf0da1`.
- Exact-head checks: Final Enterprise Batch Acceptance run `51869056372` SUCCESS; Project Activity Ledger run `51869056391` SUCCESS; append-event run `51869056391` SUCCESS. The earlier append-event run `51869048821` also succeeded.
- PR #2177 changed only this handover and the Owner Execution Checkpoint; it records PR #2176 and its decisions. This post-merge section closes the documentation loop by recording #2177 itself.
- Current-main D05 review confirms EC-08 approves only its enumerated TIA actions; `tia.intake.payload_mapping.create` is not among them and remains UNKNOWN / NOT_PROVABLE. The separate exact action `tia.request.requirements.update` has a bounded EC-08 / FOUNDATION_ONLY disposition, but it is a different operation and does not authorize Intake mapping writes.
- The proposed permission `tia.intake.payload_mapping.write` remains design-only: not registered, activated, role-mapped or granted. EC-04 catalogue lifecycle and EC-02 authorization/grant controls remain distinct; no inference from `tia.intake.task.enqueue` is permitted.
- Issue #2170 remains OPEN/BLOCKED. Intake-specific D02, D01, D04 and Foundation/Architecture-Security decisions remain prerequisites. No mapping writer, outbox, relay or producer event is authorized for implementation.
- W0 ACTIVE/NOT CLOSED; W1/#521 OPEN/BLOCKING W2; DB2-L/#1358 and TIA Production/#455 OPEN/GATED; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.

### Next execution

1. Obtain formal D05 disposition for the exact permission semantics and exact producer action/resource/event class; distinguish catalogue definition (EC-04), authorization/grant (EC-02), and any Owner-reserved lifecycle decision (EC-03).
2. Obtain the producer-specific D02 decision for immutable identity/projection, typed append receipt, authoritative read-back, source transaction ownership and retry/restart behavior; obtain D01 caller-visible PENDING/DELIVERED/UNKNOWN/QUARANTINED and operational ownership decisions.
3. Obtain D04 minimization/retention/lifecycle and Foundation/Architecture-Security trust-boundary acceptance. Until then, keep writer/outbox/relay and verified-consumption changes unimplemented.
4. Once all authorities and implementation scope are explicit, deliver the integrated authenticated writer + immutable mapping revisions + source intent/outbox + Foundation relay/read-back + verified task-host consumption as one bounded package, with one consolidated positive/negative acceptance run.
5. Continue W1/#521, DB2-L/#1358, TIA Production/#455 and D03 production-authority closure independently; preserve manual-only D03 retrieval and `NON_ACTIVATABLE` runtime posture.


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


## 2026-12-26 — TIA trade discovery/evidence chain and adaptive country intelligence merged

- PR #2198 merged to `main` as `76cd8f0ba757c99067df60ef5e5221458a63c309`. It consolidates the Group provider-neutral search contract, TIA request/lead projection, evidence-backed entity-resolution proposals, bounded source evidence acquisition planning, fetch-integrity validation, D03 evidence-capture adapter, and TIA claim-to-D03 finding adapter.
- The integrated discovery/evidence workflow #51991677381 completed with 125 tests: 109 passed and 16 PostgreSQL-only tests were skipped in that first targeted batch because no disposable PostgreSQL DSN was configured. The full PR #2198 acceptance checks subsequently passed, including the dedicated PostgreSQL conformance job #51991956423, enterprise batch, portable runtime, provider contracts, audit witness, D03 capture integration and trade-claim integration.
- PR #2186 merged to `main` as `356b06806455b0e8596cc3229f42b4bb74b1f9ad`. Its dedicated D03 source catalogue projection workflow #51992171621 passed 11 tests. Catalogue matching remains descriptive metadata only and does not grant retrieval.
- PR #2199 merged to `main` as `8663696b2046aa6e9fab470acb5737b206f54319`. It consolidates the adaptive product-led country map, expanded country-role taxonomy, D03 reviewed country-evidence projection, map-to-query-planner handoff, D03 catalogue-driven country/source discovery, sparse localized query handoff, and coverage denominator.
- PR #2199 adaptive country-intelligence workflow #51992363620 passed 56 tests. Its full PR acceptance checks also passed: enterprise batch, TIA discovery/provider contracts, PostgreSQL conformance, trade discovery/evidence chain, census and Project Activity Ledger.
- The earlier stacked PRs #2184–#2197 were integrated through their dependency branches; #2198 and #2199 are the consolidated mainline integration points. No independent GitHub review was available; no self-approval was recorded.
- Current implementation remains planning/projection and bounded adapter seams, not a live operational trade desk. Search responses remain LEAD_ONLY; D03 evidence capture remains CAPTURED until D03 verification; country/source catalogue matches do not authorize retrieval; entity-link proposals require review and are not auto-merged.
- Remaining material gaps: production D03 SourcePolicyVerifier and qualified policy-review authority; source-specific approved retrieval grants and retention policy; live Group search-provider implementation/activation under an authorized source lane; live fetch and evidence verification composition; supplier capability/product read model integration and persisted product/offer/inventory workflows; actual UI/API/worker/PostgreSQL/browser vertical slice. No supplier outreach, paid provider use, model transfer, production deployment or activation is claimed.
- Continue with a single authorized non-production vertical slice only after source-policy and provider permissions are real and evidenced. Keep public-source retrieval read-only and bounded; do not treat synthetic test verifiers/reviewers as real policy authority or human approval.


## 2026-12-26 — TIA Production 2027 integration review refreshed

- PR #2200 merged to `main` as `faefe02ef35941efbdf65e38d4365628854c2a14` after Final Enterprise Batch Acceptance and Project Activity Ledger checks succeeded.
- The canonical review `docs/implementation/TIA_PRODUCTION_2027_AI_GROUP_TIA_INTEGRATION_AND_EXTERNAL_INPUTS_REVIEW_2026-12-26.md` now records sections 8A–8G, the accepted #2186/#2198/#2199 implementation seams, exact test evidence, trust boundaries and remaining prerequisites for live operation.
- The former stacked PRs #2187–#2189 were closed as superseded by consolidated mainline PR #2199. No source-policy approvals, grants, provider activations or production permissions were created by closing them.


## 2026-12-26 — PR #2202 merged: progressive discovery independent of D03 catalogue coverage

- PR #2202 merged to `main` as `3bdc603c22b63fccb5af7bd41f1be52d2b70e166` (squash), from exact PR head `a72161659f8132af3b71f0f5d462fbf47638199d`.
- The Country Intelligence query handoff no longer requires eligible D03 catalogue targets before creating search-provider queries. It plans across the request's explicitly declared country/role/language/source-category frontier and rejects cells outside that frontier.
- D03 catalogue coverage is reported separately through `catalogue_covered_query_cell_count`; zero catalogue sources no longer means zero discoverability. Missing localized category terms remain explicit; the implementation does not fabricate translations.
- Regression coverage proves that an uncovered discovery plan with zero eligible catalogue targets still produces the declared search query and reports zero catalogue-covered cells.
- Exact-head checks all succeeded: TIA Discovery Provider Contracts (#51996685381), Adaptive Country Intelligence (#51996685219), Trade Discovery Evidence Chain (#51996685264), Enterprise Batch Tests (#51996685236), PostgreSQL Conformance (#51996685279), Census (#51996685374 and #51996685211), and append-event / activity-ledger checks (#51996685252 and #51996667279).
- Scope remains query planning only: no target-site retrieval, source grant, D03 policy approval, model transfer, supplier communication, provider activation or production deployment was authorized or performed.
- Next: inspect and integrate the live orchestration path so provider partial successes/failures and source-level enrichment remain independent; add run-level coverage accounting and end-to-end regression tests. Do not gate search-result lead visibility on target-site retrieval policy.


## 2026-12-26 — PR #2203 merged: executable Country Desk search composition

- PR #2203 merged to `main` as squash commit `d3c40c2e7a1090a7a3fa38a197d5b3603cd86883`, from exact tested head `5a42e1efb9ab60ed7b0ecaa6c34e64e1aaadb09a`.
- Added `src/tia/discovery/country_desk_execution.py` with `execute_country_desk_search`, composing the adaptive Country Intelligence query handoff with the Group `SearchRequest` contract, an injected `SearchProviderAdapter`, and the existing TIA lead-only projection.
- Execution coverage reports planned, attempted, successful, failed, completed-without-results and lead counts, plus partial completion. Partial query results and query failures remain represented together; provider-level exceptions propagate rather than being fabricated as query-level failures.
- Provider identity is checked against the invoked adapter. Zero D03 catalogue targets do not prevent executing the already-declared discovery frontier.
- Exact-head CI for `5a42e1e` passed: Project Activity Ledger (#51997536012), Adaptive Country Intelligence Integration Tests (#51997536005), Discovery and Website Provider Tests (#51997536002), Trade Discovery Evidence Chain Acceptance (#51997535985), DB2-L AST Census (#51997536021), W1 D05 AST Audit Producer Census (#51997536017), PostgreSQL Persistence Conformance (#51997535999), and Final Enterprise Batch Acceptance (#51997536000).
- This is an injected-adapter execution seam, not a live provider registration or activation. No target-site fetch, evidence persistence/verification, external model transfer, supplier communication, paid provider use or production deployment was performed or authorized.
- Next: inspect the existing Group provider registry/runtime and determine the narrowest authorized configuration seam; preserve broad discovery and partial successes while keeping target-site retrieval, model processing and supplier communication as separate operation-level gates. Do not activate a live provider or use credentials without Owner authorization.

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

## 2026-12-26 — Dynamic Knowledge Acquisition architecture review

- Mainline inspected at `a79d5ad51f371c629b714d1be6958bd533cfe22f`; new architecture direction documented in `docs/architecture/TIA_DYNAMIC_KNOWLEDGE_ACQUISITION_AND_NON_BLOCKING_REFERENCE_DATA_2026-12-26.md` on branch `tia/dynamic-knowledge-acquisition-20261226`.
- Confirmed exact-match snapshot behavior: unknown product aliases raise `TIAResearchReferenceResolutionError`; unresolved typed country fields become issues without exploratory country-role cells; `target_countries` remains ambiguous and is not role-assigned; missing official-language packs are reason-coded; no approved source-category terms causes resolution failure.
- Confirmed query planner requires typed country roles and explicit localized term sets; missing category terms skip cells and zero generated queries raises. This is safe for canonical planning but makes the snapshot/lexicon a prerequisite to the current only discovery path.
- Confirmed Gemini adapter and registration helper exist, but registration is not composed by default. Readiness is deployment-supplied and requires exact project/model/quota and Business-scoped secret grant. No live Gemini request or active credential is evidenced. Default TIA prompts remain BUSINESS_CONFIDENTIAL and are not eligible for Gemini Free. No captured content may be transferred without the separate model-processing authorizer.
- Decision direction: keep exact reference resolution strict, but make reference enrichment optional for exploratory discovery. Preserve raw request terms, add a distinct provenance-bearing exploratory query contract, and reuse Group Agent/Model Gateway only when classification and transfer authorization permit. No provider activation, credentials, model transfer, source retrieval, paid use, supplier contact or deployment.
- Next code sequence: (A) non-blocking raw-request/reference composition, (B) exploratory query DTO/planner and reason-coded coverage, then (C) shared Group Dynamic Knowledge Acquisition task contract with deterministic conformance fixtures before any live model composition.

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


## 2026-12-27 — Owner-approved dual search provider execution batch (PR #2242)

- Owner selected **You.com Web Search API as default Primary** and **Exa Search Lite as default Fallback**, with configuration allowing the order to be reversed without code changes.
- Owner explicitly accepted both providers' published terms for the bounded PUBLIC-only search use case. This does not approve confidential/commercial request content, supplier outreach, target-site fetching, full-page extraction, model transfer, auto-recharge, paid plan upgrades or deployment.
- Implementation adds the You.com snippet-only adapter and explicit usage receipt cost basis, plus a Group-owned failover router that delegates each provider attempt to its own separately governed runtime/callback.
- Fallback is permitted only for definitive quota/budget exhaustion before invocation or definitive provider rate-limit/credit-exhaustion responses. Authentication/scope errors, classification/disclosure denial, paid-usage denial, ambiguous network/5xx outcomes and accounting failures do not trigger fallback.
- Both providers remain disabled by default. No API keys, accounts, registry activation, external requests, free-credit consumption, billing action or deployment is performed by this package.
- Each provider callback must be composed with its own provider/version/service usage policy, exact disclosure authorization, trusted PUBLIC classification resolver, verifier and audit/outbox path. The router module alone does not activate dual-provider production composition.
- You.com uses snippets only (no extraction/full-page/knowledge), country/language targeting where supplied, at most 25 queries per invocation, 50 results per query and a local 5 QPS default. Its `X-YDC-Usage.estimated_cost_usd` is represented as `PROVIDER_ESTIMATE`, with a bounded $0.005 per-call reservation ceiling; separate invoice/balance reconciliation remains necessary.
- Exa remains Lite-only, at most 25 queries, 10 results per query and its existing provider-reported request/cost evidence path.
- PR #2242 exact-head CI evidence must be recorded after checks complete. Adapter tests do not prove live provider readiness.


## 2026-12-27 — PR #2242 merged: Owner-approved You.com Primary / Exa Fallback

- Merge commit: `38151c36b0a29072ec453a3efb26a48a48b9484d`; exact tested PR head: `b23c86cc4f58578d741d8d9a0b693b4b3568d73b`.
- Owner decision: You.com Web Search API is default Primary; Exa Search Lite is default Fallback; order is reversible by configuration. Owner accepted both providers' published terms for bounded PUBLIC-only search.
- Added `YouSearchProviderAdapter` and `YouSearchUsageEvidenceVerifier` in `src/group_operating_systems/research/you_search_provider.py`. It is snippet-only: no extraction, full-page crawl, knowledge, Answer API, or target-page retrieval. It supports country/language filters, one metered request per query, up to 25 queries per invocation, 50 results per query and a local 5 QPS default. It remains disabled by default and is not registered automatically.
- Extended `ProviderUsageReceipt` with explicit `cost_basis`. You.com's `X-YDC-Usage.estimated_cost_usd` is recorded as `PROVIDER_ESTIMATE`, not final invoice cost. The adapter enforces a $0.005 per-call estimate ceiling and reserves query-scaled usage up to the 25-query frontier. Separate account-balance/invoice reconciliation remains a later requirement.
- Added Group-owned `GovernedSearchFailoverRouter`. Each provider is invoked only through its own injected governed execution callback, so provider-specific classification, disclosure, quota reservation, receipt verification and audit remain separate. Fallback is limited to definitive pre-invocation quota/budget exhaustion or definitive 429/rate-limit and 402/credits-exhausted responses. It does not bypass auth/scope, PUBLIC classification, exact disclosure, paid-usage, unknown-outcome or accounting gates. Reversed order is covered by tests.
- Exact-head acceptance checks all succeeded:
  - TIA Async Provider Usage #52158018377 — success; 53 tests passed.
  - TIA PostgreSQL Persistence Conformance #52158018404 — success.
  - Final Enterprise Batch #52158018350 — success; 1,082 passed, 16 skipped, zero failures/errors.
  - TIA D03 Research Integration #52158018375 — success.
  - TIA D03 Evidence Capture #52158018360 — success.
  - TIA Trade Discovery Evidence Chain #52158018373 — success.
  - TIA Governed Provider Integration #52158018365 — success.
  - TIA Reconciliation #52158018548 — success.
  - DB2-L AST Census #52158018407 and W1 D05 AST Census #52158018432 — success.
  - Project Activity Ledger #52158018357 — success.
- The first provider-usage run exposed one router-result flag defect; it was corrected and the exact final head above passed the rerun.
- PR #2242 merged without self-approval or branch-protection bypass.
- **Important implementation boundary:** this merge adds the adapter and reusable Group failover orchestration contract; it does not yet compose the dual-provider router into the deployed TIA Research Desk runtime. Each callback still requires its own exact disclosure authorization and runtime configuration. Both adapters remain disabled by default. No accounts, credentials, provider registration/activation, external search, free-credit consumption, paid billing, auto-recharge, model transfer, target-site retrieval, supplier communication or deployment occurred.


## 2026-12-28 — PR #2243 merged: TIA dual-provider Research Desk runtime

- Merge commit `f4b49a0b74a8e5307f5880e5fc25c7734960ae5c`; exact tested head `5d4fda8826a14bbeb0448c17a3ed0dd334f99603`.
- TIA now composes two distinct Group governed search runtimes. Default configuration is You.com Primary / Exa Search Lite Fallback; swapping the configured provider identities/runtimes reverses the order.
- Each runtime retains its own provider/service identity, usage profile, quota/budget guard, classification and exact disclosure resolver, receipt verifier and audit path. PostgreSQL composition supports a separate fallback runtime and exposes both usage guards over the same caller-owned connection.
- Authenticated Research Desk disclosure preparation creates provider-specific Foundation approval cases for the same exact SearchRequest payload. Each case binds provider ID/version/service. Preparation does not call providers or reserve usage.
- Research Desk run now routes through Group GovernedSearchFailoverRouter. Only definitive pre-invocation quota/budget exhaustion or definitive 429/402 provider responses permit fallback. Auth/scope/classification/disclosure/paid-usage/accounting/unknown-outcome failures fail closed.
- TIA exposes provider-attributed execution records and a consolidated deduplicated lead summary while retaining separate provider coverage/usage/provenance.
- Fallback currently replays the full approved SearchRequest, so completed primary queries may be repeated and incur additional usage. Query-subset retry would require a new exact provider-bound disclosure case.
- Exact-head checks on `5d4fda8826a14bbeb0448c17a3ed0dd334f99603` all succeeded: Enterprise Batch #52321496709 (1,082 passed, 16 skipped, zero failures/errors); Operational Acceptance #52321496812 (375 passed, 14 skipped); Async Provider Usage #52321496769 (53 passed); PostgreSQL Conformance #52321496766; D03 Research #52321496772; DB2-L #52321496779; W1 D05 #52321496718; Project Activity Ledger #52321496899.
- [SUPERSEDED BY DEC-AUTH-005] Governance remains fail-closed on the exact approved disclosure case and final Owner approval; no independent reviewer is required. Owner acceptance of both providers' published terms is not a per-payload disclosure approval.
- Both adapters remain disabled by default. No credentials, provider registrations/activation, external requests, free-credit use, paid usage, auto-recharge, target retrieval, model transfer, supplier contact or deployment occurred.
- Research Lead persistence remains unresolved pending approved classification/retention/freshness policy.


## 2026-12-28 — DEC-AUTH-005: Group-wide removal of mandatory independent-human review

- Owner decision DEC-AUTH-005 applies across AI Group, all nine departments, Foundation and TIA. No separate independent human reviewer or reviewer committee is a mandatory project gate. The assistant performs delegated cross-functional assessment and internal challenge; the Owner remains the final human authority for reserved decisions.
- Replaced mandatory separation gates in Research/D03, Strategy, HR performance, Knowledge/Learning, Legal, Tax, Finance invoice/settlement, Technology change/release/security verification, Marketing and Foundation approval assessment. Functional role qualification, evidence verification, exact scope, audit, access control, non-self-certification by the subject, and Owner approval remain where applicable.
- Foundation approval requests can receive direct Owner decisions from Submitted; optional functional assessment is not a prerequisite. Search Disclosure authorization binds the exact provider/request/payload/source-lineage evidence and final Owner decision. Provider terms acceptance alone still does not authorize any specific outbound payload.
- Legacy reviewer fields/statuses remain for compatibility and historical traceability. They must not be fabricated or treated as proof of independent assurance. Current operational guidance is DEC-AUTH-005; older checkpoint entries describing mandatory independent review are superseded.
- Implementation batch complete and merged:
  - PR #2244 merged by squash at ce5aa4b335e521f01ccc18076b7bc844acb7b160 from exact tested head e9def89677d98fc429ad18fabd3b5fb81af80051.
  - Exact-head acceptance checks all succeeded: Final Enterprise Batch #52350909282 (1,079 passed, 16 skipped, 0 failures/errors); TIA D03 Research Integration #52350909220; TIA PostgreSQL Persistence Conformance #52350909272; TIA Trade Claim D03 Integration #52350909241; TIA Trade Discovery Evidence Chain #52350909346; TIA D03 Evidence Capture #52350909345; Group Operating Systems Reference Persistence #52350909289; W1 EC-06 Owner Registry #52350909236; W1 EC-07 Producer-to-Foundation Mirror #52350909735; W1 FND-039-042 Workload Authentication Audit #52350909244; W1 D05 AST Census #52350909226; TIA DB2-L AST Census #52350909311; Project Activity Ledger #52350909213.
  - No independent human reviewer was fabricated, no PR self-approval was performed and no branch protection was bypassed. This merge changes governance/workflow behavior only; it does not activate providers, transfer data, use credits, create credentials, deploy production or authorize external communication.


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


## 2026-12-29 — PR #2260 merged: payload-free Research Run Coverage

- PR #2260 merged to `main` by squash as `78f15144cbfc0239a6cc51a61cacd858bc5d9704` from exact tested head `cbb8b74ac912b033c05ecc3e6cab6b97368cfc17`.
- Added immutable payload-free run coverage records and SQLite/PostgreSQL repositories with exact Business-scoped reads, append/idempotency behavior, planned/attempted/completed/incomplete/not-started query IDs, provider/service/version and opaque usage reservation references.
- TIAApplication persists coverage after governed Research Desk execution and returns `run_id` plus `coverage_persistence_status`; API exposes both. Discovery results remain available when persistence is unavailable, but no run ID is issued.
- Registered the coverage migration and PostgreSQL composition. Fixed component migration ordering so the coverage table exists before the later Business RLS migration; added a migration-order regression test.
- Exact latest-head CI SUCCESS: PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA Operational Acceptance, TIA Async Provider Usage, TIA Adaptive Country Intelligence Integration, TIA D03 Research Integration Contract Tests, TIA Discovery and Website Provider Tests, TIA Trade Discovery Evidence Chain Acceptance, TIA DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger. Main post-merge Project Activity Ledger SUCCESS.
- No raw query text, snippets, result titles/URLs, provider response bodies or secrets are stored. No provider activation, credentials, live requests, paid usage, deployment or migration application occurred.
- **Next:** implement authenticated exact subset retry from a persisted prior run only. Server must derive eligibility from stored incomplete/not-started query IDs and bind Business, request ID/version, plan/payload digest and prior run. Never replay successful query IDs; reject ambiguous outcomes and unavailable coverage persistence. Prepare a separate exact-subset disclosure and usage reservation/receipt; preserve prior-run lineage and idempotency.


## 2026-12-29 — PR #2261 merged: persisted-run exact subset retry

- PR #2261 merged to `main` as `5a3a011216224a2273f6f8ab9d0936bc26b9a5c5` from exact tested head `9a543c68c75464d44ad333ec1bfb2a88bf8e7fbb`.
- Added retryability metadata to Research Run Coverage. Only definitive provider `provider_rate_limited` failures marked retryable are eligible from attempted queries; queries not started by the provider are also eligible. Typed failures are recorded as incomplete. Ambiguous transport/unknown outcomes do not yield a persisted retry-eligible run.
- Added server-side prior-run eligibility resolution, exact Business/request/version/plan/payload binding, completed-query replay prevention, and rejection of client-invented IDs.
- Added distinct prior-run-bound exact subset disclosure and authenticated CSRF-protected retry execution endpoints. The disclosure includes the prior-run evidence lineage and task identity; execution invokes the governed primary provider with a separate usage reservation.
- Retry coverage is cumulative and links `prior_run_id`, so completed IDs from earlier attempts remain excluded from later retries.
- Exact latest-head CI SUCCESS: PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA Operational Acceptance, TIA Async Provider Usage, TIA Adaptive Country Intelligence Integration, TIA D03 Research Integration Contract Tests, TIA Discovery and Website Provider Tests, TIA Trade Discovery Evidence Chain Acceptance, TIA DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger.
- No provider activation, credentials, live requests, paid usage, deployment, model transfer or supplier communication occurred.
- **Next:** surface run/retry lineage and exact eligibility in the TIA workspace; then continue D03-authorized source inspection, evidence capture/read-back, counterparty/product/capability linkage and comparable supplier-offer workflows. Fallback-provider retry must have its own provider-bound disclosure and usage reservation; it cannot reuse primary approval.


## 2026-12-29 — PR #2262 merged: Research Desk run history in TIA Workspace

- PR #2262 merged to `main` as `aa5215e95052ea91c5a21fdf92a92b9800a49158` from exact tested head `b6417d7de0806a04e4e754480a48d7d08ed3b821`.
- Added bounded exact-Business run-history listing to SQLite/PostgreSQL repositories and an audited application read under `tia.request.read`.
- Added `GET /api/v1/tia/requests/{request_id}/research-desk/runs`; the response contains payload-free coverage metadata, provider identity/version, retry-eligible IDs and prior-run lineage. No raw query text, snippets, provider response bodies, secrets or opaque usage reservation references are exposed.
- TIA Workspace displays persisted run history, coverage counts/IDs, retry eligibility and stale request-version warnings. This panel is read-only; retry still requires the separate disclosure approval and governed execution path.
- Exact latest-head CI SUCCESS: Owner Dashboard Web Build, Owner Dashboard Playwright E2E, PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA Operational Acceptance, TIA Async Provider Usage, TIA Adaptive Country Intelligence Integration, TIA D03 Research Integration Contract Tests, TIA Discovery and Website Provider Tests, TIA Trade Discovery Evidence Chain Acceptance, TIA DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger.
- **Next:** build initial Research Desk plan/disclosure/approval/run controls and exact-subset retry controls in the workspace; then proceed into D03-authorized source inspection and evidence-to-counterparty/product/capability linkage.


## 2026-12-29 — PR #2263 merged: governed Research Desk run controls

- PR #2263 merged to `main` as `4ac2e7c95597093ed15aa153bfac093ab804d679` from exact tested head `7cf0fc26d4e8d73d7583d09c21038715c2a330d9`.
- TIA Workspace now previews the Research Desk plan without provider I/O, prepares exact provider-bound disclosure, displays query text/provider/evidence/approval metadata, refreshes approval status and enables execution only after primary disclosure approval is confirmed.
- The workspace displays run ID, coverage persistence, lead count, completed/incomplete/not-started counts and fallback attribution.
- Exact-subset retry controls use only the server-provided complete eligible frontier. Backend binds retries to prior run and exact request/plan/payload; one child per prior run, cumulative completed IDs, stable provider execution idempotency and existing-reservation rejection prevent duplicate provider calls.
- Initial full-plan execution also uses stable task execution idempotency; the same request version and plan digest cannot be replayed from the workspace after a persisted run. Initial disclosure retains rotating-key anti-replay; workspace stores its disclosure key in session storage when available.
- Exact latest-head CI SUCCESS: Owner Dashboard Web Build, Owner Dashboard Playwright E2E, PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA Operational Acceptance, TIA D03 Research Integration Contract Tests, TIA DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger.
- No provider activation, credentials, live requests, paid usage, deployment, model transfer or supplier communication occurred.
- **Next:** surface the canonical Foundation Owner approval workflow in the TIA workspace, then continue D03-authorized source inspection, evidence capture/read-back, claim assessment, entity resolution and verified product/capability linkage to counterparties.


## 2026-12-29 — PR #2264 merged: canonical Foundation Owner disclosure decisions

- PR #2264 merged to `main` as `c429ec8ca449ecff12f5d2c1fc8bf2ca23fd50b7` from exact tested head `2d0f7a02ce0d0776f7abb153cfc239143b522468`.
- Added `POST /api/v1/tia/research-disclosures/{approval_request_id}/decision` as a narrow TIA adapter over Foundation's existing `decide_approval_request`; no parallel approval record or authority is introduced.
- The route requires a live authenticated Owner context, exact Business scope, exact `research.search.disclosure` action and exactly one registered Foundation evidence record bound to the ApprovalRequest, expected evidence filename/resource/uploader and integrity-verified status. Foundation remains authoritative for final decision validation and audit.
- TIA Workspace now has explicit approve/reject controls for primary and fallback disclosures, including exact-subset retry. Reject requires a reason. Search remains blocked until the governed runtime re-reads and validates the exact current Foundation authorization.
- Exact PR-head CI SUCCESS: Owner Dashboard Web Build (#91), Owner Dashboard Playwright E2E (#89), Final Enterprise Batch Acceptance (#5457), TIA DB2-L AST Census (#1370), W1 D05 AST Audit Producer Census (#1527), Project Activity Ledger (#25316).
- No Owner decision was made and no provider was activated or invoked; no credentials, credit consumption, paid usage, external transfer, supplier communication, migration or deployment occurred.

### Next integrated execution

1. Verify post-merge mainline build/E2E and Project Activity Ledger after this checkpoint.
2. Implement the authorized TIA ClaimAssessment application/API workflow only after its exact permission, classification semantics, source hierarchy/corroboration and claim-specific freshness are grounded; repository primitives alone do not authorize a write path.
3. Connect D03-authorized source evidence read-back to TIA product/capability claim review and counterparty dossier.
4. Build supplier-confirmed comparable-offer intake and commercial evaluation without inferring current availability or missing cost/logistics/regulatory facts.


> **POST-MERGE VALIDATION UPDATE — 29 December 2026:** After PR #2264 merged as `c429ec8ca449ecff12f5d2c1fc8bf2ca23fd50b7`, mainline Owner Dashboard Web Build (#92), Owner Dashboard Playwright E2E (#90), W1 D05 AST Audit Producer Census (#1528) and Project Activity Ledger (#25320) all completed SUCCESS. The exact PR-head checks also all completed SUCCESS. The subsequent checkpoint/handover commits are documentation-only and do not change executable code; the next integrated PR's Project Activity Ledger check will reconcile those latest documentation commits. Current documented mainline head at this update: `f2a3ad816f76ffd98e925db8d21d0e8647bbb232`.


## 2026-12-29 — PR #2265 merged: Research Desk leads visible in TIA Workspace

- PR #2265 merged to `main` as `984a641335bfeff2cd15d3d6ddbb20e0d9178b00` from exact tested head `43a6769caed9a40e1d9a56fea2ecb9e938dc267f`.
- TIA Workspace now renders all returned initial-run and exact-subset-retry leads with provider, query ID, title and source URL.
- Clickable links require HTTP(S) and reject embedded URL username/password; unsafe URLs remain visible as lead records but are not clickable.
- Results are explicitly LEAD ONLY and are not verified identity, capability, stock, supplier-confirmed availability or binding offers. Results remain session-visible only; persisted run history still contains coverage metadata only.
- Exact PR-head CI SUCCESS: Owner Dashboard Web Build (#93), Owner Dashboard Playwright E2E (#91), Final Enterprise Batch Acceptance (#5458), Project Activity Ledger (#25336).
- No result persistence/promotion, target-site fetch, supplier contact, provider activation/invocation, credentials, credit consumption, paid usage, model transfer or deployment occurred.

### Next integrated execution

1. Connect D03-authorized source/evidence read-back to TIA claim and counterparty review while preserving exact request/project/version and D03 ownership boundaries.
2. Resolve ClaimAssessment's missing authorized application/API workflow. Its field catalogue leaves classification semantics, source hierarchy, corroboration and claim-specific freshness unresolved; D05 EC-08's finite action list does not include a ClaimAssessment write action. Do not reuse `tia.evidence.add` as a substitute or add an unapproved permission.
3. Link reviewed product/capability claims to counterparties; build supplier-confirmed comparable-offer intake and evaluation.


## 2026-12-29 — PR #2266 merged: read-only D03 evidence metadata in TIA

- PR #2266 merged to `main` as `ecd972562aa2c6b55e6e44dc9699f3cef1dfe5f0` from exact tested head `6bd677f84fbc48b9391781d9bbec0bfd6f5f0bda`.
- Added `GET /api/v1/tia/requests/{request_id}/d03-evidence` and a user-triggered Workspace evidence panel.
- The TIAApplication resolves the immutable project link for the exact current request version and validates the request against the authoritative Foundation Business Group/Company/Business scope before any D03 read. It rechecks the active D03 project and exact version.
- TIA `tia.request.read` and D03 `research.read` remain separate authorization gates. D03 remains evidence system of record and owns read audit.
- API exposes only evidence ID/version/status, source ID, sanitized HTTP(S) URL, publisher/title, published/retrieved timestamps and D03 verifier metadata. No document refs, object storage refs, bytes or hashes.
- Pagination, D03 denied/incomplete outcomes, NOT_LINKED and STALE_LINK are explicit. No project ID is guessed.
- Exact PR-head CI SUCCESS: TIA Operational Acceptance (#674), PostgreSQL Persistence Conformance (#1161), D03 Research Integration Contract Tests (#604), Owner Dashboard Web Build (#96), Playwright E2E (#94), Final Enterprise Batch Acceptance (#5460), DB2-L Census (#1372), W1 D05 Census (#1530), Project Activity Ledger (#25368).
- The view requires the D03 read port and TIA project-link repository. The PostgreSQL link repository remains optional in runtime composition; no migration was applied. This PR does not create project links. D05 EC-08 does not currently include a project-link creation action, so no write path is authorized by this change.

### Next integrated execution

1. Resolve an existing authorized TIA↔D03 project-link creator or prepare a precise permission/action/resource/scope/audit/idempotency/version decision packet. Keep link creation disabled until its action is authorized.
2. Once linked, connect D03 evidence metadata to product/capability claim review without copying D03 masters.
3. Resolve ClaimAssessment's missing authorized write facade and exact D05 action/permission plus classification/source/corroboration/freshness semantics.
4. Continue supplier-confirmed comparable-offer intake.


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


## 2027-01-01 continuation — Research Run retry lifecycle hardening (#2281–#2284)

The following changes are merged to `main` and were validated on their exact PR heads:

- **PR #2281** — require a durably persisted retry `STARTED` intent before entering the governed provider runtime. If the retry intent cannot be written, the provider is not invoked. Ordinary exploratory discovery retains its existing best-effort behavior.
  - Merge commit: `11bcc690c5a861108e9cecec12daf7f7eed8d272`.
- **PR #2282** — characterize ambiguous usage-reservation accounting failure. The retry lifecycle records `STARTED` then `UNKNOWN`, never `FINALIZED`, when the reservation outcome is ambiguous.
  - Merge commit: `4c48ad43360ce0d77951a87fd8d83772d08da12f`.
- **PR #2283** — persist retry `prior_run_id` in the PostgreSQL attempt-event JSON record, matching SQLite, so parent lineage survives PostgreSQL serialization/read-back.
  - Merge commit: `9f0e08abe9248cf923b85350f6b33200193e33dc`.
- **PR #2284** — add shared SQLite/PostgreSQL conformance tests for a child coverage + `FINALIZED` transaction that commits but whose caller loses the commit acknowledgement, and the rollback counterpart where only the durable `STARTED` intent remains.
  - Exact tested head: `c44008a746d4b587850411aa0d07424516f15b50`.
  - Merge commit: `1f987bc536ffe1b46baef9ce93298516e6aa0851`.
  - Exact-head Enterprise Batch Acceptance, TIA DB2-L AST Census and Project Activity Ledger all completed SUCCESS.
  - The acknowledgement-loss test injects the exception after the database commit returns; it is a caller-boundary simulation, not a DB-driver socket/network fault injection. Repository reconstruction and durable read-back verify the committed child record and parent lineage. The rollback test verifies no child coverage or `FINALIZED` survives rollback.

These changes improve retry intent, lineage and durable outcome recovery. They do not establish live provider execution, provider activation, credentials, external requests, usage/billing, model transfer, supplier communication or production deployment.

### Next integrated execution

1. Verify the complete exact-subset disclosure → Owner decision → governed retry path end-to-end at the application/API/runtime boundary. Existing TIA tests establish retry subset derivation and provider-bound disclosure preparation, but the next acceptance should prove that missing, pending, rejected, expired, wrong-provider, wrong-service, wrong-task, wrong-subset and changed-payload authorization each stop before provider invocation and before usage reservation.
2. Prove the positive case using a persisted prior run: only server-derived retryable incomplete query IDs are disclosed and invoked; completed, not-started, UNKNOWN or ambiguous IDs are never replayed. Verify exact prior-run lineage, request/version, plan/payload digest, provider/version/service, idempotency and provider receipt/usage settlement.
3. Add an application-level lost-commit-ack recovery test that joins the commit-ack fault with the public retry replay path, proving the retry returns durable child coverage without a second provider invocation after repository reconstruction.
4. Refresh post-merge mainline checks and then continue the broader TIA evidence-to-claim, supplier-confirmed offer and commercial comparison work. Keep provider activation, external effects and production cutover behind their existing Owner gates.


## 2027-01-01 continuation — PR #2287/#2288 merged: exact retry disclosure and lost-ack replay

- **PR #2287** merged to `main` as `10050e12cec4a507571eba20951328ce0568abaa`.
  - Strengthened TIA application tests to assert that retry disclosure preparation uses the server-derived prior-run-bound task ID, deterministic retry-disclosure idempotency key, exact selected query subset and complete subset payload digest, exact fallback provider/version/service, and `tia-research-run://{prior_run_id}` lineage.
  - The execution test now also asserts that the actual retry task identity is stable across different client idempotency keys and that the execution idempotency key is derived from that exact task identity.
  - Exact-head Enterprise Batch Acceptance, TIA D03 Research Integration Contract Tests, TIA DB2-L AST Census and Project Activity Ledger all completed SUCCESS.
- **PR #2288** merged to `main` as `f2e429cef794ce5035492687f38666c8d720efea`.
  - Added an application-level replay test using the real SQLite Research Run Coverage repository.
  - The test persists a parent run, exact retry-child coverage and FINALIZED event; simulates loss of the caller acknowledgement after commit; closes the SQLite connection; reconstructs the repository and application transaction port; and calls the public `run_research_desk_retry_as` path.
  - The replay returns the exact durable child, preserves `prior_run_id`, and does not call the provider a second time.
  - Exact-head Enterprise Batch Acceptance, TIA D03 Research Integration Contract Tests, TIA DB2-L AST Census and Project Activity Ledger all completed SUCCESS.
  - Scope is SQLite application-level restart/replay. PostgreSQL repository commit/rollback conformance remains covered separately by PR #2284; this PR does not claim a PostgreSQL application-level restart test.

### Next integrated execution

1. Add the corresponding PostgreSQL application-level lost-commit-ack/restart/replay acceptance using the actual PostgreSQL coverage repository and transaction composition, while keeping it conditional on the existing PostgreSQL CI test environment.
2. Verify the retry path's provider usage reservation, exact provider receipt verification and settlement are bound to the same subset task/request/provider identity, and that ambiguous post-invocation outcomes remain UNKNOWN and cannot be replayed.
3. Refresh post-merge mainline checks and continue the evidence-to-claim and supplier-confirmed comparable-offer workflow. No provider activation, live external requests, billing, model transfer, supplier communication or production deployment is implied by these test merges.


## 2027-01-01 continuation — PR #2290 merged: PostgreSQL application-level lost-ack replay

- **PR #2290** merged to `main` as `4d42a49f19c98ac64c5151937fd87f7ab70c5a09`.
- Added a disposable-schema PostgreSQL application-level counterpart to the SQLite restart/replay test.
- The PostgreSQL test uses the real `PostgreSQLTIAResearchRunCoverageRepository` and migration runner; it persists parent coverage and FINALIZED history, commits child coverage + child FINALIZED event, injects the caller-boundary acknowledgement loss after commit, closes and reconnects to PostgreSQL, reconstructs the repository and application transaction port, and calls `run_research_desk_retry_as`.
- The test was **actually executed and PASSED** in the PostgreSQL Persistence Conformance workflow (not skipped). It proves the exact durable child and `prior_run_id` survive reconnect and the public retry path returns `REPLAYED_FROM_DURABLE_COVERAGE` without a second provider call.
- The PostgreSQL workflow now explicitly includes `tests/test_tia_application_research_desk.py` in its disposable PostgreSQL test command and path filters, so the application-level test continues to run on future relevant changes.
- Exact-head checks all SUCCESS: PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA D03 Research Integration Contract Tests, TIA DB2-L AST Census and Project Activity Ledger.
- The injected acknowledgement loss remains at the caller boundary after a successful DB commit; this is not a DB-driver network/socket fault injection. No production database, provider invocation, billing, transfer, supplier communication or deployment occurred.

### Next integrated execution

1. Audit the retry usage/receipt path end-to-end: exact subset SearchRequest digest, task ID, provider/version/service, attempt ID, provider request ID, usage receipt, reservation settlement and durable attempt event must all describe the same invocation.
2. Add positive and negative conformance cases for wrong provider/version/service, wrong attempt ID, wrong query subset/payload digest, missing or mismatched receipt, settlement failure/ambiguity and response-validation failure after usage settlement.
3. Prove any ambiguous post-invocation or accounting outcome remains `UNKNOWN`, blocks replay, and requires reconciliation; only definitive retryable query outcomes may be included in a subsequent exact-subset retry.
4. Continue the broader TIA evidence-to-claim and supplier-confirmed comparable-offer path after this lifecycle boundary is stable.


## 2027-01-01 continuation — PR #2292 merged: TIA FINALIZED requires settled provider usage

- **PR #2292** merged to `main` as `eb9ddf0d824de3812c23522f538c05ed0ba05389`.
- TIA now refuses to persist a provider attempt as `FINALIZED` in Research Run Coverage unless the returned governed execution includes:
  - usage settlement status exactly `SETTLED`;
  - a non-empty durable usage reservation ID;
  - a typed `ProviderUsageReceipt`;
  - receipt provider and service identities matching the exact provider attempt.
- The check happens before the coverage record and FINALIZED attempt event are written. Invalid or unresolved accounting leaves immediate search results available but returns `coverage_persistence_status=UNAVAILABLE` and clears the durable run ID, preventing that outcome from becoming retry-eligible.
- Negative tests cover RESERVED, RECONCILIATION_REQUIRED, missing receipt, missing reservation ID, wrong provider and wrong service. The positive rate-limit test now supplies a settled typed receipt and still preserves the definitive provider-rate-limit query as retryable.
- Exact-head checks all SUCCESS: TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA D03 Research Integration Contract Tests, TIA Operational Acceptance, W1 D05 AST Census, TIA DB2-L AST Census and Project Activity Ledger.
- Group remains the authority for full exact SearchRequest/attempt/receipt verification and immutable usage settlement evidence; TIA stores the durable usage reservation link and its own payload-free run/query/provider coverage. This PR adds no duplicate provider receipt store.

### Next integrated execution

1. Verify the TIA usage reservation link and Group immutable settlement audit/outbox can be correlated unambiguously for every provider attempt, including primary/fallback and retry subsets. Assert the same payload digest, provider/version/service, reservation ID, provider request ID, receipt reference and cost basis across both records.
2. Verify ambiguous post-invocation accounting outcomes write UNKNOWN attempt history, retain the Group reservation/audit reconciliation evidence, and block replay; distinguish this from pre-invocation release and definitive provider-rate-limit retryability.
3. Continue only after these lifecycle and audit joins are covered; preserve discovery leads and partial results independently of whether coverage persistence succeeds.


## 2027-01-01 continuation — PR #2294 merged: TIA ↔ Group provider settlement correlation

- **PR #2294** merged to `main` as `f8aa01ee7a53bd5e7704b8c294ac1bf52715c045`.
- Added a cross-ledger contract test joining TIA's durable provider attempt to Group's immutable provider-usage settlement audit projection.
- The test proves:
  - TIA's `usage_reservation_id` matches the reservation suffix in Group's `provider-usage-settled:{reservation_id}` event ID.
  - The corresponding Group `idempotency_key` is the attempt ID derived from the same reservation identity.
  - Provider and service identities match between TIA coverage and the Group settlement event.
  - Group's composite invocation digest recomputes from TIA request ID/version, plan digest, raw request payload digest, provider ID/version and service ID.
  - TIA retains the raw SearchRequest payload digest and exact query IDs, while Group's usage settlement audit retains provider request ID, receipt reference, actual cost, currency and cost basis.
- Exact-head checks all SUCCESS: TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA D03 Research Integration Contract Tests, TIA DB2-L AST Census and Project Activity Ledger.
- This is a projection/correlation conformance test; Group remains authoritative for receipt verification and usage settlement. No duplicate receipt store, provider activation, live external request, billing, transfer, supplier communication or deployment was added.

### Next integrated execution

1. Characterize the complete ambiguous post-invocation path across Group usage and TIA attempt history: provider call entered, receipt missing/invalid, usage settlement overrun, settlement commit acknowledgement loss, and cancellation after reservation.
2. For every ambiguous case, verify Group usage state/audit remains reconciliation-required or otherwise durably identifiable, TIA records UNKNOWN (or leaves the durable STARTED intent unresolved when finalization cannot be safely written), and retry is blocked before provider invocation.
3. Keep pre-invocation release distinct: only a verified not-invoked/released outcome may be treated as not started; do not conflate it with post-invocation UNKNOWN.
4. Preserve definitive provider-rate-limit subset retry as the only automatic retryable failure currently admitted, and keep exact subset disclosure authorization mandatory.


## 2027-01-02 continuation — PR #2296 merged: definitive NOT_STARTED vs UNKNOWN

- **PR #2296** merged to `main` as `a3f9200687ef54673098b117e14ca846aacd0b99`.
- Group now exposes the deterministic provider attempt/reservation identity through a shared helper. TIA uses the same identity before writing the durable STARTED intent and stores the expected `usage_reservation_id` on that event.
- TIA validates that a successful Group execution returns the exact expected reservation ID before it accepts the execution for durable coverage.
- Added a distinct append-only `NOT_STARTED` lifecycle event for definitive pre-invocation outcomes:
  - Explicit Group `ProviderInvocationNotStarted` after the reservation was released.
  - Provider known unavailable before invocation.
  - Group invocation/classification errors that carry no reservation and are therefore proven to have occurred before reservation/provider execution.
- Post-invocation accounting ambiguity, rejected provider results after settlement, and generic exceptions remain `UNKNOWN`; the event carries the retained or expected reservation reference. `STARTED` and `UNKNOWN` remain replay-blocking. A failed terminal-event append leaves STARTED as the latest durable state and therefore remains blocked.
- A definitive NOT_STARTED event is not itself authorization for arbitrary retry. Existing exact-subset retry eligibility, disclosure binding, and provider failure classification still apply.
- PostgreSQL migration version 4 extends the event-type CHECK constraint to include NOT_STARTED. SQLite rebuilds only the legacy attempt-event table whose CHECK constraint lacks NOT_STARTED, copies all existing rows, and recreates the append-only triggers and indexes. The reservation reference is an optional payload-free record_json field; no new raw query/provider payload storage.
- Exact-head acceptance checks all SUCCESS: PostgreSQL Persistence Conformance (including SQLite legacy-table migration preservation), D03 Research Integration Contract Tests, Async Provider Usage, Discovery/Website Provider Tests, Adaptive Country Intelligence, Trade Discovery Evidence Chain, D03 Evidence Capture Integration, Operational Acceptance, Final Enterprise Batch Acceptance, W1 D05 Census, DB2-L Census and Project Activity Ledger.
- No provider activation, credentials, live external request, billing configuration, model transfer, supplier communication or production deployment occurred.

### Next integrated execution

1. Close the remaining acknowledgement/reconciliation gap across the Group usage reservation store, Group immutable settlement audit/outbox, and TIA attempt lifecycle. Verify that a lost acknowledgement after a committed settlement can be recovered by exact reservation/attempt identity without a second provider invocation.
2. Add an explicit reconciliation read model or adapter only if the existing Group reservation/audit ports expose enough authoritative state; do not create a competing TIA settlement ledger or infer settlement from an event ID alone.
3. Ensure the following outcomes remain distinct and tested: pre-invocation release (NOT_STARTED), provider invocation with ambiguous receipt/settlement (UNKNOWN), settlement committed but acknowledgement lost (reconcile exact durable settlement), and fully settled/verified result (FINALIZED).
4. Recheck primary/fallback failover lineage when a primary is definitively NOT_STARTED versus when a primary has partial successes or an ambiguous post-invocation result. Preserve completed primary results and never replay the full query plan as fallback.


## 2027-01-02 continuation — PR #2296 merged: definitive NOT_STARTED vs post-invocation UNKNOWN

- **PR #2296** merged to `main` as `a3f9200687ef54673098b117e14ca846aacd0b99` from exact tested head `7915718663b1727b8237376b660e195513a99d01`.
- Group now exposes a deterministic provider-attempt/reservation identity helper. TIA uses it to validate the exact reservation ID returned by a successful governed invocation.
- TIA attempt history now distinguishes:
  - `STARTED`: durable intent only; does not claim a usage reservation has already been created.
  - `NOT_STARTED`: Group definitively proves provider adapter invocation did not begin and the exact Business reservation was released, or a trusted Group invocation rejection is proven to have happened before reservation/provider execution. The actual released reservation ID is retained where one existed.
  - `UNKNOWN`: provider invocation may have occurred or accounting/settlement outcome is ambiguous. Retained reservation ID is recorded when available; replay remains blocked.
  - `FINALIZED`: Group returns exact expected reservation with settled typed receipt and matching provider/service identity; TIA coverage and FINALIZED event are written.
- Group post-settlement response validation and circuit-state persistence failures now carry reservation identity into TIA, so they cannot be misclassified as NOT_STARTED.
- Added PostgreSQL migration v4 to admit NOT_STARTED in the append-only event type constraint and SQLite additive table rebuild preserving existing event history and triggers.
- Exact-head CI on #2296 passed: TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA D03 Research Integration Contract Tests, TIA Operational Acceptance, TIA Adaptive Country Intelligence, TIA D03 Evidence Capture, TIA Discovery/Website Provider, TIA Async Provider Usage, TIA Trade Discovery Evidence Chain, W1 D05 AST Census, TIA DB2-L AST Census and Project Activity Ledger.
- No provider activation, credential setup, external request, paid billing, model transfer, supplier communication or deployment occurred.

### Next integrated execution — exact retry disclosure and reconciliation

1. Inspect the complete retry path from `prepare_research_desk_retry_disclosure_as` through authenticated run and Group Search Disclosure Authorization. Prove the authorization binds the exact retry-subset SearchRequest payload digest, query IDs, task ID, Business, actor, provider/version/service and idempotency identity.
2. Prove any change to subset, provider, request version, task, service or query invalidates authorization before Business usage reservation and before provider adapter I/O. Preserve primary partial successes; fallback may only receive the exact uncompleted/retryable subset with a separate exact authorization.
3. Test post-invocation UNKNOWN with and without a Group usage receipt, settlement commit acknowledgement loss, and reconciliation recovery. Until reconciliation resolves the original reservation, no replay or alternate-subset invocation is allowed.
4. Verify definitive NOT_STARTED remains retry-safe only as a pre-invocation release outcome, not as evidence that a provider query failed or is eligible for a generic retry.
5. Keep discovery leads and partial results visible even when durable coverage cannot be safely finalized; no accounting uncertainty should silently erase useful discovery evidence.


## 2027-01-02 continuation — PR #2296 merged: exact provider reservation lineage and NOT_STARTED lifecycle

- **PR #2296** merged to `main` as `a3f9200687ef54673098b117e14ca846aacd0b99`.
- Group exposes a shared deterministic provider attempt/reservation identity function. TIA uses it before writing its durable STARTED event and validates the returned Group reservation ID against that exact expected identity before accepting provider execution for coverage.
- TIA lifecycle events carry the payload-free `usage_reservation_id` link from STARTED through terminal state, joining TIA attempt history to Group usage reservation/audit evidence without duplicating raw receipt evidence.
- Added `NOT_STARTED` for definitive pre-invocation outcomes, including `ProviderInvocationNotStarted` after exact reservation release. Post-invocation accounting ambiguity and generic exceptions remain `UNKNOWN`, preserve the reservation link and block retry pending reconciliation.
- Research Run Coverage migration component advanced to version 4. PostgreSQL uses an additive constraint migration; SQLite upgrades its event-type check while preserving immutable rows. Optional reservation link is carried in existing payload-free event JSON.
- Exact-head CI all SUCCESS: TIA PostgreSQL Persistence Conformance (878 passed), Final Enterprise Batch Acceptance, TIA D03 Research Integration Contract Tests, TIA Operational Acceptance, TIA Async Provider Usage, TIA Discovery and Website Provider Tests, TIA Trade Discovery Evidence Chain Acceptance, TIA Adaptive Country Intelligence, TIA D03 Evidence Capture, W1 D05 AST Census, TIA DB2-L AST Census and Project Activity Ledger.

## 2027-01-02 continuation — PR #2301 merged: safe retry after NOT_STARTED

- **PR #2301** merged to `main` as `5d45b762dc626d439d70c370d28ded8413ba4b93`.
- A retry child without durable coverage may be retried only when every prior child attempt has a durable terminal `NOT_STARTED` event. The prior event must match the exact subset digest, query IDs, fallback provider/version/service and Business-scoped parent run.
- The next attempt number is derived from durable request-scoped history. It is incorporated into the server-generated retry task identity only after the first NOT_STARTED attempt, preserving the pre-existing first-attempt identity while generating a fresh Group attempt ID and usage reservation ID for each later attempt.
- Every later attempt therefore gets a distinct disclosure task identity and must obtain fresh exact-subset disclosure authorization before provider I/O. Query eligibility remains limited to the persisted definitive provider-rate-limit subset; arbitrary errors do not become retryable.
- STARTED, UNKNOWN, mismatched provider/subset identity, truncated history and FINALIZED without matching durable coverage remain reconciliation-blocked. Existing durable child coverage still replays without provider invocation, including where earlier child attempts were NOT_STARTED.
- Exact-head CI all SUCCESS: Final Enterprise Batch Acceptance, TIA PostgreSQL Persistence Conformance, TIA D03 Research Integration Contract Tests, TIA Operational Acceptance, W1 D05 AST Census, TIA DB2-L AST Census and Project Activity Ledger.
- No provider activation, external search request, credential setup, billing, model transfer, supplier communication or production deployment occurred.

### Next integrated execution

1. Test lost acknowledgement across Group's reservation-release transaction and TIA's NOT_STARTED append: if either outcome is ambiguous, preserve STARTED/UNKNOWN and block new attempt identity; never assume release succeeded.
2. Prove fresh disclosure authorization is bound to the new attempt task ID, exact subset digest, provider/version/service and usage attempt identity. Reject reuse of the prior attempt's authorization before reservation/provider invocation.
3. Test full sequence NOT_STARTED → fresh disclosure → new STARTED → SETTLED/FINALIZED and durable replay, plus repeated NOT_STARTED attempts with distinct reservation IDs.
4. Preserve exact-subset retry limits and lead visibility independently of coverage persistence.


## 2027-01-02 continuation — PR #2304 merged: exact settlement commit-ack recovery

- **PR #2304** merged to `main` as `642c46cb9cb5f3bbcddf0d6aaecc3a926234708d`.
- `ProviderAccountingFailed` now retains the verified provider result, typed receipt and initial reservation when the provider operation returned but settlement/accounting subsequently failed. These references are only present for the post-invocation accounting stage; earlier pre-invocation failures retain the previous shape.
- SQLite and PostgreSQL provider usage guards expose Business-scoped `get_provider_usage_audit_outbox_event(event_id, business_id)` readback.
- Group's governed Research runtime attempts recovery after `ProviderAccountingFailed` only when:
  1. A typed verified receipt, returned provider result and initial reservation are present.
  2. Exact reservation readback matches reservation ID, Business, idempotency key, SETTLED state, actual units/cost, cost basis and currency.
  3. The deterministic settlement audit event can be rebuilt from the exact request/provider/actor/task/correlation context.
  4. The immutable outbox event exists for the exact Business and reservation, and every field in the expected settlement audit envelope matches the stored row.
- Only then does Group reconstruct a successful `ProviderExecutionReceipt` and continue. Missing/mismatched event, RESERVED/RECONCILIATION_REQUIRED state, unavailable readback, or any identity mismatch re-raises the original accounting failure. No provider I/O is repeated.
- Tests cover committed settlement followed by simulated lost commit acknowledgement, mismatched settlement outbox receipt reference, exact SQLite/PostgreSQL outbox readback and Business isolation.
- Exact-head checks all SUCCESS: Governed Provider Integration Tests, Async Provider Usage, PostgreSQL Persistence Conformance, TIA Reconciliation, D03 Evidence Capture Integration, D03 Research Integration Contracts, Trade Discovery Evidence Chain, Final Enterprise Batch Acceptance, W1 D05 Census, DB2-L Census and Project Activity Ledger.
- No provider activation, credentials, live external request, billing configuration, model transfer, supplier communication or deployment occurred.

### Next integrated execution

1. Extend settlement acknowledgement recovery to TIA lifecycle acceptance end-to-end: when Group recovers a committed SETTLED receipt, TIA must write FINALIZED coverage exactly once; if the TIA FINALIZED commit acknowledgement is lost, read back exact child coverage and FINALIZED attempt event before returning durable success.
2. Prove the recovered receipt and TIA coverage use the same reservation ID, provider attempt/idempotency identity, request payload digest, provider/version/service, provider request ID, receipt reference, actual units/cost, currency and cost basis.
3. Verify no second provider call and no second settlement occur across repeated client retries after either Group settlement-ack loss or TIA coverage-commit-ack loss.
4. Preserve the distinction between a recoverable committed SETTLED state and an unresolved RESERVED/RECONCILIATION_REQUIRED state; never promote the latter to FINALIZED.


## 2027-01-02 continuation — PR #2307 merged: fresh disclosure after NOT_STARTED

- **PR #2307** merged to `main` as `1bdb0304c9302dd441dad6d521dc93b80d3fae5a`.
- Added an application acceptance test proving that after a durable NOT_STARTED child attempt, TIA prepares a fresh disclosure with a new server-generated task ID and disclosure idempotency identity.
- The exact same eligible subset, fallback provider/version/service and parent-run lineage are retained. The new disclosure cannot reuse the prior attempt's task-bound authorization.
- Exact-head CI all SUCCESS: Final Enterprise Batch Acceptance, TIA PostgreSQL Persistence Conformance, TIA D03 Research Integration Contract Tests, TIA DB2-L AST Census and Project Activity Ledger.

## 2027-01-02 continuation — PR #2311 merged: lost reservation-release acknowledgement stays ambiguous

- **PR #2311** merged to `main` as `8cc50e414f2519395c99e6a5fe27106ffa1b5a5c`.
- A Group async provider-execution fault-injection test now commits a pre-invocation reservation release, then simulates loss of the release acknowledgement.
- The provider operation is never entered and the database reservation is RELEASED, but Group surfaces `ProviderAccountingFailed`, not `ProviderInvocationNotStarted`, because the caller cannot prove the release result. TIA therefore retains UNKNOWN/reconciliation semantics and must not mint another attempt identity.
- Exact-head CI all SUCCESS: TIA Async Provider Usage, TIA Governed Provider Integration, TIA Agent Runtime, TIA DB2-L AST Census, Final Enterprise Batch Acceptance and Project Activity Ledger.
- This is a deliberate conservative ambiguity boundary, not evidence that the release failed; durable state and caller knowledge are kept separate.

### Next integrated execution

1. Exercise TIA's complete retry lifecycle with the real Group governed executor and a durable usage repository: first attempt NOT_STARTED after confirmed release, fresh exact-subset disclosure, second attempt new reservation ID, then SETTLED/FINALIZED and replay from coverage.
2. Exercise the parallel lost-ack case end-to-end: Group release commits but acknowledgement is lost; TIA must append UNKNOWN, preserve reservation link, and block a new attempt despite the underlying reservation being RELEASED.
3. Exercise TIA NOT_STARTED event append acknowledgement loss: committed event is recoverable and permits a fresh attempt; rolled-back/missing event leaves STARTED and blocks retry.
4. Verify exact authorization digests are invalidated by any changed query, subset, provider, version, service, actor, task or request version.


## 2027-01-02 continuation — PR #2303 merged: exact retry disclosure execution

- **PR #2303** merged to `main` as `1185e396f3d07b033b50903d565d7b1f5a1600b7` from exact tested head `272e0a4e17fbfc67182af25433b5f5d80bf27dc6`.
- Application-level retry test proves the exact subset SearchRequest and deterministic task ID derived for disclosure are the ones passed to Group execution; the execution idempotency key derives from that task ID; the exact configured fallback runtime/provider/version and parent run ID are preserved; and the same subset is passed to TIA coverage persistence.
- Group's `AuthorizedSearchRequestClassificationResolver` remains the enforcement point before usage reservation/provider adapter I/O. It binds the full request payload digest and query IDs, Business, actor, task, request/version, plan digest, provider/version/service and source lineage to current verified authorization.
- Exact-head checks all SUCCESS: TIA D03 Research Integration Contract Tests, TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA DB2-L AST Census and Project Activity Ledger.

## 2027-01-02 continuation — PR #2310 merged: Group settlement ambiguity ↔ TIA UNKNOWN

- **PR #2310** merged to `main` as `ee3fbf3d99218d08256bf07aa1263eb5bbb3708c` from exact tested head `30e24e7108c461cbc54a4df8e0166ac35f3e5417`.
- Cross-layer test uses the real Group `GovernedResearchSearchRuntime` with a deterministic fake adapter and injects local settlement failure after provider response.
- It proves one adapter call, one usage reservation, no successful settlement/metered actuals, Group reservation remains `RESERVED`, and TIA records `UNKNOWN` linked to the exact same reservation ID.
- The TIA STARTED event carries the deterministic expected reservation identity. This is an intent binding only, not proof that the Group reservation has already committed. The terminal UNKNOWN event carries the retained reservation ID.
- Exact-head checks all SUCCESS: TIA D03 Research Integration Contract Tests, TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA DB2-L AST Census and Project Activity Ledger.

## 2027-01-02 continuation — PR #2312 merged: provider response loss and receipt verification failure

- **PR #2312** merged to `main` as `7746f34faeb765791056793f7ce66278527dc14c` from exact tested head `241fd569df683b658603666cfce657128a22edf3`.
- Added two real Group-runtime/TIA cross-layer acceptance paths:
  - Provider adapter entered and then raised a simulated response-loss/timeout error (`ProviderOperationFailed`).
  - Provider response returned but receipt verification failed (`ProviderAccountingFailed`).
- Both paths prove the provider was called exactly once, the exact Group reservation remains `RESERVED` with no fabricated actual usage or settlement, and TIA appends `UNKNOWN` with the same reservation ID. No automatic replay occurs.
- Exact-head checks all SUCCESS: TIA D03 Research Integration Contract Tests, TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA DB2-L AST Census and Project Activity Ledger.
- These are deterministic fake-provider tests of local lifecycle boundaries, not evidence that You.com or Exa provides remote status lookup, deduplication or definitive no-effect semantics.

## 2027-01-02 continuation — PR #2316 merged: UNKNOWN reservation and parent lineage survive persistence

- **PR #2316** merged to `main` as `39c314e71d7d7b4b66e85300533b988e55db8f52` from exact tested head `103bff87e307732141ec90b7577292868821dde8`.
- Shared SQLite/PostgreSQL Research Run Coverage conformance now round-trips an UNKNOWN retry attempt with its exact Group usage reservation ID and parent run ID.
- This closes the persistence leg between the live Group/TIA cross-layer failure tests and the existing retry gate: UNKNOWN survives repository readback and remains distinguishable from NOT_STARTED and FINALIZED.
- Exact-head Final Enterprise Batch Acceptance, TIA DB2-L AST Census and Project Activity Ledger all SUCCESS.

### Next execution boundary

- Group's local RESERVED reservation and TIA UNKNOWN attempt are durable, identity-linked evidence. They do not independently establish the remote provider's actual outcome.
- Do not release, settle, replay or classify a provider operation as no-effect solely from timeout, missing receipt, transport error, local status or caller acknowledgement loss.
- Provider-specific authenticated status/receipt lookup and Owner-approved reconciliation evidence remain prerequisites for resolving remote outcome ambiguity. Until those exist, preserve UNKNOWN and block retry.
- Continue verifying durable Group usage reservation/outbox and TIA attempt history across process restart, transaction rollback and lost acknowledgement; preserve useful discovery results independently of coverage finalization.



## 2027-01-02 continuation — PR #2317 merged: complete NOT_STARTED lineage validation

- **PR #2317** merged to `main` as `c700e3959b30fa45dcf3333483507b8fabad0b2d`.
- TIA requires every no-coverage child attempt admitted for another retry to have the complete durable lifecycle sequence `STARTED → NOT_STARTED`. A lone NOT_STARTED, STARTED-only, UNKNOWN, FINALIZED-without-coverage, reordered or incomplete history is blocked for reconciliation.
- Each released child attempt's run ID and idempotency-key digest are verified against the server-derived attempt ordinal, exact subset payload and parent run. Provider/version/service and exact planned query IDs are also checked.
- Repeated NOT_STARTED attempts advance to distinct deterministic Group attempt and reservation identities. The original first-attempt identity is preserved for compatibility. Existing durable child coverage replay remains independent and does not invoke a provider.
- Exact-head CI all SUCCESS: Final Enterprise Batch Acceptance, TIA PostgreSQL Persistence Conformance, TIA D03 Research Integration Contract Tests, TIA Operational Acceptance, W1 D05 AST Census, TIA DB2-L AST Census and Project Activity Ledger.


## 2027-01-02 continuation — PR #2322 merged: NOT_STARTED append acknowledgement recovery

- **PR #2322** merged to `main` as `8b53aedd41650bf2293f55f62cd9fd7b7c09acf1`.
- SQLite/PostgreSQL Research Run Coverage conformance now tests a NOT_STARTED append whose database commit succeeds but whose caller acknowledgement is lost. Reconstructed repository history recovers the complete STARTED → NOT_STARTED sequence and exact released reservation link.
- The rollback counterpart proves that if the NOT_STARTED append transaction rolls back, durable history contains STARTED only. The retry planner therefore cannot treat the attempt as safely released and remains blocked.
- Exact-head CI all SUCCESS: Final Enterprise Batch Acceptance, TIA DB2-L AST Census and Project Activity Ledger. The Enterprise Batch suite exercised the persistence conformance test file; no live provider execution occurred.

### Next integrated execution

1. Compose one full integration test using Group's real governed provider executor and TIA's durable attempt/coverage repositories. Verify confirmed pre-invocation release, fresh disclosure identity, new reservation identity, settled receipt, FINALIZED coverage and replay without a second provider call.
2. Compose the ambiguous release acknowledgement fault with the TIA runtime and prove the reservation link remains visible while the attempt is UNKNOWN and retry stays blocked.
3. Keep all tests deterministic and local: no external provider credentials, account activation, paid usage, target-site retrieval, model transfer, supplier communication or production deployment.


## 2027-01-02 continuation — PR #2309 merged: end-to-end exact retry disclosure composition

- **PR #2309** merged to `main` as `2d24b59fdaa6ee1443635322ffe3a7419b0f32c9`.
- Added a composed integration test using the real TIA retry-disclosure preparation, Foundation Owner approval workflow, `FoundationSearchDisclosureAuthorizationAdapter`, Group `AuthorizedSearchRequestClassificationResolver` and governed provider runtime.
- The positive path proves the exact retry subset and deterministic attempt task ID prepared by TIA are the same identities presented to Group at execution. Owner approval binds the exact Business, actor, task, request/version, subset plan/payload digest, fallback provider/version/service and query IDs; only then does Group reserve usage and enter the provider adapter.
- Negative cases change the retry subset or provider version after approval. Both are rejected before Business usage reservation and before provider adapter invocation.
- Exact-head checks all SUCCESS: Enterprise Batch Tests, TIA D03 Research Integration Contract Tests, Census and Append Event checks. Test-only change; no provider activation, credentials, external calls, billing, model transfer, supplier communication or deployment.

## 2027-01-02 continuation — PR #2318 merged: Group settlement recovery through TIA finalization and replay

- **PR #2318** merged to `main` as `35cc6332ab9cc41e94cf352e72e24fc0629c04ac`.
- Added an end-to-end composed test across TIA retry disclosure, real Foundation Owner approval, Group governed runtime, Group usage settlement audit and TIA durable Research Run Coverage.
- Group settlement fault injection commits the exact SETTLED reservation and immutable settlement outbox, then simulates loss of the caller's commit acknowledgement. Group recovers by reading back the exact Business-scoped reservation and matching outbox event; provider invocation and settlement each occur once.
- TIA then writes child coverage and FINALIZED attempt event. A second fault injection loses the caller acknowledgement after the TIA transaction has committed both records. The next retry reads back the exact durable child and returns `REPLAYED_FROM_DURABLE_COVERAGE` without a second provider invocation, usage reservation or settlement.
- The test correlates the Group settlement reservation/outbox and TIA attempt/coverage using the same reservation ID, provider/service, provider request ID, receipt reference and cost basis.
- Exact-head checks all SUCCESS: Enterprise Batch Tests, TIA D03 Research Integration Contract Tests, Census and Append Event checks. Test-only fault injection; no provider activation, credentials, external calls, billing, model transfer, supplier communication or deployment.

## 2027-01-02 continuation — PR #2324 merged: PostgreSQL settlement and TIA finalization acknowledgement recovery

- **PR #2324** merged to `main` as `11d25d6cae83434cc47b5ceec98bc5ce0762c2b1`.
- Added PostgreSQL conformance for a composed TIA retry using the PostgreSQL provider usage guard/outbox, provider-account rate limiter/circuit controls and PostgreSQL Research Run Coverage repository over one caller-owned connection.
- The test commits the exact Group SETTLED reservation and immutable settlement outbox, then injects loss of the settlement caller acknowledgement. It confirms the durable reservation/outbox by exact readback. It then commits TIA child coverage and FINALIZED attempt history, injects loss of the TIA finalization acknowledgement, and proves the public retry path replays the exact durable child without a second provider invocation or settlement.
- Reservation, provider, service, provider request ID, receipt reference and cost-basis lineage are correlated across the Group usage outbox and TIA child coverage. The provider is invoked exactly once.
- Exact-head checks all SUCCESS: TIA Operational Acceptance, TIA Governed Provider Integration, TIA D03 Research Integration Contract Tests, TIA DB2-L AST Census, TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance and Project Activity Ledger.
- **Important boundary:** this is PostgreSQL Group-usage/TIA-coverage conformance on one shared connection. The test uses a test-local Foundation repository wrapper and an injected synthetic approval predicate; it does not yet prove composition with the actual PostgreSQL Foundation repository or production Owner-approval verifier. It also does not close/reconnect the database connection between lost acknowledgement and replay. Do not overstate those remaining legs as complete.
- Test-only fault injection; no runtime, schema, provider activation, credentials, external calls, billing, model transfer, supplier communication or deployment changes.

### Next integrated execution — real Foundation composition and reconnect recovery

1. Replace the test-local Foundation repository wrapper with the actual PostgreSQL Foundation repository and the exact Owner-approval verifier for non-zero usage cost, preserving the same caller-owned connection and trusted Business scope.
2. After Group settlement and TIA finalization commit-ack loss, close the connection, reconnect, reconstruct Foundation/Group/TIA repositories and retry through the public TIA path. Prove exact durable readback returns the same child without a second provider call, reservation or settlement.
3. Add rollback counterparts proving no partial settlement/outbox or coverage/FINALIZED child can become replay-eligible; test concurrent duplicate retry requests, Business isolation and bounded history.
4. Keep all acceptance local and deterministic. No live provider credentials, account activation, paid external usage, target-site retrieval, model transfer, supplier communication or production deployment.


## 2027-01-02 continuation — PR #2328 merged: PostgreSQL Foundation Owner approval and reconnect replay

- **PR #2328** merged to `main` as `2b11f12bb125ec123fa8927607ff681b9c6346d1`.
- Replaced the test-local Foundation repository shim with the actual `PostgreSQLFoundationWorkforceRepository` and `FoundationApplication` Owner-only permission/authority/approval workflow.
- The real `FoundationProviderUsageApprovalVerifier` reads the exact persisted approval request, Owner approval, Owner-reserved permission and active `OWNER_ONLY` authority rule over the same PostgreSQL connection as Group usage and TIA coverage.
- The approval binds exact Business, provider and service. The test proves no independent reviewer is required, consistent with DEC-AUTH-005 and the Owner-only governance direction.
- After Group settlement and TIA finalization commit acknowledgements are lost, the test closes the original connection, reconnects, reconstructs Foundation/Group/TIA repositories and runtime, and replays the same durable child without another provider call or settlement.
- Exact-head checks all SUCCESS: PostgreSQL Persistence Conformance, Enterprise Batch Acceptance, D03 Research Integration Contract Tests, DB2-L Census and W1 D05 AST Audit Producer Census. No live provider/account, paid external call, model transfer, supplier communication or deployment.

## 2027-01-02 continuation — PR #2329 merged: PostgreSQL TIA coverage atomicity, isolation and bounds

- **PR #2329** merged to `main` as `74c23712a9b5eaead062cf8b7f1bf0539c952d5d`.
- Added PostgreSQL proof that coverage row plus attempt event roll back together when the caller transaction fails.
- Verified exact Business-scoped coverage and attempt-event reads, including cross-Business negative lookups.
- Inserted more than 200 run and attempt-history records and proved both list APIs return the latest bounded 200 in deterministic order and reject larger caller limits.
- Used two independent PostgreSQL connections to concurrently write the same exact idempotent run. Both callers resolve to one durable record. Reusing the same run ID with different metadata or the same idempotency key with changed payload is rejected as a typed `TIAResearchRunCoverageConflict`.
- This exposed and fixed a PostgreSQL-specific edge: `ON CONFLICT` now handles both the run primary key and idempotency uniqueness constraints, then performs exact idempotency readback. A primary-key collision with no matching idempotency record becomes a typed conflict rather than leaking a raw unique violation or NotFound.
- Exact-head checks all SUCCESS, including PostgreSQL Persistence Conformance, Enterprise Batch Acceptance and W1 census.

## 2027-01-02 continuation — PR #2330 merged: Group settlement rollback and duplicate provider invocation guard

- **PR #2330** merged to `main` as `7cc7deacfd64340cc9f4fd2622d3300c2cb5b112`.
- Injected a failure after the PostgreSQL usage reservation row is updated to `SETTLED` but before transaction commit/readback. The transaction rolls back to `RESERVED`; a subsequent valid settlement succeeds.
- Executed two Group provider executors over independent PostgreSQL connections with the same Business/provider/service/idempotency key. The second receives `UsageReservationAlreadyExists` before entering its operation. The provider operation runs once, and the reservation settles once.
- Exact-head checks all SUCCESS: PostgreSQL Persistence Conformance, Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger.

## 2027-01-02 continuation — PR #2333 merged: TIA retry single-flight claim

- **PR #2333** merged to `main` as `c40a48dbee79ee9a04fdfd9b1ebbf1a0a009587c`.
- Added migration v5, a PostgreSQL partial unique index on `(run_id, provider_id, service_id)` for `event_type='STARTED'`. The SQLite reference adapter has the matching partial unique index.
- This is an atomic database-level claim for the deterministic retry attempt. Two independent `TIAApplication` instances and PostgreSQL connections are synchronized after eligibility reads and race the same retry. Exactly one durable STARTED claim succeeds; the loser is rejected before Group runtime/provider invocation.
- The losing caller does not append a misleading `UNKNOWN` or `NOT_STARTED` event. The winning attempt invokes the provider once, settles one usage reservation, and later durable replay after reconnect returns the same child without another provider call.
- The duplicate caller currently receives `TIAResearchIntegrationError` stating that STARTED intent could not be durably persisted; it is safe but not yet a dedicated public in-progress response. Exact-head checks all SUCCESS, including PostgreSQL Persistence Conformance (889 tests), D03 Research Integration Contract Tests, Trade Discovery Evidence Chain, Adaptive Country Intelligence, Discovery/Website Provider Tests, DB2-L Census, W1 D05 Census and Final Enterprise Batch Acceptance.
- The W1 constructor-census baseline was updated from 219 to 220 solely to account for the additional test-only FoundationApplication fixture; no source-side authorization boundary changed.

## 2027-01-02 continuation — PR #2335 merged: typed retry-claim API conflict

- **PR #2335** merged to `main` as `0466b2a61f1161f1bef07f0892280a9a38dbdddc`.
- When the durable STARTED append does not report success, TIA now reads back the exact attempt history and compares run ID, Business scope, request/version, plan/payload digests, query IDs, provider/version/service and prior-run lineage.
- Only a matching persisted STARTED event produces `TIAResearchAttemptAlreadyClaimed`. If readback is unavailable or the identity does not match, TIA retains the generic integration failure and blocks provider invocation.
- The authenticated retry API maps the proven duplicate to HTTP 409 with stable code `tia_research_attempt_already_claimed`, the exact run ID and next action to read run history or retry for durable replay. It does not claim the winning attempt is still running. API, TIA contract, PostgreSQL, operational, census and enterprise acceptance checks all passed.

## 2027-01-02 continuation — PR #2337 merged: TIA Workspace retry conflict recovery

- **PR #2337** merged to `main` as `7dde0d7a97964d31426079cedc711d3dbf088a95`.
- The API client parses only the exact typed 409 code and retains the server-issued run ID in `TIAResearchAttemptAlreadyClaimedError`.
- TIA Research Run History displays a non-completion notice and refreshes authenticated run/attempt history. It does not mark the retry successful, discard the durable retry identity or submit another provider invocation. Owner Dashboard Web Build, Playwright E2E and Final Enterprise Batch checks all passed.

## 2027-01-02 continuation — current-main TIA RLS evidence crosswalk

- The current `TIA_BUSINESS_SECURITY_POSTGRES_MIGRATIONS` enables RLS on 24 TIA data relations plus `ai_group_schema_migrations`. The 24 comprise 17 core/business tables and seven evidence/revision/attempt-history tables.
- Neither `CREATE POLICY` nor `FORCE ROW LEVEL SECURITY` is present in the current TIA migration source. These tables therefore remain default-deny for non-owner roles subject to RLS. This does not prove which role any deployed or proposed HTTP/worker runtime uses.
- **PR #2339** merged to `main` as `dd1ff70bd7068b3c304b22df292632d0645f5a3a`. The disposable PostgreSQL non-owner default-deny test now probes all 24 TIA data relations, including the five previously unprobed Research Run Coverage/attempt and intake mapping revision/outbox tables. Valid synthetic parent records are used so denial is attributable to RLS. All PostgreSQL, DB2-L Census, Project Activity Ledger and Final Enterprise Batch checks passed.
- PR #2329 still proves repository-level Business predicates through PostgreSQL test-owner connections, not RLS enforcement. The single-flight index on attempt events is a concurrency constraint, not a tenant policy.
- The updated current-main inventory and full 24-relation default-deny evidence are recorded in `TIA_DB2L_RLS_RUNTIME_ROLE_ARCHSEC_DECISION_BRIEF_2026-12-21.md` §7. The existing Model A/Model B runtime-role decision remains unselected; no trusted scope context, production role, positive policy, grant, `FORCE RLS`, or production deployment is authorized by this evidence update.

- **PR #2341** merged to `main` as `57149b07889e3aaa4979fd97374dfb7b404cf492`. PostgreSQL acceptance now asserts the direct/parent-inherited scope matrix for all 24 RLS-enabled TIA relations, including 22 direct Business discriminators, 20 Group columns, eight Company columns (seven nullable, one required) and four scope-relevant FK edges.
- The two mapping child/outbox tables have no direct tenant columns and inherit scope only through `mapping_set_id` to `tia_intake_payload_mapping_sets`. The intake transition and legacy payload-field mapping tables have direct Business scope and a parent signal FK but no Group/Company columns.
- The full schema/FK crosswalk is recorded in `TIA_DB2L_RLS_RUNTIME_ROLE_ARCHSEC_DECISION_BRIEF_2026-12-21.md` §7.5. This is not yet a complete repository-method authorization audit.

- A bounded review of current-main application/repository paths is now recorded in `TIA_DB2L_RLS_RUNTIME_ROLE_ARCHSEC_DECISION_BRIEF_2026-12-21.md` §7.6. It traces Intake pre-auth scope resolution, mapping revision parent checks, evidence-link validators, D03 project/receipt lineage, and Research Run Coverage/attempt Business filtering.
- Key caution: several repository writes rely on application-level exact-scope validation. Simple FKs do not always enforce that a child row's Business matches its parent, and the evidence-link repositories do not independently resolve both referenced parents. This is not a proven exploit or a request to add schema constraints; it is an explicit design boundary for future RLS and runtime-role work.

- **PR #2344** merged to `main` as `cdda9086b59e0f89c0fbda3bcbe3ac9a75ccf537`. Intake mapping application tests now reject same-Business/different-Group, same-Business/different-Company and cross-Company D03 evidence before the mapping repository is called. These prove full Scope equality at the application boundary, not a database composite FK or positive RLS policy.

- **PR #2346** merged to `main` as `648b2e8d3a1ffb9a67466711b233173926bfbb7f`. Real PostgreSQL acceptance now proves the immutable mapping repository locks and compares exact signal/TradeRequest Group/Company/Business scope and versions, rejecting same-Business/different-Group and same-Business/different-Company parents before mapping-set/field/outbox writes.

- **PR #2348** merged to `main` as `afd9228c25681ba2392c2fadb7c687960bb3eb9d`; **PR #2349** merged as `8f5672fd55ea856334e55cc7cd2771d24a85d000`. Real PostgreSQL acceptance now rejects cross-Business Offer/Evidence and Analysis/Evidence links before either append-only link repository is called.
- The current application path resolves both Offer and Evidence using the authorized Business. This is an application-level guard; the link tables do not independently resolve both parents or provide positive RLS enforcement.

## 2027-01-02 continuation — PR #2351 and #2352 merged: exact-scope read checks

- **PR #2351**: D03 receipt-binding read tests reject same-Business/different-Group and same-Business/different-Company TIA/D03 evidence; wrong-scope D03 pages are rejected before byte-read verification.
- **PR #2352** merged as `5d3987d0b365c893b3e9742d3aea6dd9e250ee05`. Protected TradeRequest reads and selected Research Desk/discovery/D03 project-link/retry/coverage/history paths now compare the persisted TradeRequest's full Group/Company/Business tuple with the authoritative Foundation Business record. Missing Foundation read port or Business record fails closed. All exact-head checks passed, including contract, PostgreSQL conformance, enterprise batch, census, operational acceptance and append-event.
- This is application-level exact-scope validation, not database RLS or composite-FK enforcement. It does not select Model A/Model B or authorize roles, grants, GUC context, runtime credentials or deployment.
- Direct TradeRequest lookups remain in Intake mapping/transition/replay, claim/evidence, RFQ, D03 receipt preparation/snapshot, source-stated analysis and offer-analysis methods. These are the next audit targets; do not claim all request paths are covered.

## 2027-01-02 continuation — PRs #2354 and #2355 merged: broadened authoritative request-scope checks

- **PR #2354** merged as `00058948cc51cb23a1f07a02a26f459ccc0c229d`: D03 receipt preparation, project-link snapshot rechecks, source-stated analysis provenance and atomic commercial/operational assessment now validate the persisted request's full scope against Foundation.
- **PR #2355** merged as `88f89139184bde1a9a52fe65597750fc978c7278`: lifecycle transitions, TradeRequest-backed claim/evidence writes and RFQ creation use the same validator.
- Progressive TradeRequest creation now fills an omitted Company only from the authoritative Foundation Business before authorization, fingerprinting and persistence; conflicting caller-supplied scope is rejected. This avoids blocking valid initial discovery while ensuring persisted requests carry complete Group/Company/Business scope.
- The remaining direct TradeRequest reads in Intake mapping and idempotent create replay were inspected: Intake compares exact scope on initial and locked parent reads plus versions before append; replay compares exact scope, actor and fingerprint. These remain explicit validations rather than helper calls.
- Exact-head CI passed for both PRs. No RLS, roles, grants, composite FKs, tenant GUC, provider activation, credentials or production deployment changed.

### Next integrated execution — finish repository authorization coverage

1. Complete the method-by-method audit of all 24 RLS-enabled TIA relations across read/list/update/delete, joins, retry/replay, reporting and background-worker access. Distinguish parent-authorized detail reads from metadata-only pre-auth lookups.
2. For each repository operation, record the effective caller, trusted context source, full scope derivation, parent lineage checks, transaction/UoW boundary, audit event, and whether the repository itself enforces Business predicates or relies on application validation.
3. Add focused negative PostgreSQL tests where current parent relationships can cross Group/Company while retaining Business IDs; preserve valid same-scope and nullable-Company semantics.
4. Produce a decision-ready RLS/runtime-role proposal only after the method audit. Keep Model A/Model B unselected until the explicit Owner decision. No tenant GUC, role/grant, positive policy, composite FK or runtime credential changes in this audit phase.
5. Preserve production-first behavior: do not block progressive discovery, do not promote unverified evidence, and do not add external provider/communication side effects. Keep rollback, reconnect, exact idempotency, bounded-history and partial-recovery guarantees.


## 2027-01-02 continuation — bounded 24-relation PostgreSQL repository inventory

- **PR #2356** merged as `1fa24c55123c4e43be4c31352ac4ced03a33a50f`, recording #2354/#2355 and the next method-level audit.
- Current-main source inspection now maps all 24 RLS-enabled TIA data relations to their PostgreSQL repository surfaces, observed Business/full-Scope selectors, write patterns and parent-validation boundaries in `TIA_DB2L_RLS_RUNTIME_ROLE_ARCHSEC_DECISION_BRIEF_2026-12-21.md` §7.11.
- Key distinction: most repository methods filter by Business, while D03 project-link selectors bind Group/Company/Business; immutable Intake mapping revision creation locks both parents and checks exact scope/version; Intake mapping audit relay scans lifecycle state as an internal worker, not a tenant-facing API.
- The inventory is not yet a complete call-site audit. Next inspect all application and worker callers for each relation and record actor, trusted scope source, parent lineage, UoW and audit. No RLS policies, FORCE RLS, composite constraints, runtime roles, grants or tenant GUC changes are authorized by this inventory.


## 2027-01-02 continuation — PRs #2358 and #2359 merged: protected entity-read scope hardening

- **PR #2358** merged as `67c850dec48c22b1b42e9128701bc01c9cc15128`: centralized Foundation Business scope resolution; protected counterparty/RFQ/analysis reads; request and offer collections now retain only records matching the authoritative full Scope; operational assessment and report generation validate the exact persisted TradeRequest.
- **PR #2359** merged as `c39c8e236824b95ae8d166c0d38676907ca20358`: website inspection, verification, RFQ create/read/approval and risk-review paths validate exact counterparty/Offer/request scope.
- Exact-head CI passed for both. No positive RLS policy, FORCE RLS, composite FK, tenant GUC, role/grant, credential or production deployment changed.
- The 24-relation repository inventory is now complemented by application-facade checks, but the full internal service/reporting/join/background-worker caller audit remains open. Remaining direct TradeRequest repository reads in the facade are Intake mapping and idempotent replay; both have explicit exact-scope/version/fingerprint checks.

### Next integrated execution — internal service and worker call-site audit

1. Trace OfferIntakeService, RiskReviewService, CounterpartyVerificationService, TIAReportService, OperationalAssessmentService, discovery, D03 and Intake mapping callers. Record whether they can be invoked outside the authenticated TIA facade and which exact-scope/parent checks they perform themselves.
2. Trace report and analysis joins across offers, evidence links, D03 bindings, operational assessments and history. Prove cross-Business and same-Business/different-Group/Company rows are not combined.
3. Trace background workers (especially Intake mapping audit relay) for system identity, payload scope validation, replay/idempotency, outbox acknowledgement and cross-Business execution authority.
4. Add focused negative tests at any direct service/worker boundary that lacks the same guarantees as the TIA facade. Keep metadata-only pre-auth lookups explicitly classified.
5. Only after this audit prepare the RLS/runtime-role proposal for Owner decision. Do not add positive policies, FORCE RLS, composite constraints, tenant GUC, roles or grants in this phase.


## 2027-01-02 continuation — PRs #2361 and #2362 merged: internal service scope checks

- **PR #2361** merged as `f47d869318a9d58bd628b4e5098044b1a0d5962c`: OfferIntakeService now validates that the returned Counterparty profile matches the Offer's full Group/Company/Business scope.
- **PR #2362** merged as `b1e71b0eae075811e915f75c3dc7db3aaa7e0575`: TIAReportService now validates VerificationCheck and RiskReview Scope before report aggregation, closing two same-Business/different-Group/Company join gaps.
- The inspected service set now has explicit exact-scope parent checks at the TIA facade and relevant domain-service boundaries. Intake audit relay remains an internal caller-scheduled component only; no relay wiring or scheduler exists in `tia.postgres_runtime.py`, and no production worker identity/activation is established.

### Next integrated execution — finalize service/worker and report join coverage

1. Add report-level tests for cross-scope candidate, counterparty, Offer, RFQ, analysis, operational, evidence, D03 binding, verification and risk-review joins using same Business with mismatched Group/Company where the schema permits.
2. Inspect alternate callers of OfferIntake, verification, risk, reporting, operational and discovery services; prove none bypasses the authenticated TIA facade in production composition.
3. Keep Intake audit relay disabled/uncomposed until the D05 event disposition, W1 audit-port boundary, worker identity/authorization, source-record read-back and operational scheduling/monitoring contracts are resolved. Do not invent a scheduler or mark the outbox delivered without exact Foundation acknowledgement.
4. Finish the 24-relation read/write/delete/join/replay/worker call-site matrix. Then present the RLS/runtime-role options to Owner without selecting a model or applying policies, roles, grants, GUCs or composite constraints ahead of that decision.


## 2027-01-02 continuation — PR #2364 merged: exact Offer mapping readback

- **PR #2364** merged as `ccbfd96a41c01210886b6ebf691b1dfe69be7a04`: Offer evidence mapping history now rejects OfferFactEvidenceLink and AnalysisInputEvidenceLink records whose Group/Company/Business Scope differs from the exact authoritative Offer Scope.
- **PR #2361** and **PR #2362** also merged: Offer Intake validates exact Counterparty Scope; TIAReportService rejects VerificationCheck/RiskReview rows outside the report TradeRequest Scope. All exact-head CI passed.
- **PR #2363** documented internal service/worker findings. Intake audit relay remains uncomposed from `tia.postgres_runtime.py`; no production scheduler or authorized worker identity is established.

### Next integrated execution — close remaining report and worker call-site questions

1. Continue report-join negative tests across the full 24-relation graph, including same-Business/different-Group/Company where each relation can contain such a row.
2. Verify every API and internal caller reaches the authenticated TIA facade or independently validates the exact parent Scope; record any intentionally trusted internal-only ports.
3. Keep Intake audit relay uncomposed until D05 disposition, W1 audit-port boundary, worker identity/authorization, source mapping-set readback and operational scheduling/monitoring are resolved. Do not add an automatic scheduler or claim delivery.
4. Finish the relation-by-relation join/read/write/replay/delete/background-worker matrix. Only then prepare RLS/runtime-role options for Owner decision; no policies, roles, grants, GUC or composite constraints are applied in this phase.


## 2027-01-02 continuation — PR #2366 merged: accepted discovery replay scope

- **PR #2366** merged as `39117ba4205e20697f087013a9c9b9eb41ff5b41`: accepted DiscoveryCandidate replay now validates the existing promoted Counterparty's full Scope against Foundation and the exact candidate/TradeRequest Scope before returning it. The final exact-head CI passed; the earlier run only exposed an overly narrow test error-message assertion, which was corrected.
- The inspected TIA facade read/write paths and relevant Offer/Report services now have materially stronger full-scope enforcement. Remaining trust boundary is internal service/worker alternate entrypoints, report joins beyond current tests, and the Intake mapping audit relay.

### Next integrated execution — worker boundary and final relation matrix

1. Finish the full 24-relation call-site matrix, with every read/list/create/update/delete/join/replay/background path mapped to actor, scope source, parent validation, UoW and audit behavior.
2. Decide whether the Intake mapping audit relay is required for MVP/production and, if so, resolve its exact D05 event disposition, W1 audit-port contract, worker identity and authorization, immutable source-record readback, durable Foundation acknowledgement, scheduling, retry/quarantine and monitoring. Do not wire it prematurely.
3. Add PostgreSQL negative join tests for any remaining untested same-Business/different-Group/Company relationship; retain valid progressive discovery and exact request Company canonicalization.
4. Present the RLS/runtime-role options only after the method/worker matrix is complete. Wait for Owner's explicit trust-model decision before policies, FORCE RLS, composite constraints, roles, grants or tenant GUC changes.


## 2027-01-02 continuation — PR #2368 merged: ten report input scope joins covered

- **PR #2368** merged as `2fc218565b01eedfc27dadab59ce5fe4ba1f3185`. Added same-Business/different-Group or Company negative report tests for candidates, counterparties, offers, RFQs, analyses, evidence, operational assessments and D03 receipt bindings. Existing tests cover VerificationCheck and RiskReview. All ten current report input families now have explicit negative scope coverage; exact-head Enterprise Batch, Operational Acceptance, Census and both Append Event checks succeeded.
- Bounded source caller census: the PostgreSQL TIA composition constructs the domain services; protected calls for Offer Intake, verification, risk review, operational assessment and report generation route through `TIAApplication` in inspected source. No non-test production factory invocation of `build_postgres_tia_composition` was established, so production API reachability remains UNKNOWN.
- The Intake mapping audit relay remains uncomposed and has no production worker factory/scheduler or worker identity. `TIAAgentTaskWorker` is a distinct worker and does not deliver the Intake mapping audit outbox.

### Next integrated execution — complete repository operation and worker matrix

1. Finish per-relation create/update/delete/transition/replay/list and join call-site coverage, including legacy Intake mappings, research run coverage/attempt events and immutable mapping-set child rows.
2. Verify all PostgreSQL repositories and their parent-link operations have negative same-Business/different-Group/Company tests where schema shape permits; explicitly document relations whose scope is inherited from a parent.
3. Keep the Intake audit relay uncomposed until D05 event disposition, W1 worker identity/authorization, source projection read-back, Foundation append acknowledgement, scheduler/retry/quarantine and monitoring are all proven.
4. Once the operation matrix is complete, prepare Model A/Model B RLS/runtime-role options for Owner decision. Do not apply policies, FORCE RLS, composite constraints, tenant GUC, roles or grants before that decision.


## 2027-01-02 continuation — PR #2370 merged: Research Run history exact-scope and audit ordering

- **PR #2370** merged as `e64e6346d3b6bde42a2ce3dc128a523ed7610dd0`: Research Run Coverage history validates full Scope and exact request identity; Attempt Event history validates full Scope and request identity. Both checks now occur before the successful read audit is appended, inside the same read transaction.
- Negative tests cover same-Business/different-Group Coverage, same-Business/different-Company Attempt Events and mismatched request identity in Coverage payload. Exact-head Enterprise Batch, PostgreSQL Conformance, Census, Contract Tests, Operational Acceptance and Append Event checks all succeeded.

### Next integrated execution — finish remaining 24-relation operations and RLS trust-model evidence

1. Complete relation-by-relation write/transition/replay and legacy Intake mapping review; separate immutable append-only rows from versioned mutable state and the worker-owned outbox lifecycle.
2. Prove exact parent-scope inheritance for mapping-set fields/outbox and all other child relations, including negative same-Business/different-Group/Company tests wherever the schema permits.
3. Keep the Intake mapping audit relay uncomposed until D05, W1 worker identity/authorization, Foundation acknowledgement/read-back, retry/quarantine and operations are resolved.
4. Then prepare RLS/runtime-role Model A/Model B options for Owner decision; no positive policies, FORCE RLS, composite constraints, tenant GUC, roles or grants are applied before that decision.


## 2027-01-02 continuation — relation write/transition census

- Current-main source census found the exposed TradeRequest create/list/read/transition paths and DiscoveryCandidate ingestion/status transition routed through the TIA facade; Offer receive is routed through OfferIntake after exact request/evidence/Counterparty checks; RFQ create/read/approval submission is routed through the facade. No outbound RFQ dispatch is implied.
- `PostgreSQLIntakeSignalRepository.create` and `save_transition` have no non-test source caller in the inspected repository, and no TIAApplication Intake Signal create/transition facade was found. The authenticated task host's scope-only pre-auth read followed by Foundation authorization and verified mapping read is the active source path.
- The Intake mapping-set writer locks exact signal/request parents, compares full Scope and versions, then appends immutable set/fields/outbox in one caller-owned transaction. The verified reader rechecks both parent scopes/versions and delivered Foundation audit identity before loading child fields through the parent ID.
- Offer repository `save` supports versioned status updates but has no non-test source caller found; do not mistake this adapter method for an exposed Offer editing workflow. Attempt Event history has immutable update/delete triggers. No business-facing delete API was found in the bounded 24-relation source search.
- Intake audit outbox remains a cross-Business internal relay surface with no established production worker factory/scheduler/identity. No RLS/role/schema/deployment changes were made.

### Next integrated execution — remaining relation edges and production composition proof

1. Continue with D03 project-link lifecycle, evidence/claim-assessment append paths, verification/risk/report/operational record creation and Offer/Analysis evidence-link mutations; verify each caller's exact parent lineage and transaction owner.
2. Inspect legacy `tia_intake_payload_field_mappings` compatibility readers/writers and all direct SQL consumers; preserve the immutable mapping-set path as canonical and avoid creating a second source of truth.
3. Finish proving whether any deployment/API factory invokes `build_postgres_tia_composition`, and identify exact API, worker and migration database roles only from deployment evidence. Do not infer from source composition helpers.
4. Keep the RLS/runtime-role decision and Intake relay activation gated; no positive policy, FORCE RLS, composite FK, tenant GUC, role/grant or production deployment before Owner decision and required governance evidence.


## 2027-01-02 continuation — PR #2373 merged: report exact request lineage

- **PR #2373** merged as `4c0e1ae952b36d97746e0e5289527031d9a42046`: report aggregation now validates exact `request_id` on candidates, offers, analyses, operational assessments and RFQs; D03 receipt bindings must match the report's full Scope and request identity. Negative tests cover all six request-bound input families. Exact-head Enterprise Batch, PostgreSQL Conformance, Census, Operational Acceptance and Append Event checks succeeded.
- Report aggregation now checks both full Group/Company/Business Scope (PR #2368) and request lineage (PR #2373). Counterparty/Verification/Risk/Evidence history remains Business-scoped and is included only through the exact counterparties/offers/evidence linked to the request; that history is not misrepresented as created by this request.

### Next integrated execution — remaining D03, evidence and operational record mutation paths

1. Audit D03 project-link create/read idempotency and exact request/project-version lineage; verify no cross-request project link can be surfaced through a report or task host.
2. Audit EvidenceItem and ClaimAssessment append/read paths, including subject lineage, same-Business/different-Group/Company payload drift and audit ordering.
3. Audit VerificationCheck, RiskReview, OperationalAssessment and Report append semantics and their exact parent IDs/version snapshots; preserve immutable history.
4. Continue proving production composition/role reachability separately from source-level adapters. Keep RLS selection and Intake relay activation gated by Owner and W1/D05 decisions.


## 2027-01-02 continuation — PR #2375 merged: Evidence parent-scope validation

- **PR #2375** merged as `f26aea8d03355f7f8c22a1229f965bef7fd5e597`: EvidenceItem writes now compare the full Evidence Scope with the exact persisted Counterparty or TradeRequest parent before insert. Negative same-Business/different-Group test proves no row is persisted. Exact-head Enterprise Batch, PostgreSQL Conformance, Census, Contract Tests, Operational Acceptance and Append Event checks succeeded.
- `assess_claim_as_owner` already verifies exact Owner context, subject Scope, evidence Scope, subject identity and claim key. D03 project-link creation is Owner-only, exact-request-version-bound, idempotent, and revalidates the D03 active project and Foundation request before immutable append. Verification/Risk/Operational/Report persistence is append/read oriented; report now checks full scope and request lineage.

### Next integrated execution — complete production composition and worker trust boundary

1. Finish source-level audit of direct repository consumers and legacy evidence/mapping adapters; ensure no alternate writer bypasses the authenticated TIA facade.
2. Establish actual deployment/API composition caller, exact database role and connection lifecycle from deployment artifacts, not repository helpers or CI. Production reachability remains UNKNOWN until this is proven.
3. Resolve the Intake audit relay worker's identity, exact D05 disposition, W1 authority, Foundation append/read-back acknowledgement, retry/quarantine and operational scheduler before wiring it.
4. Prepare the RLS/runtime-role trust-model decision packet only after the relation and worker matrix is complete. No positive RLS policy, FORCE RLS, composite FK, tenant GUC, role/grant or production deployment before explicit Owner decision.


### Legacy Intake relation disposition — current-main source census

- `tia_intake_payload_field_mappings` is still RLS-enabled but no current non-test reader/writer was found beyond migration/initialization references. The legacy `save_for_request` method hard-fails; `load_payload_field_mappings` is a compatibility projection over the verified mapping-set loader and has no non-test source caller found. The authenticated task host uses `load_verified_payload_mapping_set` after Foundation authorization.
- `tia_intake_signals.create` and `save_transition`/`list_transitions` exist at repository level but no non-test source caller or TIA API create/transition facade was found. Do not treat these adapters as a live Intake Signal workflow.
- No legacy table drop or new Intake lifecycle API is authorized by this audit; retain the schema inventory and keep the canonical immutable mapping-set path.
