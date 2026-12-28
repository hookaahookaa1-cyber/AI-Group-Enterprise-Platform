# TIA Dual-Provider Research Desk Runtime Integration — 2026-12-28

## Decision and implementation

PR #2243 merged as `f4b49a0b74a8e5307f5880e5fc25c7734960ae5c` from exact tested head `5d4fda8826a14bbeb0448c17a3ed0dd334f99603`.

Owner-approved default provider order:
- Primary: You.com Web Search API.
- Fallback: Exa Search Lite.
- The order is reversible by swapping the provider runtime/identity configuration; no code rewrite is required.
- Owner accepted both providers' published terms for bounded PUBLIC-only search. This acceptance is not a blanket approval to disclose confidential or mixed commercial request data, to use target-site retrieval, to transfer data to models, or to contact suppliers.

The merged code connects the Group `GovernedSearchFailoverRouter` to TIA's authenticated Research Desk execution path. TIA accepts two distinct Group `GovernedResearchSearchRuntime` instances. Each runtime has its own provider registration, service identity, usage profile, quota/budget guard, classification/disclosure resolver, provider receipt verifier and usage audit path. PostgreSQL composition can construct both runtimes over the exact same caller-managed connection and exposes both usage guards.

## Execution behavior

- Primary executes first.
- Fallback may run only after definitive quota/budget exhaustion before primary invocation, or definitive provider rate-limit (HTTP 429) / credits-exhausted (HTTP 402) response.
- Authentication/scope errors, PUBLIC classification failure, missing/invalid/expired/revoked disclosure approval, paid-usage denial, accounting failure and ambiguous provider outcomes do not trigger fallback.
- Fallback reruns the complete exact approved SearchRequest. This avoids changing the disclosed payload, but can repeat already-successful queries and incur additional provider usage. Query-subset retries need a newly approved exact payload and are not implemented.
- TIA returns provider-attributed executions and a consolidated deduplicated lead summary. Provider-specific coverage, usage status and provenance remain available; fallback results are not represented as verified supplier evidence.
- Each provider gets a distinct Foundation disclosure approval case bound to the same exact request/version/plan/payload digest and that provider's exact ID/version/service. Preparation performs no provider call or usage reservation.

## Governance and activation limits

The Foundation authorization resolver still requires a current exact provider-bound disclosure case, integrity-verified evidence, a distinct independent reviewer, and final Owner approval. Owner acceptance of the providers' terms does not itself approve a concrete outbound query payload. The current project governance has no qualified independent reviewer identity configured; therefore newly prepared cases remain pending and the runtime fails closed. No synthetic test reviewer is a production approval.

Both provider adapters remain disabled by default. This merge does not create provider accounts, credentials, enabled registrations, owner-approved usage policies, or any external provider call. No free credits were consumed, no paid usage or auto-recharge was initiated, no target pages were fetched, no model transfer or supplier communication occurred, and no deployment was performed.

Research Lead persistence remains a separate open data-classification/retention/freshness decision. Search results continue as lead-only observations and are not persisted as counterparties, verified source evidence, current stock, or supplier offers.

## Exact-head acceptance evidence

All listed checks passed on `5d4fda8826a14bbeb0448c17a3ed0dd334f99603`:

- Final Enterprise Batch #52321496709 — 1,082 passed, 16 skipped, zero failures/errors.
- TIA Operational Acceptance #52321496812 — 375 passed, 14 skipped.
- TIA Async Provider Usage #52321496769 — 53 passed.
- TIA PostgreSQL Persistence Conformance #52321496766 — success.
- TIA D03 Research Integration #52321496772 — success.
- TIA DB2-L AST Census #52321496779 — success.
- W1 D05 AST Audit Producer Census #52321496718 — success.
- Project Activity Ledger #52321496899 — success.

The PostgreSQL/D03 suites retain their documented skips for tests requiring external disposable PostgreSQL/DSN fixtures; passing CI does not establish provider activation or production deployment.
