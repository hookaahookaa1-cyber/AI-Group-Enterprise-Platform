# You.com usage estimate and authoritative billing reconciliation boundary

**Date:** 2026-12-28  
**Status:** Engineering finding and implementation proposal; no provider billing API, account access, credentials, or live reconciliation is configured.  
**Scope:** You.com Web Search API as the selected default Primary; Exa Search Lite remains the reversible fallback.

## Executive finding

The You.com adapter correctly labels `X-YDC-Usage.estimated_cost_usd` as `PROVIDER_ESTIMATE` in its typed `ProviderUsageReceipt`. That distinction is not preserved end-to-end by the current usage ledger:

1. `YouSearchUsageEvidenceVerifier` returns `actual_cost=estimated_cost` and `cost_basis=PROVIDER_ESTIMATE`.
2. `GovernedResearchSearchRuntime` passes the typed receipt to `GovernedProviderExecutor`.
3. The executor calls `usage_guard.settle(actual_units=receipt.units, actual_cost=receipt.actual_cost)`; the guard interface and PostgreSQL/SQLite reservation records store the amount as `actual_cost`, but do not store `cost_basis`.
4. The provider-usage outbox and Foundation event preserve amounts and a digest over receipt facts, but the current outbox columns and digest preimage do not include the cost basis.
5. Consequently, after persistence/audit projection, consumers cannot distinguish a provider-reported final amount from a provider estimate using the usage ledger alone. The You.com adapter's in-memory typed receipt is not enough to preserve this distinction across restart or downstream reporting.

This is a semantic/accounting provenance gap, not evidence that You.com has overcharged or that a final invoice amount is known.

## Current You.com evidence semantics

- One Web Search request is made per query cell.
- `X-YDC-Usage` supplies billed SKU counts and `estimated_cost_usd`; the latter is an estimate and must remain labelled `PROVIDER_ESTIMATE`.
- The verifier derives a synthetic batch correlation value (`you-batch:<digest>`) from per-query `search_uuid` values or the local attempt ID. It is not a provider-issued invoice ID or necessarily a single provider request ID.
- HTTPS/TLS and locally computed digests establish transport and byte binding; they do not establish cryptographic provider-origin authenticity.
- No authoritative You.com account balance, billing statement, invoice export or authenticated usage-history source is currently integrated or verified in this repository.
- Do not infer that the estimate equals final invoice cost, cash debit, remaining credits, taxes, adjustments or a settled amount.

## Required accounting model

Keep separate immutable facts rather than overwriting the estimate:

| Fact | Meaning | Permitted source |
|---|---|---|
| Reserved amount | Conservative pre-call budget reservation | Approved Group usage policy |
| Provider estimate | Per-request estimate from `X-YDC-Usage` | You.com response, basis `PROVIDER_ESTIMATE` |
| Provider-reported usage | Usage amount from an authoritative provider usage record, if offered | Authenticated provider usage source with documented semantics |
| Invoice/billing amount | Amount invoiced or charged for the billing period | Authoritative account invoice/statement/export |
| Reconciled allocation | Amount allocated to this reservation from an aggregate provider record | Explicit deterministic allocation policy; otherwise unresolved |

Every amount must retain currency, unit/SKU, provider account scope, service, source reference, observed/occurred timestamps, cost basis, evidence digest, verification status and reconciliation status. Do not use the generic field name `actual_cost` for an estimate in user-facing or accounting reports.

## Reconciliation rules

1. Preserve each request-time estimate immutably and link it to the exact reservation, attempt, request digest, provider/service and query frontier.
2. Treat later provider usage/billing records as separate evidence events. Never replace the original estimate or settlement record.
3. Verify provider account scope, billing period, currency, SKU/pricing plan, request/usage identity where available, duplicate status, corrections, credits and adjustments.
4. Allocate aggregate monthly invoices to individual requests only when provider data supports a deterministic, auditable allocation. Otherwise reconcile at account/period level and keep per-request final cost UNKNOWN.
5. Represent estimate-to-authoritative variance explicitly: amount, currency, direction, period, allocation method, evidence refs and reason. No FX conversion, tax inference or proration without source data and an approved rule.
6. Missing, stale, contradictory or unauthenticated billing evidence remains `EVIDENCE_PENDING` / `RECONCILIATION_REQUIRED`; it is never converted to zero cost.
7. Provider credit balance is a separate account snapshot, not a substitute for invoice usage or a request receipt. Balance polling must be added only if a documented provider endpoint, authentication method, permitted use and Owner-authorized account access are available.
8. Never trigger a paid-plan upgrade, top-up, auto-recharge or payment action as part of reconciliation.

## Implementation sequence

### A. Preserve cost basis in the current ledger (next code slice)

- Extend the typed usage settlement/outbox contract to carry `cost_basis` without changing its meaning.
- Persist the basis in PostgreSQL and SQLite reference ledgers and outbox rows; include it in the immutable receipt-evidence digest and Foundation audit projection.
- Keep backward compatibility for existing non-You.com receipts by using the typed receipt default `PROVIDER_REPORTED`; migrations must assign an explicit legacy/unknown interpretation rather than silently relabel historic amounts.
- Expose basis in internal usage snapshots and reconciliation views. Estimates remain estimates.
- Test provider-reported vs provider-estimate vs fixed-rate estimate vs zero-cost; restart/read-back; replay; audit digest; PostgreSQL/SQLite parity; overrun path; and ensure no estimate is presented as invoice-final.

### B. Add authoritative billing reconciliation only after source qualification

- First verify whether You.com provides an authenticated usage-history, account balance or invoice/export interface and document exact fields, granularity, retention, authentication, rate limits and terms.
- If only aggregate invoices exist, use period-level reconciliation and leave request-level final amounts unknown unless a supported allocation method exists.
- Add append-only provider billing evidence and variance records with idempotent ingestion, duplicate/conflict handling, correction lineage, account/period scope and audit.
- Keep credentials in deployment secret injection; no credentials or billing endpoints in source control.

### C. Live acceptance is a separate gate

- Requires a real provider account, injected credentials, exact account/service quota configuration, current Foundation disclosure for the exact PUBLIC query payload, verified account-level billing source, approved cost ceiling and bounded smoke-test runbook.
- A successful deterministic test suite does not establish live account balance, invoice accuracy or provider authenticity.

## Explicit non-actions

This review does not create a You.com account, retrieve balances/invoices, add credentials, enable either adapter, call an external API, consume credits, authorize paid usage, change billing, enable auto-recharge, deploy production, or contact suppliers.

## Acceptance criteria

- An estimate cannot be read as provider-reported final cost after database persistence, API projection, audit relay, restart or export.
- Cost basis is immutable and included in the receipt evidence digest and audit lineage.
- Authoritative provider billing evidence remains distinct from request-time estimates.
- Duplicate, corrected, late, conflicting and aggregate billing records are handled without overwriting prior evidence or inventing per-request allocations.
- No live billing integration is enabled until its exact source and trust profile are documented and Owner-authorized.


## 2026-12-28 — Implementation and current provider billing source addendum

### Cost-basis implementation closure — PR #2254

The implementation sequence in §Implementation A is now complete. PR #2254 merged at `8870bc7aca7fb9c224df2984aa93d771de238db3` from exact tested head `63ec849c1fd3f095208839a6d34d118a4b91f88a`.

- `ProviderUsageReceipt.cost_basis` now flows through governed settlement into SQLite/PostgreSQL reservation rows, provider-usage outbox and Foundation audit v3 projection/digest.
- PostgreSQL migration `0004_add_provider_usage_cost_basis.sql` and SQLite additive initialization migration were added. Legacy rows remain NULL/UNKNOWN; historical amounts are not relabelled.
- You.com `X-YDC-Usage.estimated_cost_usd` is preserved as `PROVIDER_ESTIMATE`. Exa response `costDollars.total` remains response-backed `PROVIDER_REPORTED` evidence under its current verifier, not a cryptographically signed invoice.
- Exact-head acceptance passed 13/13 checks, including dedicated PostgreSQL conformance and Enterprise Batch.

### Updated public billing-source review

Official provider documentation reviewed on 28 December 2026 identifies these additional read-only evidence sources:

- You.com `GET /v1/billing/account_balance` returns a remaining-credit snapshot for the billing entity associated with the API key, expressed in cents. It is not a usage statement or invoice and may represent an organization-wide shared pool.
- You.com `GET /v1/billing/rate-card` returns SKU, invoice-line label, list price and effective date. The documented rate card excludes custom contract rates, volume discounts and credits. The billing dashboard exposes usage history; the reviewed public docs do not describe a historical per-key usage or invoice-download API.
- Exa Team Management `GET /team-management/api-keys/{publicId}/usage` returns API-key period totals and cost breakdown. The feature must be enabled for the team and uses a dedicated service key; lookback is limited to 180 days. The response field `api_key_id` is documented as the API-key secret despite its name and MUST be redacted; use stable public ID.

Detailed evidence model and provider-specific controls are in `docs/implementation/TIA_SEARCH_PROVIDER_BILLING_RECONCILIATION_EVIDENCE_REVIEW_2026-12-28.md`.

The remaining sequence is §Implementation B: qualify and authorize an exact provider billing evidence source, then add a separate append-only provider-period evidence/reconciliation flow. Keep balance snapshots, period reports, rate cards and invoices distinct from request receipts. Do not allocate aggregate costs to individual requests or overwrite the immutable request-time estimate.

No billing API call, account access, credentials, provider activation, balance probe, Team Management enablement, credit consumption, paid usage, auto-recharge or deployment occurred.
