-- TIA Agent Task Store — PostgreSQL migration 0013.
-- Task state is mutable; attempt events are append-only and TIA-owned.
CREATE TABLE tia_agent_tasks (
    task_id TEXT PRIMARY KEY,
    business_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    task_json JSONB NOT NULL,
    task_digest TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN (
        'PENDING','IN_PROGRESS','SUCCEEDED','FAILED','NEEDS_REVIEW','BLOCKED','DEAD_LETTER'
    )),
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    max_attempts INTEGER NOT NULL CHECK (max_attempts BETWEEN 1 AND 10),
    available_at TIMESTAMPTZ NOT NULL,
    claim_token TEXT NULL,
    lease_expires_at TIMESTAMPTZ NULL,
    fencing_generation BIGINT NOT NULL DEFAULT 0 CHECK (fencing_generation >= 0),
    selected_worker_id TEXT NULL,
    last_attempt_id TEXT NULL,
    result_json JSONB NULL,
    last_error TEXT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    UNIQUE (business_id, idempotency_key)
);
CREATE INDEX ix_tia_agent_tasks_ready
    ON tia_agent_tasks (state, available_at, created_at, task_id);
CREATE INDEX ix_tia_agent_tasks_lease
    ON tia_agent_tasks (state, lease_expires_at);
CREATE TABLE tia_agent_task_attempt_events (
    event_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL REFERENCES tia_agent_tasks(task_id),
    attempt_id TEXT NULL,
    attempt_number INTEGER NOT NULL CHECK (attempt_number >= 0),
    worker_id TEXT NULL,
    fencing_generation BIGINT NOT NULL CHECK (fencing_generation >= 0),
    event_type TEXT NOT NULL,
    occurred_at TIMESTAMPTZ NOT NULL,
    error_code TEXT NULL,
    lease_expires_at TIMESTAMPTZ NULL
);
CREATE INDEX ix_tia_agent_attempt_events_task
    ON tia_agent_task_attempt_events (task_id, occurred_at, event_id);
CREATE INDEX ix_tia_agent_attempt_events_attempt
    ON tia_agent_task_attempt_events (attempt_id, occurred_at, event_id);
CREATE OR REPLACE FUNCTION tia_reject_agent_attempt_event_mutation()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'task attempt history is append-only';
END;
$$;
CREATE TRIGGER tia_agent_attempt_events_no_update
    BEFORE UPDATE OR DELETE ON tia_agent_task_attempt_events
    FOR EACH ROW EXECUTE FUNCTION tia_reject_agent_attempt_event_mutation();
