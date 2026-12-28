-- Provider-account-wide shared request limits. Limits are explicit deployment data.
CREATE TABLE provider_account_rate_limits (
    account_ref TEXT PRIMARY KEY,
    provider_id TEXT NOT NULL,
    service_id TEXT NOT NULL,
    requests_per_minute INTEGER NOT NULL CHECK (requests_per_minute > 0),
    requests_per_day INTEGER NOT NULL CHECK (requests_per_day > 0),
    active BOOLEAN NOT NULL DEFAULT TRUE,
    CHECK (requests_per_minute <= requests_per_day)
);

CREATE TABLE provider_account_rate_limit_windows (
    account_ref TEXT NOT NULL REFERENCES provider_account_rate_limits(account_ref),
    window_kind TEXT NOT NULL CHECK (window_kind IN ('minute','day')),
    window_start TIMESTAMPTZ NOT NULL,
    request_count INTEGER NOT NULL CHECK (request_count > 0),
    PRIMARY KEY (account_ref,window_kind,window_start)
);

CREATE TABLE provider_account_rate_limit_attempts (
    account_ref TEXT NOT NULL REFERENCES provider_account_rate_limits(account_ref),
    idempotency_key TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    service_id TEXT NOT NULL,
    units INTEGER NOT NULL CHECK (units > 0),
    occurred_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (account_ref,idempotency_key)
);
CREATE INDEX ix_provider_account_rate_limit_attempts_time
    ON provider_account_rate_limit_attempts (account_ref,occurred_at);
