-- Provider-account-scoped shared request-rate limits.
-- account_ref is an opaque deployment reference, never a credential or secret.
CREATE TABLE provider_account_rate_limits (
    account_ref TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    service_id TEXT NOT NULL,
    requests_per_minute INTEGER NOT NULL CHECK (requests_per_minute > 0),
    requests_per_day INTEGER NOT NULL CHECK (requests_per_day > 0),
    active BOOLEAN NOT NULL DEFAULT TRUE,
    minute_window_start TIMESTAMPTZ,
    minute_count INTEGER NOT NULL DEFAULT 0 CHECK (minute_count >= 0),
    day_window_start TIMESTAMPTZ,
    day_count INTEGER NOT NULL DEFAULT 0 CHECK (day_count >= 0),
    PRIMARY KEY (account_ref, provider_id, service_id),
    CHECK (length(btrim(account_ref)) > 0),
    CHECK (length(btrim(provider_id)) > 0),
    CHECK (length(btrim(service_id)) > 0)
);

CREATE TABLE provider_account_rate_reservations (
    reservation_id TEXT PRIMARY KEY,
    account_ref TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    service_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    minute_window_start TIMESTAMPTZ NOT NULL,
    day_window_start TIMESTAMPTZ NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('RESERVED','INVOKED','RELEASED')),
    created_at TIMESTAMPTZ NOT NULL,
    UNIQUE (account_ref, provider_id, service_id, idempotency_key),
    FOREIGN KEY (account_ref, provider_id, service_id)
        REFERENCES provider_account_rate_limits(account_ref, provider_id, service_id)
);
CREATE INDEX ix_provider_account_rate_reservations_scope
    ON provider_account_rate_reservations
       (account_ref, provider_id, service_id, created_at);
