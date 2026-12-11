-- TIA-owned immutable references to D03 project versions — migration 0010.
-- D03 remains the canonical owner of project/source/evidence masters.
CREATE TABLE tia_d03_research_project_links (
    link_id TEXT PRIMARY KEY,
    request_id TEXT NOT NULL,
    request_version INTEGER NOT NULL CHECK (request_version >= 1),
    project_id TEXT NOT NULL,
    project_version INTEGER NOT NULL CHECK (project_version >= 1),
    group_id TEXT NOT NULL,
    company_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (group_id, company_id, business_id, request_id, request_version),
    UNIQUE (group_id, company_id, business_id, project_id, project_version)
);
CREATE INDEX ix_tia_d03_link_request_lookup
    ON tia_d03_research_project_links (group_id, company_id, business_id, request_id, request_version);
CREATE INDEX ix_tia_d03_link_project_lookup
    ON tia_d03_research_project_links (group_id, company_id, business_id, project_id, project_version);
