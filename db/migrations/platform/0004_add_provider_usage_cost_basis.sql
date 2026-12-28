-- Preserve the provenance of provider usage amounts across settlement and audit.
-- Existing rows remain UNKNOWN; no historical amount is silently relabelled.
ALTER TABLE provider_usage_reservations
    ADD COLUMN IF NOT EXISTS actual_cost_basis TEXT;

ALTER TABLE provider_usage_audit_outbox
    ADD COLUMN IF NOT EXISTS cost_basis TEXT NOT NULL DEFAULT 'UNKNOWN';

ALTER TABLE provider_usage_reservations
    ADD CONSTRAINT provider_usage_actual_cost_basis_check
    CHECK (actual_cost_basis IS NULL OR actual_cost_basis IN
        ('PROVIDER_REPORTED','PROVIDER_ESTIMATE','FIXED_RATE_ESTIMATE','ZERO_COST','UNKNOWN'));

ALTER TABLE provider_usage_audit_outbox
    ADD CONSTRAINT provider_usage_cost_basis_check
    CHECK (cost_basis IN
        ('PROVIDER_REPORTED','PROVIDER_ESTIMATE','FIXED_RATE_ESTIMATE','ZERO_COST','UNKNOWN'));
