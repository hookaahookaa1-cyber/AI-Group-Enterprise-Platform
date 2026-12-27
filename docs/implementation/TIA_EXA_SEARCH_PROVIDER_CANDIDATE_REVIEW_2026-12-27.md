# TIA Search Provider Candidate Review — Exa Search Lite

**Date:** 27 December 2026  
**Status:** Disabled fallback candidate; provider not selected/activated by Owner. The current provider comparison prefers You.com Web Search API on data-handling posture.

## Executive decision

Exa Search Lite was the first technical candidate and its adapter is implemented in a disabled-by-default state. The later comparison ranks You.com Web Search API as the preferred candidate on data-handling posture; Exa remains a fallback if cache-only search and exact per-response cost/request IDs are prioritized. No API key, account, provider registration, live query, paid plan, external data transfer or provider activation has been created.

Exa is separate from Gemini. Gemini remains an AI/model provider; Exa would be a web-search provider returning ranked source leads and excerpts.

## Why Exa Lite fits the discovery stage

- The Search API returns ranked results with title, URL and query-focused highlights.
- Lite is priced at $4 per 1,000 requests, includes up to 10 results per request, and serves indexed/cached page content without fetching target pages live.
- The response includes a provider request ID and `costDollars.total`, allowing the adapter to bind raw response evidence to measured provider usage.
- The Starter plan provides $10 in monthly credits, resets monthly, and supports 10 QPS. The pricing/billing documentation describes Starter as free; Exa's official materials state that no payment method is required for the free tier.
- The adapter deliberately caps each query at 10 results, each invocation at 25 queries, and 5 QPS. It sends only query text, optional canonical country code, `type=lite`, `moderation=true`, and `contents.highlights=true`. It does not call the Contents API or request live page fetches.

Official references:
- Search API / Lite behavior, response IDs and cost: https://exa.ai/docs/search/quickstart
- Billing, Starter credits and rate limits: https://exa.ai/docs/admin/billing
- Pricing and no-payment-method Starter plan: https://exa.ai/pricing/
- Default Query Data collection and training terms: https://exa.ai/privacy-policy

## Data-use limitation — material Owner decision

Exa's default privacy terms allow query data to be used to improve its services, including model training/fine-tuning. Zero Data Retention is available only on Growth/Enterprise plans, not Starter. The Growth plan is paid and is outside the approved no-paid-services baseline.

Therefore:
- Only exact, Owner-approved PUBLIC query payloads may be sent.
- No customer data, confidential trade instructions, negotiated prices, target margins, personal data, credentials, or non-public supplier/buyer details may be included.
- TIA's exact Foundation Search Disclosure approval remains mandatory before invocation.
- The Starter adapter is not suitable for confidential or regulated workloads.
- Search results remain LEAD_ONLY and do not prove current availability, prices, stock, supplier capability or binding offers.
- Lite cached results are discovery evidence only; current facts require a separately authorized source retrieval or supplier confirmation.

Reference on default query use and ZDR scope:
https://exa.ai/privacy-policy

## Implementation prepared in this package

- `ExaSearchProviderAdapter`: HTTPS-only, no redirects, default disabled, injected secret provider, no direct legacy search path, bounded rate/query/result limits, partial-failure preservation.
- `ExaSearchUsageEvidenceVerifier`: validates exact SearchRequest identity, exact outbound query body, TLS-verification flag, response-body digest, provider request IDs and `costDollars.total`.
- `SearchUsageProfile`: supports query-scaled reservations; Exa Lite reserves one unit and $0.004 per query, capped at 25 queries per invocation.
- No automatic provider registry entry or activation is created. The PostgreSQL runtime still requires an explicit Owner approval verifier for non-zero usage cost.
- The verifier validates provider response evidence over the trusted HTTPS transport. Exa does not return a cryptographically signed usage receipt in this contract; do not describe this as a signed attestation.

## Owner approval still required before live use

1. Approve or reject Exa Starter as TIA's public-only search provider.
2. Approve the stated query-data use terms for exact PUBLIC query payloads.
3. If approved, supply an Exa API key through the deployment secret manager; never commit it.
4. Keep the account on Starter, do not add a payment method, and do not enable auto-recharge or upgrade.
5. Only after the above, activate the exact provider registration and run a small, bounded public-only canary with usage evidence and audit relay enabled.

Until those decisions occur, the adapter remains disabled and all tests use mocked HTTPS responses.


See also: `docs/implementation/TIA_SEARCH_PROVIDER_SELECTION_COMPARISON_2026-12-27.md` for the current side-by-side Owner decision packet.
