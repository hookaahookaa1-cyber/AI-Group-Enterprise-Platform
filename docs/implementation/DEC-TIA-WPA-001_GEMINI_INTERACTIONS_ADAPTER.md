# DEC-TIA-WPA-001 — Gemini Interactions adapter implementation

**Date:** 14 December 2026  
**Status:** Approved within delegated engineering authority for non-production implementation and deterministic testing  
**Authority:** TIA-DEC-2026-12-10-01; DEC-AUTH-004; ADR-004; DEC-ARCH-002  
**Scope:** WP-A provider adapter implementation only. This decision does not activate a provider or authorize live data transfer.

## Departmental role analysis and executive synthesis

The D02/D03/D05 sections below are the assistant's internal decision-surrogate challenge from the relevant departmental perspectives under DEC-AUTH-004. They are not separate actors, signatures, approvals or independent assurance. The integrated decision is recorded once under the delegated authority.

### D02 — Technology & AI Systems perspective
- Reuse the existing provider-neutral `ModelAdapter` contract, `FoundationJITModelAdapter`, immutable `ModelExecutionTargetBinding`, model registry and per-model quota pool.
- Do not create a parallel gateway, secret store, invocation ledger, quota ledger or runtime.
- Keep provider transport injectable and deterministic in tests. Provide an optional `httpx` transport whose lifecycle is owned by the composition root.
- Enforce the exact provider, model, API surface, provider account/project, quota scope, logical secret reference and requesting Business binding.
- Do not retain or log secret material. Pass it only as a Foundation JIT invocation argument.

### D03 — Research / provider-contract perspective
Google's current Gemini documentation identifies the Interactions API as generally available and recommended for new integrations; it describes `generateContent` as a legacy API that remains supported. The Interactions API supports stateless requests with `store=false`, JSON text response format, and exposes interaction ID, status, execution steps and usage metadata.

The documented model catalogue includes `gemini-3.5-flash-lite` and `gemini-3.6-flash`. A model appearing in the catalogue does not prove that the Group's specific project has free-tier eligibility or non-zero quota. The approved default target is the only model implemented in this increment. The advanced target remains a separately configured candidate and is not silently selected as fallback.

### D05 — Governance / risk perspective
- Existing FREE-tier data-classification restrictions remain in force. `store=false` reduces provider-side interaction retention but does not replace data classification, purpose limitation, provider terms/privacy review or approval of external data transfer.
- Provider credentials remain logical references in configuration and are resolved only through `TIAFoundationSecretGateway` / `FoundationJITModelAdapter`.
- HTTP 429 with explicit retry evidence maps to `ModelRateLimitError`; ambiguous/daily quota exhaustion is not automatically retried. HTTP 402 is a billing restriction; 401/403 are access denial; 5xx and transport failure preserve uncertain outcome.
- Local cancellation does not prove non-execution. No automatic replay is introduced.
- Provider usage metadata is diagnostic only; no authenticated billing receipt or cost settlement is created.

### CEO / integrated executive decision
Approve the narrow implementation below as the next WP-A increment because it advances the shared AI capability through the existing AI Group architecture, preserves the company's Business identity and Foundation secret boundary, and avoids adding an obsolete API surface or parallel infrastructure.

### Programming execution decision
Implement a provider-specific adapter for `gemini-3.5-flash-lite` over the Gemini Interactions API:
- API surface: `gemini.interactions.create`.
- Endpoint: `POST https://generativelanguage.googleapis.com/v1beta/interactions`.
- Request is stateless (`store=false`) and asks for JSON text output.
- API key is supplied only from the exact Business-scoped `SecretMaterial` returned by Foundation JIT resolution.
- HTTP transport is injectable; `httpx` is an optional runtime extra.
- No live key, real provider call, production composition, paid fallback, external data transfer or deployment is part of this change.

## Implementation and acceptance boundary

The implementation is limited to:
1. `src/tia/agents/gemini_model_adapter.py` — concrete Interactions adapter and optional httpx transport.
2. `tests/test_tia_model_gemini_adapter.py` — deterministic non-billable transport tests for request/response, identity, secret scope/redaction, quota/error classification, malformed responses, cancellation and transport lifecycle.
3. `pyproject.toml` — optional `gemini` dependency group.
4. `.github/workflows/tia-agent-tests.yml` — execute the new focused test module.
5. ADR/issue/continuity documentation updates.

The adapter does not implement a provider-specific authenticated usage receipt, distributed quota coordination, production secret custody, or a production runtime composition. It must remain behind the existing `FoundationJITModelAdapter` and existing registry/pool contracts.

## Required next gates

- Run the focused TIA Agent Runtime workflow and Final Enterprise Batch on the exact PR head.
- Review the adapter against the exact current registry and Foundation secret contracts.
- Complete adapter conformance for response identity, cancellation, deadline/unknown outcome, and error classification.
- Keep the provider inactive until the Owner-authorized secret handoff, project/model free-tier quota inspection, data-transfer approval, and all applicable W0/W1/TIA production controls are satisfied.
- Keep #417 and #455 open until their full acceptance criteria are met.

## Official provider references reviewed

- Gemini Interactions API overview: https://ai.google.dev/gemini-api/docs/interactions-overview
- Gemini Interactions API reference: https://ai.google.dev/api/interactions-api
- Gemini model catalogue: https://ai.google.dev/gemini-api/docs/models
- Gemini Interactions API free-tier guidance for Gemini 3.5 Flash-Lite: https://discuss.ai.google.dev/t/gemini-free-tier-interactions-v1-quota-applicability/211328

**Non-claims:** This decision does not prove that the Group's Google project is eligible for the selected model, that any free quota is available, that a secret has been provisioned, that a live call has succeeded, that confidential data may be sent to Google, or that TIA is production-ready.

## Data-classification constraint confirmed — 14 December 2026

The shipped `DEFAULT_PROMPTS` use `AgentPromptSpec.data_classification="business_confidential"` by default. The existing `ModelTarget` policy explicitly prohibits FREE-tier targets from `BUSINESS_CONFIDENTIAL` and `RESTRICTED` data. Therefore **the current default TIA agent prompts are not eligible to route to Gemini Free**. The adapter's routed-registration test now proves both sides: the default discovery prompt is rejected by the Free target, while a separate synthetic `INTERNAL`-only prompt can exercise the route with fake transport and fake secret material. This test does not alter or downgrade any shipped prompt.

Gemini Free remains a capability for explicitly approved PUBLIC/INTERNAL-only work after task data minimization and classification; it is not the default model path for real TIA business records. Any prompt/data reclassification requires its own evidence-backed review and must not be used to evade the Free-tier boundary. Provider activation and live data transfer remain disabled.


## Owner authorization amendment — DEC-TIA-WPA-002 — 14 December 2026

The Owner has now expressly authorized Gemini Free activation in the TIA MVP, within the PUBLIC-only processing lane and controls defined in [DEC-TIA-WPA-002](DEC-TIA-WPA-002_OWNER_AUTHORIZATION_GEMINI_FREE_MVP.md). This supersedes the earlier general provider-activation deferral only for that bounded use. It does not permit confidential/personal/restricted data, paid usage, paid fallback, billing activation, deployment or production cutover.

Implementation follow-up adds:
- persisted non-default task classification, with legacy/default tasks still BUSINESS_CONFIDENTIAL;
- an explicit public-only discovery prompt pack;
- resolver injection into the routed executor, while retaining the fail-closed resolver when no trusted resolver is composed;
- deterministic positive/negative routed Free-tier tests.

This is an activation-enabling code increment, not evidence of a live call. Exact project/model quota, Foundation JIT secret grant, trusted production resolver and non-sensitive smoke test remain operational prerequisites.
