# TIA Session Handover

## 2026-12-27 — Owner-approved dual search provider execution batch

- Owner selected **You.com Web Search API as default Primary** and **Exa Search Lite as default Fallback**, with configuration allowing the order to be reversed without code changes.
- Owner explicitly accepted both providers' published terms for the bounded PUBLIC-only search use case. This does not approve sending confidential/commercial request content, supplier outreach, target-site fetching, full-page extraction, model transfer, auto-recharge, paid plan upgrades, or deployment.
- Implementation batch adds the You.com snippet-only adapter and provider-estimate usage receipt basis, plus a Group-owned failover router that delegates each provider attempt to its own separately governed runtime/callback.
- Fallback is allowed only for definitive quota/budget exhaustion before invocation or definitive provider rate-limit/credit-exhaustion responses. Authentication/scope errors, classification/disclosure denial, paid-usage denial, ambiguous network/5xx outcomes, and accounting failures do not trigger fallback.
- Both providers remain disabled by default; no API keys, accounts, registry activation, external request, credit consumption, billing action or deployment is performed by this code package.
- Each provider callback must be composed with its own provider/version/service usage policy, exact disclosure authorization, classification resolver, verifier and audit/outbox path. A single-provider TIA runtime is not silently converted into dual-provider production composition by adding the router module.
- You.com uses snippets only (no extraction/full-page/knowledge), country/language targeting where supplied, at most 25 queries per invocation, 50 results per query and a local 5 QPS default. Its `X-YDC-Usage.estimated_cost_usd` is represented as `PROVIDER_ESTIMATE`, with a bounded $0.005 per-call reservation ceiling; separate invoice/balance reconciliation remains necessary.
- Exa remains Lite-only, at most 25 queries, 10 results per query and its existing provider-reported request/cost evidence path.
- Exact-head CI evidence must be recorded after PR checks complete. Do not claim live provider readiness from adapter tests.
