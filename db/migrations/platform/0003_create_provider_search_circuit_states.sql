-- Durable provider/account/service scoped adaptive circuit breaker.
-- State is shared across workers; this table contains no credentials or provider payloads.
CREATE TABLE provider_search_circuit_states (
    account_ref TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    service_id TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'CLOSED'
        CHECK (state IN ('CLOSED','OPEN','HALF_OPEN')),
    failure_count INTEGER NOT NULL DEFAULT 0 CHECK (failure_count >= 0),
    window_started_at TIMESTAMPTZ,
    open_until TIMESTAMPTZ,
    half_open_lease_until TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (account_ref, provider_id, service_id),
    CHECK (length(btrim(account_ref)) > 0),
    CHECK (length(btrim(provider_id)) > 0),
    CHECK (length(btrim(service_id)) > 0)
);
CREATE INDEX ix_provider_search_circuit_state
    ON provider_search_circuit_states (state, open_until);
