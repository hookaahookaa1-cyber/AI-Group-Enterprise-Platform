-- Durable per-supervisor cursor for caller-correlated claim intent recovery.
-- supervisor_id must be stable across process restarts and unique per logical worker supervisor.
CREATE TABLE tia_agent_claim_supervisors (
    supervisor_id TEXT PRIMARY KEY,
    worker_id TEXT NULL,
    current_claim_intent_id TEXT NOT NULL UNIQUE
        REFERENCES tia_agent_claim_intents(claim_intent_id),
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);
