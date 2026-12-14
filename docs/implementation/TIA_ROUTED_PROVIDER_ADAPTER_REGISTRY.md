# TIA Routed Provider Adapter Registry

- **Status:** Integration candidate; not production-ready.
- **Decision:** DEC-ARCH-002.
- **Issues:** #417, #419, #455.
- **Activation:** No provider credentials, paid usage, production configuration, or live provider execution is enabled.

## Execution boundary

- The immutable registry resolves adapters by provider ID and contract version, checks declared model IDs and structured-output capability, and requires positive readiness.
- The selected route is converted into an immutable `ModelExecutionTargetBinding` containing target, provider, model, contract version, capabilities, and a configuration digest. The adapter must accept this binding before `generate()` is invoked; the same binding and task idempotency key are included in `ModelRequest`. Provider/model response identity is still checked after execution.
- This is an application-level configuration and routing guarantee, not cryptographic proof of a provider's internal execution. Only provider-verifiable evidence can establish that the external service executed the bound model.
- Readiness is checked at discovery, resolution, and immediately before invocation. Readiness may still change after the final check; the implementation does not claim an atomic availability guarantee.
- Paid targets are excluded by both routing and registry resolution. `ConfiguredModelRouter.select()` accepts no paid-approval boolean. The routed runtime does not activate paid providers, credentials, billing, or settlement; Issue #455 remains open.

## Deadline, cancellation, and retries

- Adapters conform to asynchronous `assert_target(binding)`, `generate(request)`, and `cancel(attempt_id)` methods. `generate()` must honor `request.deadline_at` and must not return while detached work remains.
- The executor bounds model generation by the remaining task deadline. On timeout or cancellation it requests adapter cancellation and waits at most one second for each cancellation acknowledgement and local coroutine cleanup. Adapter-created child tasks are tracked; outstanding children are cancelled and kept tracked until completion.
- Local task cancellation does not prove that an external provider request stopped. Unless cancellation is acknowledged and execution is confirmed absent, the ledger records `outcome_uncertain` and blocks another attempt using the same task idempotency identity pending reconciliation.
- The task idempotency key remains stable across attempts and is passed to the adapter for provider-supported idempotency. Each attempt receives a distinct ID bound to task, provider, model, contract version, target, and correlation ID. This is not an at-most-once guarantee: the provider must support and enforce idempotency for that property.
- The caller-managed SQLite model invocation ledger commits attempt creation and lifecycle events under an immediate write transaction. Runtime composition requires this ledger, and a routed executor must share the same instance. Ledger persistence failures propagate before provider invocation; uncertain, active, and completed attempts cannot be blindly replayed. Only confirmed pre-execution failures and confirmed-not-executed cancellations can be retried.

## Usage receipts and readiness limitations

`ModelUsageReceipt` remains diagnostic adapter-reported data. It is not authenticated, billing-grade, or settlement-grade evidence and cannot authorize spend. Issue #455 remains required for provider receipt authenticity, Foundation approval, production persistence, audit, and recovery controls.

The SQLite ledger is a reference implementation, not a production persistence approval. Its event history supports operational traceability but is not tamper-proof. Provider adapters and the runtime remain subject to independent review and deployment-specific durability, cancellation, and recovery verification.

## Focused validation

The `TIA Agent Runtime Tests` workflow runs routing, registry, invocation-ledger, model-runtime, Foundation JIT secret-gateway/adapter, task-store, execution, and runtime-composition tests. Tests cover pre-execution target assertion, response identity mismatch, readiness revalidation and failure, timeout/cancellation uncertainty, suppressed or detached tasks, attempt identity and persistence, safe retry blocking, JIT alias resolution through the Foundation gateway, and rejection of caller-supplied paid approval.

On the current Windows worktree (Python 3.14):

- `$env:PYTHONPATH='src;tests'; python -m unittest -v tests.test_tia_model_provider_registry tests.test_tia_model_invocation_ledger tests.test_tia_model_routing tests.test_tia_model_runtime tests.test_tia_agent_execution tests.test_tia_agent_task_store tests.test_tia_runtime_composition` — **59 tests passed**.
- `$env:PYTHONPATH='src;tests'; python -m tests.run_enterprise_department_acceptance` — **698 tests, 0 failures, 2 errors**. `test_relay_resume_preserves_pending_events_and_anchors_them_once` and `test_file_backed_runtime_survives_backup_restore_and_reopen` errored on Windows due to SQLite temp-file locking (`WinError 32`) and `os.fsync` on a read-only descriptor (`Bad file descriptor`). These failures are outside the changed files; the Linux CI acceptance run remains authoritative for that environment.

Passing focused tests is not proof of cryptographic provider identity, external cancellation, paid-use authorization, production readiness, or merge approval. The PR description records the exact branch commit and local results.

 
## Foundation JIT secret adapter increment — 14 December 2026

PR #1518 merged as `e5f3a19e53dbb8eaadd870c30e3dd7a9c140d43f`. `FoundationJITModelAdapter` wraps a secret-aware provider adapter, resolves the configured logical alias via `TIAFoundationSecretGateway` after attempt creation, validates exact Business scope, and passes `SecretMaterial` separately from `ModelRequest`. The focused workflow now includes `tests.test_tia_foundation_secret_gateway`.

Exact-head Linux CI: TIA Agent Runtime #49326802456 **241 passed**; Final Enterprise Batch #49326802462 **1,055 passed, 0 failures/errors/skips**; W1 D05 Census #49326802490 **4 passed**; Project Activity Ledger #49326802400 succeeded. No concrete provider adapter, secret grant, live credential or provider execution was added; production readiness remains gated by #455.

 
## Trusted requester Business binding — 14 December 2026

PR #1519 merged as `439130eb43ae1abe2199073ae7e3f477f6d276cf`. The selected attempt binding carries `requesting_business_id` from the trusted `AgentExecutionContext.task.scope`; `FoundationJITModelAdapter` checks exact match before secret resolution. This is the current TIA Business-level consumer identity and is separate from provider account/project/quota identity. No Project Registry is created and D03 ResearchProject IDs are not reused.

Exact-head TIA Agent Runtime #49328361906: **242 passed**; Final Enterprise Batch #49328361877: **1,055 passed, 0 failures/errors/skips**; W1 D05 Census #49328361931: **4 passed**; Project Activity Ledger #49328361843 succeeded.

## Gemini Interactions adapter increment — 14 December 2026

Decision `DEC-TIA-WPA-001` records the delegated D02/D03/D05 review and integrated executive/programming decision. The new `GeminiInteractionsAdapter` uses `gemini.interactions.create` (the current recommended API) for `gemini-3.5-flash-lite` only, with `store=false` and the existing `FoundationJITModelAdapter` secret boundary. It does not create another registry, gateway, ledger, secret store or quota manager.

The adapter uses an injected HTTP transport; `HttpxGeminiTransport` is available through the optional `gemini` dependency group and must be lifecycle-managed by the composition owner. Deterministic tests cover exact model/API/Business binding, JIT secret scope, response identity and usage, error classification, unknown outcome, cancellation and transport closure. The TIA Agent Runtime workflow explicitly includes the new test module.

This is adapter implementation only. Runtime registration/composition, project-specific Free-tier eligibility, a provisioned secret, provider activation, live smoke test, provider receipt authenticity and production acceptance remain open. No live provider request or external data transfer was performed.

## WP-A Gemini adapter CI evidence — 14 December 2026

On code head `59b6926bac691b9e15c8ed8ced7010df7467894d` (PR #1520): TIA Agent Runtime workflow #49338230764 **SUCCESS — 253 tests passed**; Final Enterprise Batch #49338230669 **SUCCESS — 1,055 tests passed**; W1 D05 AST Census #49338230725 **SUCCESS**; Audit Witness Conformance #49338231054 **SUCCESS**; Project Activity Ledger #49338230701 **SUCCESS**. PostgreSQL Persistence Conformance #49338230797 **FAILED — 8 failed / 484 passed**, with stale/expired worker-attempt lease rejections in PostgreSQL discovery-tool and governed-workforce integration tests. This failure is outside the PR's changed code paths and is separately recorded on Issue #1358; it remains a real acceptance blocker and is not waived. Local test execution was unavailable because this environment could not resolve GitHub DNS for a clone. No live provider or production action occurred.

## WP-A Gemini routed registration — 14 December 2026

After PR #1520 merged as `10cbd6b1fa8ceaa24ab51c2bc34eda9fbd72178b`, the next bounded increment is being implemented on branch `tia/wp-a-gemini-registration-20261214`: a small composition helper that wraps `GeminiInteractionsAdapter` with the existing `FoundationJITModelAdapter` and returns an ordinary `ModelAdapterRegistration` for the existing `ModelProviderAdapterRegistry`. It creates no new registry, gateway, secret store, router, usage ledger or runtime. Its provider-readiness callback is mandatory and supplied by the trusted composition; the helper does not probe Google or retrieve secrets.

A routed-runtime test exercises the existing `RoutedLLMRoleExecutor`, model invocation ledger and Business-scoped usage guard using only a fake transport and synthetic JIT secret material. The discovery role already declares `secret.read`; the task must request it and Foundation must grant it in the actual runtime. No role capability is broadened by this increment. The test's fake gateway is not production authorization evidence; the existing `TIAFoundationSecretGateway` tests remain the authority for the real Foundation checks.

The prior PostgreSQL test-clock failure was corrected and merged in PR #1521 as `ac9b49ae93ab10543b55b6c111dccb4d93c7badf`; exact-head PostgreSQL conformance passed 492/492. PR #1520 was refreshed on top of that merge and all exact-head gates passed: TIA Agent Runtime 253, PostgreSQL 492, Final Enterprise Batch 1,055, W1 D05 AST Census, Audit Witness and Activity Ledger. PR #1520 then merged as `10cbd6b1fa8ceaa24ab51c2bc34eda9fbd72178b`.

Still not authorized or implemented: actual provider account/project/quota/secret alias values, active Google key, live provider call, production runtime composition, external data transfer, paid fallback or production launch. The next PR must keep provider readiness false until the exact project/model/quota eligibility and Owner-authorized secret grant are evidenced. W0/W1/#521, TIA #455 and the wider DB2-L/#1358 acceptance remain open.

## Data-classification constraint confirmed — 14 December 2026

The shipped `DEFAULT_PROMPTS` use `AgentPromptSpec.data_classification="business_confidential"` by default. The existing `ModelTarget` policy explicitly prohibits FREE-tier targets from `BUSINESS_CONFIDENTIAL` and `RESTRICTED` data. Therefore **the current default TIA agent prompts are not eligible to route to Gemini Free**. The adapter's routed-registration test now proves both sides: the default discovery prompt is rejected by the Free target, while a separate synthetic `INTERNAL`-only prompt can exercise the route with fake transport and fake secret material. This test does not alter or downgrade any shipped prompt.

Gemini Free remains a capability for explicitly approved PUBLIC/INTERNAL-only work after task data minimization and classification; it is not the default model path for real TIA business records. Any prompt/data reclassification requires its own evidence-backed review and must not be used to evade the Free-tier boundary. Provider activation and live data transfer remain disabled.

## WP-A implementation status after routed registration merge — 14 December 2026

Merged implementation:
- PR #1521 `ac9b49ae93ab10543b55b6c111dccb4d93c7badf`: injects a timezone-aware clock into `PostgreSQLAgentTaskStore` (runtime default remains UTC wall clock) and fixes deterministic lease validation in integration tests. PostgreSQL conformance passed 492/492; wider Issue #1358 remains open.
- PR #1520 `10cbd6b1fa8ceaa24ab51c2bc34eda9fbd72178b`: concrete Gemini Interactions adapter for `gemini-3.5-flash-lite`, stateless `store=false`, Foundation JIT secret boundary, optional httpx transport and deterministic tests. Refreshed pre-merge gates passed TIA Agent Runtime 253, PostgreSQL 492, Final Enterprise Batch 1,055, D05 Census, Audit Witness and Activity Ledger.
- PR #1522 `7b517cb47c0d3eba5e78cfd62be4317201702378`: composition helper returns a `ModelAdapterRegistration` wrapping the existing `FoundationJITModelAdapter`; routed synthetic test through `RoutedLLMRoleExecutor`, invocation ledger and Business usage guard. TIA Agent Runtime passed 255, Final Enterprise Batch 1,055, D05 Census and Activity Ledger passed.

**Critical routing constraint:** the shipped `DEFAULT_PROMPTS` use `business_confidential` by default. Existing ModelTarget policy forbids FREE-tier targets from `business_confidential` and `restricted` data. The routed registration test confirms the default discovery prompt is rejected; only a separate synthetic `internal` prompt is used for the fake invocation. No shipped prompt classification was changed, and no default TIA role is eligible for Gemini Free today.

Still not configured or authorized: real provider account/project/quota values, active Business-scoped secret grant, verified project/model Free-tier eligibility and production readiness callback. No live key, live provider call, real data transfer, paid fallback or production composition has occurred. The next work is to define the exact target/readiness configuration only after those prerequisites are evidenced. W0/W1/#521, TIA #455 and the wider DB2-L/#1358 remain open; no launch acceptance is implied.
