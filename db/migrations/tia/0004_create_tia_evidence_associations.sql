-- TIA-owned evidence associations — PostgreSQL migration 0004.
-- This stores TIA source metadata and claim assessments only; D03 evidence masters remain canonical in D03.
CREATE TABLE tia_source_evidence (
    evidence_id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    subject_type TEXT NOT NULL,
    subject_id TEXT NOT NULL,
    claim_key TEXT NOT NULL,
    collected_at TEXT NOT NULL,
    record_json TEXT NOT NULL
);

CREATE INDEX ix_tia_source_evidence_subject_order
    ON tia_source_evidence
        (business_id, subject_type, subject_id, collected_at DESC, evidence_id);

CREATE TABLE tia_claim_assessments (
    assessment_id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    subject_type TEXT NOT NULL,
    subject_id TEXT NOT NULL,
    claim_key TEXT NOT NULL,
    assessed_at TEXT NOT NULL,
    record_json TEXT NOT NULL
);

CREATE INDEX ix_tia_claim_assessments_claim_order
    ON tia_claim_assessments
        (business_id, subject_type, subject_id, claim_key, assessed_at DESC, assessment_id);
