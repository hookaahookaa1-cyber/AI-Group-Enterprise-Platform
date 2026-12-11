-- TIA Model Usage Guard — PostgreSQL migration 0015.
-- Business-scoped LOCAL/FREE invocation quota, reservation lifecycle and audit outbox.
CREATE TABLE tia_model_usage_policies (
    policy_id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    company_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    model_id TEXT NOT NULL,
    window_start TIMESTAMPTZ NOT NULL,
    window_end TIMESTAMPTZ NOT NULL,
    invocation_limit INTEGER NOT NULL CHECK (invocation_limit > 0),
    active BOOLEAN NOT NULL DEFAULT TRUE,
    CHECK (window_start < window_end)
);
CREATE INDEX ix_tia_model_usage_policies_scope
    ON tia_model_usage_policies (business_id, group_id, company_id);

CREATE TABLE tia_model_usage_reservations (
    reservation_id TEXT PRIMARY KEY,
    policy_id TEXT NOT NULL REFERENCES tia_model_usage_policies(policy_id),
    group_id TEXT NOT NULL,
    company_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    model_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    correlation_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('RESERVED','COUNTED','OUTCOME_UNCERTAIN','RELEASED')),
    created_at TIMESTAMPTZ NOT NULL,
    provider_request_id TEXT,
    failure_code TEXT,
    actor_role_id TEXT NOT NULL,
    target_id TEXT NOT NULL,
    contract_version TEXT NOT NULL,
    worker_id TEXT,
    task_attempt_id TEXT,
    UNIQUE (business_id, idempotency_key),
    CHECK ((worker_id IS NULL) = (task_attempt_id IS NULL))
);
CREATE INDEX ix_tia_model_usage_reservations_policy_status
    ON tia_model_usage_reservations (policy_id, status);
CREATE INDEX ix_tia_model_usage_reservations_scope
    ON tia_model_usage_reservations (business_id, reservation_id);

CREATE TABLE tia_model_usage_events (
    event_id TEXT PRIMARY KEY,
    reservation_id TEXT NOT NULL REFERENCES tia_model_usage_reservations(reservation_id),
    event_type TEXT NOT NULL,
    event_time TIMESTAMPTZ NOT NULL,
    details_json JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX ix_tia_model_usage_events_reservation
    ON tia_model_usage_events (reservation_id, event_time, event_id);

CREATE TABLE tia_model_usage_audit_outbox (
    outbox_id TEXT PRIMARY KEY,
    source_event_id TEXT NOT NULL UNIQUE REFERENCES tia_model_usage_events(event_id),
    reservation_id TEXT NOT NULL REFERENCES tia_model_usage_reservations(reservation_id),
    event_type TEXT NOT NULL,
    event_time TIMESTAMPTZ NOT NULL,
    group_id TEXT NOT NULL,
    company_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    model_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    correlation_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    actor_role_id TEXT NOT NULL,
    target_id TEXT NOT NULL,
    contract_version TEXT NOT NULL,
    worker_id TEXT,
    task_attempt_id TEXT,
    lifecycle_status TEXT NOT NULL,
    failure_code TEXT,
    delivery_state TEXT NOT NULL DEFAULT 'PENDING' CHECK (delivery_state IN ('PENDING','DELIVERED')),
    delivered_at TIMESTAMPTZ,
    foundation_event_id TEXT,
    foundation_actor_id TEXT,
    CHECK ((worker_id IS NULL) = (task_attempt_id IS NULL))
);
CREATE INDEX ix_tia_model_usage_outbox_pending
    ON tia_model_usage_audit_outbox (delivery_state, event_time, outbox_id);

CREATE OR REPLACE FUNCTION tia_reject_model_usage_event_mutation()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'model usage lifecycle history is append-only';
END;
$$;
CREATE TRIGGER tia_model_usage_events_no_update
    BEFORE UPDATE OR DELETE ON tia_model_usage_events
    FOR EACH ROW EXECUTE FUNCTION tia_reject_model_usage_event_mutation();
