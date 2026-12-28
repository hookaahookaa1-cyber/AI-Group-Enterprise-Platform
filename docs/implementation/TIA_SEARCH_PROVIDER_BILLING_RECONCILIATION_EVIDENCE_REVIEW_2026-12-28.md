# TIA Search Provider Billing Reconciliation — Evidence Source Review

**Date:** 28 December 2026  
**Status:** Provider documentation review / implementation proposal  
**Scope:** You.com Web Search primary and Exa Search Lite fallback  
**Change class:** Documentation only. No account access, credentials, billing API calls, provider activation, credit consumption, paid usage, schema or runtime change.

## 1. Executive finding

PR #2254 now preserves request-time cost basis end to end. The next gap is not another request receipt field: it is a separate provider-account / API-key / billing-period evidence stream that can be compared with request-level metering without pretending an aggregate is an individual request charge.

Official provider documentation reviewed on 28 December 2026 exposes useful reconciliation inputs, but the evidence granularity differs:

- **You.com:** request-level `X-YDC-Usage` is explicitly an estimate; the public billing APIs documented are account balance and a rate card. The billing dashboard exposes usage history. The reviewed public documentation does not describe a historical per-key usage-report or invoice-download API.
- **Exa:** the Search response returns `requestId` and `costDollars.total`; Exa also documents a Team Management API for historical API-key usage totals and cost breakdowns. The Team Management API is not automatically available: it must be enabled for the team and uses a dedicated service API key. Its report is period/key aggregate, not request-level invoice allocation.

**Conclusion:** keep request receipts and billing-period evidence as separate immutable records. Never overwrite a request-level estimate with an account/key aggregate or allocate an aggregate invoice to individual requests without a documented deterministic allocation rule.

## 2. You.com — documented evidence sources

### 2.1 Per-request response usage

The successful synchronous Search API response includes the `X-YDC-Usage` header:
- version;
- billed SKU/count entries;
- `estimated_cost_usd` as a decimal string;
- `pricing` (the docs show `plan`).

The official billing page explicitly says `estimated_cost_usd` is an estimate. The header is absent on error responses. This remains `PROVIDER_ESTIMATE` in the Group usage ledger, even when the amount and SKU counts are parsed and preserved exactly.

### 2.2 Account Balance API

Documented endpoint: `GET https://api.you.com/v1/billing/account_balance`.

It returns the remaining credit balance, expressed in cents, for the billing entity associated with the API key. The billing entity may be an organization-wide shared pool or an individual account. The response includes a hashed account identifier.

This is an **account balance snapshot**, not a period usage statement, invoice, or per-request charge. A balance delta can be affected by top-ups, grants/credits, other keys, other You.com products, pricing changes, refunds/adjustments and account-level activity. Do not equate a balance delta with TIA Search spend without complete supporting evidence.

### 2.3 Rate Card API

Documented endpoint: `GET https://api.you.com/v1/billing/rate-card`.

It returns stable SKU identifiers, invoice-line labels, USD per-unit list prices, `effective_at` and a published rate-card version/ETag. It is useful for interpreting SKU counts and retaining the applicable public list-price snapshot.

The rate card explicitly excludes custom contract rates, volume discounts and credits. It is therefore a pricing reference, not an invoice or final charge source.

### 2.4 Dashboard evidence

The billing documentation says the dashboard exposes remaining credits and usage history. The public documentation reviewed here does not describe a programmatic historical per-key usage or invoice-download endpoint. Until a documented API or approved provider export is identified, historical billing evidence should be an Owner-authorized dashboard export/provider statement uploaded through an approved internal evidence path—not an invented endpoint.

## 3. Exa — documented evidence sources

### 3.1 Per-request Search response

The current Exa Lite adapter/verifier binds the raw HTTPS request/response evidence and extracts `costDollars.total` alongside the provider `requestId`. This is response-backed evidence for the exact request. It is not a cryptographically signed receipt; TLS, request/response digests and provider request IDs do not prove a provider signature.

Keep the current receipt basis and verification semantics explicit. Do not describe this evidence as a signed invoice.

### 3.2 Team Management — Get API key usage

Official endpoint documented:

```
GET https://admin-api.exa.ai/team-management/api-keys/{id}/usage
```

Documented properties:
- Defaults to the last 30 days; accepts `start_date` and `end_date`.
- A `start_date` older than 180 days returns 400.
- Returns a period, `total_cost_usd`, and `cost_breakdown` with quantities and amounts by price type.
- The Team Management API must be enabled for the team. Authentication uses a dedicated Service API key created in the dashboard's Service keys area; Exa documentation says to contact support to request access.
- The path `id` should be the API key's stable `publicId`. The docs also accept the current secret for backward compatibility.
- **Credential safety:** the response field named `api_key_id` is documented as the API key secret despite its name. Never persist or log that field. Use the stable `id`/public ID for identity and redact the secret-bearing field at ingestion.

This report is a provider API-key / time-period aggregate. It is not a per-request ledger and cannot by itself settle each individual TIA reservation.

### 3.3 Billing dashboard and invoices

Exa's billing documentation states that the dashboard provides credit balances and invoice history. Starter and Developer plans are prepaid-credit arrangements; Enterprise can support postpaid invoice billing. Receipts are emailed for credit purchases and auto-recharges.

The reviewed public documentation does not describe an invoice-download API. Do not infer one. For invoice-grade evidence, use an Owner-authorized invoice or statement export through an approved evidence path unless Exa documents a supported API for the exact account/plan.

## 4. Evidence hierarchy and reconciliation model

Keep the following as separate evidence types:

| Evidence type | Granularity | Meaning | Permitted use |
|---|---|---|---|
| Request usage receipt | One provider invocation / exact request | Response-backed metering, estimate or provider-reported request amount | Settle the request only according to its explicit cost basis and verifier |
| Provider API-key usage report | API key + billing period | Provider-reported aggregate usage and cost breakdown | Compare aggregate totals against local request evidence for the same key/period |
| Account balance snapshot | Billing entity + observation time | Remaining credit balance at a point in time | Balance movement and credit reconciliation only; not a standalone spend statement |
| Invoice / provider statement | Invoice or account billing period | Provider's billed/charged amount, credits, taxes and adjustments as represented by the document | Financial reconciliation at its stated granularity |
| Rate card | SKU + effective interval | Public list price reference | Explain/estimate expected charges; never treat as a bill |

A provider-period report or invoice may be stronger evidence for its own period/account total than request-time estimates. It still does not prove which individual request caused a variance unless the provider supplies request-level linkage or a documented deterministic allocation.

### 4.1 Proposed append-only evidence envelope

A future `ProviderBillingPeriodEvidence` record should bind:
- provider ID/version and service family;
- opaque provider account reference and stable API key public ID (never a secret);
- billing entity/account identifier as supplied, appropriately hashed or redacted;
- period start/end and timezone semantics;
- evidence type (usage report, balance snapshot, invoice/statement, credit purchase, adjustment);
- amount, currency, amount semantics and granularity;
- SKU/price-line breakdown where supplied;
- rate-card ID/ETag and effective price versions where relevant;
- provider report/invoice/reference IDs;
- source retrieval/import timestamp, evidence digest, ingestion actor and verifier/version;
- explicit coverage gaps, missing keys, partial period, credits/refunds/taxes/adjustments and uncertainty.

Do not duplicate request-level cost rows or overwrite their original basis. Corrections, credits, refunds and invoice adjustments are separate linked evidence events.

### 4.2 Reconciliation states

Recommended period-level states:
- `NOT_AVAILABLE`: no provider-period evidence source has been configured.
- `COLLECTED`: a source document/report was obtained and bound to provider/account/period.
- `PARTIAL_COVERAGE`: missing keys, products, dates, line items or adjustments prevent a complete comparison.
- `COMPARABLE`: local evidence and provider report align in account, key, service, currency and period.
- `RECONCILED`: the difference is within an explicitly approved tolerance and all coverage assumptions are documented.
- `VARIANCE`: unexplained difference remains; preserve both evidence sets and open a finance reconciliation item.
- `STALE` / `SUPERSEDED`: a newer statement or adjustment has been linked without deleting the previous evidence.

Never make `RECONCILED` mean that individual request costs are proven when only period totals were compared.

## 5. Provider-specific implementation path

### You.com primary

1. Preserve the current per-request `X-YDC-Usage` estimate and SKU counts as `PROVIDER_ESTIMATE`.
2. Capture the rate-card version and applicable SKU/effective-price references when available; do not apply public list prices as actual charges when the account may have contract pricing or credits.
3. If an approved account credential and billing read permission are later provisioned, collect account-balance snapshots as separate balance evidence. Do not infer period spend from balance deltas alone.
4. For actual billing reconciliation, first identify an approved provider usage-history export or invoice/statement source. The public docs reviewed here do not establish a historical per-key usage API or invoice-download API.
5. Compare at the billing-entity/account and period level. If multiple API keys or other products share the balance, mark the comparison incomplete unless those sources are included.

### Exa fallback

1. Preserve the current per-request `costDollars.total` and `requestId` response evidence under the existing response-backed verifier semantics.
2. If Exa enables Team Management for the exact team and the Owner approves the service-key path, collect per-key period reports using the stable API key public ID and a bounded date range.
3. Redact `api_key_id` from the report response before any logging or durable evidence storage; the docs identify it as the secret itself.
4. Compare per-key period totals with local Exa request receipts for the same key, endpoint/SKU, currency and period. Keep the report as aggregate evidence; do not allocate its total to each reservation.
5. Obtain invoice/credit purchase/adjustment evidence separately from the approved billing statement/dashboard path where required.

## 6. Controls and acceptance tests

- Provider billing collection is read-only and separately permissioned from search invocation.
- No automatic credit purchase, auto-recharge, payment method change, plan upgrade or sales contact.
- Account and key references are opaque; secrets are retrieved lazily from an approved secret store and never logged, returned, or persisted in the billing evidence.
- Period boundaries, timezone, account/key scope, currency, SKU/price version and provider plan are explicit.
- Missing data, unsupported endpoint, API disabled, authentication failure, stale report and partial period remain reason-coded; no guessed totals.
- Duplicate report ingestion is idempotent by provider/account/key/period/evidence digest; changed reports are append-only corrections, not overwrites.
- Aggregate reports cannot settle individual requests unless exact provider-issued request linkage or a separately approved deterministic allocation exists.
- Reconcile provider reports against local receipts using exact scope and denominator; show unmatched local requests, unmatched provider units, credits/refunds and variance.
- The Exa response secret-bearing `api_key_id` field is redacted in positive, negative, exception and audit tests.
- You.com balance snapshots are not classified as invoices or period usage.
- No collection occurs while provider activation/account access remains unapproved.

## 7. Gates and non-actions

This review authorizes no provider account setup, credentials, Team Management enablement, billing API call, dashboard access, invoice retrieval, balance probe, live search, credit consumption, paid usage, auto-recharge, plan upgrade, external communication or production deployment.

The user previously approved You.com and Exa terms and selected You.com primary / Exa Lite fallback. That does not authorize billing-account access, new credentials, provider activation or a paid plan. Any new access or paid/financial commitment remains subject to the Owner gate.

## 8. Official sources reviewed

- You.com Billing & Credits: https://you.com/docs/administration/billing
- You.com Account Balance API: https://you.com/docs/api-reference/billing/get-account-balance
- You.com Rate Card API: https://you.com/docs/api-reference/billing/get-rate-card
- Exa Billing and Rate Limits: https://exa.ai/docs/admin/billing
- Exa Get API Key Usage: https://exa.ai/docs/reference/team-management/get-api-key-usage
- Exa pricing and plan details: https://exa.ai/pricing/

**Disposition:** preserve request-level cost evidence as implemented in PR #2254. Implement provider-period billing evidence only after the exact read-only source, account/key scope, authentication, classification/retention and Owner authorization are established. No aggregate-to-request allocation by inference.
