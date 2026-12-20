-- TIA durable caller-correlated task claim intents.
-- The caller commits an opaque intent before attempting a lease claim.
-- Claim receipt and task lease are bound atomically in the task-claim transaction.
CREATE TABLE tia_agent_claim_intents (
    claim_intent_id TEXT PRIMARY KEY,
    worker_id TEXT NULL,
    state TEXT NOT NULL CHECK (state IN ('PENDING','CLAIMED','ACKNOWLEDGED')),
    task_id TEXT NULL REFERENCES tia_agent_tasks(task_id),
    claim_token TEXT NULL,
    attempt_id TEXT NULL,
    fencing_generation BIGINT NULL CHECK (fencing_generation IS NULL OR fencing_generation > 0),
    lease_expires_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    CHECK (
        (state = 'PENDING' AND task_id IS NULL AND claim_token IS NULL
         AND attempt_id IS NULL AND fencing_generation IS NULL AND lease_expires_at IS NULL)
        OR
        (state = 'CLAIMED' AND task_id IS NOT NULL AND claim_token IS NOT NULL
         AND attempt_id IS NOT NULL AND fencing_generation IS NOT NULL AND lease_expires_at IS NOT NULL)
        OR
        (state = 'ACKNOWLEDGED' AND task_id IS NOT NULL AND claim_token IS NULL
         AND attempt_id IS NOT NULL AND fencing_generation IS NOT NULL AND lease_expires_at IS NOT NULL)
    )
);
CREATE INDEX ix_tia_agent_claim_intents_task
    ON tia_agent_claim_intents (task_id, state);
