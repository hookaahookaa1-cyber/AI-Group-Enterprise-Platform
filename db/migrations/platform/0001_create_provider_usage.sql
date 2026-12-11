-- Shared Group Provider Usage Guard — PostgreSQL migration 0001.
-- This is provider spend/quota accounting, separate from TIA LOCAL/FREE model quota.
CREATE TABLE provider_usage_policies (
    policy_id TEXT PRIMARY KEY,
    business_id TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    service_id TEXT NOT NULL,
    window_start TIMESTAMPTZ NOT NULL,
    window_end TIMESTAMPTZ NOT NULL,
    unit_limit INTEGER NOT NULL CHECK (unit_limit > 0),
    spend_limit NUMERIC NOT NULL CHECK (spend_limit >= 0),
    currency CHAR(3) NOT NULL,
    paid_usage_approved BOOLEAN NOT NULL DEFAULT FALSE,
    approval_reference TEXT,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    CHECK (window_start < window_end),
    CHECK (currency ~ '^[A-Z]{3}$'),
    CHECK ((paid_usage_approved AND approval_reference IS NOT NULL AND length(btrim(approval_reference)) > 0)
        OR (NOT paid_usage_approved AND approval_reference IS NULL))
);
CREATE INDEX ix_provider_usage_policies_business
    ON provider_usage_policies (business_id, policy_id);

CREATE TABLE provider_usage_reservations (
    reservation_id TEXT PRIMARY KEY,
    policy_id TEXT NOT NULL REFERENCES provider_usage_policies(policy_id),
    business_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    units INTEGER NOT NULL CHECK (units > 0),
    reserved_cost NUMERIC NOT NULL CHECK (reserved_cost >= 0),
    currency CHAR(3) NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('RESERVED','SETTLED','RELEASED','RECONCILIATION_REQUIRED')),
    created_at TIMESTAMPTZ NOT NULL,
    actual_units INTEGER CHECK (actual_units IS NULL OR actual_units >= 0),
    actual_cost NUMERIC CHECK (actual_cost IS NULL OR actual_cost >= 0),
    settled_at TIMESTAMPTZ,
    UNIQUE (business_id, idempotency_key)
);
CREATE INDEX ix_provider_usage_reservations_policy_status
    ON provider_usage_reservations (policy_id, status);

CREATE TABLE provider_usage_audit_outbox (
    event_id TEXT PRIMARY KEY,
    reservation_id TEXT NOT NULL REFERENCES provider_usage_reservations(reservation_id),
    group_id TEXT NOT NULL,
    company_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    correlation_id TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    service_id TEXT NOT NULL,
    tool_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    payload_digest TEXT NOT NULL,
    provider_request_id TEXT NOT NULL,
    provider_receipt_ref TEXT NOT NULL,
    actual_units INTEGER NOT NULL CHECK (actual_units >= 0),
    actual_cost NUMERIC NOT NULL CHECK (actual_cost >= 0),
    currency CHAR(3) NOT NULL,
    outcome TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    delivered_at TIMESTAMPTZ
);
CREATE INDEX ix_provider_usage_audit_outbox_pending
    ON provider_usage_audit_outbox (created_at, event_id) WHERE delivered_at IS NULL;
