# TIA continuation reconciliation — 16 December 2026

**Purpose:** authoritative continuation checkpoint after inspecting current `main`, the TIA delegation decision, current TIA handover, integrated execution package, W1 revalidation, and live GitHub issue/PR/Actions state.

## 1. Baseline and evidence boundary

- Verified `main` HEAD at this reconciliation: `bc18e8d33a566e610e23c46b0d3ff11bcb913f37` (PR #1596 merged).
- PR #1585 merged 2026-12-15 22:14:59 UTC; its exact PR head was `25a3b84501a0df771d7dc23e361e44361d2a15ff`; merge commit is the verified HEAD above.
- PR #1585 changes only `docs/implementation/W1_D05_EC02_API_RUNTIME_ENTRYPOINT_REVALIDATION_2026-12-16.md`.
- The current W1 revalidation is an evidence-only bounded source review, not a runtime witness, deployment, or production acceptance.
- The Actions runs visible for the exact current main SHA are Project Activity Ledger runs #49664687031, #49664648222, #49662151893, #49662008507, #49661587284, #49661001789 and #49660928241; these are activity-ledger runs only. Do not infer TIA or enterprise test success on this SHA from them.

## 2. Current project gates

| Area | Live state | Consequence |
|---|---|---|
| W0 | ACTIVE / NOT CLOSED | Exit evidence remains required. |
| W1 / Issue #521 | OPEN / BLOCKING W2 | Do not begin W2 runtime/schema/queue implementation. |
| W2–W7 | NOT ACCEPTED | No phase acceptance is implied. |
| TIA DB2-L / #1358 | OPEN | No PostgreSQL runtime cutover; complete Agent/Runtime SQLite inventory and transaction/audit consistency first. |
| TIA production / #455 | OPEN / GATED | No production composition, activation or launch. |
| TIA requirement-change / #1575 | Owner decision pending | Existing product-requirement API remains read-only. |

Live issue references:
- #521: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/521
- #1358: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/1358
- #455: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/455
- #1575: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/1575

## 3. W1 EC-02 facts — do not overstate

The current-main document `W1_D05_EC02_API_RUNTIME_ENTRYPOINT_REVALIDATION_2026-12-16.md` establishes:

1. `src/ai_group_api/app.py` exposes optional injected Foundation/TIA/services. The module-level `app = create_app()` has no FoundationApplication, TIAApplication or optional business services. TIA routes are registered only when a non-null TIA application is injected.
2. The Owner model-intelligence factory validates shared SQLite connection and enrolled Owner identity, but exact-name search found only its definition and a test caller. It does not build the 38 Group OS service authorizers.
3. `build_tia_agent_runtime(...)` explicitly builds the TIA `FoundationAgentCapabilityAuthorizer` reference path, but requires SQLite stores/ledgers, does not own worker lifecycle, does not construct the 38 Group OS `ScopedTaskAuthorizer` ports, and no non-test production TIA API/runtime composition caller or launcher was found in the bounded repository search.
4. `pyproject.toml` declares only `ai-group-model-research = ai_group_platform.model_research_runner:main`; it does not declare an API or TIA worker launcher.
5. The 38 injected `require_scope` authorizer calls remain unbound source candidates for production Foundation audit-event purposes. The one explicit `FoundationGroupToolAuthorizer` factory has no established non-test caller.
6. All 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; D02 R8 and D01 denial-gap remain OPEN. Permission fixture activation in tests is not production catalogue evidence.
7. External host wiring is UNKNOWN outside the repository review boundary. Do not claim that an external deployment does not exist.

The architecture target and internal ownership are already settled: ADR-003 approves Cloud Run as the initial container runtime (Cloudflare optional at the edge); D02 owns technical runtime/API/worker composition; D01 owns operational coordination/readiness; Foundation owns identity, authorization, approvals and governed secrets. Owner Issue #521 comments 7751699532, 7751753932 and 7751776181 clarify these points. What remains UNKNOWN is the actual external GCP project/account/region, deployed service/process graph, live IAM and secret bindings, and concrete production composition. This does not block local/CI packaging or lifecycle conformance. Do not create external resources, credentials, permissions, migrations or deployments without the applicable Owner approval.

## 4. TIA functionality already merged through PR #1576

- Progressive product-family profiles exist for crude fish oil, thermal coal and Polish apples.
- Read-only authenticated product-requirement assessment exists at `GET /api/v1/tia/requests/{request_id}/product-requirements`.
- Unified commercial report exposes missing requirements and clarification questions.
- Initial discovery remains available despite incomplete product details.
- Requirement updates are represented by a domain helper with optimistic expected-version behavior, but no API write route, new permission/action, durable audit contract, or authorized schema migration exists.
- The metadata encoding in `other_requirements` is a backward-compatible transition bridge, not a canonical product master.
- The current read/assessment behavior is not proof of actual product verification, regulatory eligibility, HS classification, customs, tax, freight, supplier quotations or profitability.

PR references:
- #1572 progressive product-family requirements.
- #1573 read-only product-requirement assessment API.
- #1576 progressive product requirements in unified reports.

## 5. AI Group ↔ TIA shared Gateway state

Existing merged work includes provider-neutral pools/cooldowns, a Gemini Interactions adapter, the Foundation JIT secret decorator, requester-Business binding and routed registration. Reuse these components; do not create parallel registries, gateways, secret stores, usage ledgers or model pools.

Critical limits:
- Shipped default TIA prompts are `business_confidential`; current FREE-tier target policy rejects `BUSINESS_CONFIDENTIAL` and `RESTRICTED`.
- Only synthetic INTERNAL test data has exercised the Free route.
- No active Google credential, live provider call, real data transfer, paid fallback or production adapter composition is evidenced.
- The pool manager remains process-local; no distributed quota coordinator is established.
- Current TIA requester identity is trusted Business ID from the execution context, not a general multi-project registry.
- D03 ResearchProject IDs must not be repurposed as consumer-project identity.

## 6. Portable runtime (WP-E) disposition

The initial current-main tree had no Dockerfile, API launcher or TIA worker launcher. ADR-003 already approves Cloud Run as the initial runtime target; the Owner has also settled D02 technical ownership and D01 operational-readiness ownership. The actual external GCP environment and deployed composition remain UNKNOWN.

Local/CI WP-E packaging and lifecycle conformance are authorized under the existing delegation. PR #1587 merged as cdea11025d35bb75efb107d4356cb0900e1c3e30, adding one non-root OCI image, separate explicit API/worker commands, bounded configuration, JSON metadata logs, API graceful shutdown and worker batch-boundary SIGTERM/SIGINT drain. PR #1588 merged as 51faca97709d394cda36cce463eda429c546dc7d and bounds API graceful shutdown to 8 seconds default / 9 seconds maximum. Both commands require an explicit trusted factory; neither falls back to the module-level health/OpenAPI-only ASGI app. The worker factory must provide an explicit close() contract. This is packaging/process-lifecycle infrastructure, not a production TIA composition.

No GCP resource, billing, service account/IAM grant, live credential, secret binding, database migration, provider activation, external data transfer or deployment is authorized by WP-E. Railway remains unselected.

## 7. Open PR inventory relevant to continuation

Current open PR search includes:
- #1530 — TIA DB3 logical replication CI and recovery baseline (open, non-draft).
- #1259, #1258, #1260, #1261 and multiple older documentation/test proposals (draft/stale; must be reconciled before reuse).
- #910 and #904 — older TIA drafts; do not assume current applicability.
No open PR is accepted as current implementation without checking its base, head, diff and exact-head CI.

## 8. Next execution sequence

1. Keep W1/#521 canonical and blocking W2. The 38 injected require_scope bindings remain unproven, all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE, D02 R8 and D01 denial-gap remain OPEN.
2. WP-E packaging/lifecycle PR #1587 is merged. Exact-head e38e37e2420637a21bd520cc13b5070d6b5fcb19 passed 15 focused tests + OCI build, Final Enterprise Batch 1,055, PostgreSQL conformance 506, TIA Agent Runtime, Audit Witness, DB2-L Census, D05 Census and Activity Ledger. A follow-up hardening patch is reducing API shutdown to fit Cloud Run's 10-second SIGTERM window.
3. Do not invent a production API/worker factory. Actual TIA production composition remains dependent on W1/#521 and DB2-L/#1358; no external GCP resources, credentials, IAM grants, billing or deployment.
4. Continue TIA non-production product/report work only within existing approved read-only/domain contracts. Do not create a requirement write endpoint until #1575 and durable Foundation audit/permission contracts are resolved.
5. Continue DB2-L inventory and failure-matrix work; no PostgreSQL runtime cutover or migration.
6. Continue WP-A only with fake/non-billable transport and existing Foundation boundaries; no live provider key/call or confidential-data transfer.
7. Every implementation PR must cite exact-head workflow evidence; Activity Ledger success alone is not acceptance.

## 9. Current continuation branch

A documentation reconciliation branch was created from the verified main SHA:
`tia/continuation-reconcile-20261216`.

This checkpoint is a reconciliation artifact, not a phase exit, production approval, deployment, or change to the Owner-reserved gates.

### PR #1530 freshness check

PR #1530 had historical exact-head checks on `f606e9ba2adc3f9652a724b849fd5bdc75d8e694` (PostgreSQL conformance 495; Enterprise Batch 1,055; Activity Ledger success). Comparison with current main `25240f7b358c1f00acd7d2ce0fcf160b74e19164` was DIVERGED: 13 commits ahead / 82 behind. The stale PR was closed as superseded (not merged); its bounded test/workflow/doc slice was freshly ported and merged through PR #1590.


## 10. Post-merge current-main checkpoint — 16 December 2026

- Current verified main: cea558208a9fc39eda1a9e6587cb27142360d27e (WP-E PRs #1587/#1588, DB3 PR #1590 and W1 AST census PR #1593 merged).
- WP-E implementation head: e38e37e2420637a21bd520cc13b5070d6b5fcb19.
- Exact-head acceptance: focused workflow #49683967629 (15 tests + Docker build); Final Enterprise Batch #49683967525 (1,055/1,055); PostgreSQL conformance #49683967636 (506/506); TIA Agent Runtime #49683967570; Audit Witness #49683967798; DB2-L AST Census #49683967836; D05 AST Census #49683967480; Activity Ledger #49683967484 — all PASS.
- Follow-up Cloud Run shutdown-budget hardening merged in PR #1588; API grace is 8 seconds default / 9 seconds maximum, inside the documented 10-second Cloud Run SIGTERM window.
- PR #1530 was closed as superseded (not merged); it was 13 commits ahead / 82 behind current main. Fresh-main PR #1590 merged the bounded test slice.
- Phase gates unchanged: W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED; DB2-L/#1358 and TIA production/#455 remain open.

 
## DB3 logical-replication CI slice — 16 December 2026

PR #1590 merged as `25240f7b358c1f00acd7d2ce0fcf160b74e19164`. It adds a disposable PostgreSQL 17 publisher/subscriber conformance test for initial snapshot, ordered INSERT/UPDATE/DELETE delivery, pause/resume catch-up, local identity-sequence non-replication and promotion-style sequence reseeding.

Exact-head validation on `c65913edd5ba914ffbbe97fad1ab7d134af53d96`: PostgreSQL Persistence Conformance #49685658493 passed 507 tests; Final Enterprise Batch #49685658346 passed 1,055 tests with zero failures/errors/skips; DB2-L AST Census #49685658196 and Project Activity Ledger #49685658233 succeeded.

This is a disposable CI mechanics proof only. It does not establish hosted Supabase/Neon connectivity or compatibility, schema/DDL migration, single-writer fencing, independent failure domains, measured RPO/RTO, automated failover/failback, backup/restore acceptance or production HA. No hosted provider, database, credential, replication slot or production data was changed. #1358 remains open.

 
## W1 D05 incident/SLA authorizer source trace — 16 December 2026

The bounded source trace now records three additional injected-authorizer service contracts:
- IncidentApplicationService: operations.incident.read plus status-specific acknowledge/mitigate/resolve/close permissions; verified employee actor; caller-supplied exact Business Scope.
- SLAReviewOperationalReportService: fixed operations.sla.review.report permission; verified employee actor; caller-supplied Group/Business Scope checked against stored SLA record/profile; case/workflow/SLA repositories share one SQLite connection.
- SLAReviewCaseWorkflowService: exact claim/decide permission map; verified employee actor; Scope reconstructed from the stored case Group/Company/Business tuple; case/workflow repositories share one SQLite connection.

Exact-name construction searches find test constructors only. Service-specific authorizers, reviewer/evidence verifiers and audit sinks remain injected; no production Foundation binding, authoritative ACTIVE catalogue entry, role mapping or Business grant is proven. This is evidence refinement only: all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE, 38 injected bindings remain unproven, D02 R8 and D01 durable-denial gap remain open, W1/#521 blocks W2.

 
## W1 D05 source inventory — require_scope AST register v2

PR #1593 merged as cea558208a9fc39eda1a9e6587cb27142360d27e. The D05 AST census now reports 43 source-level require_scope call expressions across 37 files: 4 direct Foundation access-controller calls, 1 GroupToolBroker adapter call and 38 injected-authorizer calls. The persisted full source/actor/permission/scope expression register is in W1_D05_EC02_INJECTED_REQUIRE_SCOPE_CONSTRUCTION_TRACE_2026-12-15.md section 8.4.

This is static source evidence, not proof of runtime composition, production reachability, active permission catalogue membership, grants, trusted principal provenance or D05 acceptance. All 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; the 38 injected call expressions remain unbound; D02 R8 and D01 durable-denial gap remain open; W1/#521 still blocks W2.

 
## Constructor reachability census v4 — 16 December 2026

The census now scans 425 source Python files and 353 test/reference Python files with zero parse errors. Across the 38 classes containing require_scope calls it found 194 direct-name constructor-call candidates.

- 38/38 classes have test/reference constructor-call candidates.
- Only 3 classes have direct constructor candidates in src/: FoundationAuditAppendWitnessAuthorizer, FoundationGroupToolAuthorizer and GroupToolBroker.
- Those 3 source constructor calls all occur inside one function: build_foundation_group_tool_broker in group_operating_systems/tools/foundation_context.py.
- That source-defined factory has zero source callers and one direct test caller: tests/test_foundation_group_tool_audit_adapter.py:140.
- 35 of the 38 require_scope-bearing classes have no direct-name constructor candidate in src/.
- FoundationApplication itself has test/reference constructor calls only; no direct source constructor candidate was found.

This is static direct-name AST evidence, not a proof that no import alias, reflection, dynamic dispatch or external runtime loader exists. A source constructor candidate inside an uncalled factory is not a production-reachable composition root. The result therefore identifies no demonstrated production construction path for the 38 require_scope-bearing classes.

Exact-head evidence on e29c895ac3fec9e056b8f2fefe4331413df53754:
- W1 D05 AST Census #49688899819 — PASS; schema v4 and source/test constructor scan.
- Final Enterprise Batch #49688899865 — PASS; 1,055/1,055.
- TIA DB2-L AST Census #49688899932 — PASS.
- Project Activity Ledger #49688899822 — PASS.

Disposition unchanged: all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; no production Foundation binding or grant is inferred; D02 R8 and D01 durable-denial gap remain open; W1/#521 remains OPEN / BLOCKING W2.


## W1 D05 constructor-reachability census v5 — PR #1596 (16 December 2026)

- Merged PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/1596
- Merge commit / current main checkpoint: `bc18e8d33a566e610e23c46b0d3ff11bcb913f37`.
- Exact PR head: `4c8a2542f587a5a9fc5c456074fe2c341a6a30f6`.
- The census now resolves simple `from module import Symbol as Alias` bindings for authorizer service constructor and source-factory call candidates, preserves the source spelling, and emits schema v5.
- Exact-head W1 D05 AST Census run #49691341188: PASS; the eight focused census tests passed. Artifact: `w1-d05-ast-audit-producer-census`.
- Exact-head census result: 425 source files, 353 reference/test files, zero parse errors; 43 `require_scope` calls across 38 classes; 194 constructor candidates. The observed counts did not change after alias resolution. Only three target classes have source constructor candidates, all inside `build_foundation_group_tool_broker`; that factory has no source caller and one test/reference caller.
- Exact-head TIA DB2-L AST Census #49691341245: PASS. Final Enterprise Batch #49691341325: PASS, 1,055 passed, zero failures/errors/skips. Project Activity Ledger #49691341209: PASS.
- Post-merge W1 D05 Census #49691510336 and Project Activity Ledger #49691510116: PASS.
- Static AST evidence only: local assignment aliases, re-export chains, reflection, decorators, dynamic dispatch, external loaders and runtime dependency containers may remain unresolved. No production composition or live Foundation authorizer binding is proven.
- Disposition unchanged: all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; 38 injected authorizer bindings remain unproven; D02 R8 and D01 durable-denial gap remain open; W1/#521 remains OPEN / BLOCKING W2. No W2, production composition, database cutover, provider, credential, permission, cloud resource or deployment is authorized by this increment.


## TIA MVP sandbox and local UI boundary — 2026-12-16 follow-up

- PR #1618 merged as `daa10f8feb76c37dd7f3e9018828979216e1caca`. Exact PR-head Final Enterprise Batch and Project Activity Ledger passed; post-merge Project Activity Ledger passed. The merged runner is `python scripts/run_tia_mvp_sandbox.py`; it reuses the existing synthetic Crude Fish Oil request-to-report acceptance test. Local test execution was not performed in the repository-connected session.
- Reconciliation after merge confirms that `src/ai_group_api/app.py` defaults to a health/OpenAPI-only app. TIA routes are registered only when an explicit `TIAApplication` is injected alongside the exact same Foundation application. `src/ai_group_api/dependencies.py` resolves browser sessions through Foundation and requires CSRF for writes. The portable API runner requires an explicit trusted factory; WP-E intentionally supplies no TIA production factory.
- The existing Owner Dashboard contains model-intelligence screens and a read-only TIA/D03 research-coverage view only. It is not a commercial TIA workspace for request intake, candidate review, evidence/verification, RFQ approval, offer intake, analysis and reports.
- Therefore no safe interactive local TIA UI can be honestly exposed by pointing the default ASGI app at the browser, nor by inserting a fake Foundation identity into an app-level factory. A local synthetic interactive composition would need to remain isolated in test/developer-only code and must not be importable by the production launcher or weaken Foundation session/CSRF/scope checks. Do not create that composition as a shortcut to W1/#521 or DB2-L/#1358.
- Next executable boundary: keep the merged synthetic journey as the current acceptance baseline; if an interactive local demo is pursued, first design a clearly segregated developer-only harness using existing service contracts and explicit test-only identity, with localhost-only binding, synthetic fixtures, no external providers/outbound actions, and tests proving it cannot be selected by the production factory. Production API/worker composition remains blocked by W1/#521 and DB2-L/#1358; production/#455 remains gated. No gate or external-action authorization changes.

---
## Owner-approved integrated programme update — 2026-12-16

Owner confirmed that AI Group remains the full multi-company enterprise platform and TIA is to be created, governed and managed by AI Group as one operating business using Group shared services. The platform must serve multiple current/future companies; do not narrow W3/W4/W5/W6/W7 to TIA alone. This is a platform operating relationship, not a declaration of legal incorporation.

Approved planning weight: AI Group 60%, TIA 40%. Provisional progress indicators: Group 25%, TIA non-production product 55%, TIA operational readiness 10%, TIA composite ~42%, whole programme ~32%. The new living dashboard is `docs/implementation/AI_GROUP_TIA_MASTER_REVIEW_AND_EXECUTION_ROADMAP.md`.

Latest reconciled main checkpoint for this review: `b1b2035b0c395f77847bf9630723a4f36c1b2687`. W0/W1/DB2-L/TIA production gate states remain as stated above. PR #1623's exact-head PostgreSQL Conformance failed (518 passed, 1 failed, `AuditAppendNotConfirmedError`); other listed required checks passed. No merge until the failure is resolved and all exact-head checks pass.

This addendum supersedes older continuation "next action" statements where they conflict with the Owner-approved integrated roadmap, but does not erase historical evidence.

---
## Batch 0 current-main source and evidence reconciliation — 16 December 2026

Exact main baseline: `3f7b13344ad4e51128137176c5ce5f26b5a744f8`. Detailed register: `docs/implementation/AI_GROUP_TIA_W0_BASELINE_RECONCILIATION_2026-12-16.md`.

- 73 AD IDs are present in the Owner capability inventory and Department-to-Architecture Traceability.
- Base traceability: 74 rows / 68 unique TR-BASE IDs; TR-BASE-051..056 each appear twice; 13 AD IDs are not directly referenced by that matrix.
- W0 source register's latest AD-specific source/test section is §6.150 (AD-015, 10 Dec); the W0 exit checklist is dated 7 Dec. Refresh needed.
- Primary Project specs named by README are not available in the current Project Files listing; full source audit remains limited.
- PR #1625 merged; implicit PostgreSQL transaction leakage in trusted identity reads corrected. All exact-head required checks and post-merge Activity/W1 D05 checks passed. PR #1623 closed unmerged.
- W0 remains active; W1 remains open/blocking W2; W2–W7 not accepted; DB2-L #1358 open; TIA production #455 gated.

The previous 25% / 42% / 32% figures remain provisional and low–medium confidence until work-package weights and exact evidence links are completed.

---
## Final W1 D02 standalone authorization status — 16 December 2026

Current main: `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`. PR #1625 fixed the trusted identity read transaction lifecycle; PR #1629 removed the facade-owned transaction and `allow_staged=True` from standalone `check_scope_access_as()`. Standalone authorization now rejects caller-owned transactions and requires default `allow_staged=False` / durable COMMITTED audit.

Exact-head checks on #1629 head `b0b7b22318d7232630cfe7f748b73cc273a466dc`: PostgreSQL 519 passed (`49881699151`); Final Enterprise Batch 1,055 passed, 0 failures/errors/skips (`49881699559`; selected TIA API/schema/contract modules included; the final one-shot D01–D09 acceptance sub-suite excludes TIA); Activity Ledger `49881699185`; DB2-L AST `49881699339`; W1 D05 AST `49881699182`; Workload Auth `49881699278`; EC-06 `49881699198`. Post-merge W1 D05 census `49882275792` and Activity Ledger `49882275641` succeeded.

#1623 closed unmerged; #1625 and #1629 merged. W1 remains OPEN/BLOCKING W2; no production protected-operation UoW, production composition, full injected-binding closure, denial durability or independent audit recovery is claimed.

---
## W1 production composition and protected-operation UoW evidence — 16 December 2026

W1 D05 AST/source census v5 records 43 `require_scope` source calls across 37 files, including 38 injected authorizer Protocol calls. The constructor scan found 194 direct-name candidates across 38 classes, but only three source constructor candidates, all inside an uncalled `build_foundation_group_tool_broker` factory; all 38 classes have test/reference constructors, and `FoundationApplication` itself has test/reference construction only. Six injected `AccessController.require` callers and all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE. Post-merge W1 D05 census `49882275792` passed.

No production source callsite opts into STAGED. The adapters and tests exist, but there is no proven production protected operation that places both the business write and Foundation audit event in the same caller-owned Workforce UoW. Next W1 work must prove the Group API/worker composition root, bind the injected authorizers and active permission IDs, choose one concrete protected operation, and test committed/staged/denial/lost-ack/rollback/restart/recovery behavior. Do not create a generic callback API or widen STAGED by repository type alone.


---
## PR #1631 candidate-promotion authorization ordering — current-main clarification

PR #1631 merged as `a38e4c97a163139524a197c31ff9355147f3e514`. In `TIAApplication.decide_discovery_candidate_as()`, the standalone `tia.counterparty.create` Foundation authorization check now occurs before opening the candidate-promotion write transaction. Candidate status transition, counterparty creation and TIA audit remain atomic in the write UoW. The API test Foundation double rejects authorization while its SQLite connection is already in a transaction.

Exact-head evidence recorded for #1631: TIA Operational Acceptance 49 passed (`49884929968`); Final Enterprise Batch 1,055 passed (`49884929985`); PostgreSQL Conformance 519 passed (`49884930437`); TIA DB2-L AST (`49884930507`); W1 D05 AST (`49884930075`); Project Activity Ledger (`49884930244`). Post-merge W1 D05 AST (`49885281893`) and Activity Ledger (`49885281905`) passed. The overall Final Enterprise Batch includes selected TIA API/schema/contract tests; its final one-shot D01–D09 acceptance sub-suite excludes TIA. This is an internal authorization-ordering correction, not production activation; W1/#521, DB2-L/#1358 and TIA Production/#455 remain open/gated.
