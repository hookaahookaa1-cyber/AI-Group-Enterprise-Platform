-- TIA Counterparties — PostgreSQL migration 0002
-- Applied only by the explicit PostgresSchemaMigrationRunner.
CREATE TABLE tia_counterparties (
    counterparty_id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    company_id TEXT NULL,
    business_id TEXT NOT NULL,
    normalized_name TEXT NOT NULL,
    country TEXT NOT NULL,
    record_json TEXT NOT NULL,
    CONSTRAINT tia_counterparties_business_name_country_key
        UNIQUE (business_id, normalized_name, country)
);
