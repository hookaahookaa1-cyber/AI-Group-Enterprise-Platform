# TIA Search Provider Selection Comparison

**Date:** 27 December 2026  
**Status:** Owner decision packet. No provider selected or activated.

## Executive recommendation

For TIA's first public-only discovery search provider, You.com Web Search API is the stronger candidate if the priority is preventing query/response content from being used for model training and having request/response content automatically purged. Exa Search Lite remains a technically complete, disabled alternative when cache-only discovery and provider-returned per-request cost/request IDs are preferred.

Do not activate either provider until the Owner approves the exact provider and its terms. The Group runtime's provider-level authorization and TIA's exact Search Disclosure approval remain mandatory; target-domain D03 policy unknown/denied must not suppress lead discovery.

## Side-by-side

| Dimension | You.com Web Search API | Exa Search Lite |
|---|---|---|
| Free allowance | $10 at signup plus $90 after account verification; no credit card; credits expire 90 days after grant | $10 monthly Starter credits; no card required |
| Published base price | $5 / 1,000 search calls | $4 / 1,000 Lite requests |
| Results per call | Up to 100 | Up to 10 |
| Localized search | Country and language targeting filters | Query-language text and optional country location |
| Freshness | Live web/news results; page-age/freshness controls | Lite uses cached/indexed content and does not live-fetch pages |
| Training use | Provider says queries/results are never used for model training | Default Query Data terms permit use to improve services, including model training/fine-tuning |
| Request/response retention | Web Search API product page states Zero Data Retention automatically purges request/response content | Starter does not include ZDR |
| Usage evidence | Successful response includes X-YDC-Usage header with billed SKU counts and estimated_cost_usd; the published docs do not show a provider request ID in the example response | Response includes provider requestId and costDollars.total |
| Result storage | AUP prohibits storing significant portions of Search Content without contractual authorization; provider guidance recommends references/verdicts/short-lived context | Starter data-use and storage terms need Owner acceptance; snippets should not be persisted without a specific rights/retention review |
| Search style | Live web and news index; useful for current source discovery | Cache-only Lite; useful for inexpensive lead discovery, not current stock/price/availability |

Official references:
- You.com Web Search API: https://about.you.com/product/web-search-api
- You.com Billing and X-YDC-Usage: https://you.com/docs/administration/billing
- You.com AUP (effective 22 October 2026): https://you.com/aup
- You.com rights-aware storage guidance: https://about.you.com/resources/rights-aware-content-index
- Exa Search API / Lite: https://exa.ai/docs/search/quickstart
- Exa Billing: https://exa.ai/docs/admin/billing
- Exa Privacy Policy: https://exa.ai/privacy-policy

## You.com usage-evidence consideration

The documented `X-YDC-Usage` response header contains exact billed SKU counts but labels `estimated_cost_usd` as an estimate. It is therefore weaker than a final invoice/settlement record and differs from Exa's response `costDollars.total`. If You.com is selected, the Group usage contract should preserve:
- raw request body and digest;
- raw response body and digest;
- raw `X-YDC-Usage` header and parsed SKU counts;
- local attempt/correlation ID (not misrepresented as a provider-generated request ID);
- estimated cost and explicit `PROVIDER_ESTIMATE` cost basis;
- account-balance/invoice reconciliation as a separate later operation.

No adapter should label the You.com estimate as an exact final charge. This may require a small provider-neutral extension to the usage receipt contract before production activation.

## Storage compatibility

The current Research Lead persistence proposal stores references, title/URL metadata and a snippet digest only; it does not store raw query text, snippets/highlights or provider response bodies. That is aligned with the conservative reading of You.com's AUP and rights-aware storage guidance. Any storage of significant Search Content or full-page content requires a separate written authorization and publisher-rights review.

## Recommended choice

**Preferred candidate: You.com Web Search API**, for public-only search queries, because:
- It supports country and language targeting and up to 100 results per call.
- The free allowance is materially larger than Exa Starter and requires no credit card.
- Its Web Search API product terms state no model training and automatic ZDR.
- Its own AUP still limits reuse/storage of significant Search Content, which matches a metadata-only lead record.

**Fallback candidate: Exa Search Lite**, if the Owner prioritizes cache-only search and exact provider request/cost fields over the stronger You.com data-handling posture. Exa remains disabled.

Neither candidate authorizes confidential procurement intent, customer data, non-public supplier details, full-page extraction, target-site retrieval, model transfer, supplier communication, auto-recharge or paid upgrades.

## Owner decision required

1. Select You.com Web Search API, Exa Search Lite, or neither as the first provider.
2. Approve the provider's query/response data terms for exact PUBLIC queries.
3. If You.com is selected, approve treating `X-YDC-Usage.estimated_cost_usd` as a provisional estimate with separate reconciliation; do not call it final cost.
4. Keep all provider activation, credentials, free-credit consumption and outbound requests disabled until the exact approval and deployment secret/config are present.


## 2026-12-28 — Owner selection and billing-source update

This addendum supersedes the earlier status line that no provider had been selected. The Owner subsequently approved both providers' published terms and selected the following reversible default order:

- **Primary:** You.com Web Search API.
- **Fallback:** Exa Search Lite.

This is a provider selection and terms decision, not activation. Both adapters remain disabled by default. No account/credentials, live requests, credit consumption, paid usage, auto-recharge, or production deployment are authorized by this selection alone. Exact PUBLIC query payloads still require their own Foundation disclosure authorization.

### Billing evidence update

Official documentation review on 28 December 2026 found:
- You.com exposes a per-request `X-YDC-Usage` estimate, an Account Balance API returning remaining credits, and a Rate Card API returning public SKU list prices/effective dates. The account balance is not a period usage statement; rate-card prices exclude custom contracts, discounts and credits. The reviewed public docs describe dashboard usage history but not a historical per-key usage or invoice-download API.
- Exa documents a Team Management API for per-key period usage totals and cost breakdown, but it requires enablement for the team and a dedicated service key, with a 180-day lookback. The response field `api_key_id` contains the API-key secret and must be redacted; use the stable public key ID.
- Request-level usage, period aggregates, balance snapshots, rate cards and invoices remain separate evidence types. No aggregate is allocated to individual requests without exact provider linkage or a documented deterministic allocation.

See `docs/implementation/TIA_SEARCH_PROVIDER_BILLING_RECONCILIATION_EVIDENCE_REVIEW_2026-12-28.md` for the complete source review and implementation proposal. No billing API calls or account access occurred.
