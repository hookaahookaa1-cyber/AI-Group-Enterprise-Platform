# TIA Provider Account Rate-Limit Runtime Integration — 2026-12-28

## Decision and scope

This change connects the PostgreSQL provider-account minute/day limiter to the actual Group governed search invocation used by TIA Research Desk. It does not provision provider accounts, invent provider limits, enable adapters, or make outbound requests.

The account limiter is separate from the existing Business-scoped provider usage guard:
- Business usage guard: units, reserved/actual cost, paid-use approval and settlement.
- Provider account limiter: aggregate request count across Businesses and worker connections for one opaque provider-account reference, provider ID and service ID.

## Runtime behavior

- PostgreSQL TIA search composition accepts an opaque `provider_account_ref` for each provider runtime.
- Composition verifies that the corresponding account/provider/service minute/day limit row already exists.
- An enabled and ready provider cannot be composed through the PostgreSQL runtime without this account-wide reference.
- After the Business usage reservation is recorded but before adapter I/O, the governed executor reserves one account request and marks it `INVOKED` off the async event loop. If the account quota is definitively exhausted, the executor releases the Business usage reservation and proves the provider adapter was never entered.
- A deterministic reservation identity is derived from the exact invocation attempt; the account reference is metadata only and is never a credential.
- A definitive minute/day exhaustion is represented by `ProviderAccountRateLimitExceeded`, wrapped as `ProviderInvocationNotStarted` after the Business reservation is released. The failover router recognizes this exact cause and may invoke the separately governed fallback.
- Missing configuration, administrative disablement, accounting errors, authorization failures, and ambiguous provider outcomes do not become quota failover signals.
- Invoked/uncertain attempts are never refunded. The limiter's counters are shared through PostgreSQL row locking across Businesses and connections.

## Deployment configuration

Deployment must provision one row per provider account, provider ID and service ID in `provider_account_rate_limits`, with actual contract/billing limits and the opaque account reference. Primary and fallback may have different account references and limits. No default numeric limits are inferred from public documentation.

No schema migration is run by TIA composition. The deployment remains responsible for applying the existing provider-account rate-limit migration before composing an enabled provider.

## Boundaries

- The account limiter is not a provider balance/credit polling API; no live balance is assumed.
- Provider-specific free credits and final invoices remain distinct from minute/day request quotas.
- You.com usage cost remains `PROVIDER_ESTIMATE` where applicable; account-rate reservations do not turn an estimate into an invoice.
- Fallback remains limited to definitive, safe pre-invocation quota exhaustion or existing explicit rate/credit exhaustion signals.
- Exact provider disclosure, PUBLIC classification, provider registration/readiness, Business usage policy, Owner cost approval and receipt verification remain independent gates.
- No credentials, provider activation, external request, free-credit consumption, paid billing, auto-recharge, target-site retrieval, model transfer, supplier communication or production deployment is performed by this change.

## Verification added

- Governed runtime test proves the account-rate guard executes before the adapter call.
- Failover test proves only the typed account-quota exhaustion cause permits fallback.
- PostgreSQL composition test proves an enabled provider cannot be composed without an account-wide rate-limit reference.
- Existing PostgreSQL limiter conformance continues to cover cross-Business/connection sharing, fixed UTC minute/day windows, idempotency, release semantics and concurrency.
