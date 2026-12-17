# Owner execution checkpoint — 17 December 2026

**Purpose:** durable continuation point for any new TIA / AI Group project conversation. This document records the Owner's latest execution direction, verified repository state, decision boundaries, parallel-work policy and immediate next actions. Revalidate live GitHub state before acting; this is a checkpoint, not a substitute for current source/CI evidence.

## 1. Owner direction confirmed in this conversation

1. The MVP must be measured in a real, controlled operating environment, not only by synthetic tests.
2. Introduce production-relevant dependencies progressively, preferring free services first, then genuine free tiers or trials. A paid plan, billing activation, paid fallback or spend commitment still requires separate explicit Owner approval.
3. Use provider-neutral, versioned adapter contracts so providers can be replaced without rewriting TIA domain/application logic. Record latency, quality, reliability, quota, error rates and estimated cost per useful task.
4. When a decision blocks W0 or W1, explicitly notify the Owner if an Owner decision could resolve it. Explain why it is needed, options, consequences, recommendation and what exact gate/evidence it would close. Do not ask for decisions that are ordinary delegated engineering work.
5. Do not treat W1 as a blanket prohibition on all W2–W5 development. Continue independent design, implementation and testing in parallel. Only dependent integration, operational acceptance or production activation remains gated where the missing Foundation controls are required.
6. Keep execution on the agreed critical path; do not divert into unrelated provider/database revalidation ahead of its actual integration step.

## 2. Provider and live-pilot policy

- Use a provider-neutral adapter boundary with versioned contracts, conformance tests, explicit configuration/routing, health/readiness separation, bounded retries/timeouts, quota/error telemetry and safe unavailable behavior.
- Free-first means use the provider's legitimate free allowance and terms; it does not authorize quota circumvention, account/project rotation to evade limits, or assumed quota multiplication.
- No automatic paid fallback, upgrade, billing activation or paid service usage.
- Begin with minimized PUBLIC-only, source-terms-permitted test/pilot content. Do not send confidential, personal, privileged or restricted data without the applicable approved classification, trusted intake and security boundary.
- Keep outbound supplier/buyer communication, RFQ dispatch, commercial commitments, legal actions and production cutover separately gated.
- Existing Decision Register entries already record:
  - DEC-TIA-WPA-001: Gemini Interactions adapter engineering implementation authority for `gemini-3.5-flash-lite`, non-production code/test only.
  - DEC-TIA-WPA-002: Owner-authorized bounded Gemini Free MVP activation for PUBLIC-only, minimized, terms-permitted content; paid usage/fallback and deployment remain prohibited. Exact project quota, Foundation secret grant, trusted intake resolver and live smoke-test evidence remain prerequisites before the first live request.
- Do not reinterpret the Owner's recent free-first direction as widening DEC-TIA-WPA-002 data classification or production scope. Confirm exact current model/version, provider terms and quota at integration time.

## 3. W0/W1 and parallel delivery interpretation

- W0 remains ACTIVE / NOT CLOSED. It is the broader AI Group engine completion programme, not a single Owner decision.
- W1 / Issue #521 remains OPEN. It is a shared Foundation authority/identity/scope/audit/UoW/recovery gate. It blocks dependent acceptance and downstream gated work, not independent coding.
- W2–W7 remain NOT ACCEPTED unless repository evidence explicitly changes their state.
- Work in W2–W5 (including W3 departmental/internal capabilities) should be classified per work item:
  1. **Independent:** proceed now using provider-neutral ports, test doubles and synthetic/local test data.
  2. **Foundation-dependent integration:** implement the seam and tests now; do not claim integrated acceptance until the required W1 contracts/composition are proven.
  3. **Protected operation / production activation:** remain gated until trusted identity, exact scope, authorization, audit and transaction/recovery evidence are accepted.
- Do not assume all of W3 is independent; perform a dependency-level classification from canonical plans and source callsites. Equally, do not block all W3 merely because some operations consume Foundation.
- Owner decisions should be raised only for genuine reserved matters: unresolved business policy/scope, material risk acceptance, provider selection beyond delegated scope, paid usage, live credentials/permission widening, production cutover, external commitments, legal/financial commitments, or acceptance of a formal gate.

## 4. Latest verified repository / PR checkpoint

Repository: `hookaahookaa1-cyber/AI-Group-Enterprise-Platform`.

- Main baseline observed during this checkpoint: `7e8b3bc4b4c81861e309d6bb21cc1df86d9c20d7`.
- PR #1644 is **MERGED**. It delivered driver-neutral service contracts.
- PR #1647 (`test(tia): prove full PostgreSQL request-to-report journey`) is **OPEN, NOT MERGED**, head `d17b946fd4727bc77af942b7a115dd93a4684570`, base main, 16 commits ahead / 0 behind at last comparison. Its six exact-head workflows were all successful:
  - Project Activity Ledger — run `49916319001`
  - TIA DB2-L AST Census — `49916319388`
  - TIA Operational Acceptance — `49916318915`
  - TIA PostgreSQL Persistence Conformance — `49916319318`
  - W1 D05 AST Audit Producer Census — `49916319191`
  - Final Enterprise Batch Acceptance Tests — `49916318905`
- PostgreSQL conformance includes the full Foundation-authenticated TIA request-to-report journey. It is a test-composition result, not W1/DB2-L closure or production runtime acceptance.
- PR #1647 description still says “CI is pending” despite the successful exact-head runs; update its validation text before merge.
- PR #1633 (documentation synchronization) is OPEN, NOT MERGED, and was 11 commits ahead / 43 behind main at the observed comparison; do not assume its docs are in main or use its divergent branch as the base for new work. Reconcile/rebase safely if continuing that PR.
- PR #1644 is merged; do not describe its work as pending.
- Latest exact status of W0 #510: OPEN; W1 #521: OPEN; DB2-L #1358: OPEN; TIA Production #455: BLOCKED / gated. Re-fetch before acting.

## 5. Technical truth and remaining boundaries

- PostgreSQL business persistence/composition and the complete request-to-report business journey now have meaningful implementation and test evidence.
- The approved `AI-Group-W1-Test` Supabase project is the canonical TIA MVP database target when the execution path reaches that integration step. Do not re-open Supabase checks as a side task before then.
- The prior DB2-L reconciliation records 13 TIA business migration components applied to the approved test project; Agent/Runtime tables are excluded from that business migration plan.
- PostgreSQL Agent/Runtime adapters exist for multiple stores, but no accepted production ToolRegistry/worker/model-provider runtime composition is established by the cited test results.
- W1 still needs a production-reachable Foundation composition and a concrete protected operation with business write + audit in the same caller-owned UoW, plus allow/deny, audit failure rollback, lost acknowledgement, retry/recovery and restart evidence.
- Do not claim production readiness, W1/DB2-L closure, or W0 closure from passing CI alone.
- The existing synthetic sandbox runbook uses in-memory SQLite and fake providers; it is a reference/test harness, not a real provider performance measurement.

## 6. Immediate execution sequence

1. Refresh main, PR #1647, PR #1633 and exact workflow statuses.
2. Correct PR #1647's stale “CI pending” description. Review dependencies/base and branch protection; merge only when dependency-safe and all required reviews/checks permit.
3. Continue the Foundation protected-operation vertical slice for W1; do not broaden APIs or staged permissions as a shortcut.
4. In parallel, map W2–W5 work items into independent / Foundation-dependent / production-gated buckets and start the independent W3 departmental capabilities where source dependencies allow.
5. Prepare the first live, free-tier provider pilot through the existing adapter boundary. Before the first external request, satisfy DEC-TIA-WPA-002 prerequisites (exact provider/model/version and quota/terms, approved Foundation secret access, trusted PUBLIC-only intake classification, and bounded smoke test). No secrets in source, logs or chat.
6. At the proper DB integration step, use the approved `AI-Group-W1-Test` target and reconcile current migration state; do not apply migrations speculatively.
7. Keep outbound commercial actions, paid services, and production cutover separately gated.

## 7. Owner communication contract

Whenever an Owner decision is genuinely required, send a concise decision brief containing:
- exact decision and why it blocks the next step;
- options and consequences;
- recommended option and rationale;
- exact work/gate it enables and what remains open;
- cost, security, data and reversibility implications.

If no Owner decision is needed, execute under delegation and report verified evidence. Never ask for secrets/tokens or claim completion without a fresh check.

## 8. Current checkpoint limitation

This document records verified state as of 17 December 2026 and the specific refs above. It does not claim that PR #1647 or #1633 has merged, that any W0/W1/W2–W7 gate has closed, that Gemini has already made a live request, or that a production deployment exists.


## 9. Owner clarification — semi-production MVP and human-in-the-loop

The Owner clarified on 17 December 2026 that TIA MVP is not a disposable synthetic experiment. It is intended to operate as a controlled, production-relevant semi-production workflow for as long as eligible free services/free tiers/trials remain available under their terms and quotas. Human interaction is intentionally part of the operating model and must be measured, including active human minutes, waiting time, intervention reason, handoffs, corrections and rework.

The objective is to measure whether TIA can create useful commercial outcomes and whether paid models/services would improve quality, reduce human effort or increase conversion enough to justify their full cost. Compare free and paid alternatives on equivalent task cohorts where paid comparison is separately authorized. This direction does not itself authorize paid calls, billing, paid fallback, new provider activation or spending.

### Owner-approved source-based data classification

- Genuinely public information collected from open websites, public search, geographic search and specialist public portals may be PUBLIC where source terms permit the intended collection, processing and provider transfer.
- Purchased, licensed, subscription-gated or paid-API data is BUSINESS_CONFIDENTIAL, even if similar facts are available elsewhere online.
- Direct/private conversations and non-public information obtained through CFO/CEO, buyer, supplier or other counterparty relationship channels are BUSINESS_CONFIDENTIAL, as are non-public offers, quotes, negotiation and deal context.
- Mixed, unknown or unassessed payloads remain BUSINESS_CONFIDENTIAL and fail closed. Derived content inherits the most restrictive source classification.
- Public availability does not override source terms, privacy obligations or provider-specific restrictions.

Canonical decision: `DEC-TIA-MVP-OPERATING-001` in `docs/governance/DECISION_REGISTER.md`; full record: `docs/implementation/DEC-TIA-MVP-OPERATING-001_FREE_FIRST_SEMIPRODUCTION_MEASUREMENT.md`.

This clarification does not widen DEC-TIA-WPA-002: Gemini Free remains PUBLIC-only, minimized and source-terms-permitted, with its exact project/model/quota, trusted classification and Foundation prerequisites. It does not waive W0/W1, DB2-L, production, outbound-commercial or paid-service gates.

## 10. Agent continuity and checkpoint-first startup

The repository now has a concise agent entry path:
1. `docs/implementation/TIA_AGENT_QUICK_START.md`
2. This Owner checkpoint (or a newer dated checkpoint).
3. `docs/governance/TIA_EXECUTION_DELEGATION.md`
4. `docs/implementation/PROJECT_CONTINUATION_PROTOCOL.md`

`AGENTS.md` is updated to require this order and to prohibit a full-project re-audit by default. Agents must refresh live GitHub evidence and inspect only task-relevant specifications/code/tests unless a concrete dependency, conflict or stale checkpoint requires wider review.


## 11. Execution continuation — after PRs #1648 and #1647 (17 December 2026)

### Verified repository delivery

- PR #1648 merged to main as `4aa7b90332c4069a55aecf5dd7176ebbf07bfd08`. Exact-head Project Activity Ledger run `49966594444`, Final Enterprise Batch `49966576734`, and Project Activity Ledger `49966576771` succeeded. Post-merge Activity Ledger `49968026360` succeeded; no post-merge Final Enterprise Batch result was returned.
- PR #1647 merged to main as `01d68f78bc402928b6b2f2efa7e0cf9d11fd978a`. Six exact-head workflows succeeded: Project Activity Ledger `49916319001`; TIA DB2-L AST Census `49916319388`; TIA Operational Acceptance `49916318915`; TIA PostgreSQL Persistence Conformance `49916319318`; W1 D05 AST Audit Producer Census `49916319191`; Final Enterprise Batch `49916318905`. Post-merge Activity Ledger `49968116223` and W1 D05 AST Census `49968116314` succeeded.
- PR #1647 provides a Foundation-authenticated TIA business request-to-report journey on one disposable PostgreSQL connection, with deterministic discovery/website test doubles and no external network, supplier/buyer communication, dispatch, production DB or Supabase use. It proves a test composition and business-path persistence/audit behavior only; it does not prove deployment invocation, Agent/Runtime composition, W1, DB2-L or production readiness.
- Main is at merge commit `01d68f78bc402928b6b2f2efa7e0cf9d11fd978a` as of this checkpoint update.

### Live blockers rechecked

- W0 #510 OPEN.
- W1 #521 OPEN.
- DB2-L #1358 OPEN.
- TIA Production #455 OPEN / GATED.
- Model routing #417 OPEN.

### Next W1 execution target — no blanket audit restart

The next task is the real production-reachable Foundation composition / protected-operation vertical slice, not another broad code census and not a generic callback abstraction.

1. Identify the actual Group API/worker host and lifecycle entry point; current `src/ai_group_api/app.py` exposes TIA routes only when a caller explicitly injects a TIA application. The default module-level app is health-only. `src/tia/postgres_runtime.py` builds a reusable business HTTP composition but has no production deployment caller established.
2. Map the injected authorizers and `AccessController` callers to actual Foundation implementations, active permission catalogue IDs, trusted identity source and exact Group/Company/Business scope.
3. Select one existing protected operation with a real production-reachable caller. Use the exact caller-owned Foundation PostgreSQL Workforce/Scoped Authorization UoW only if that operation's transaction participants and event eligibility are proven. Do not add generic callbacks or widen STAGED merely because repositories are PostgreSQL-backed.
4. Prove allowed committed/staged behavior, denial outcome preservation and durability/visibility, append rejection, lost acknowledgement, rollback, restart and recovery with exact same-connection evidence.
5. Keep DB2-L #1358 separate: TIA Agent/Runtime PostgreSQL adapters exist, but a complete production Agent/Runtime composition, migration ownership and cross-store recovery acceptance remain open.

### Important architecture evidence

- `src/ai_group_api/app.py` is an opt-in composition boundary; `create_app()` creates a health/OpenAPI-only default app. TIA routes require explicit injection of a TIA application that shares the exact FoundationApplication.
- `src/tia/postgres_runtime.py::build_postgres_tia_composition` constructs eleven TIA business repositories and routes over a caller-owned PostgreSQL connection shared with Foundation; it does not migrate schemas, own the connection, start workers or activate providers.
- The production workload credential issuer/provider Protocol still has no concrete production implementation evidenced in repository source. The Foundation verifier requires a concrete cryptographic adapter and pinned issuer/audience, not a test stub.
- The latest bounded D05/EC-02 evidence still does not establish a production-reachable root for the 38 injected authorizers, the six injected AccessController callers, or all 11 EC-02 rows; prior source census recorded UNKNOWN / NOT_PROVABLE items. Reconcile only the specific source/host path needed for the selected vertical slice.

No W0/W1/DB2-L/TIA Production gate is closed by these merges.


## 12. W1 protected-operation increment — PR #1650 merged (17 December 2026)

### Delivery

PR #1650 merged as `8bfe49a007d08681a5ad275cc4d1571291579359`.

It adds the guarded Foundation boundary `FoundationApplication.check_scope_access_for_protected_operation_as`, which rejects calls unless a transaction is already active and the repository explicitly advertises atomic staged audit append. The only current callsite is `TIAApplication.create_trade_request_as` on the marked same-connection PostgreSQL Workforce repository.

For this one operation, the Foundation allowed authorization receipt is STAGED in the caller-owned UoW, then the TradeRequest write and TIA action audit execute in that same UoW. The existing standalone committed authorization path remains for adapters that do not expose the explicit atomic capability. The PostgreSQL tests prove:
- allowed scoped authorization + TradeRequest + TIA action audit commit on the same connection;
- direct protected-operation authorization outside an active UoW fails closed;
- failure of the TIA action audit rolls back the TradeRequest and staged authorization receipt;
- failure of the TradeRequest write after staged authorization rolls back both;
- wrong Business scope remains denied before persistence.

Exact-head CI on `20c1ef0aae6d5f8000942c33061ffe2aca2acfdc` passed all eight workflows:
- TIA Operational Acceptance `49969082069`
- W1 FND-039-042 Workload Authentication Audit Tests `49969081935`
- TIA PostgreSQL Persistence Conformance `49969082065` — 536 tests passed
- W1 D05 AST Audit Producer Census `49969081990`
- TIA DB2-L AST Census `49969082274`
- W1 EC-06 Owner Registry Transaction Tests `49969082073`
- Final Enterprise Batch Acceptance Tests `49969081986`
- Project Activity Ledger `49969082005`

D05 AST baseline now records 44 `require_scope` calls across 37 files, five direct Foundation access calls and the same 38 injected authorizer Protocol calls. This is a source census delta only, not caller reachability proof.

Post-merge Project Activity Ledger runs `49969269914` and `49969297250` and W1 D05 AST Census run `49969269951` also passed on merge commit `8bfe49a007d08681a5ad275cc4d1571291579359`.

### Explicit limitations / next W1 work

This is one test-proven protected-operation slice, not W1 closure. It does not prove:
- a production-reachable Group API/worker host invokes this composition;
- the production workload credential issuer has a concrete trusted cryptographic implementation and pinned issuer/audience;
- `tia.request.create` and the remaining TIA permission IDs are active in the deployed permission catalogue with exact Owner-approved role mappings and grants;
- all 38 injected authorizer Protocol calls and six AccessController callers resolve to concrete Foundation implementations;
- durable denied-event visibility/reconciliation, lost acknowledgement, restart and recovery behavior for the integrated host;
- all 11 EC-02 D05 rows or any W0/W1/DB2-L/TIA Production gate acceptance.

No permission catalogue or grant was mutated by PR #1650. Its test fixture seeds the exact permission/grant only in a disposable PostgreSQL schema. The STAGED opt-in remains limited to `tia.request.create` through this one callsite; denial/not-found never accept STAGED and durable denial visibility remains OPEN.

Next: identify the actual production API/worker composition root and bind its trusted workload identity, Foundation implementation, permission catalogue and scope. Then extend the same proven UoW pattern only to a second concrete protected operation after its exact caller and audit policy are proven. Keep W1/#521 OPEN until the common Foundation and recovery requirements are met.


## 13. Runtime-entrypoint reconciliation — 17 December 2026

The 16 December API/runtime revalidation had a stale launcher statement. Current-main source inspection confirms the portable process runners are already implemented and merged:
- `ai-group-api` → `ai_group_api.runner:main`; requires `AI_GROUP_API_FACTORY=module:callable`, starts Uvicorn and never falls back to the health-only module app.
- `ai-group-tia-worker` → `tia.agents.worker_runner:main`; requires `AI_GROUP_TIA_WORKER_FACTORY=module:callable`, with `worker.run_once` and `close()` contract, bounded polling and graceful batch-boundary shutdown.
- `build_postgres_tia_composition` is a reusable HTTP composition helper that binds eleven TIA business repositories to the exact caller-owned Foundation PostgreSQL connection; only test callers were found, not a non-test production factory caller.

Therefore, do not create duplicate launchers or process lifecycle code. The remaining missing layer is the concrete trusted API/worker factory and its Foundation identity, permission/grant, PostgreSQL persistence and Agent/Runtime dependencies. No concrete production factory definitions/callers for `AI_GROUP_API_FACTORY` or `AI_GROUP_TIA_WORKER_FACTORY` were found in bounded source searches. External deployment wiring remains UNKNOWN, not assumed absent.

The portable runners are process shells; they do not create database stores, Foundation identity, permission grants, audit sinks or providers. The default `src/ai_group_api/app.py::app` remains health/OpenAPI only. TIA Agent Runtime remains SQLite reference; PostgreSQL Agent/Runtime composition remains DB2-L/#1358 OPEN.

The detailed current-main correction is in `docs/implementation/W1_D05_EC02_API_RUNTIME_ENTRYPOINT_REVALIDATION_2026-12-16.md` Section 7. The intended runtime target remains Cloud Run under ADR-003; GCP resources, IAM/service accounts, live secrets, billing and deployment/cutover remain Owner-reserved. This source reconciliation does not close W1/#521 or production gates.


## 14. Current-main refresh — PR #1653 (17 December 2026)

- PR #1653 merged as `b99fddda42b23747867c392859f29032ca542d2f`. It is a README-only correction aligning the runtime-entrypoint summary with the already-existing portable API/worker runners and the still-unestablished concrete production factories. No application behavior, identity, permission, persistence, provider or deployment code changed.
- Post-merge Project Activity Ledger run `49969845243` completed SUCCESS for the merge commit. No broader post-merge Enterprise Batch or application acceptance run is claimed from this lookup.
- Live issue refresh confirms W1/#521 remains OPEN and DB2-L/#1358 remains OPEN. The open-PR refresh still lists #1633 as OPEN / NOT MERGED; its branch is not used as a base.
- Current main at this refresh: `b99fddda42b23747867c392859f29032ca542d2f`.

### Continuation disposition

The next W1 dependency is not another launcher: it is the concrete trusted API/worker factory and its Foundation identity, permission/grant, PostgreSQL business and Agent/Runtime bindings. Source evidence still shows `InternalWorkloadCredentialIssuer` and Foundation `CredentialVerifier` as Protocol boundaries, with no production signer/verifier or trusted factory established in repository source. The Cloud Run bootstrap exchange also has an unresolved unknown-issuance-outcome reconciliation boundary; do not blindly retry or add a fake production adapter.

The concrete private runtime host/factory invocation and GCP service-account/IAM, key custody, live secret and deployment choices remain Owner-reserved. Continue provider-neutral contract/test work and dependency-safe W2–W5 work without treating those unresolved boundaries as permission to activate production. W0/W1/DB2-L/TIA Production gates remain open/gated.


## 15. Current-main refresh — PR #1656 (17 December 2026)

- PR #1656 merged as `3677158e5ac00ad98806d0a080755b31d8cf1d19`, based on main after PR #1654. Its three-file change separates pre-issuer validation failures from failures after entering the internal credential issuer. The exchange now records `denied` only before the issuer side effect; issuer exceptions and post-issue audit failures no longer generate a contradictory denial event.
- Exact-head PR checks all passed: Workload Identity Contract Tests `49971549089`; W1 D05 AST Audit Producer Census `49971549117`; TIA DB2-L AST Census `49971549067`; Project Activity Ledger `49971549063`; Final Enterprise Batch Acceptance Tests `49971549128`.
- This is an audit-classification correction only. It does not resolve unknown issuance: no stable idempotency/request correlation, issuance status lookup, reconciliation, or safe bearer recovery exists. No production issuer, retry, token escrow, new state store, credential, permission, secret, or deployment was introduced.
- Post-merge Project Activity Ledger `49971779842` and W1 D05 AST Census `49971779788` were in progress at checkpoint refresh; no result is claimed here.
- Current main at this refresh: `3677158e5ac00ad98806d0a080755b31d8cf1d19`. W1/#521 and DB2-L/#1358 remain OPEN; W0 remains ACTIVE / NOT CLOSED; TIA Production remains BLOCKED/GATED.

### Continuation disposition

Continue W1 by mapping the concrete workload issuer/verifier trust and reconciliation contract, the actual API/worker factory boundary, and the exact active Foundation permission/grant/scope bindings. Do not add automatic retries after unknown issuance or infer that this reference fix proves production issuance. Keep production runtime, KMS/HSM/key custody, Cloud Run IAM/resources, live secrets and deployment Owner-reserved. Independent W2–W5 work continues under the dependency classification already recorded; provider pilots remain PUBLIC-only/minimized and free-tier only under their separate prerequisites.


## 16. Current-main refresh — PR #1658 (17 December 2026)

- PR #1658 merged as `d3af58d9466e713a2d2bf4faf6e14ec2eda25e20`, based on main `4592f4b713a90ce2ded6f215fbd998c4806eeb33`. It updates `src/group_foundation/cloud_run_workload_identity.py` and `tests/test_cloud_run_workload_identity.py`.
- The pre-issuer denial path now preserves the primary fail-closed exchange exception if the denial audit append also fails, adding only a bounded non-sensitive exception note and suppressing the secondary audit exception as the cause.
- Added focused tests for denial-audit failure preserving the original AuthenticationError and malformed issuer return values remaining unclassified as a confirmed denial.
- Exact-head PR checks on `def29bd7135c100e4e946e6799c3c9bdabe6faec` all passed: Workload Identity Contract Tests `49972380762`; W1 D05 AST Audit Producer Census `49972380726`; TIA DB2-L AST Census `49972380622`; Project Activity Ledger `49972380553`; Final Enterprise Batch Acceptance Tests `49972380671`.
- Post-merge main checks passed: Project Activity Ledger `49972542421` and W1 D05 AST Audit Producer Census `49972542498`.
- This is a bounded error-preservation and test-coverage increment only. It does not add stable issuance intent/idempotency, issuer status lookup, reconciliation, bearer recovery, retry, a state store, signer/verifier, production identity composition or deployment. Unknown issuance remains unresolved; do not retry automatically or treat this fix as W1 acceptance.
- Current main at this refresh: `d3af58d9466e713a2d2bf4faf6e14ec2eda25e20`. W0 remains ACTIVE / NOT CLOSED; W1/#521 and DB2-L/#1358 remain OPEN; TIA Production remains BLOCKED/GATED.

### Continuation disposition

Continue W1 with source-grounded mapping of the concrete trusted issuer/verifier, runtime factory invocation, active permission catalogue/role/grant/scope bindings, and durable denial/recovery evidence. The issuance reconciliation semantics remain an Architecture/Security decision boundary under the existing production workload credential contract; do not invent an API, persistence model, key custody strategy or bearer escrow. Keep production runtime, Cloud Run IAM/resources, KMS/HSM/key custody, live secrets and deployment Owner-reserved.


## 17. Current-main workload trust revalidation — PR #1659 (17 December 2026)

- PR #1659 merged as `ffec687d9b6b42ef3329cf265bb5b6aa7b7fa701`, recording PR #1658's evidence. Exact-head Final Enterprise Batch `49972680634` and Project Activity Ledger `49972680653` passed. A duplicate Project Activity Ledger attempt `49972804705` failed in its append-event step; the available job metadata does not expose the underlying log detail. Post-merge Project Activity Ledger `49972804916` passed.
- Added `docs/implementation/W1_WORKLOAD_IDENTITY_CURRENT_MAIN_REVALIDATION_2026-12-17.md` as a bounded source revalidation. It distinguishes the implemented Cloud Run bootstrap verifier from the absent production internal signer/verifier; confirms `InternalWorkloadCredentialIssuer` and `CredentialVerifier` remain Protocol boundaries; records that the Cloud Run exchange has no non-test composition caller found; and keeps the portable API/worker launchers distinct from the still-unestablished concrete factories.
- The current source map does not establish production Cloud Run IAM, external deployment wiring, internal credential signer/verifier, distributed replay/registration persistence, PostgreSQL Agent Runtime, or an authoritative issuance-status/reconciliation path. External deployment wiring remains UNKNOWN, not inferred absent.
- PR #1656/#1658 corrected audit classification and primary-error preservation only. Unknown issuance remains unresolved. Do not add blind retries, a new issuer API, issuance ledger, bearer escrow, crypto profile, KMS/HSM adapter, production credential, permission, secret or deployment from this evidence.
- Next dependency-safe W1 work: continue exact mapping of Foundation authorizer/AccessController bindings and the API/worker composition boundary; conduct the internal Architecture/Security decision-surrogate review of the existing issuer/reconciliation contract before any runtime API change. Owner-reserved provider, key custody, secret, retention, deployment and production decisions remain gated.
- Current main at this refresh: `ffec687d9b6b42ef3329cf265bb5b6aa7b7fa701`. W0 remains ACTIVE / NOT CLOSED; W1/#521 and DB2-L/#1358 remain OPEN; TIA Production/#455 remains BLOCKED/GATED.


## 18. Internal Architecture/Security review of workload issuance reconciliation (17 December 2026)

- PR #1660 merged as `903ad601745c1846e77c8ce74a555463b0a1bc2f`. Exact-head Final Enterprise Batch `49973561419` and Project Activity Ledger `49973561400` both passed. The post-merge push lookup returned no workflow runs for the merge SHA; no post-merge CI pass is claimed.
- Added Section 11 to `docs/architecture/W1_WORKLOAD_CREDENTIAL_ISSUANCE_RECONCILIATION_DEEP_REVIEW.md` as an internal Architecture/Security decision-surrogate review under DEC-AUTH-001..004. It is not independent assurance or Owner gate acceptance.
- **Disposition:** REVIEWED-WITH-CONDITIONS for logical provider-neutral contract semantics and test-only conformance planning. It accepts a stable caller-held idempotency identifier bound by the trusted exchange to the verified registration/principal and immutable claims fingerprint; issuer-side idempotent create; authoritative status lookup; no blind retry; replay-safe reconciliation; truthful UNKNOWN outcomes; and no application-side bearer escrow.
- Preferred future recovery direction is issuer-native re-delivery of the exact same credential for the same intent, after current registration/credential/key checks. If unavailable, new issuance remains blocked until authoritative revocation/terminal non-delivery is proven. Actual issuer storage/recovery, cryptographic implementation, key custody and retention remain unresolved.
- This review unblocks a test-only provider-neutral interface/fake-conformance design. It does not authorize production runtime API changes, a database schema, token persistence, provider SDK, signer/verifier, credentials, permissions, secrets, cloud resources or deployment.
- Next engineering action: define and test the provider-neutral test-only issuer idempotency/status contract and deterministic fake against the accepted logical semantics. Keep production implementation separately gated.
- Current main at the preceding verified merge: `903ad601745c1846e77c8ce74a555463b0a1bc2f`. W1/#521 remains OPEN; W0 remains ACTIVE / NOT CLOSED; DB2-L/#1358 and TIA Production/#455 remain OPEN/GATED.


## 19. Test-only workload issuer idempotency conformance — PR #1662 (17 December 2026)

- PR #1662 merged as `29611dcbef7df3b97595a25f56882e507fc09224`.
- Added a test-only provider-neutral issuer Protocol and in-memory fake in `tests/test_cloud_run_workload_identity.py`; no source/runtime integration. Extended `.github/workflows/workload-identity-contract-tests.yml` so the new test module runs on relevant PRs.
- Exact-head Workload Identity Contract Tests `49974465160`: PASS, 24 tests total including eight new fake-conformance cases. TIA DB2-L AST Census `49974465182`, Final Enterprise Batch `49974465278`, Activity Ledger `49974465132`, `49974475290`, `49974542885` and push ledger `49974459049` all PASS.
- Post-merge push lookup returned no workflow runs for `29611dcbef7df3b97595a25f56882e507fc09224`; no post-merge CI pass is claimed.
- This proves only the deterministic in-memory fake's contract behavior. The fake is not imported by `src/`, not wired to `CloudRunWorkloadCredentialExchange`, and does not prove production issuer durability, distributed idempotency, status lookup, bearer recovery, key custody or deployed workload identity. The production-facing `InternalWorkloadCredentialIssuer.issue(...)` Protocol is unchanged.
- Next W1 action: continue exact source mapping of the actual API/worker composition boundary and Foundation identity/permission/grant bindings. Keep production issuance integration gated pending the real issuer and Owner-reserved provider/key-custody/retention decisions.
- Current main at this refresh: `29611dcbef7df3b97595a25f56882e507fc09224`. W1/#521 remains OPEN; W0 ACTIVE / NOT CLOSED; DB2-L/#1358 OPEN; TIA Production/#455 BLOCKED/GATED.


## 19. TIA scoped request-create idempotency — PR #1665 merged (17 December 2026)

### Delivery and recovery

- The original PR #1664 was closed without merge. Its final commit `cad0d12fdc010b87dd82f16c667f5eb46b1aa6b2` removed 1,354 files and 277,285 lines; it was not safe to merge.
- The useful work was recovered from the last intact commit before that deletion and reconstructed on a fresh branch from current main. The clean PR changed exactly seven intended files (533 additions / 15 deletions), with no mass deletions.
- PR #1665 merged to main as `907f633d06437f75275c2aa344a00355a99391e1`.

### Implemented behavior

- Optional `Idempotency-Key` for `POST /api/v1/tia/requests`, scoped to authenticated employee + exact Group/Company/Business + `tia.request.create`.
- Versioned canonical SHA-256 fingerprint and deterministic `REQ-` + 32 uppercase hex (128-bit) identifier; no-header callers retain legacy random IDs.
- Exact replay re-authorizes and verifies stored scope, creator and payload; returns only the original request ID and emits no second TIA create-action event. Changed payload or mismatched stored identity/scope returns 409.
- Duplicate-key races are isolated in a nested savepoint, preserving the staged authorization receipt in the outer caller-owned UoW while replay is reconciled.
- Raw key and transient digest are not persisted or logged. No schema/table/migration, permission, audit action, provider, deployment or production activation was introduced.

### Exact-head validation

All six PR #1665 exact-head workflows passed on `4a0a5746a9cc0667850146220b2a6c12157d1a95`:
- Project Activity Ledger `49981916269`.
- W1 D05 AST Audit Producer Census `49981916301`.
- Final Enterprise Batch Acceptance Tests `49981916259`.
- TIA DB2-L AST Census `49981916305`.
- TIA PostgreSQL Persistence Conformance `49981916265`.
- TIA Operational Acceptance `49981916273`.

The post-merge lookup on merge commit `907f633d06437f75275c2aa344a00355a99391e1` returned no push workflow runs. Therefore exact-head PR CI is PASS; post-merge CI is NOT RETURNED / NOT CLAIMED.

### Remaining gates and next action

- W0 remains ACTIVE / NOT CLOSED; W1/#521 OPEN; W2 BLOCKED / NOT ACCEPTED; DB2-L/#1358 OPEN; TIA Production/#455 BLOCKED/GATED.
- Continue targeted W1 source mapping of the concrete API/worker factory boundary, Foundation trusted identity, active permission catalogue/grant/scope bindings and denial durability/recovery. The portable launchers exist; no concrete in-repository production factory caller has been established. External deployment wiring remains UNKNOWN.
- Do not create duplicate launchers, select/activate a production issuer or provider, widen permissions, migrate Agent/Runtime stores, deploy, or perform external/paid actions without the applicable gate.

Current main at this checkpoint: `907f633d06437f75275c2aa344a00355a99391e1`.


## 20. TIA progressive product-requirements workspace — PR #1666 (17 December 2026)

- PR #1666 merged to `main` as `a5ddbb9e718392a588b9d8c6d701bd57db30f559` (squash merge).
- The TIA workspace now consumes the existing Business-scoped, authenticated read-only product-requirements endpoint. It presents product family, request version, missing fields and clarification questions for Initial Discovery, Product Matching and Commercial Qualification.
- The UI keeps product-family assessment separate from WP2 operational-module readiness. It does not edit request specifications, infer classifications/specifications/origin/customs codes/regulatory eligibility, or create a new permission, route, audit action, schema, migration or persistence path.
- Added client tests for exact request/Business URL encoding, GET/no-CSRF/no-body semantics and 403 handling; extended Owner Dashboard Playwright coverage with a synthetic crude-fish-oil fixture.
- All four exact-head PR workflows passed on `4ca4d95d70a5f484d681879215a485418e8b8f9d`: Owner Dashboard Web Build `49986239113`; Owner Dashboard Playwright E2E `49986239221`; Final Enterprise Batch Acceptance `49986239118`; Project Activity Ledger `49986239157`.
- PR review listing returned no review submissions. The merge action succeeded without bypassing repository protection. Post-merge push workflow lookup returned no runs for the merge SHA; exact-head PR checks are PASS, post-merge CI is NOT RETURNED / NOT CLAIMED.
- This UI increment does not authorize product-requirement mutation. Owner decision #1575 remains OPEN; proposed permission/audit contract is not approved. W1/#521 remains OPEN / BLOCKING W2; DB2-L/#1358 remains OPEN; TIA Production/#455 remains BLOCKED/GATED.

### Next dependency-safe engineering disposition

1. Keep product-specification mutation blocked until #1575 receives an explicit Owner decision and the W1 durable audit/transaction criteria are accepted.
2. Continue W1/#521 with exact source-to-runtime mapping of API/worker factory invocation, trusted Foundation identity and workload identity, permission catalogue/grant/scope bindings, and durable denial/recovery. The two portable launchers are present; no concrete in-repository production factory caller has been established. Do not add a duplicate launcher or invent production composition.
3. Keep DB2-L/#1358 Agent/Runtime PostgreSQL persistence distinct from TIA business request-to-report persistence. No production runtime, provider, credential, secret, paid usage or deployment activation is implied.
4. Continue independent WP2/WP3/WP4 work only where it does not introduce unapproved product taxonomy, capability, commercial-rights or external-side-effect semantics. Preserve the three pilot unknowns and source provenance.

Current main at this checkpoint: `a5ddbb9e718392a588b9d8c6d701bd57db30f559`.


## 21. Test-only workload issuer reconciliation choreography — PR #1668 (17 December 2026)

- PR #1668 merged to `main` as `64480f2f23232643dfe92a4fbacd042104d8debe`.
- Added `TestOnlyIssuanceCoordinator` beside the deterministic in-memory issuer fake in `tests/test_cloud_run_workload_identity.py`. It is not imported by `src/` and is not wired into `CloudRunWorkloadCredentialExchange`.
- The test-only caller sequence checks status against the same stable request ID and immutable claims fingerprint; permits first issue only after `NOT_FOUND_AUTHORITATIVE`; permits only issuer-native same-intent re-delivery after `ISSUED`; and stops without issue/re-delivery for `PENDING`, `OUTCOME_UNKNOWN`, `FAILED_FINAL`, `REVOKED` and `EXPIRED`.
- Five new tests cover first issue, commit-then-lost-response reconciliation, UNKNOWN fail-closed, PENDING fail-closed and terminal-state non-redelivery. The Architecture/Security deep review now records this exact test-only choreography.
- All four exact-head workflows passed on `96665c6c73060ff7a2f47bc03ee46c99f6dda23b`: Workload Identity Contract Tests `50067093724`; TIA DB2-L AST Census `50067093728`; Project Activity Ledger `50067093804`; Final Enterprise Batch Acceptance `50067093617`.
- No post-merge push workflows were returned for merge SHA `64480f2f23232643dfe92a4fbacd042104d8debe`; exact-head PR CI is PASS and post-merge CI is NOT RETURNED / NOT CLAIMED.
- No production source, issuer Protocol, exchange integration, API, state store, retry, token persistence, bearer escrow, signer/verifier, permission, credential, secret, provider or deployment changed. This does not close W1/#521 or authorize production issuance.

### Next W1 continuation

Continue bounded source mapping of the actual API/worker factory invocation and Foundation trusted identity, permission-catalogue, role/grant and exact-scope bindings. Preserve the distinction between portable launchers, test-only factories and production composition. Continue denial durability/recovery evidence without adding an unapproved production issuer API or automatic retry. W1/#521 remains OPEN; DB2-L/#1358 remains OPEN; W2–W7 remain unaccepted; TIA Production/#455 remains gated.

Current main at this checkpoint: `64480f2f23232643dfe92a4fbacd042104d8debe`.

## 22. Test-only PostgreSQL operational assessment in TIA report journey — PR #1670 (17 December 2026)

- PR #1670 merged to `main` as `6bc39a0dc008530364502ef867596cb25a1e5be5`; tested head: `9785cdd4b2247ad2b5c3641d884d67fb081fbace`.
- Extended the existing disposable-PostgreSQL TIA request-to-report integration journey with a selected `SHIPPING_FEASIBILITY` assessment using synthetic wheat inputs and explicit source references. The test asserts assessment version 1, `ready_for_analyst`, shared-connection idleness, persisted report-section evidence (including `SRC-QUANTITY`), and the `tia.operational_analysis.run` audit action.
- Exact-head checks on `9785cdd4b2247ad2b5c3641d884d67fb081fbace` all passed: PostgreSQL Persistence Conformance, Enterprise Batch Tests, TIA DB2-L AST Census, and Project Activity Ledger.
- The change is confined to `tests/test_postgres_foundation_workforce_repository.py`; no production source, schema, migration, permission, credential, provider, deployment, or external side effect changed. This validates the test journey only; it does not close DB2-L or authorize production activation.
- W1/#521 remains OPEN / BLOCKING W2; DB2-L/#1358 remains OPEN; TIA Production/#455 remains BLOCKED/GATED; product-spec mutation decision #1575 remains OPEN.

Current main at this checkpoint: `6bc39a0dc008530364502ef867596cb25a1e5be5`.
## 23. W1 Foundation identity / TIA permission source map — PR #1672 (17 December 2026)

- Refreshed the bounded W1 source review against main after PR #1671 (5ab2f64b85c591e99ffe75a05760f97bac13fd17).
- Recorded the explicit API/worker factory environment contract; Foundation-issued context/session/binding checks; TIA actor lineage; Business-to-exact-Scope derivation; 17 distinct TIA caller-side permission IDs; Foundation catalogue/assignment/role-mapping/grant evaluation; and the separate committed standalone authorization vs staged protected-create UoW paths.
- Confirmed that tia.operational_analysis.run is an audit action label, while the operational assessment permission input is tia.analysis.run; they must not be conflated.
- The nine-entry tests/permission_fixtures.py seed is generic test setup, not a TIA or production permission catalogue. No live TIA ACTIVE definitions, role mappings, assignments or Business grants were established.
- Documentation-only. No runtime, permission, grant, identity, credential, database, audit-anchor, provider, cloud-resource or deployment change. External factory/deployment invocation remains UNKNOWN / OWNER-GATED.
- Gates unchanged: W1/#521 OPEN / BLOCKING W2; DB2-L/#1358 OPEN; TIA Production/#455 gated; #1575 OPEN.

Current main at this checkpoint: 5ab2f64b85c591e99ffe75a05760f97bac13fd17.
- Additional W1 finding from the same source trace: scoped authorization success requires a confirmed audit receipt, but a denied authorization remains fail-closed while its audit append is best-effort; an unconfirmed denial is only logged diagnostically. This is not durable denial recovery. D01 denial visibility/recovery remains OPEN pending an approved Foundation contract.

## 24. W1 D01 denial-gap logical contract choreography — test-only (17 December 2026)

- Added `tests/test_w1_denial_gap_contract.py` and `docs/implementation/W1_D01_DENIAL_GAP_TEST_ONLY_CONTRACT_CHOREOGRAPHY_2026-12-17.md` on a clean branch from main after PR #1672 (`f4e14edd99dd623379e9f0a99be73fbe36a90a68`).
- The self-contained test fake exercises the already accepted D01/D02/D04/D05/Architecture-Security logical contract: original source-event ID + immutable fingerprint/source-family/exact-scope/failure-code conflict tuple; exact replay; conflict without overwrite; closed vocabularies; exact scope shapes; FND-003 unresolved-target constraints; minimized record fields.
- The fake always returns `UNVERIFIED_FAILURE_DOMAIN` and no durability attestation. It cannot claim durable success, has no production imports/caller, no credential/system principal, no Operations API, no database or notification.
- This is test-only contract choreography, not the trusted Operations boundary, physical independent failure domain, source-event read-back/reconciler, D02 R8 completion, 11 D05 row closure or W1 acceptance.
- No production source, schema, migration, permission, identity, credential, provider, cloud resource or deployment changed. Original denial semantics remain unchanged.
- Validation is pending exact-head CI; no test pass is claimed until workflows complete.
- Gates unchanged: W1/#521 OPEN / BLOCKING W2; DB2-L/#1358 OPEN; TIA Production/#455 BLOCKED/GATED; product-spec mutation decision #1575 OPEN.


## 25. D02 R8 caller inventory correction — AuthorizedPlatformCommandService (17 December 2026)

- Reconciled the stale six-call status against current `src/ai_group_platform/authorized_service.py` after PR #1514.
- Six operations now call `FoundationApplication.check_business_access_as`; constructor requires an actual FoundationApplication; each operation passes a request-guard-bound trusted context and exact Business ID.
- Source permission inputs: `platform.event.publish`; `platform.schedule.manage` (2); `platform.schedule.audit.read` (2); `platform.dead_letter.read`.
- Bounded constructor/import searches found only three test construction sites; no non-test source factory/caller found. External runtime reachability remains UNKNOWN / OWNER-GATED.
- Current distinct inventory: 3 direct FoundationApplication `AccessController.require` expressions; 6 Foundation-facade source callers (test-only construction found); 38 separate injected `require_scope` bindings still unproven.
- Added `docs/implementation/W1_D02_R8_AUTHORIZED_PLATFORM_CALLER_RECONCILIATION_2026-12-17.md`; D02 and D05 records updated. No runtime, catalogue, grant, credential, schema, provider, or deployment change.
- D02 R8 and all 11 D05 rows remain OPEN / UNKNOWN; W1/#521 remains OPEN / BLOCKING W2. Gates otherwise unchanged.


## 26. Injected require_scope input provenance — bounded source review (17 December 2026)

- Added `docs/implementation/W1_D05_EC02_INJECTED_REQUIRE_SCOPE_INPUT_PROVENANCE_2026-12-17.md` to classify the 38 previously inventoried injected `require_scope` call expressions by permission-input source, actor expression, scope source, and constructor/reachability evidence.
- Permission inputs include constructor scalars/maps, source-defined maps/constants, fixed source-enforced values, and manifest-derived values. Exact source constraints were confirmed for SLA Review report/workflow, Incident, Internal Notification, SLA Dead Letter and SLA Clock; none proves ACTIVE catalogue/grant state or Foundation binding.
- Most actor expressions use `trusted.principal.employee_id`, but same-instance Foundation context provenance remains unproven. Scope inputs include caller-supplied, stored-record, and event/envelope-derived scopes.
- No production-reachable Foundation composition root is demonstrated for the 38 injected population. No production source, schema, migration, permission, grant, identity, credential, runtime, provider, cloud resource or deployment changed.
- D02 R8 OPEN; all 11 D05 EC-02 rows UNKNOWN / NOT_PROVABLE; D01 durable denial visibility/recovery OPEN; W1/#521 OPEN / BLOCKING W2. DB2-L/#1358 OPEN; TIA Production/#455 gated; #1575 owner decision OPEN.


## 27. D01 denial-audit typed receipt outcome matrix — test-only (17 December 2026)

- Added `tests/test_w1_denial_receipt_outcome_matrix.py` and `docs/implementation/W1_D01_DENIAL_AUDIT_TYPED_RECEIPT_OUTCOME_MATRIX_2026-12-17.md` on a branch from main after PR #1675 (`d7cb840c4c9b0092472096b89dfdfdebd4218444`).
- The tests characterize the existing denial path for UNKNOWN (commit uncertainty, lookup unavailable, caller transaction active), STAGED, REJECTED, CONFLICT, invalid fingerprint/schema, and exact COMMITTED `ACK_LOSS_CONFIRMED` receipts.
- Confirmed source semantics: `ACK_LOSS_CONFIRMED` is accepted only as COMMITTED after exact same-event read-back by the adapter; other unconfirmed outcomes produce only the payload-free diagnostic while preserving the primary denial.
- Test-only synthetic receipts and in-memory repository; no real commit/failure-domain proof, durable gap record, Operations API, system identity, reconciler, alerting or restart recovery.
- No production source, receipt semantics, authorization policy, schema, permission, grant, identity, credential, provider, notification, storage topology or deployment change.
- D01 durable denial visibility/recovery remains OPEN; D02 R8 OPEN; all 11 D05 rows UNKNOWN / NOT_PROVABLE; W1/#521 OPEN / BLOCKING W2. Other gates unchanged.
