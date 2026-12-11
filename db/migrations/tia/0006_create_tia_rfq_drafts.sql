-- TIA RFQ drafts — PostgreSQL migration 0006.
-- Draft persistence only. This schema does not provide any outbound dispatch state or transport.
CREATE TABLE tia_rfq_drafts (
    rfq_id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    request_id TEXT NOT NULL,
    counterparty_id TEXT NOT NULL,
    status TEXT NOT NULL,
    version INTEGER NOT NULL CHECK (version >= 1),
    record_json TEXT NOT NULL
);

CREATE INDEX ix_tia_rfq_request_order
    ON tia_rfq_drafts (business_id, request_id, rfq_id);

CREATE INDEX ix_tia_rfq_business_order
    ON tia_rfq_drafts (business_id, rfq_id);
