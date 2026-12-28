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

The Foundation authorization resolver requires a current exact provider-bound disclosure case, integrity-verified evidence and final authenticated Owner approval. Under DEC-AUTH-005 no separate independent human reviewer is required; the Owner decision binds the exact request, payload digest, provider/version/service, source lineage and expiry. Owner acceptance of the providers' terms does not itself approve a concrete outbound query payload.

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


## 2026-12-28 — Health-aware Primary/Fallback failover (PR #2245)

PR #2245 is MERGED at `39c0abf37f875f42222afad4276f5294cee993f0` from exact tested head `b4ed8b113213ea9ee00f2687078c84dcd70efb74`. It adds a typed `SearchProviderTemporarilyUnavailable` registry outcome when a provider is enabled, ready and contract-conformant but its known health is `degraded` or `unhealthy`. The existing governed router now switches to the configured fallback on this definitive pre-invocation signal. Unknown health remains fail-closed; disabled, unready, non-conformant, authorization/disclosure/classification denial, accounting failure, paid-use denial and ambiguous post-invocation outcomes do not authorize fallback. This avoids retrying a request that may already have been billed.

This is health-state-aware routing based on the registry's known health value; it does not add a live active-probing/health-monitor service. Quota/budget exhaustion and definitive provider 429/402 handling remain as previously implemented. Provider order remains configurable (You.com Primary / Exa Fallback by default; reversible).

Exact-head checks all succeeded on `b4ed8b113213ea9ee00f2687078c84dcd70efb74`: Final Enterprise Batch #52361839222 (1,079 passed, 16 skipped, zero failures/errors); TIA PostgreSQL Persistence Conformance #52361839282; TIA D03 Research Integration #52361839218; TIA D03 Evidence Capture #52361839439; TIA Trade Discovery Evidence Chain #52361839169; TIA Async Provider Usage #52361839314; TIA DB2-L AST Census #52361839188; W1 D05 AST Census #52361839217; Project Activity Ledger #52361839171. All nine checks succeeded. The cleanup after the first green run removed a duplicate test/import; all nine checks were rerun and passed on the final exact head.

No provider credentials were added, no provider was activated, no live request or health probe was sent, no credits were consumed, no paid billing or auto-recharge was initiated, and no production deployment occurred. Each exact outbound payload still requires its own current Foundation authorization and final Owner approval; acceptance of provider terms is not a blanket payload authorization. Research Lead persistence remains blocked on its separate classification/retention/freshness decision.


## 2026-12-28 — PR #2246: TIA application-level dual-provider failover acceptance

- PR #2246 merged by squash at `c7211529730bc72584ebe8eb8c86827e24412ed3` from exact tested head `5a0ed77516c5d0ccd451f2112851502cf533e34a`.
- Added an application-level Research Desk acceptance test for a definitive primary HTTP 429/rate-limit response. It proves that the primary governed runtime is invoked once, the separately governed fallback runtime is invoked once, both provider-attributed executions remain available, the primary failure is preserved, the fallback lead is attributed to Exa, and the result remains LEAD_ONLY.
- Exact-head CI checks all succeeded: Final Enterprise Batch #52363677800; TIA D03 Research Integration Contract Tests #52363677672; TIA DB2-L AST Census #52363677811; Project Activity Ledger #52363677690.
- This is test-only; no runtime behavior changed. It verifies the TIA application boundary but does not establish a live provider request, external health probe, account-wide shared rate limit, provider balance polling, or production activation.
- Both adapters remain disabled by default. No credentials, external calls, free-credit use, paid billing, auto-recharge, target retrieval, model transfer, supplier communication or deployment occurred.

## Remaining account-level quota and health work

- Current You.com/Exa adapter QPS controls are local to each adapter instance; they do not coordinate one provider account across multiple TIA worker processes/replicas.
- Current provider usage reservations enforce configured Business-scoped unit/spend policies. They do not automatically aggregate consumption across multiple Businesses sharing one provider account.
- Provider balance/free-credit exhaustion is discovered from definitive provider responses (e.g. HTTP 402) unless a separately documented account/balance API is integrated. No such live balance poller is currently configured.
- Next implementation slice: a provider-account-scoped shared limiter/quota ledger (opaque account reference, not credential), atomically reserved across workers, with separate minute/day windows and conservative handling of unknown invocation outcomes. The configured limits must come from the actual account/provider contract and must not be invented. A live balance poller remains separate and must not be added unless provider API terms and Owner-approved account credentials permit it.


## 2026-12-28 — PR #2247: shared provider-account rate limiter primitive

PR #2247 merged at `a10625713ebe048cc9abc2a250141bfc3acfd982` from exact tested head `7dab9fca3e7d8ad297d5eae52571bdb4a36b9f6c`.

- Added `PostgreSQLProviderAccountRateLimiter` and platform migration `0002_create_provider_account_rate_limits.sql`.
- Scope is opaque provider account reference + provider ID + service ID, shared across Business contexts and worker processes using the same PostgreSQL database.
- Configured fixed UTC minute and day request windows are atomically reserved under a PostgreSQL row lock. Limits must be explicitly supplied from the actual provider/account contract; no provider quotas are hard-coded or inferred.
- Attempt lifecycle is RESERVED → INVOKED or RELEASED. Only a proven pre-invocation RESERVED attempt can release capacity. Invoked/uncertain attempts are never refunded. Missing/disabled configuration fails closed.
- Disposable PostgreSQL tests cover cross-Business sharing, concurrent connections, minute/day rollover, idempotency, disabled/missing configuration, and pre-invocation release semantics.
- Exact-head CI all succeeded: TIA PostgreSQL Persistence Conformance #52368828548; Final Enterprise Batch Acceptance #52368828885; TIA DB2-L AST Census #52368828481; W1 D05 AST Census #52368829067; Project Activity Ledger #52368828780.

IMPORTANT SCOPE LIMIT: This PR delivers the durable shared limiter primitive and tests only. It is NOT yet injected into `GovernedResearchSearchRuntime`, the primary/fallback router, or TIA PostgreSQL search composition. Therefore account-wide RPM/day enforcement is not active on search invocations yet. Do not represent this as live quota protection until the runtime integration batch and its end-to-end tests merge. The provider adapters remain disabled by default; no credentials, provider activation, external calls, balance polling, credit consumption, paid billing, auto-recharge or production deployment occurred.

Next implementation batch: inject the same connection-bound account limiter into both primary and fallback provider runtimes; reserve before any provider invocation; mark INVOKED immediately before network I/O; release only if execution is proven not to have started; route an account-limit denial to the alternate provider only if that alternate has its own valid account reservation and authorization. Add TIA API/application acceptance for minute/day exhaustion, concurrent Business requests and ambiguous post-invocation outcomes. Keep balance/credit polling separate until a documented provider account API and Owner-authorized credentials are available.
