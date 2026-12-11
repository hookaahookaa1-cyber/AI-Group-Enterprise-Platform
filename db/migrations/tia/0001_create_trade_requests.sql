-- TIA Trade Requests — migration 0001
-- PostgreSQL portable SQL; applied only by an explicit migration runner.
CREATE TABLE tia_trade_requests (
    request_id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    company_id TEXT NULL,
    business_id TEXT NOT NULL,
    status TEXT NOT NULL,
    version INTEGER NOT NULL CHECK (version >= 1),
    record_json TEXT NOT NULL
);
CREATE INDEX tia_trade_requests_business_request_idx
    ON tia_trade_requests (business_id, request_id);
