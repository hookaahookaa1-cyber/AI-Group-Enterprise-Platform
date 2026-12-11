-- TIA Agent/Runtime tool invocation idempotency ledger — PostgreSQL migration 0012.
-- This stores TIA invocation state only; it does not duplicate Foundation audit records.
CREATE TABLE tia_tool_invocations (
    task_id TEXT NOT NULL,
    tool_ref TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    group_id TEXT NOT NULL,
    company_id TEXT NULL,
    business_id TEXT NULL,
    payload_digest TEXT NOT NULL,
    status TEXT NOT NULL CHECK (
        status IN ('started', 'completed', 'outcome_unknown', 'not_executed_before_provider')
    ),
    result_json JSONB NULL,
    PRIMARY KEY (task_id, tool_ref, idempotency_key),
    CHECK (
        (status = 'completed' AND result_json IS NOT NULL)
        OR (status <> 'completed' AND result_json IS NULL)
    )
);
CREATE INDEX ix_tia_tool_invocations_scope_status
    ON tia_tool_invocations (business_id, status, task_id);
