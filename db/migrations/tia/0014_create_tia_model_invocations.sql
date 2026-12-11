-- TIA Model Invocation Ledger — PostgreSQL migration 0014.
-- Each provider attempt has a durable lifecycle; potentially executed attempts
-- remain reconciliation-required and cannot be silently retried.
CREATE TABLE tia_model_invocations (
    attempt_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    task_idempotency_key TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    model_id TEXT NOT NULL,
    contract_version TEXT NOT NULL,
    target_id TEXT NOT NULL,
    correlation_id TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN (
        'created',
        'execution_started',
        'failed_before_execution',
        'completed',
        'outcome_uncertain',
        'cancelled_not_executed'
    )),
    provider_request_id TEXT,
    failure_code TEXT,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX ix_tia_model_invocations_task
    ON tia_model_invocations (task_id, task_idempotency_key, created_at, attempt_id);

CREATE TABLE tia_model_invocation_events (
    event_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    attempt_id TEXT NOT NULL REFERENCES tia_model_invocations(attempt_id),
    event_type TEXT NOT NULL,
    event_time TIMESTAMPTZ NOT NULL,
    details_json JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX ix_tia_model_invocation_events_attempt
    ON tia_model_invocation_events (attempt_id, event_id);

CREATE OR REPLACE FUNCTION tia_reject_model_invocation_event_mutation()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'model invocation history is append-only';
END;
$$;
CREATE TRIGGER tia_model_invocation_events_no_update
    BEFORE UPDATE OR DELETE ON tia_model_invocation_events
    FOR EACH ROW EXECUTE FUNCTION tia_reject_model_invocation_event_mutation();
