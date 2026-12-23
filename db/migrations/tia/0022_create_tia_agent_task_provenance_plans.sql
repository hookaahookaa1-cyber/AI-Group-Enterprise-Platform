-- TIA Agent Task Provenance Plan — PostgreSQL migration 0022.
-- TIA owns only task-to-source/evidence references; D03 remains the canonical
-- owner of ResearchSource, ResearchEvidence and the underlying document bytes.
CREATE TABLE tia_agent_task_provenance_plans (
    task_id TEXT PRIMARY KEY REFERENCES tia_agent_tasks(task_id),
    plan_ref TEXT NOT NULL UNIQUE,
    planner_id TEXT NOT NULL,
    request_id TEXT NOT NULL,
    role_id TEXT NOT NULL,
    input_contract TEXT NOT NULL,
    group_id TEXT NOT NULL,
    company_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    payload_sha256 TEXT NOT NULL CHECK (
        length(payload_sha256) = 64
        AND payload_sha256 ~ '^[0-9a-f]{64}$'
    ),
    plan_json JSONB NOT NULL,
    issued_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    CHECK (expires_at > issued_at)
);
CREATE INDEX ix_tia_agent_task_provenance_expiry
    ON tia_agent_task_provenance_plans (expires_at, task_id);

CREATE OR REPLACE FUNCTION tia_reject_task_provenance_plan_mutation()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'task provenance plans are immutable';
END;
$$;
CREATE TRIGGER tia_agent_task_provenance_plans_no_update
    BEFORE UPDATE OR DELETE ON tia_agent_task_provenance_plans
    FOR EACH ROW EXECUTE FUNCTION tia_reject_task_provenance_plan_mutation();
