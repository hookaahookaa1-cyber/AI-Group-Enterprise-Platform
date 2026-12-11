-- TIA commercial analysis and risk review PostgreSQL migrations.
-- Apply only through the governed migration runner; no live database is changed here.
CREATE TABLE tia_commercial_analyses (
    analysis_id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    request_id TEXT NOT NULL,
    analyzed_at TEXT NOT NULL,
    record_json TEXT NOT NULL
);
CREATE INDEX ix_tia_analysis_request_order
    ON tia_commercial_analyses (business_id, request_id, analyzed_at DESC, analysis_id);

CREATE TABLE tia_offer_risk_reviews (
    review_id TEXT PRIMARY KEY,
    group_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    offer_id TEXT NOT NULL,
    reviewed_at TEXT NOT NULL,
    record_json TEXT NOT NULL
);
CREATE INDEX ix_tia_risk_offer_order
    ON tia_offer_risk_reviews (business_id, offer_id, reviewed_at DESC, review_id);
