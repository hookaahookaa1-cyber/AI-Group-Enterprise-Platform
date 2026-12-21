-- TIA reconciliation cases retain the exact originating execution identity for safe restart projection.
-- Legacy cases remain NULL-bound and must fail closed for policy-bound incident replay.
ALTER TABLE tia_reconciliation_cases
    ADD COLUMN executor_worker_id TEXT,
    ADD COLUMN executor_attempt_id TEXT;

ALTER TABLE tia_reconciliation_cases
    ADD CONSTRAINT tia_reconciliation_execution_identity_pair_check
    CHECK (
        (executor_worker_id IS NULL AND executor_attempt_id IS NULL)
        OR (
            executor_worker_id IS NOT NULL AND length(btrim(executor_worker_id)) BETWEEN 1 AND 160
            AND executor_attempt_id IS NOT NULL AND length(btrim(executor_attempt_id)) BETWEEN 1 AND 160
        )
    );
