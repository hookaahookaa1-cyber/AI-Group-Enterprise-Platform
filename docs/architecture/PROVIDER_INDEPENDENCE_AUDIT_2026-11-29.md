# Provider Independence Audit — 2026-11-29

- **Status:** Initial bounded audit; findings require implementation and verification.
- **Decision basis:** DEC-ARCH-002 — Provider-Agnostic, Pluggable & Replaceable Architecture.
- **Audit scope:** TIA model-provider execution path and the shared provider-usage control path visible on `main`.
- **Out of scope for this pass:** exhaustive adapter audit for search, browser automation, database, queues, object storage, hosting, identity, messaging and observability. Those require separate capability-by-capability inspections.
- **No provider selection or activation is made by this audit.**

## 1. Executive result

The repository already contains meaningful provider-neutral foundations: a `ModelAdapter` protocol, normalized model request/response contracts, role prompt registry, output validation boundary, configuration-driven model routing, and a shared provider usage reservation component.

However, the current repository evidence does **not** yet demonstrate end-to-end provider replacement for TIA model execution. The router, adapter contract, execution runtime and usage guard exist as separate pieces, but their composition into one governed runtime path is not established by the inspected implementation. Therefore the model-provider capability is **partially provider-neutral, not yet replacement-accepted** under DEC-ARCH-002.

## 2. Evidence inspected

The audit inspected the `main` versions of:

- `src/tia/agents/model_runtime.py`
- `src/tia/agents/model_routing.py`
- `src/tia/agents/runtime.py`
- `src/ai_group_platform/provider_execution.py`
- `src/ai_group_platform/usage.py`
- `src/ai_group_platform/runtime.py`
- `src/ai_group_platform/config.py`
- `docs/implementation/TIA_PROVIDER_NEUTRAL_MODEL_RUNTIME_NOTES.md`
- `docs/implementation/PHASE6_PROVIDER_USAGE_GUARD_NOTES.md`
- `docs/architecture/ADR-002-MODEL-PROVIDER-PILOT.md`
- `docs/architecture/ADR-003-HYBRID-MODEL-ROUTING.md`
- `docs/architecture/ADR-003-CLOUD-RUN-CLOUDFLARE-PORTABILITY.md`
- `tests/test_tia_model_runtime.py`
- `tests/test_tia_model_routing.py`
- `tests/test_provider_execution.py`

The inspected documentation explicitly describes the TIA model adapter as a fake-adapter-tested reference boundary with no live provider selected or connected, and explicitly states that usage metadata is not yet settled through a production adapter.

## 3. Findings

### AUD-002-01 — Router is not proven to select and instantiate the runtime adapter

**Severity:** High  
**Evidence:** `ConfiguredModelRouter` selects a `ModelTarget` from a configured route, but `LLMRoleExecutor` receives one already-constructed `ModelAdapter`. The inspected `build_tia_agent_runtime` composes an injected `AgentExecutor` and does not compose a router, provider adapter registry/factory, or selected target into the model execution path.

**Risk:** Changing a route record may not change the adapter actually used for a TIA task. The configuration surface could therefore imply replaceability without proving it operationally.

**Required remediation:**
1. Introduce a platform-owned adapter registry/factory keyed by provider/adapter ID and contract version.
2. Resolve the workload route for each execution (or a versioned, immutable execution snapshot) and instantiate/select the adapter from the resolved target.
3. Bind the selected target to the execution context and audit record.
4. Reject missing, duplicate, incompatible or disabled adapters before provider invocation.
5. Add integration tests proving that changing only route configuration changes the selected fake adapter while task contracts and agent code remain unchanged.

### AUD-002-02 — Provider usage reservation and settlement are not wired into model execution

**Severity:** High  
**Evidence:** `LLMRoleExecutor` invokes `adapter.generate` directly and returns token/provider usage metadata. `GovernedProviderExecutor` reserves and settles usage around a provider operation, but the inspected TIA model executor does not use it. The provider-neutral runtime notes and Phase 6 usage-guard notes both identify this as unfinished integration.

**Risk:** Model calls can be made without the shared reservation/settlement control being enforced by this execution path. Unknown provider outcomes and metering failures may not be reconciled through the shared guard.

**Required remediation:**
1. Place a governed execution wrapper between the selected adapter and the provider call.
2. Reserve Business-scoped quota/cost before the call using a trusted active policy.
3. Settle only from provider-authenticated/adapter-verified usage receipts.
4. Preserve reservations for ambiguous outcomes; require reconciliation rather than replay.
5. Test that no adapter call occurs if policy, quota, approval, or reservation fails, and that provider timeout/meter failure retains the reservation.

### AUD-002-03 — Paid-use eligibility is represented as a caller-supplied boolean at routing boundary

**Severity:** High  
**Evidence:** `ConfiguredModelRouter.select(..., paid_usage_approved: bool)` accepts the approval decision as an argument. Tests pass this boolean directly. The shared usage guard has an optional approval verifier, and the Phase 6 notes explicitly state that stored approval metadata is not proof of authenticated Owner approval by itself.

**Risk:** If an application caller can supply `True` without a trusted Foundation-backed decision, the routing boundary can be misused or inconsistently enforced.

**Required remediation:**
1. Replace the raw boolean at the production composition boundary with a trusted policy/approval decision object issued by the authorized Foundation-backed control.
2. Ensure the route resolver cannot independently authorize spend.
3. Revalidate approval and budget at reservation time immediately before provider invocation.
4. Add negative tests for missing, expired, wrong-Business, wrong-provider/service and revoked approval.

### AUD-002-04 — Selected provider identity is not cryptographically/structurally bound to returned response metadata

**Severity:** Medium  
**Evidence:** `ModelResponse` contains `provider_id` and `model_id`, and `LLMRoleExecutor` records those response-supplied values in task usage metadata. The inspected executor does not compare them to a previously selected and approved `ModelTarget`.

**Risk:** Audit and usage attribution could record a provider/model identifier that differs from the configured target used for the attempt, whether due to adapter misconfiguration or a faulty/malicious adapter.

**Required remediation:**
1. Bind the resolved target ID/provider/model/version to the attempt before invocation.
2. Have the adapter return a receipt tied to that target and provider request ID.
3. Reject mismatched provider/model identifiers; record adapter and contract versions.
4. Keep provider-supplied usage as untrusted until validated against a trusted receipt or reconciled provider record.

### AUD-002-05 — Usage execution is coupled to SQLite implementation

**Severity:** Medium  
**Evidence:** `GovernedProviderExecutor` requires a concrete `SQLiteProviderUsageGuard`; `PlatformRuntime` constructs SQLite stores directly. The current code is explicitly described as a local/reference runtime.

**Risk:** Replacing the usage persistence backend may require changes to the execution wrapper instead of swapping a repository/port implementation. This is acceptable for a bounded local reference but not sufficient for production provider portability.

**Required remediation:**
1. Define a provider-usage reservation port/protocol with atomic reserve, settle, reconcile and snapshot semantics.
2. Keep SQLite as one adapter implementing that contract.
3. Add contract tests that can run against each supported persistence adapter.
4. Document transaction, uniqueness, concurrency and durability guarantees.

### AUD-002-06 — No live provider adapter or replacement conformance evidence

**Severity:** Medium  
**Evidence:** The model runtime tests use a deterministic `FakeModelAdapter`. The implementation notes state that no OpenAI/Gemini/other provider adapter is selected or connected and no provider credentials are configured.

**Risk:** Contract-level tests do not establish that a real adapter preserves structured output, timeout, cancellation, retry, idempotency, data-handling, usage-metering and error semantics.

**Required remediation:** When a provider pilot is separately approved, implement its adapter behind `ModelAdapter`, run the adapter conformance suite using synthetic/anonymized data, and demonstrate a second fake or approved adapter can be substituted by configuration alone. This audit does not authorize a pilot, credentials, paid usage or live data.

## 4. Existing strengths to preserve

- Provider SDKs are not imported into the inspected TIA model-domain runtime.
- `ModelRequest` does not expose API keys or unrestricted tool handles.
- Model output is validated through a scope-aware validator before becoming a task result.
- Model-generated tool calls are excluded; tool execution remains separately mediated by ToolBroker and Foundation.
- Model routing requires an explicit primary and configured fallbacks; there is no implicit fallback chain.
- Free-tier targets cannot be configured for business-confidential or restricted classifications.
- Paid targets are skipped unless paid use is approved at the routing input, and the shared usage guard can fail closed when a trusted approval verifier is absent.
- Ambiguous provider operation or metering failures retain usage reservations in the shared provider execution component.
- Existing architecture records explicitly prohibit automatic paid fallback and do not authorize provider activation.

## 5. Prioritized implementation sequence

| Priority | Work package | Completion evidence |
|---|---|---|
| P0 | Adapter registry/factory + route-to-runtime composition | Route-only change selects a different compatible fake adapter in an integration test |
| P0 | Foundation-backed spend decision + usage guard in model path | Provider call is impossible without valid Business-scoped reservation and approval |
| P1 | Target/adapter/response identity binding | Mismatched provider/model receipt fails closed and is audited |
| P1 | Usage repository port; SQLite adapter retained | Shared conformance suite passes for repository adapters |
| P1 | Adapter conformance suite | Contract tests cover schema, timeout, cancellation, errors, usage, retry/idempotency and data classification |
| P2 | Owner-facing provider configuration and rollback workflow | Versioned preview, approval, activation, audit and rollback demonstrated |
| P2 | Search/browser/storage/database/queue/hosting/identity/messaging/observability audits | Separate evidence-backed audits and conformance criteria per capability |

## 6. Acceptance gate

The TIA model-provider path SHALL NOT be marked DEC-ARCH-002 compliant until:

1. Route selection is demonstrably connected to adapter selection.
2. The selected target, adapter and returned provider receipt are bound to one execution attempt.
3. Foundation-backed policy and usage reservation/settlement guard every provider call.
4. Replacing one adapter with another requires no changes to role prompts, task contracts or business logic.
5. Conformance tests prove equivalent required behavior and fail-closed handling.
6. Configuration changes are versioned, auditable and safely reversible.
7. No provider is activated and no paid commitment is made without the existing separate approvals.

## 7. Verification limitations

This audit is based on repository source and documentation inspection. It did not execute the test suite, run a live provider, create credentials, benchmark models, or perform a production cutover. No passing-test or production-readiness claim is made.

