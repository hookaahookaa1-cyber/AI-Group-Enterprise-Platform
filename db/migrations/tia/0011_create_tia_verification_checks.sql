-- TIA criterion-level verification checks — PostgreSQL migration 0011.
-- These are human-reviewed evidence-linked records, not legal certification.
CREATE TABLE tia_verification_checks (
    check_id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    counterparty_id TEXT NOT NULL,
    criterion_key TEXT NOT NULL,
    reviewed_at TEXT NOT NULL,
    record_json TEXT NOT NULL
);
CREATE INDEX ix_tia_verification_counterparty_order
    ON tia_verification_checks (business_id, counterparty_id, reviewed_at DESC, check_id);
