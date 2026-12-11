-- TIA operational readiness assessment history — PostgreSQL migration 0009.
-- Stores only supplied readiness inputs and module-local assessments; no clearance is implied.
CREATE TABLE tia_operational_assessments (
    assessment_id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    request_id TEXT NOT NULL,
    version INTEGER NOT NULL CHECK (version >= 1),
    assessed_at TEXT NOT NULL,
    record_json TEXT NOT NULL,
    UNIQUE (business_id, request_id, version)
);
CREATE INDEX ix_tia_operational_request_version
    ON tia_operational_assessments (business_id, request_id, version DESC);
