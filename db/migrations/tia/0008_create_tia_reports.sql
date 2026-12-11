-- TIA rendered reports — PostgreSQL migration 0008.
-- Reports remain summaries of stored evidence, not legal or regulatory certification.
CREATE TABLE tia_reports (
    report_id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    request_id TEXT NOT NULL,
    generated_at TEXT NOT NULL,
    record_json TEXT NOT NULL
);
CREATE INDEX ix_tia_reports_request_order
    ON tia_reports (business_id, request_id, generated_at DESC, report_id);
