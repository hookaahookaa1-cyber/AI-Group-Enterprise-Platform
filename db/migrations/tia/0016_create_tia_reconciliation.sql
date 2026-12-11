-- TIA PostgreSQL provider reconciliation and usage-overrun state — migration 0016.
-- These case stores share the TIA source transaction with tool invocation and Group provider usage.
-- Add the explicit terminal states used by governed reconciliation; preserve prior states.
ALTER TABLE tia_tool_invocations
    DROP CONSTRAINT IF EXISTS tia_tool_invocations_status_check;
ALTER TABLE tia_tool_invocations
    ADD CONSTRAINT tia_tool_invocations_status_check
    CHECK (status IN (
        'started','completed','outcome_unknown','not_executed_before_provider',
        'not_executed','reconciled_result'
    ));

CREATE TABLE tia_reconciliation_cases (
    case_id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    company_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    executor_role_id TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    provider_contract_version TEXT NOT NULL,
    service_id TEXT NOT NULL,
    tool_id TEXT NOT NULL,
    tool_contract_ref TEXT NOT NULL,
    invocation_idempotency_key TEXT NOT NULL,
    usage_reservation_id TEXT NOT NULL UNIQUE,
    usage_policy_id TEXT NOT NULL,
    payload_digest TEXT NOT NULL,
    reserved_units INTEGER NOT NULL CHECK (reserved_units > 0),
    reserved_cost NUMERIC NOT NULL CHECK (reserved_cost >= 0),
    currency CHAR(3) NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('OPEN','RESOLVED_SETTLED','RESOLVED_NOT_EXECUTED')),
    resolution_action TEXT,
    evidence_digest TEXT,
    resolved_by TEXT,
    resolved_at TIMESTAMPTZ,
    UNIQUE (task_id,tool_contract_ref,invocation_idempotency_key),
    CHECK (
        (status='OPEN' AND resolution_action IS NULL AND evidence_digest IS NULL AND resolved_by IS NULL AND resolved_at IS NULL)
        OR (status<>'OPEN' AND resolution_action IS NOT NULL AND evidence_digest IS NOT NULL AND resolved_by IS NOT NULL AND resolved_at IS NOT NULL)
    )
);
CREATE INDEX ix_tia_reconciliation_cases_scope_status
    ON tia_reconciliation_cases (group_id,company_id,business_id,status,case_id);

CREATE TABLE tia_provider_usage_overruns (
    case_id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    company_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    executor_role_id TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    provider_contract_version TEXT NOT NULL,
    service_id TEXT NOT NULL,
    tool_id TEXT NOT NULL,
    tool_contract_ref TEXT NOT NULL,
    invocation_idempotency_key TEXT NOT NULL,
    payload_digest TEXT NOT NULL,
    reservation_id TEXT NOT NULL UNIQUE,
    policy_id TEXT NOT NULL,
    reserved_units INTEGER NOT NULL CHECK (reserved_units > 0),
    reserved_cost NUMERIC NOT NULL CHECK (reserved_cost >= 0),
    actual_units INTEGER NOT NULL CHECK (actual_units >= 0),
    actual_cost NUMERIC NOT NULL CHECK (actual_cost >= 0),
    currency CHAR(3) NOT NULL,
    provider_request_id TEXT NOT NULL,
    provider_receipt_ref TEXT NOT NULL,
    evidence_digest TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('OPEN','RESOLVED_SETTLED')),
    approval_digest TEXT,
    resolved_by TEXT,
    resolved_at TIMESTAMPTZ,
    UNIQUE (task_id,tool_contract_ref,invocation_idempotency_key),
    CHECK (
        (status='OPEN' AND approval_digest IS NULL AND resolved_by IS NULL AND resolved_at IS NULL)
        OR (status='RESOLVED_SETTLED' AND approval_digest IS NOT NULL AND resolved_by IS NOT NULL AND resolved_at IS NOT NULL)
    )
);
CREATE INDEX ix_tia_provider_usage_overruns_scope_status
    ON tia_provider_usage_overruns (group_id,company_id,business_id,status,case_id);

CREATE TABLE tia_reconciliation_audit_outbox (
    event_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    group_id TEXT NOT NULL,
    company_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    actor_role_id TEXT NOT NULL,
    action TEXT NOT NULL,
    outcome TEXT NOT NULL,
    evidence_digest TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    delivered_at TIMESTAMPTZ
);
CREATE INDEX ix_tia_reconciliation_audit_outbox_pending
    ON tia_reconciliation_audit_outbox (created_at,event_id) WHERE delivered_at IS NULL;
