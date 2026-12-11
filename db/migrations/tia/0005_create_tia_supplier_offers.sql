-- TIA supplier offers — PostgreSQL migration 0005.
-- Values are persisted as supplied; no FX, tax, freight or Incoterm assumptions are introduced.
CREATE TABLE tia_supplier_offers (
    offer_id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    request_id TEXT NOT NULL,
    counterparty_id TEXT NOT NULL,
    source_reference TEXT NOT NULL,
    status TEXT NOT NULL,
    version INTEGER NOT NULL CHECK (version >= 1),
    record_json TEXT NOT NULL,
    CONSTRAINT tia_supplier_offer_source_identity_key
        UNIQUE (business_id, request_id, counterparty_id, source_reference)
);

CREATE INDEX ix_tia_supplier_offers_request_order
    ON tia_supplier_offers (business_id, request_id, offer_id);
