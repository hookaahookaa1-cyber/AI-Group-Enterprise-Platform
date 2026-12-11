-- TIA Discovery Candidates — PostgreSQL migration 0003
-- Applied only by the explicit PostgresSchemaMigrationRunner.
CREATE TABLE tia_discovery_candidates (
    candidate_id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    request_id TEXT NOT NULL,
    normalized_name TEXT NOT NULL,
    country TEXT NOT NULL,
    normalized_country TEXT NOT NULL,
    record_json TEXT NOT NULL,
    CONSTRAINT tia_discovery_candidate_identity_key
        UNIQUE (business_id, request_id, normalized_name, normalized_country)
);

CREATE INDEX ix_tia_discovery_candidate_request_order
    ON tia_discovery_candidates
        (business_id, request_id, normalized_name, normalized_country, candidate_id);
