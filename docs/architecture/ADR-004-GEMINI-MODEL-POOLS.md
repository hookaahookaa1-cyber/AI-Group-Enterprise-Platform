# ADR-004 — Gemini model pools and per-model cooldown

**Date:** 13 December 2026  
**Status:** Approved under delegated engineering authority for implementation; provider activation remains gated.  
**Scope:** AI Group shared model-provider boundary and TIA model execution through the existing provider-neutral contracts.  
**Related:** ADR-002, ADR-003, src/tia/agents/model_routing.py, src/tia/agents/model_provider_registry.py, src/tia/agents/model_usage_governance.py.

## Decision

Use two independently routed Google Gemini model targets:

| Target | Model ID | Intended role | Priority |
|---|---|---|---|
| Default | gemini-3.5-flash-lite | High-volume, bounded extraction, classification, normalization, summaries and routine drafting | Primary |
| Advanced | gemini-3.6-flash | Higher-complexity reasoning and structured analysis when task evaluation shows a material benefit | Secondary / scarce quota |

Both targets are configured as FREE-tier candidates only. The advanced model must not be called for routine work merely because it is available. A model's presence in Google's catalogue does not prove that a particular AI Studio project is eligible for its free tier or has a non-zero quota. Activation requires a successful, non-billable project-level smoke test and inspection of that project's model-specific quota.

## Pool boundary

Each model receives its own admission pool. A pool is keyed by:
- provider ID;
- exact model ID;
- provider quota scope, normally the Google AI Studio / Cloud project identity.

The pool is **not** keyed by API key. Multiple API keys in one Google project do not create independent model quota pools and must not be rotated to evade provider limits.

Each pool owns:
- a bounded in-flight request count;
- a separate cooldown state;
- provider-supplied retry delay when present;
- bounded exponential backoff with jitter when the provider supplies no usable retry delay;
- a readiness signal consumed by the existing model registry/router.

A cooldown affects only the matching provider/model/quota-scope pool. It must not pause the other Gemini model or unrelated providers.

## Rate-limit and failure behavior

1. Normalize provider-specific throttling into ModelRateLimitError.
2. Use a provider Retry-After / retryDelay signal when available, subject to the configured maximum cooldown.
3. When no delay is supplied, use bounded exponential backoff with jitter.
4. Distinguish per-minute request/token throttling from daily quota exhaustion, project eligibility failures, service overload and billing/spend-cap errors. Do not retry non-retryable eligibility or billing failures as if they were transient RPM limits.
5. Do not blindly replay an invocation whose execution outcome is uncertain. The existing invocation ledger remains authoritative for attempt lifecycle and reconciliation.
6. If no eligible model pool is available, defer/queue the task or return a clear unavailable result. Paid fallback remains disabled unless separately approved.
7. Do not treat model switching as a way to bypass a project-wide restriction. The router may select the other model only when it is explicitly configured for that workload, eligible for the data classification and independently available.

## Data and spend controls

- Existing ModelTarget FREE-tier classification restrictions remain in force: free targets cannot process BUSINESS_CONFIDENTIAL or RESTRICTED data.
- API credentials are resolved only from server-side secret references. They must not enter source, browser bundles, task envelopes, prompts or logs.
- No paid tier, paid fallback, automatic billing change or external commercial action is enabled by this ADR.
- Provider-reported token/cost metadata remains diagnostic until the existing receipt-authenticity and accounting requirements are satisfied.

## Implementation status and limits

This increment adds a provider-neutral ModelPoolManager and PooledModelAdapter wrapper, exports their contracts, and adds deterministic tests for per-model isolation, Retry-After, exponential backoff, concurrency and readiness.

The initial manager is **process-local**. It is suitable as an adapter-level control for a single process and for deterministic conformance tests; it does not coordinate cooldown or concurrency across multiple Cloud Run instances/workers. Do not claim distributed quota protection or production readiness from this implementation. Before multi-instance activation, connect the same contract to an accepted shared/durable coordination store and test concurrent workers, restarts and lost commits. Do not add Redis or a second scheduler by default; first assess the existing Foundation/TIA persistence and worker coordination boundaries.

The wrapper is not yet a live Google adapter and no API key or provider credential was connected by this change. The existing routed executor and invocation ledger remain in place; production composition must explicitly wrap the registered adapter and provide the matching ModelPoolManager.readiness_check(key) callback so the router can skip a cooling-down model before selection.

## Official references reviewed

- Gemini model catalogue: https://ai.google.dev/gemini-api/docs/models
- Gemini rate limits: https://ai.google.dev/gemini-api/docs/rate-limits
- Gemini API error handling / 429 guidance: https://discuss.ai.google.dev/t/handling-429-503-errors-from-the-gemini-api/124640

**Non-claims:** This ADR does not claim that either model is currently callable from the Group's Google project, that free quota is guaranteed, that a live provider adapter is connected, that the pool is distributed across workers, or that TIA/AI Group has entered production operation.
