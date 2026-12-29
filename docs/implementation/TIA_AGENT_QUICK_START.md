# TIA Agent Quick Start — Resume Without Re-reading the Project

**Purpose:** Give every new TIA execution session a fast, reliable entry point. Read this first, then the linked current checkpoint. This is an index and compact state summary, not a replacement for live GitHub evidence or governing specifications.

## 1. Mandatory startup — fast path

1. Read this file.
2. Read `docs/implementation/OWNER_EXECUTION_CHECKPOINT_2026-12-29.md` (latest Owner checkpoint; refresh live main before acting).
3. Read `docs/governance/TIA_EXECUTION_DELEGATION.md`, TIA-DEC-2026-12-20-02 (Owner-only authority and cross-functional execution), TIA-DEC-2026-12-10-01, and DEC-AUTH-001..004.
4. Read `docs/implementation/PROJECT_CONTINUATION_PROTOCOL.md`.
5. Refresh live GitHub state: `main` HEAD; open PRs and their exact heads/base/mergeability/reviews/checks; active blockers #510, #521, #455, #417 and task-specific issues. Read only the latest relevant Activity Ledger entries from `project-activity-ledger`.
6. Select the first incomplete, dependency-safe task from the checkpoint / Master Execution Plan. Inspect only the relevant source specifications, code, tests and workflows before changing them.

**Do not restart a full project audit by default.** Do not read every architecture, department, source register, historical checkpoint or the full activity log unless the task depends on it, a conflict is found, or live evidence shows the checkpoint is stale/incomplete. Expand the review only to the smallest set of sources needed to resolve the actual dependency.

## Current continuation delta — 29 December 2026

- Current application-code baseline: PR #2271 merged to `main` as `5c4970c14b30a1b765f35592f0099c889f51422b` from exact tested head `5edbd7d24bb3484a5327314c48c8b79c6ac18318`. Latest Owner checkpoint: `docs/implementation/OWNER_EXECUTION_CHECKPOINT_2026-12-29.md`. Refresh live main and docs commits before acting.
- PRs #2260–#2263 delivered Research Run Coverage persistence, exact-subset retry, run history and governed Research Desk controls. PR #2266 added D03 evidence metadata read-back. PR #2267 added Owner-only immutable D03 project linking. PRs #2268–#2269 added Owner-only ClaimAssessment creation/history and Workspace controls. PR #2270 added exact-source D03 capability provenance preview (read-only, non-persistent, UNASSESSED). PR #2271 adds Owner-only D03 receipt-binding history.
- D05-W1-FND062-007 classifies only `tia.evidence.d03_receipt_binding.list` on `tia_d03_receipt_binding_collection` as EC-08 FOUNDATION_ONLY. No permission ID, role mapping or employee grant is created.
- GET `/api/v1/tia/requests/{request_id}/counterparties/{counterparty_id}/d03-receipt-bindings` returns immutable TIA-side byte-read receipt metadata for the exact request/counterparty/Business. Owner identity and Business actor must match; all TIA repositories and Foundation audit share one physical transaction.
- Each record is classified CURRENT/HISTORICAL/LINK_MISSING/LINK_CONFLICT/LEGACY_UNBOUND by exact request version and immutable project-link identity. Bounded history exposes `history_complete`/`truncated`; no bytes, download/export or D03 re-read.
- PostgreSQL D03 receipt-binding repository is already wired in `src/tia/postgres_runtime.py` and included in the migration bundle; no migration has been applied. The D03 project-link repository/read port must also be configured for current-vs-historical reconciliation.
- Exact PR-head #2271 checks all SUCCESS: TIA Operational #687; PostgreSQL #1174; D03 Contract #617; Enterprise Batch #5473; DB2-L Census #1385; W1 D05 Census #1548; Web Build #110; Playwright #108; Project Activity Ledger #25607. Post-merge W1 D05 #1549, Ledger #25609, Web Build #111 and Playwright #109 all SUCCESS.
- No D03 re-read/mutation, byte read, document download/export, migration, production activation, provider activation, credentials, live provider calls, paid usage, model transfer, supplier communication, deployment or production cutover occurred. W0 remains ACTIVE; W1/#521 blocks W2; DB2-L/#1358 and TIA Production/#455 remain gated.

### Next integrated execution
1. Perform a read-only preflight of the deployed/approved PostgreSQL migration ledger and exact D03 project-link/read-port composition. Do not apply migrations or change production runtime without the Owner production gate.
2. Reconcile receipt-binding producer with D02 typed append acknowledgement, exact read-back, restart durability and UNKNOWN handling.
3. Implement field-specific source hierarchy, independent corroboration and freshness semantics without universal TTL or promoting D03 status to commercial truth.
4. Continue supplier-confirmed comparable-offer intake and evidence-backed landed-cost/time/risk comparison.

## 2. Mission and outcome

TIA (Trade Intelligence Agent) discovers commercial opportunities, buyers and suppliers; researches and verifies companies and sources; prepares commercial correspondence and RFQs within authorization; analyses offers, costs, risks and feasibility; and produces decision-useful trade intelligence. TIA is the first AI Group operating business, not the whole platform. Day-One scope is Trade Facilitator & Commercial Intelligence, not Principal Trading.

Optimize for real, useful commercial outcomes and measurable operating economics—not merely passing synthetic tests or producing activity.

## 3. Execution authority and current operating model

- TIA-DEC-2026-12-20-02 is the explicit Owner clarification: **the Owner is the only human participant; the assistant is the sole current assistant participant and the delegated cross-functional execution operator.**
- Perform the relevant CEO/executive, departmental, specialist-analysis, engineering, security, quality and integration functions as functional perspectives. Do not wait for nonexistent human department heads, committees, reviewers or approvers; do not fabricate separate identities, signatures, votes, approvals or independent reviews. DEC-AUTH-005 makes the Owner the sole human authority and removes mandatory independent human reviewer gates Group-wide; the assistant performs functional analysis and internal challenge, while reserved decisions remain Owner-approved. Preserve actual statutory/professional qualification requirements where specifically applicable.
- The assistant may make routine internal decisions under DEC-AUTH-004 and the TIA-DEC-2026-12-10-01 delegation, then implement them. It is an interim decision surrogate/delegated execution lead, not a legally appointed CEO, human officer, licensed professional or legal signatory.
- The Owner is the sole human decision-maker. Escalate Owner-reserved decisions directly to the Owner as a concise options-and-recommendation packet; after the Owner decides, record and implement the decision within lawful and applicable controls. Do not re-escalate settled choices or routine delegated engineering.
- Perform specialist analysis and internal challenge where capable, but never claim professional sign-off or independent assurance that did not occur. If a specific action legally requires qualified external input, constrain only that action and give the Owner practical options; continue unrelated safe work.
- Use integrated work packages; test at the component level as needed and perform coherent package/integration acceptance. Do not claim completion without evidence.
- Continue reversible, provider-neutral and dependency-safe work without waiting for routine Owner decisions.

**Owner-reserved:** new spend, paid usage/billing, procurement, provider engagement/activation outside an explicit bounded authorization, credentials/key custody, permission widening, protected-data transfer, external binding commitments/outbound commercial actions requiring approval, legal-entity/institutional changes, production deployment/cutover/launch, and formal gate acceptance. Do not bypass W0/W1 or other project gates.

## 4. MVP operating and measurement policy

The MVP is a controlled, production-relevant operating pilot—not a throwaway synthetic demo. Use available free services/free tiers during their permitted availability, within exact provider terms, quota and existing authorization. Human-in-the-loop is an intentional operating control and must be measured, not hidden.

For every meaningful task, capture (without exposing confidential payloads in logs): task cohort, source/provider/model/version, result quality and usefulness, verification outcome, latency, reliability/errors/quota, retries/uncertain outcomes, human intervention category and minutes, rework, downstream commercial outcome, and estimated cost per useful/qualified task.

Compare free and paid models on equivalent task cohorts when a paid comparison is separately authorized. Measure whether the paid model reduces human effort, rework or time and improves quality/conversion enough to justify its full cost. Calculate ROI using provider costs plus human operating cost and realized/credible commercial value. No paid usage, billing activation or paid fallback is authorized by this policy alone.

## 5. Data classification for the MVP

Use source and relationship context; do not classify all TIA data as confidential or public by default.

- Public internet information collected from open websites, public search, geographic search and specialist public portals may be classified PUBLIC only when it is genuinely publicly accessible and the source terms permit the intended collection, processing and provider transfer.
- Data purchased, licensed, subscription-gated or obtained from a paid data/API source is BUSINESS_CONFIDENTIAL for TIA, even if similar information appears elsewhere online.
- Direct/private conversations and non-public information received through relationship channels with company officers, employees, buyers or suppliers (including CFO/CEO channels), plus quotes, offers, negotiation details and deal-specific context, are BUSINESS_CONFIDENTIAL.
- Mixed, unclear, unassessed or unknown payloads remain BUSINESS_CONFIDENTIAL / fail closed. Derived summaries inherit the most restrictive source classification when they reveal protected context.
- A public URL does not make a mixed payload, private relationship context, or paid-source data public. Follow source terms, privacy obligations and provider-specific restrictions.

Gemini Free remains bounded by DEC-TIA-WPA-002: PUBLIC-only, minimized, terms-permitted content and its explicit readiness prerequisites. This new MVP operating policy does not widen Gemini's classification allowance, authorize other providers, or remove W0/W1/Foundation controls.

## 6. Current project checkpoint — 20 December 2026

Snapshot: **20 December 2026**. Read `docs/implementation/OWNER_EXECUTION_CHECKPOINT_2026-12-20.md` for exact PRs, commit SHAs, workflow IDs and limitations. Revalidate live GitHub state before action.

- Current main: `9fd54bc89a9c3e4420bc56302b60f7b37092ff4d`.
- W0 / Issue #510: OPEN; not accepted/closed.
- W1 / Issue #521: OPEN; dependent Foundation integration and protected operations remain gated. Continue independent work.
- DB2-L / Issue #1358: OPEN.
- TIA Production / Issue #455: OPEN / GATED.
- Model routing / Issue #417: OPEN.
- PR #1764: merged as `4c37d2e3c31847f067cf5b273b111e820e312b28`; establishes the Owner-only human authority and assistant cross-functional execution model. Decision `TIA-DEC-2026-12-20-02` is in the decision register and mandatory startup guidance.
- PR #1765: merged as `228394cd651fb2bda57705026d117f0666082c71`; adds documentary stage-gate evidence readiness without implying gate approval. All five exact-head workflows passed: D03 Contract Tests `50566136648`, DB2-L AST Census `50566136646`, W1 D05 AST Census `50566136629`, Project Activity Ledger `50566136657`, Final Enterprise Batch `50566136719`. Post-merge Project Activity Ledger `50566217142` passed; post-merge W1 D05 AST Census `50566217178` was still in progress at checkpoint creation.
- PR #1763: closed unmerged as stale/diverged; its intended stage-gate readiness change was rebuilt cleanly and merged via #1765. Do not reopen or merge the stale branch.
- PR #1766: merged as `3f6a1645c1da7f25b5c38bac0286e9c2e5e34492`; refreshed the current checkpoint and quick-start. Project Activity Ledger `50566311426` passed.
- PR #1767: merged as `9fd54bc89a9c3e4420bc56302b60f7b37092ff4d`; test-only PostgreSQL task-claim commit-ack-loss characterization. Exact-head PostgreSQL Persistence `50566404082`, Final Enterprise Batch `50566404005`, DB2-L AST Census `50566404083`, Project Activity Ledger `50566404074` all passed; post-merge Project Activity Ledger `50566515504` passed. The test proves conservative UNKNOWN/no-replay behavior only; it does not add recovery.
- Innovation governance decision `TIA-DEC-2026-12-20-01` remains final: Model A weights, inclusive ≥75 priority threshold, unresolved-critical-risk veto, and separate prior approval for every experiment. Operational scoring-scale/aggregation and critical-risk taxonomy details remain unspecified; do not invent them.
- The Owner-only execution decision `TIA-DEC-2026-12-20-02` applies immediately. The Owner is the only human decision-maker; the assistant performs cross-functional work within delegation and escalates reserved decisions directly to the Owner with options and a recommendation.

Do not infer operational acceptance, W0/W1/DB2-L closure, provider activation, production readiness or launch from these documentation/domain PRs.

## 7. Immediate execution sequence

1. The `tia.request.create` protected-operation slice is now implemented and merged: allowed authorization receipt, TradeRequest write and TIA action audit share one caller-owned PostgreSQL UoW; standalone calls reject STAGED; failure of the business write or TIA audit rolls back the staged authorization receipt too.
2. The portable process launchers already exist (`ai-group-api`, `ai-group-tia-worker`). Do not create duplicate launchers. Continue W1/#521 by proving the concrete API/worker factories and their trusted Foundation/workload identity, permission-catalogue/grant bindings and remaining injected authorizer/AccessController mappings. Do not infer production reachability from the test factory.
3. `build_postgres_tia_composition` is a reusable HTTP composition helper, not a production factory caller. The portable API runner requires `AI_GROUP_API_FACTORY`; the worker runner requires `AI_GROUP_TIA_WORKER_FACTORY`. Neither concrete production factory is established in repository source. Prepare their contract only after Foundation identity, same-connection persistence and DB2-L dependencies are proven.
4. Continue denial durability/visibility, lost-ack, restart and recovery evidence; STAGED remains opt-in for the one proven TIA create operation only. Do not widen it by repository type.
4. Keep #1358 Agent/Runtime PostgreSQL migration/cross-store work distinct from the completed TIA business request-to-report conformance journey; do not infer DB2-L closure.
4. Classify W2–W5 tasks as (a) independent—proceed now, (b) Foundation-dependent—build seams/tests now but defer integrated acceptance, or (c) protected production activation—keep gated. Start independent work.
5. Prepare the bounded free-tier operating pilot under existing provider-specific authorization; verify terms, exact model/project/quota, trusted classification, Foundation secret grant and smoke-test requirements before any live request.
6. Perform database/Supabase integration only when the execution plan reaches that step; use the Owner-confirmed `AI-Group-W1-Test` target and verify migrations then.
7. Keep external outreach, commercial commitments, paid usage and production cutover separately gated.

## 8. Evidence and closeout

Record exact branch, commit, changed paths, PR/issue, exact-head workflow run IDs/results and remaining gaps. Separate proposed, approved, implemented, tested, merged, operationally accepted and production-ready. Never claim an action or pass without live evidence. Update the Master Execution Plan, Phase Tracker, decision register and checkpoint when their semantic status or next action changes.

- PR #1658: merged as `d3af58d9466e713a2d2bf4faf6e14ec2eda25e20`; all five exact-head workflows passed (Workload Identity Contract, W1 D05 AST, TIA DB2-L AST, Project Activity Ledger, Final Enterprise Batch). Post-merge Project Activity Ledger `49972542421` and W1 D05 AST `49972542498` passed. The change preserves the primary pre-issuer failure when denial-audit append also fails and tests malformed issuer results without misreporting denial; unknown issuance reconciliation remains unresolved.


- PR #1659: merged as `ffec687d9b6b42ef3329cf265bb5b6aa7b7fa701`; exact-head Final Enterprise Batch `49972680634` and Project Activity Ledger `49972680653` passed; duplicate ledger run `49972804705` failed in append-event (cause unavailable in returned job metadata); post-merge Activity Ledger `49972804916` passed.
- Current-main W1 workload trust revalidation: `docs/implementation/W1_WORKLOAD_IDENTITY_CURRENT_MAIN_REVALIDATION_2026-12-17.md`. It confirms the Cloud Run bootstrap verifier is not the internal workload signer/verifier; the issuer/verifier and production factories remain unimplemented/unestablished in repository source. Unknown issuance remains fail-closed; no blind retry, new API/store, bearer escrow or production identity activation.


- PR #1660 merged as `903ad601745c1846e77c8ce74a555463b0a1bc2f`; exact-head Final Enterprise Batch `49973561419` and Project Activity Ledger `49973561400` passed. No post-merge push workflow run was returned.
- Workload issuance reconciliation has an internal Architecture/Security decision-surrogate disposition in Section 11 of `docs/architecture/W1_WORKLOAD_CREDENTIAL_ISSUANCE_RECONCILIATION_DEEP_REVIEW.md`: logical test-only idempotency/status semantics are reviewed-with-conditions; production issuer, key custody and bearer recovery remain gated. Next: test-only provider-neutral issuer interface and deterministic fake conformance.


- PR #1661 merged as `bca356311eabd9c9d41306d68684d4b6c6950f4f`: internal Architecture/Security decision-surrogate review approved logical test-only idempotency/status semantics, not production API or provider/key-custody choices.
- PR #1662 merged as `29611dcbef7df3b97595a25f56882e507fc09224`: test-only in-memory issuer fake and eight conformance cases added; Workload Identity Contract Tests passed 24 total tests (`49974465160`), DB2-L AST Census `49974465182`, Final Enterprise Batch `49974465278` and Activity Ledger `49974465132` passed. No post-merge push workflow run was returned.
- The test fake is not imported by `src/` or wired to the exchange. Production `InternalWorkloadCredentialIssuer.issue(...)` remains unchanged. Next: continue API/worker composition and Foundation identity/permission/grant mapping; production issuer integration remains gated.


## 9. Current-main refresh — scoped TIA request-create idempotency (17 December 2026)

- Original PR #1664 was closed without merge after its final commit deleted 1,354 files (277,285 deletions). The useful work was reconstructed on a clean branch based on main; only seven intended files were changed.
- Clean PR #1665 merged as `907f633d06437f75275c2aa344a00355a99391e1`. It adds opt-in `Idempotency-Key` support for `tia.request.create`, exact actor/Group/Company/Business scoping, versioned payload fingerprinting, 128-bit deterministic request IDs, exact replay, changed-payload conflict, and nested-savepoint recovery. The raw key and transient digest are not persisted; no schema migration or new permission was added.
- All six exact-head workflows passed: Project Activity Ledger `49981916269`; W1 D05 AST `49981916301`; Final Enterprise Batch `49981916259`; TIA DB2-L AST `49981916305`; TIA PostgreSQL Persistence `49981916265`; TIA Operational Acceptance `49981916273`. No post-merge push workflow result was returned at refresh; no post-merge CI pass is claimed.
- W1/#521 remains OPEN; W0 ACTIVE / NOT CLOSED; DB2-L/#1358 OPEN; TIA Production/#455 BLOCKED/GATED. Continue with source-grounded W1 API/worker factory and Foundation identity/permission/grant mapping; do not create duplicate launchers or infer external deployment wiring.


## 10. Current-main refresh — progressive product requirements UI (17 December 2026)

- PR #1666 merged as `a5ddbb9e718392a588b9d8c6d701bd57db30f559`.
- Exact-head workflows on `4ca4d95d70a5f484d681879215a485418e8b8f9d`: Owner Dashboard Web Build `49986239113`, Owner Dashboard Playwright E2E `49986239221`, Final Enterprise Batch Acceptance `49986239118`, Project Activity Ledger `49986239157` — all PASS.
- The TIA workspace now shows the existing read-only product-family assessment by request version and stage, including missing fields and clarification questions. It does not add a write route or infer product specifications/classifications.
- No post-merge push workflows were returned for the merge SHA; exact-head CI is PASS and post-merge CI is NOT CLAIMED.
- Owner decision #1575 remains OPEN. W1/#521 remains OPEN / BLOCKING W2; DB2-L/#1358 OPEN; TIA Production/#455 BLOCKED/GATED.
- Continue W1 with source-grounded API/worker factory and Foundation identity/permission/grant mapping. Do not add duplicate launchers, infer production factory bindings, or activate production identity/deployment.


## 11. Current-main refresh — test-only workload issuer reconciliation choreography (17 December 2026)

- PR #1668 merged as `64480f2f23232643dfe92a4fbacd042104d8debe`.
- Added five test-only caller-choreography cases: first issuance only after authoritative NOT_FOUND; commit-then-lost-response reconciliation to the same fake credential; UNKNOWN and PENDING fail-closed; terminal-state non-redelivery.
- Exact-head Workload Identity Contract Tests `50067093724`, TIA DB2-L AST Census `50067093728`, Project Activity Ledger `50067093804`, and Final Enterprise Batch Acceptance `50067093617` all passed on `96665c6c73060ff7a2f47bc03ee46c99f6dda23b`.
- The helper remains test-only and is not wired into the current Cloud Run exchange or imported by `src/`. No production issuance/retry/API/store/credential/permission/provider/deployment change occurred.
- No post-merge push workflows were returned; exact-head CI PASS, post-merge CI NOT CLAIMED.
- W1/#521 remains OPEN; DB2-L/#1358 OPEN; TIA Production/#455 BLOCKED/GATED. Continue source-grounded API/worker factory and Foundation identity/permission/grant mapping.

## 12. Current-main refresh — PostgreSQL operational assessment report journey (17 December 2026)

- PR #1670 merged as `6bc39a0dc008530364502ef867596cb25a1e5be5`; tested head `9785cdd4b2247ad2b5c3641d884d67fb081fbace`.
- The existing disposable-PostgreSQL TIA request-to-report integration test now exercises selected shipping-feasibility assessment, persistence as version 1, readiness status, unified-report evidence and the exact Foundation audit action.
- Exact-head PostgreSQL Persistence Conformance, Enterprise Batch Tests, TIA DB2-L AST Census and Project Activity Ledger all passed. Test-only change; no production/runtime/schema/permission/provider/deployment change.
- W1/#521 remains OPEN / BLOCKING W2; DB2-L/#1358 OPEN; TIA Production/#455 BLOCKED/GATED; #1575 OPEN.
## 13. Current-main refresh — W1 Foundation identity and TIA permission mapping (17 December 2026)

- W1 source review refreshed against main after PR #1671 (5ab2f64b85c591e99ffe75a05760f97bac13fd17).
- TIA API authorization uses a Foundation-issued context, revalidated session/identity binding, and a Business lookup to derive exact Group/Company/Business scope. The 17 caller-side TIA permission IDs are recorded in W1_D05_EC02_API_RUNTIME_ENTRYPOINT_REVALIDATION_2026-12-16.md Section 8.
- Foundation source requires ACTIVE catalogue definition, active assignment, covering role-permission mapping, active individual grant, and workforce identity; however, no live TIA catalogue/grant snapshot or production API/worker factory caller is established.
- tia.analysis.run is the operational-assessment permission input; tia.operational_analysis.run is the audit action, not a permission.
- This is source mapping only. W1/#521 remains OPEN / BLOCKING W2; DB2-L/#1358 OPEN; TIA Production/#455 gated; #1575 OPEN.
- Denial remains fail-closed, but scoped denial-audit append is best-effort; unconfirmed denial evidence is logged diagnostically rather than durably reconciled. D01 denial visibility/recovery remains OPEN.

## 14. W1 denial-gap logical contract — test-only choreography (17 December 2026)

- Added `tests/test_w1_denial_gap_contract.py` with a self-contained in-memory fake for the accepted D01/D02/D04/D05 logical contract.
- Tests cover source-event idempotency/conflict, exact scope tuple forms, FND-003 unresolved target, closed vocabularies, minimized fields and UTC/fingerprint validation.
- The fake always returns `UNVERIFIED_FAILURE_DOMAIN`; it has no production imports, system credential, Operations API, database, durable read-back or notification path.
- No runtime behavior or production state changed. The accepted logical contract does not authorize runtime; W1/#521 remains OPEN / BLOCKING W2 pending Owner topology/identity and remaining source evidence.


## 15. D02 R8 caller inventory correction — 17 December 2026

- The six former low-level `AuthorizedPlatformCommandService` `AccessController.require` calls were replaced by trusted `FoundationApplication.check_business_access_as` calls after PR #1514.
- The constructor now requires a concrete FoundationApplication; six operations pass request-guard-bound context and exact Business scope with source-visible permissions.
- Bounded constructor searches found only test construction; production reachability remains UNKNOWN. This does not close D02 R8 or any D05 row.
- The 38 injected `require_scope` bindings remain a separate open population.
- See `W1_D02_R8_AUTHORIZED_PLATFORM_CALLER_RECONCILIATION_2026-12-17.md`.


## 16. Injected require_scope input provenance — 17 December 2026

- See `W1_D05_EC02_INJECTED_REQUIRE_SCOPE_INPUT_PROVENANCE_2026-12-17.md` for the bounded 38-binding review: permission input classes, actor/scope provenance, exact source-enforced exceptions, and evidence required per binding.
- Constructor-supplied permission maps/scalars and source-defined permission constants are source evidence only; they do not prove ACTIVE catalogue/grants or a Foundation authorizer binding.
- No production-reachable Foundation composition root is demonstrated for the 38 injected calls. D02 R8 and all 11 D05 rows remain open/unknown; W1/#521 remains OPEN / BLOCKING W2. No production behavior changed.


## 17. D01 denial-audit typed receipt outcomes — test-only (17 December 2026)

- Added `tests/test_w1_denial_receipt_outcome_matrix.py` to characterize UNKNOWN, STAGED, REJECTED, CONFLICT, invalid receipt and exact COMMITTED acknowledgement-loss outcomes on the existing denial path.
- Exact `ACK_LOSS_CONFIRMED` is treated as committed only after same-event exact read-back; unconfirmed outcomes preserve the original denial and emit only a payload-free diagnostic.
- See `W1_D01_DENIAL_AUDIT_TYPED_RECEIPT_OUTCOME_MATRIX_2026-12-17.md` for scope and non-claims. This remains test-only; no durable denial recovery or runtime channel was added.
- D01 durable denial visibility/recovery OPEN; D02 R8 OPEN; all 11 D05 rows UNKNOWN / NOT_PROVABLE; W1/#521 OPEN / BLOCKING W2.


## Latest merged continuation — PR #1862 (21 December 2026)

- Verified main after PR #1862: `8c3fed02c5c29c4897842d576df6f3e9c4c25fd6` (refresh live main before acting).
- Complete direct-SQLite census: 21 modules under `src/tia/` (12 domain repositories + nine Agent/Runtime/tool execution). See `TIA_DB2L_COMPLETE_DIRECT_SQLITE_CONSUMER_INVENTORY_2026-12-21.md`.
- Next: PostgreSQL conformance suite for the twelve existing domain repositories. Do not create duplicate adapters. #1358 remains open; full Agent Runtime and production readiness remain unaccepted.


## Latest merged continuation — PR #1864 (21 December 2026)

- Verified main after PR #1864: 9b1eb2547539fa157995df9a0475c9fbfb235f1b (refresh live main before acting).
- PR #1864 isolates both PostgreSQL Trade Request test suites in unique schemas and binds the concurrent second connection to the same schema. PostgreSQL Persistence Conformance, Enterprise Batch Acceptance and DB2-L AST Census passed on the exact PR head.
- Corrected DB2-L business repository evidence: eleven shared SQLite/PostgreSQL conformance files cover all twelve direct-SQLite business-domain modules; the central TIA migration test verifies the ordered plan and idempotency. See TIA_DB2L_COMPLETE_DIRECT_SQLITE_CONSUMER_INVENTORY_2026-12-21.md for the precise map and caveats.
- Next: use the existing suite's results to identify concrete behavioral gaps and verify complete transaction/composition reachability. Do not create duplicate adapters or a duplicate conformance package. #1358 remains open; full Agent Runtime and production readiness remain unaccepted.


## Latest merged continuation — PR #1865 (21 December 2026)

- Verified main after PR #1865: 66af67ebd54582401ae6546d8497bd1b94d5135c (refresh live main before acting).
- Corrected DB2-L business repository conformance map: eleven shared SQLite/PostgreSQL conformance files cover all twelve direct-SQLite business-domain modules; tests/test_tia_postgres_migrations.py covers ordered migration apply/verify/idempotency.
- PR #1864 also isolated both PostgreSQL Trade Request test suites in unique schemas. Exact-head PostgreSQL Persistence Conformance and Enterprise Acceptance passed on PR #1864; PR #1865's Enterprise Acceptance and Activity Ledger checks passed.
- Next: targeted gap analysis from actual conformance behavior and current composition/transaction reachability. Do not create duplicate adapters or conformance suites. #1358 remains open; full Agent Runtime and production readiness remain unaccepted.


## Latest merged continuation — PR #1866 (21 December 2026)

- Verified main after PR #1866: f30686b5d7afb76aa2667ad4f6a66e0fb6568973 (refresh live main before acting).
- Current repository conformance map: eleven shared SQLite/PostgreSQL conformance files cover all twelve direct-SQLite business-domain modules; see TIA_DB2L_COMPLETE_DIRECT_SQLITE_CONSUMER_INVENTORY_2026-12-21.md.
- New bounded security finding: TIA business migrations enable RLS but the reviewed repository contains no CREATE POLICY/FORCE RLS declarations, and current migration tests do not exercise a non-owner app role. Effective RLS/runtime-role behavior remains UNKNOWN, not production accepted. See TIA_DB2L_POSTGRES_RLS_RUNTIME_ROLE_ACCEPTANCE_GAP_2026-12-21.md.
- Next: obtain Architecture/Security acceptance for the exact database role, tenant-context source and policy matrix; then characterize the approved non-owner role against disposable PostgreSQL. Do not create RLS policies or alter runtime role behavior without that acceptance. #1358 remains open; full Agent Runtime remains non-activatable.


## Latest merged continuation — PR #1867 (21 December 2026)

- Verified main after PR #1867: e34e0e4610e53007cd4ec871c20ad8854b328603 (refresh live main before acting).
- New DB2-L security acceptance gap: RLS is enabled on TIA business tables, but no CREATE POLICY/FORCE RLS declarations were found in the reviewed repository and no test exercises a non-owner application role. Effective tenant isolation at the database layer remains UNKNOWN / NOT ACCEPTED. See TIA_DB2L_POSTGRES_RLS_RUNTIME_ROLE_ACCEPTANCE_GAP_2026-12-21.md.
- Next: Architecture/Security decision on the exact DB role, owner/BYPASSRLS posture, tenant-context lifecycle and policy matrix; then disposable non-owner-role characterization. Do not alter policies, grants or runtime behavior before acceptance.
- Business repository conformance coverage remains eleven shared suites across twelve modules; full Agent Runtime and production readiness remain unaccepted. #1358 remains open.


## Latest continuation — PR #1869 (21 December 2026)

- Main baseline before this increment: `a8ce0199d14838863dc60ef2fa9b216766673ea9`; refresh live main before acting.
- Added a disposable PostgreSQL characterization of RLS default-deny behavior for a non-owner role with explicit schema/table grants. It verifies zero visible rows, zero UPDATE/DELETE effects, rejected INSERT, and table-owner visibility, without creating any row policy.
- The test uses a unique isolated schema and temporary NOLOGIN role with cleanup; it runs in the existing PostgreSQL persistence workflow through `tests/test_tia_postgres_migrations.py`.
- This is not an application-role selection or production isolation acceptance. Architecture/Security must still decide the exact app role, tenant context and table policy matrix before positive tenant-policy tests or runtime changes.
- Full Agent Runtime remains NON_ACTIVATABLE; #1358 remains OPEN.


## Latest merged continuation — PR #1869 (21 December 2026)

- Verified main after PR #1869: `7c1180d0468cc2279bc87386cdf265ed8048f175` (refresh live main before acting).
- Disposable PostgreSQL test now characterizes RLS default-deny for a unique NOLOGIN non-owner role with explicit schema/table privileges: SELECT sees zero rows; UPDATE/DELETE affect zero rows; INSERT is rejected; table owner sees its row. Temporary role/grants are cleaned up.
- Exact-head PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger checks passed. See `TIA_DB2L_POSTGRES_RLS_RUNTIME_ROLE_ACCEPTANCE_GAP_2026-12-21.md`.
- Next: Architecture/Security acceptance of application DB role, owner/BYPASSRLS posture, tenant-context lifecycle and policy matrix. No production role/policy/runtime changes before that decision. #1358 remains open; Agent Runtime remains NON_ACTIVATABLE.


## Latest continuation — Architecture/Security RLS decision brief (21 December 2026)

- Main baseline at brief creation: `a25f31cef0409e8286347268689da534a5f04143`; refresh live main before acting.
- Read `TIA_DB2L_RLS_RUNTIME_ROLE_ARCHSEC_DECISION_BRIEF_2026-12-21.md` together with `TIA_DB2L_POSTGRES_RLS_RUNTIME_ROLE_ACCEPTANCE_GAP_2026-12-21.md`.
- The brief records two non-selected role models and the outstanding decisions around runtime DB role, tenant context, Company/Group hierarchy integrity, transaction ownership, pooling, policies and migration-ledger access.
- No policy/role/grant/runtime change is approved. Next: Architecture/Security review; then only implement tests/behavior covered by an accepted decision. #1358 remains open; Agent Runtime remains NON_ACTIVATABLE.


## Latest continuation — PRs #1877 and #1878 merged (21 December 2026)

- Refresh live `main` before acting. The two latest exact-head changes are test-only:
  - PR #1877 (`ae4100c5043443bed682c62adee77e3cd6e93f3f`): Tool Invocation Ledger post-COMMIT acknowledgement loss during first claim and completed-result persistence. Exact-head PostgreSQL conformance: **588 passed**; Enterprise Batch, DB2-L AST Census and Project Activity Ledger succeeded.
  - PR #1878 (`9431cd8ec9d6d5124e4926c157b607c25e4c7e7c`): coordinated reconciliation transaction post-COMMIT acknowledgement loss. Exact read-back proves the case, usage reservation, invocation state and one audit outbox event commit together; exact retry does not duplicate the event. PostgreSQL conformance: **589 passed**; Enterprise Batch, DB2-L AST Census and Project Activity Ledger succeeded.
- Both changes are test-only; no production source, schema, migration, runtime, provider or activation behavior changed.
- Latest Owner checkpoint: `docs/implementation/OWNER_EXECUTION_CHECKPOINT_2026-12-21.md`, Sections 51–52. DB2-L inventory: Sections 12–13.
- Next safe increment: continue bounded DB2-L transaction/recovery and operational-acceptance gap review. Do not alter EC-08 typed audit or the RLS runtime-role contract before their explicit gates.
- W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; #1358 and #455 remain OPEN / GATED. Full PostgreSQL Agent Runtime remains NON_ACTIVATABLE. These test results do not authorize production activation.


## Latest continuation — PR #1879 merged (21 December 2026)

- PR #1879 merged as `5262eac0d587bd0d073bddbcb48a44d10f191bfe`: test-only PostgreSQL reconciliation audit outbox source-ACK COMMIT-loss characterization.
- Exact-head PostgreSQL Persistence Conformance: **590 passed**; Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger succeeded.
- The test proves that a committed `delivered_at` source acknowledgement is confirmed by pending/health read-back after lost caller ACK; repeating it is a no-op. It does not prove Foundation destination delivery or independent witness acceptance.
- Owner checkpoint Section 53 and DB2-L inventory Section 14 record the result. Refresh live `main` before acting.
- Continue bounded DB2-L transaction/recovery and operational-acceptance review. Keep EC-08 typed audit and RLS runtime-role changes behind explicit gates. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358 and #455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.


## Latest continuation — DB2-L transaction ownership and operational recovery review (21 December 2026)

- Added `docs/implementation/TIA_DB2L_TRANSACTION_OWNERSHIP_AND_OPERATIONAL_RECOVERY_REVIEW_2026-12-21.md` and synchronized the Owner checkpoint Section 54 and DB2-L inventory Section 15.
- Review confirms bounded TIA transaction ownership and the specific #1877–#1879 COMMIT-loss evidence while separating those tests from cross-store Foundation delivery and independent failure-domain acceptance.
- Newly explicit operational gaps: managed worker `close()` lifecycle is missing from the model-only composition; FND-079 delivery scheduling/alert/escalation is not established; terminal quarantine has no authorized resolution workflow; backup/restore and RPO/RTO are not evidenced.
- No code/runtime/schema/security/production behavior changed. W0 remains ACTIVE; W1 OPEN/BLOCKING W2; #1358/#455 OPEN/GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.


## Latest worker lifecycle update — PR #1881 (21 December 2026)

- PR #1881 merged: `e54211de6bb9b0dd4f91afacd5db61e95d6d8e23`.
- Worker runner now best-effort cleans up invalid direct-loop runtime compositions, awaits asynchronous close, and logs cleanup failure without masking the original contract error.
- Exact-head Portable Runtime (including OCI build), TIA Agent Runtime, Enterprise Batch Acceptance, Census and Project Activity Ledger checks succeeded.
- No PostgreSQL managed factory, connection ownership, schema, role, credential or activation behavior was introduced. Runtime remains NON_ACTIVATABLE; #1358/#455 remain OPEN/GATED.



## Latest worker lifecycle continuation — PR #1883 (21 December 2026)

- PR #1883 merged as `7dffa1ae7f4363ddc003e55478d53b1b5710d59a`.
- Added test-only cancellation failure injection: cancel `run_worker_loop` while a batch is suspended; assert `CancelledError` propagates and asynchronous managed-runtime `close()` is awaited.
- Exact-head TIA Portable Runtime (including lifecycle tests and OCI build), TIA DB2-L AST Census, Project Activity Ledger and Final Enterprise Batch Acceptance all succeeded.
- This covers the generic runner's cancellation/finally boundary only. It does not prove provider/driver cancellation semantics, cross-store rollback, deployed process-signal behavior, or PostgreSQL/Foundation connection ownership.
- If factory construction fails before returning a runtime, cleanup of partially acquired resources belongs to that factory. The runner cannot close an object it never received. A returned managed runtime must close only resources it owns; do not add a fake `close()` to the caller-owned `PostgreSQLTIAAgentRuntime`.
- No production factory, schema, migration, role, credential, policy, scheduler or activation was added. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358/#455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.
- Next: continue bounded, non-activating lifecycle/failure evidence. Do not proceed to concrete production factory wiring before trusted Foundation identity, complete participant graph, accepted EC-08/RLS contracts, and explicit connection/pool ownership are proven and gated approvals exist.



## Latest worker shutdown hardening — PR #1885 (21 December 2026)

- PR #1885 merged as `826567f1a6e8bf3d12b7438a9294d7c93ba479b1`.
- If worker batch execution or cancellation is already failing and managed-runtime `close()` raises an ordinary exception, the runner logs the cleanup failure and preserves the original batch exception/`CancelledError`. If shutdown is otherwise normal, cleanup-only failure still propagates.
- Exact-head Portable Runtime (including lifecycle tests and OCI build), TIA Agent Runtime Tests, Enterprise Batch Acceptance, DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger all succeeded.
- This does not prove resource release when `close()` fails. The owner/supervisor must still treat cleanup failure as an operational fault. No production factory or PostgreSQL/Foundation connection ownership was introduced.
- Next: add focused evidence that cleanup-only failure remains visible; keep all runtime composition, DB role, EC-08, relay scheduling and activation gates unchanged. W0 ACTIVE; W1 OPEN/BLOCKING W2; #1358/#455 OPEN/GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.



## Latest cleanup-only failure evidence — PR #1887 (21 December 2026)

- PR #1887 merged as `08f5346f7a977114a7f12e7755c0b41c758b2e8b`.
- Test proves that a `close()` exception propagates when worker execution otherwise exits normally.
- Together with PR #1885, tests now cover both sides: preserve a primary batch error/cancellation if cleanup also fails; surface cleanup failure when it is the only failure.
- Exact-head TIA Portable Runtime/OCI build, DB2-L AST Census, Project Activity Ledger and Final Enterprise Batch Acceptance all succeeded.
- This does not prove resource release after failed close or establish production supervisor escalation/resource ownership.
- Next: continue non-activating factory-construction failure/resource-acquisition review; keep partial factory cleanup distinct from returned-runtime cleanup. W0 ACTIVE; W1 OPEN/BLOCKING W2; #1358/#455 OPEN/GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.


## Latest runtime factory construction evidence — PR #1889 (21 December 2026)

- PR #1889 merged as `8b98902e26bcfa26a4c383238b449eb03045d594`.
- The model-only PostgreSQL composition helper now defers mutation of its injected task store until all other composition validation/construction succeeds.
- Two failure-injection tests prove that invalid optional Foundation relay configuration leaves the task store's resolver and policy flags unchanged.
- Exact-head TIA Agent Runtime, PostgreSQL Persistence, Final Enterprise Batch, DB2-L AST Census, W1 D05 Census and Project Activity Ledger all succeeded.
- The failure was partial in-memory mutation, not an opened connection leak. The helper uses caller-owned connections and injected adapters; it does not acquire/close them. A future outer factory must clean up resources it acquires if it fails before returning the managed runtime. The runner cannot close an object it never receives.
- No production worker factory or runtime activation was added. W0 ACTIVE; W1 OPEN/BLOCKING W2; #1358/#455 OPEN/GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.
- Next: document and test the future factory's explicit acquisition/rollback owner contract without introducing unapproved production wiring.


## Latest continuation — outer worker-factory acquisition audit (21 December 2026)

- Rechecked the worker runner, factory loader, PostgreSQL model-only composition and source call sites.
- No concrete non-test `AI_GROUP_TIA_WORKER_FACTORY` caller or source-owned PostgreSQL pool/acquisition layer was established; test-only disposable connection creation is not production wiring. External deployment configuration remains UNKNOWN.
- The runner can clean up only a returned runtime. A factory that fails before returning must unwind the resources it acquired. The model-only PostgreSQL composition continues to accept caller-owned connections and must not gain a `close()` that closes them.
- Future contract: register cleanup immediately per acquisition; reverse-order unwind on construction failure; distinguish pool close from connection check-in; preserve primary error/cancellation; transfer ownership once to a managed wrapper whose close releases only its own resources.
- No speculative factory/helper or runtime/security change was added. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358/#455 OPEN / GATED; full PostgreSQL Agent Runtime NON-ACTIVATABLE.
- Resume from Owner checkpoint Section 60 and the DB2-L transaction ownership review addendum. Do not implement the concrete factory until the required Foundation and Architecture/Security contracts are accepted.


## Latest PostgreSQL usage-overrun settlement evidence — PR #1892 (21 December 2026)

- PR #1892 merged as `946fdcea04a3bfd91f35866a597c93ba1b300e1b`.
- PostgreSQL conformance tests cover positive atomic overrun settlement, exact-approval/actor idempotent retry, and fail-closed behavior when live approval revalidation rejects.
- Exact-head Final Enterprise Batch Acceptance, Project Activity Ledger, TIA DB2-L AST Census and TIA PostgreSQL Persistence Conformance all succeeded.
- The approval revalidator is a synthetic test double. This is TIA transaction evidence, not proof of Foundation's authoritative approval verifier, production identity, EC-08 typed audit or production readiness.
- No production behavior/schema/role/RLS/policy/credential/provider/scheduler/deployment/activation change. W0 ACTIVE; W1 OPEN/BLOCKING W2; #1358/#455 OPEN/GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.
- Resume from Owner checkpoint Section 61 and the DB2-L review addendum. Continue only source-grounded, non-activating tests while Foundation identity/audit and Architecture/Security RLS decisions remain gated.


## Latest PostgreSQL usage-overrun COMMIT acknowledgement-loss evidence — PR #1893 (21 December 2026)

- PR #1893 merged as `7e6da543995f360bed69830eb3983c91fc15c737`.
- Test-only coverage confirms atomic committed state after simulated COMMIT acknowledgement loss, exactly one TIA source outbox event, and idempotent retry without repeating synthetic revalidation.
- Exact-head TIA DB2-L AST Census, Project Activity Ledger, Final Enterprise Batch Acceptance and TIA PostgreSQL Persistence Conformance all succeeded (runs `50866329028`, `50866328879`, `50866328928`, `50866328971`).
- Evidence is limited to a synthetic exact-connection revalidator; no Foundation destination delivery, independent witness durability, EC-08 typed audit acceptance or production identity/relay proof.
- No production behavior or activation changed. W0 ACTIVE; W1 OPEN/BLOCKING W2; #1358/#455 OPEN/GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.
- **Next execution direction:** move effort toward end-to-end MVP integration/operational blockers (Foundation identity + audit + destination delivery, Architecture/Security RLS/runtime-role gate, and externally owned worker-factory/resource lifecycle). Avoid adding isolated tests unless they close a named acceptance gap on that path.


## Latest integration focus — EC-08 ToolBroker typed Foundation audit (21 December 2026)

Current-main review identifies the next concrete TIA/AI Group integration package as replacing the legacy `FoundationRegistryToolAuditSink` only after producer-specific decisions and Foundation/Architecture-Security acceptance. The sink still creates a fresh UUID per call, uses legacy `append_audit`, collapses scope, and exposes no typed receipt/exact read-back. The provider-neutral `FoundationAuditAppendPort` exists, but the current PostgreSQL Foundation store does not implement it; the SQLite contract adapter is not the authoritative PostgreSQL store.

The required order is D02 (event identity + immutable projection + API mapping), D04 (minimization/provenance/retention), D01 (UNKNOWN/CONFLICT hold/quarantine), D05 (actor/scope attribution), Foundation + Architecture/Security (authoritative PostgreSQL adapter, exact lookup and transaction owner), then a single integrated adapter/sink migration and PostgreSQL failure/recovery conformance. Do not add a speculative adapter, parallel audit table or another isolated test. B0 claim-intent work (#1770/#1774/#1820) is already implemented/tested and must not be reopened. See W1/#521 comment `7922422037` and Owner checkpoint Section 63.


**Current controlling governance:** `docs/governance/DEC-AUTH-005_OWNER_ONLY_NO_MANDATORY_INDEPENDENT_HUMAN_REVIEW.md` — applies to all AI Group/TIA work and supersedes conflicting internal reviewer-gate language.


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
