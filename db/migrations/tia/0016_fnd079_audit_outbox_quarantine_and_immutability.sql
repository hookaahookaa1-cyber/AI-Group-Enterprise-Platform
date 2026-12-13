-- FND-079 bounded quarantine and immutable source-outbox preimage.
ALTER TABLE tia_model_usage_audit_outbox
    DROP CONSTRAINT IF EXISTS tia_model_usage_audit_outbox_delivery_state_check;

ALTER TABLE tia_model_usage_audit_outbox
    ADD COLUMN hold_code TEXT,
    ADD COLUMN held_at TIMESTAMPTZ;

ALTER TABLE tia_model_usage_audit_outbox
    ADD CONSTRAINT tia_model_usage_audit_outbox_delivery_state_check
    CHECK (delivery_state IN ('PENDING','DELIVERED','QUARANTINED'));

ALTER TABLE tia_model_usage_audit_outbox
    ADD CONSTRAINT tia_model_usage_audit_outbox_delivery_metadata_check
    CHECK (
        (delivery_state='PENDING'
            AND delivered_at IS NULL AND foundation_event_id IS NULL
            AND hold_code IS NULL AND held_at IS NULL)
        OR
        (delivery_state='DELIVERED'
            AND foundation_actor_id IS NOT NULL
            AND delivered_at IS NOT NULL AND foundation_event_id IS NOT NULL AND foundation_event_id=outbox_id
            AND hold_code IS NULL AND held_at IS NULL)
        OR
        (delivery_state='QUARANTINED'
            AND delivered_at IS NULL AND foundation_event_id IS NULL
            AND hold_code IS NOT NULL AND hold_code IN (
                'FOUNDATION_OUTCOME_UNKNOWN',
                'FOUNDATION_EVENT_CONFLICT',
                'FOUNDATION_READBACK_INCOMPLETE',
                'FOUNDATION_APPEND_REJECTED'
            )
            AND held_at IS NOT NULL)
    );

CREATE INDEX ix_tia_model_usage_outbox_quarantined
    ON tia_model_usage_audit_outbox (delivery_state, held_at, outbox_id)
    WHERE delivery_state='QUARANTINED';

CREATE OR REPLACE FUNCTION tia_guard_model_usage_audit_outbox_update()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF ROW(
        OLD.outbox_id, OLD.source_event_id, OLD.reservation_id, OLD.event_type,
        OLD.event_time, OLD.group_id, OLD.company_id, OLD.business_id,
        OLD.provider_id, OLD.model_id, OLD.task_id, OLD.correlation_id,
        OLD.idempotency_key, OLD.actor_role_id, OLD.target_id, OLD.contract_version,
        OLD.worker_id, OLD.task_attempt_id, OLD.lifecycle_status, OLD.failure_code
    ) IS DISTINCT FROM ROW(
        NEW.outbox_id, NEW.source_event_id, NEW.reservation_id, NEW.event_type,
        NEW.event_time, NEW.group_id, NEW.company_id, NEW.business_id,
        NEW.provider_id, NEW.model_id, NEW.task_id, NEW.correlation_id,
        NEW.idempotency_key, NEW.actor_role_id, NEW.target_id, NEW.contract_version,
        NEW.worker_id, NEW.task_attempt_id, NEW.lifecycle_status, NEW.failure_code
    ) THEN
        RAISE EXCEPTION 'model usage audit outbox source preimage is immutable';
    END IF;

    IF OLD.foundation_actor_id IS DISTINCT FROM NEW.foundation_actor_id
       AND NOT (OLD.foundation_actor_id IS NULL AND NEW.foundation_actor_id IS NOT NULL
                AND length(btrim(NEW.foundation_actor_id)) > 0) THEN
        RAISE EXCEPTION 'model usage Foundation actor may only be frozen once';
    END IF;

    IF OLD.delivery_state = NEW.delivery_state THEN
        IF ROW(OLD.delivered_at, OLD.foundation_event_id, OLD.hold_code, OLD.held_at)
           IS DISTINCT FROM
           ROW(NEW.delivered_at, NEW.foundation_event_id, NEW.hold_code, NEW.held_at) THEN
            RAISE EXCEPTION 'model usage audit delivery metadata is immutable without a state transition';
        END IF;
        RETURN NEW;
    END IF;

    IF OLD.delivery_state <> 'PENDING' THEN
        RAISE EXCEPTION 'model usage audit outbox terminal state cannot transition';
    END IF;

    IF NEW.delivery_state = 'DELIVERED' THEN
        IF NEW.foundation_actor_id IS NULL OR NEW.delivered_at IS NULL OR NEW.foundation_event_id IS DISTINCT FROM OLD.outbox_id
           OR NEW.hold_code IS NOT NULL OR NEW.held_at IS NOT NULL THEN
            RAISE EXCEPTION 'invalid model usage audit delivered transition';
        END IF;
    ELSIF NEW.delivery_state = 'QUARANTINED' THEN
        IF NEW.delivered_at IS NOT NULL OR NEW.foundation_event_id IS NOT NULL
           OR NEW.hold_code IS NULL OR NEW.hold_code NOT IN (
                'FOUNDATION_OUTCOME_UNKNOWN',
                'FOUNDATION_EVENT_CONFLICT',
                'FOUNDATION_READBACK_INCOMPLETE',
                'FOUNDATION_APPEND_REJECTED'
           )
           OR NEW.held_at IS NULL THEN
            RAISE EXCEPTION 'invalid model usage audit quarantine transition';
        END IF;
    ELSE
        RAISE EXCEPTION 'unsupported model usage audit outbox transition';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER tia_model_usage_audit_outbox_update_guard
    BEFORE UPDATE ON tia_model_usage_audit_outbox
    FOR EACH ROW EXECUTE FUNCTION tia_guard_model_usage_audit_outbox_update();


CREATE OR REPLACE FUNCTION tia_reject_model_usage_audit_outbox_delete()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'model usage audit outbox history is append-only';
END;
$$;

CREATE TRIGGER tia_model_usage_audit_outbox_no_delete
    BEFORE DELETE ON tia_model_usage_audit_outbox
    FOR EACH ROW EXECUTE FUNCTION tia_reject_model_usage_audit_outbox_delete();
