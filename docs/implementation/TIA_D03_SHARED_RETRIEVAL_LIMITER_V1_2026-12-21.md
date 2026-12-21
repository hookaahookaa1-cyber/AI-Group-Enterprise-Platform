# TIA D03 Shared Retrieval Limiter v1

## Decision

The per-process semaphore and rolling request deque are not an acceptable control for a multi-worker deployment. Automated website retrieval now requires an injected shared reservation limiter whenever the fetcher is enabled.

The PostgreSQL implementation is `PostgreSQLSharedRetrievalReservationLimiter`. It uses a caller-supplied connection factory and short, independent transactions. Each operation serializes on a transaction-scoped advisory lock derived from the D03 source ID, checks the rolling 60-second request window and active reservation count, and creates or releases a bounded reservation.

## Boundaries

- D03 remains the authority for approved source metadata, retrieval grants, source version, permitted purpose, scope, and grant expiry.
- TIA's PostgreSQL limiter only enforces shared transport rate and concurrency budgets. It does not grant permission, activate a source, or replace the D03 authorization evaluator.
- The limiter uses database time, so workers do not rely on local clock agreement.
- A request reservation counts toward the rate window even after its concurrency lease is released.
- Reservations have a bounded lease; abandoned reservations expire automatically. The lease is longer than the v1 transport timeout.
- A failed or unavailable limiter denies the fetch. There is no process-local fallback in the automated path.
- The in-memory limiter is explicitly for deterministic unit tests only.

## Schema and activation

The `tia.website-retrieval-runtime` migration is intentionally isolated from the accepted TIA business migration plan and from Agent Runtime migrations. It must be explicitly applied and verified by the deployment owner before a runtime can use the PostgreSQL limiter.

The migration enables RLS on the internal reservation table and defines no user-facing policy. Runtime-role access therefore remains a separate DB2-L/security acceptance item; this change does not grant broad table access or bypass RLS.

The PostgreSQL TIA composition accepts an explicitly supplied PostgreSQL shared limiter, a global automated-retrieval enablement flag, and a source-ID allowlist. Defaults remain disabled and empty. Enabling this path is not part of this change and still requires source-specific approval, independent security review, and an explicit activation decision.

## Validation

- Unit tests cover mandatory shared-limiter injection, rolling rate windows, and one-at-a-time concurrency.
- PostgreSQL integration tests use independent connections to prove cross-connection serialization and shared rate accounting.
- Tests use synthetic source IDs and no live external HTTP.
- The isolated runtime migration is not added to the TIA business migration plan; no production schema is applied by this change.

## Known limits

- This is a PostgreSQL shared transport limiter, not atomic with D03's current SQLite research repository. D03 remains the source-policy authority and is read through its application service. The cross-domain boundary remains explicit.
- Runtime-role RLS access and production composition remain gated. No source is activated.
- This does not change W0, W1, DB2-L, TIA Production, or Full PostgreSQL Agent Runtime status.
