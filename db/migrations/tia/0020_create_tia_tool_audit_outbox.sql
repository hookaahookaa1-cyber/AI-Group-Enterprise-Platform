-- TIA ToolBroker typed audit source outbox.
-- One immutable source-intent outbox for the eight D02-selected transitions:
-- not_executed_destination_fence_unavailable, not_executed_fence_unavailable,
-- not_executed_stale_lease, idempotent_replay, started,
-- not_executed_before_provider, outcome_unknown, completed.
-- Generic pre-entry denials and claim-conflict/reconciliation branches are deferred.
-- The Python adapter enforces the event-name allowlist; this table stores immutable
-- typed content and delivery state only.
-- Delivery metadata is mutable only through the guarded state machine below.

CREATE TABLE tia_tool_audit_outbox (
    outbox_id TEXT PRIMARY KEY,
    transition_key_sha256 CHAR(64) NOT NULL UNIQUE,
    source_system TEXT NOT NULL,
    source_event_id TEXT NOT NULL UNIQUE,
    schema_version SMALLINT NOT NULL,
    immutable_content BYTEA NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    delivery_state TEXT NOT NULL DEFAULT 'PENDING',
    attempt_count INTEGER NOT NULL DEFAULT 0,
    last_attempt_at TIMESTAMPTZ,
    foundation_content_sha256 CHAR(64),
    delivered_at TIMESTAMPTZ,
    hold_code TEXT,
    held_at TIMESTAMPTZ,
    CONSTRAINT tia_tool_audit_outbox_identity_ck CHECK (
        outbox_id = source_event_id
        AND source_system = 'tia.tool_broker'
        AND source_event_id ~ '^tia[.]tool[.]invoke:v1:[0-9a-f]{8}-[0-9a-f]{4}-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'
        AND transition_key_sha256 ~ '^[0-9a-f]{64}$'
        AND schema_version >= 1
        AND attempt_count >= 0
    ),
    CONSTRAINT tia_tool_audit_outbox_delivery_ck CHECK (
        (delivery_state = 'PENDING'
         AND foundation_content_sha256 IS NULL
         AND delivered_at IS NULL
         AND hold_code IS NULL
         AND held_at IS NULL)
        OR
        (delivery_state = 'DELIVERED'
         AND foundation_content_sha256 IS NOT NULL
         AND foundation_content_sha256 ~ '^[0-9a-f]{64}'
         AND delivered_at IS NOT NULL
         AND hold_code IS NULL
         AND held_at IS NULL)
        OR
        (delivery_state = 'QUARANTINED'
         AND foundation_content_sha256 IS NULL
         AND delivered_at IS NULL
         AND hold_code IS NOT NULL
         AND hold_code IN (
             'FOUNDATION_EVENT_CONFLICT',
             'FOUNDATION_APPEND_REJECTED',
             'FOUNDATION_OUTCOME_UNKNOWN',
             'FOUNDATION_READBACK_INCOMPLETE',
             'FOUNDATION_RECEIPT_MISMATCH'
         )
         AND held_at IS NOT NULL)
    ),
    CONSTRAINT tia_tool_audit_outbox_attempt_ck CHECK (
        (attempt_count = 0 AND last_attempt_at IS NULL)
        OR (attempt_count > 0 AND last_attempt_at IS NOT NULL)
    )
);

CREATE INDEX tia_tool_audit_outbox_pending_idx
    ON tia_tool_audit_outbox(created_at, outbox_id)
    WHERE delivery_state = 'PENDING';

CREATE INDEX tia_tool_audit_outbox_quarantine_idx
    ON tia_tool_audit_outbox(held_at, outbox_id)
    WHERE delivery_state = 'QUARANTINED';

CREATE OR REPLACE FUNCTION tia_guard_tool_audit_outbox_insert()
RETURNS trigger
LANGUAGE plpgsql
AS '
BEGIN
    IF NEW.delivery_state <> ''PENDING''
       OR NEW.attempt_count <> 0
       OR NEW.last_attempt_at IS NOT NULL
       OR NEW.foundation_content_sha256 IS NOT NULL
       OR NEW.delivered_at IS NOT NULL
       OR NEW.hold_code IS NOT NULL
       OR NEW.held_at IS NOT NULL THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_INITIAL_STATE_INVALID'';
    END IF;
    RETURN NEW;
END;
';

CREATE TRIGGER tia_tool_audit_outbox_insert_guard
BEFORE INSERT ON tia_tool_audit_outbox
FOR EACH ROW EXECUTE FUNCTION tia_guard_tool_audit_outbox_insert();

CREATE OR REPLACE FUNCTION tia_guard_tool_audit_outbox_update()
RETURNS trigger
LANGUAGE plpgsql
AS '
BEGIN
    IF ROW(
        OLD.outbox_id, OLD.transition_key_sha256, OLD.source_system,
        OLD.source_event_id, OLD.schema_version, OLD.immutable_content, OLD.created_at
    ) IS DISTINCT FROM ROW(
        NEW.outbox_id, NEW.transition_key_sha256, NEW.source_system,
        NEW.source_event_id, NEW.schema_version, NEW.immutable_content, NEW.created_at
    ) THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_SOURCE_PREIMAGE_IMMUTABLE'';
    END IF;

    IF NEW.attempt_count < OLD.attempt_count
       OR (OLD.last_attempt_at IS NOT NULL AND
           (NEW.last_attempt_at IS NULL OR NEW.last_attempt_at < OLD.last_attempt_at)) THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_ATTEMPT_METADATA_NOT_MONOTONIC'';
    END IF;

    IF OLD.delivery_state = NEW.delivery_state THEN
        IF ROW(
            OLD.foundation_content_sha256, OLD.delivered_at, OLD.hold_code, OLD.held_at
        ) IS DISTINCT FROM ROW(
            NEW.foundation_content_sha256, NEW.delivered_at, NEW.hold_code, NEW.held_at
        ) THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_TERMINAL_METADATA_IMMUTABLE'';
        END IF;
        IF OLD.delivery_state <> ''PENDING''
           AND ROW(OLD.attempt_count, OLD.last_attempt_at)
               IS DISTINCT FROM ROW(NEW.attempt_count, NEW.last_attempt_at) THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_TERMINAL_ATTEMPTS_IMMUTABLE'';
        END IF;
        RETURN NEW;
    END IF;

    IF OLD.delivery_state <> ''PENDING'' THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_TERMINAL_STATE_IMMUTABLE'';
    END IF;

    IF NEW.delivery_state = ''DELIVERED'' THEN
        IF NEW.attempt_count < 1
           OR NEW.last_attempt_at IS NULL
           OR NEW.foundation_content_sha256 IS NULL
           OR NEW.delivered_at IS NULL
           OR NEW.hold_code IS NOT NULL
           OR NEW.held_at IS NOT NULL THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_DELIVERED_METADATA_INVALID'';
        END IF;
    ELSIF NEW.delivery_state = ''QUARANTINED'' THEN
        IF NEW.attempt_count < 1
           OR NEW.last_attempt_at IS NULL
           OR NEW.foundation_content_sha256 IS NOT NULL
           OR NEW.delivered_at IS NOT NULL
           OR NEW.hold_code IS NULL
           OR NEW.held_at IS NULL THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_QUARANTINE_METADATA_INVALID'';
        END IF;
    ELSE
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_STATE_TRANSITION_INVALID'';
    END IF;
    RETURN NEW;
END;
';

CREATE TRIGGER tia_tool_audit_outbox_update_guard
BEFORE UPDATE ON tia_tool_audit_outbox
FOR EACH ROW EXECUTE FUNCTION tia_guard_tool_audit_outbox_update();

CREATE OR REPLACE FUNCTION tia_reject_tool_audit_outbox_delete()
RETURNS trigger
LANGUAGE plpgsql
AS '
BEGIN
    RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_DELETE_FORBIDDEN'';
END;
';

CREATE TRIGGER tia_tool_audit_outbox_delete_guard
BEFORE DELETE ON tia_tool_audit_outbox
FOR EACH ROW EXECUTE FUNCTION tia_reject_tool_audit_outbox_delete();

         AND delivered_at IS NOT NULL
         AND hold_code IS NULL
         AND held_at IS NULL)
        OR
        (delivery_state = 'QUARANTINED'
         AND foundation_content_sha256 IS NULL
         AND delivered_at IS NULL
         AND hold_code IN (
             'FOUNDATION_EVENT_CONFLICT',
             'FOUNDATION_APPEND_REJECTED',
             'FOUNDATION_OUTCOME_UNKNOWN',
             'FOUNDATION_READBACK_INCOMPLETE',
             'FOUNDATION_RECEIPT_MISMATCH'
         )
         AND held_at IS NOT NULL)
    ),
    CONSTRAINT tia_tool_audit_outbox_attempt_ck CHECK (
        (attempt_count = 0 AND last_attempt_at IS NULL)
        OR (attempt_count > 0 AND last_attempt_at IS NOT NULL)
    )
);

CREATE INDEX tia_tool_audit_outbox_pending_idx
    ON tia_tool_audit_outbox(created_at, outbox_id)
    WHERE delivery_state = 'PENDING';

CREATE INDEX tia_tool_audit_outbox_quarantine_idx
    ON tia_tool_audit_outbox(held_at, outbox_id)
    WHERE delivery_state = 'QUARANTINED';

CREATE OR REPLACE FUNCTION tia_guard_tool_audit_outbox_insert()
RETURNS trigger
LANGUAGE plpgsql
AS '
BEGIN
    IF NEW.delivery_state <> ''PENDING''
       OR NEW.attempt_count <> 0
       OR NEW.last_attempt_at IS NOT NULL
       OR NEW.foundation_content_sha256 IS NOT NULL
       OR NEW.delivered_at IS NOT NULL
       OR NEW.hold_code IS NOT NULL
       OR NEW.held_at IS NOT NULL THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_INITIAL_STATE_INVALID'';
    END IF;
    RETURN NEW;
END;
';

CREATE TRIGGER tia_tool_audit_outbox_insert_guard
BEFORE INSERT ON tia_tool_audit_outbox
FOR EACH ROW EXECUTE FUNCTION tia_guard_tool_audit_outbox_insert();

CREATE OR REPLACE FUNCTION tia_guard_tool_audit_outbox_update()
RETURNS trigger
LANGUAGE plpgsql
AS '
BEGIN
    IF ROW(
        OLD.outbox_id, OLD.transition_key_sha256, OLD.source_system,
        OLD.source_event_id, OLD.schema_version, OLD.immutable_content, OLD.created_at
    ) IS DISTINCT FROM ROW(
        NEW.outbox_id, NEW.transition_key_sha256, NEW.source_system,
        NEW.source_event_id, NEW.schema_version, NEW.immutable_content, NEW.created_at
    ) THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_SOURCE_PREIMAGE_IMMUTABLE'';
    END IF;

    IF NEW.attempt_count < OLD.attempt_count
       OR (OLD.last_attempt_at IS NOT NULL AND
           (NEW.last_attempt_at IS NULL OR NEW.last_attempt_at < OLD.last_attempt_at)) THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_ATTEMPT_METADATA_NOT_MONOTONIC'';
    END IF;

    IF OLD.delivery_state = NEW.delivery_state THEN
        IF ROW(
            OLD.foundation_content_sha256, OLD.delivered_at, OLD.hold_code, OLD.held_at
        ) IS DISTINCT FROM ROW(
            NEW.foundation_content_sha256, NEW.delivered_at, NEW.hold_code, NEW.held_at
        ) THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_TERMINAL_METADATA_IMMUTABLE'';
        END IF;
        IF OLD.delivery_state <> ''PENDING''
           AND ROW(OLD.attempt_count, OLD.last_attempt_at)
               IS DISTINCT FROM ROW(NEW.attempt_count, NEW.last_attempt_at) THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_TERMINAL_ATTEMPTS_IMMUTABLE'';
        END IF;
        RETURN NEW;
    END IF;

    IF OLD.delivery_state <> ''PENDING'' THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_TERMINAL_STATE_IMMUTABLE'';
    END IF;

    IF NEW.delivery_state = ''DELIVERED'' THEN
        IF NEW.foundation_content_sha256 IS NULL
           OR NEW.delivered_at IS NULL
           OR NEW.hold_code IS NOT NULL
           OR NEW.held_at IS NOT NULL THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_DELIVERED_METADATA_INVALID'';
        END IF;
    ELSIF NEW.delivery_state = ''QUARANTINED'' THEN
        IF NEW.foundation_content_sha256 IS NOT NULL
           OR NEW.delivered_at IS NOT NULL
           OR NEW.hold_code IS NULL
           OR NEW.held_at IS NULL THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_QUARANTINE_METADATA_INVALID'';
        END IF;
    ELSE
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_STATE_TRANSITION_INVALID'';
    END IF;
    RETURN NEW;
END;
';

CREATE TRIGGER tia_tool_audit_outbox_update_guard
BEFORE UPDATE ON tia_tool_audit_outbox
FOR EACH ROW EXECUTE FUNCTION tia_guard_tool_audit_outbox_update();

CREATE OR REPLACE FUNCTION tia_reject_tool_audit_outbox_delete()
RETURNS trigger
LANGUAGE plpgsql
AS '
BEGIN
    RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_DELETE_FORBIDDEN'';
END;
';

CREATE TRIGGER tia_tool_audit_outbox_delete_guard
BEFORE DELETE ON tia_tool_audit_outbox
FOR EACH ROW EXECUTE FUNCTION tia_reject_tool_audit_outbox_delete();

         AND delivered_at IS NOT NULL
         AND hold_code IS NULL
         AND held_at IS NULL)
        OR
        (delivery_state = 'QUARANTINED'
         AND foundation_content_sha256 IS NULL
         AND delivered_at IS NULL
         AND hold_code IS NOT NULL
         AND hold_code IN (
             'FOUNDATION_EVENT_CONFLICT',
             'FOUNDATION_APPEND_REJECTED',
             'FOUNDATION_OUTCOME_UNKNOWN',
             'FOUNDATION_READBACK_INCOMPLETE',
             'FOUNDATION_RECEIPT_MISMATCH'
         )
         AND held_at IS NOT NULL)
    ),
    CONSTRAINT tia_tool_audit_outbox_attempt_ck CHECK (
        (attempt_count = 0 AND last_attempt_at IS NULL)
        OR (attempt_count > 0 AND last_attempt_at IS NOT NULL)
    )
);

CREATE INDEX tia_tool_audit_outbox_pending_idx
    ON tia_tool_audit_outbox(created_at, outbox_id)
    WHERE delivery_state = 'PENDING';

CREATE INDEX tia_tool_audit_outbox_quarantine_idx
    ON tia_tool_audit_outbox(held_at, outbox_id)
    WHERE delivery_state = 'QUARANTINED';

CREATE OR REPLACE FUNCTION tia_guard_tool_audit_outbox_insert()
RETURNS trigger
LANGUAGE plpgsql
AS '
BEGIN
    IF NEW.delivery_state <> ''PENDING''
       OR NEW.attempt_count <> 0
       OR NEW.last_attempt_at IS NOT NULL
       OR NEW.foundation_content_sha256 IS NOT NULL
       OR NEW.delivered_at IS NOT NULL
       OR NEW.hold_code IS NOT NULL
       OR NEW.held_at IS NOT NULL THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_INITIAL_STATE_INVALID'';
    END IF;
    RETURN NEW;
END;
';

CREATE TRIGGER tia_tool_audit_outbox_insert_guard
BEFORE INSERT ON tia_tool_audit_outbox
FOR EACH ROW EXECUTE FUNCTION tia_guard_tool_audit_outbox_insert();

CREATE OR REPLACE FUNCTION tia_guard_tool_audit_outbox_update()
RETURNS trigger
LANGUAGE plpgsql
AS '
BEGIN
    IF ROW(
        OLD.outbox_id, OLD.transition_key_sha256, OLD.source_system,
        OLD.source_event_id, OLD.schema_version, OLD.immutable_content, OLD.created_at
    ) IS DISTINCT FROM ROW(
        NEW.outbox_id, NEW.transition_key_sha256, NEW.source_system,
        NEW.source_event_id, NEW.schema_version, NEW.immutable_content, NEW.created_at
    ) THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_SOURCE_PREIMAGE_IMMUTABLE'';
    END IF;

    IF NEW.attempt_count < OLD.attempt_count
       OR (OLD.last_attempt_at IS NOT NULL AND
           (NEW.last_attempt_at IS NULL OR NEW.last_attempt_at < OLD.last_attempt_at)) THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_ATTEMPT_METADATA_NOT_MONOTONIC'';
    END IF;

    IF OLD.delivery_state = NEW.delivery_state THEN
        IF ROW(
            OLD.foundation_content_sha256, OLD.delivered_at, OLD.hold_code, OLD.held_at
        ) IS DISTINCT FROM ROW(
            NEW.foundation_content_sha256, NEW.delivered_at, NEW.hold_code, NEW.held_at
        ) THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_TERMINAL_METADATA_IMMUTABLE'';
        END IF;
        IF OLD.delivery_state <> ''PENDING''
           AND ROW(OLD.attempt_count, OLD.last_attempt_at)
               IS DISTINCT FROM ROW(NEW.attempt_count, NEW.last_attempt_at) THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_TERMINAL_ATTEMPTS_IMMUTABLE'';
        END IF;
        RETURN NEW;
    END IF;

    IF OLD.delivery_state <> ''PENDING'' THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_TERMINAL_STATE_IMMUTABLE'';
    END IF;

    IF NEW.delivery_state = ''DELIVERED'' THEN
        IF NEW.attempt_count < 1
           OR NEW.last_attempt_at IS NULL
           OR NEW.foundation_content_sha256 IS NULL
           OR NEW.delivered_at IS NULL
           OR NEW.hold_code IS NOT NULL
           OR NEW.held_at IS NOT NULL THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_DELIVERED_METADATA_INVALID'';
        END IF;
    ELSIF NEW.delivery_state = ''QUARANTINED'' THEN
        IF NEW.attempt_count < 1
           OR NEW.last_attempt_at IS NULL
           OR NEW.foundation_content_sha256 IS NOT NULL
           OR NEW.delivered_at IS NOT NULL
           OR NEW.hold_code IS NULL
           OR NEW.held_at IS NULL THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_QUARANTINE_METADATA_INVALID'';
        END IF;
    ELSE
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_STATE_TRANSITION_INVALID'';
    END IF;
    RETURN NEW;
END;
';

CREATE TRIGGER tia_tool_audit_outbox_update_guard
BEFORE UPDATE ON tia_tool_audit_outbox
FOR EACH ROW EXECUTE FUNCTION tia_guard_tool_audit_outbox_update();

CREATE OR REPLACE FUNCTION tia_reject_tool_audit_outbox_delete()
RETURNS trigger
LANGUAGE plpgsql
AS '
BEGIN
    RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_DELETE_FORBIDDEN'';
END;
';

CREATE TRIGGER tia_tool_audit_outbox_delete_guard
BEFORE DELETE ON tia_tool_audit_outbox
FOR EACH ROW EXECUTE FUNCTION tia_reject_tool_audit_outbox_delete();

         AND delivered_at IS NOT NULL
         AND hold_code IS NULL
         AND held_at IS NULL)
        OR
        (delivery_state = 'QUARANTINED'
         AND foundation_content_sha256 IS NULL
         AND delivered_at IS NULL
         AND hold_code IN (
             'FOUNDATION_EVENT_CONFLICT',
             'FOUNDATION_APPEND_REJECTED',
             'FOUNDATION_OUTCOME_UNKNOWN',
             'FOUNDATION_READBACK_INCOMPLETE',
             'FOUNDATION_RECEIPT_MISMATCH'
         )
         AND held_at IS NOT NULL)
    ),
    CONSTRAINT tia_tool_audit_outbox_attempt_ck CHECK (
        (attempt_count = 0 AND last_attempt_at IS NULL)
        OR (attempt_count > 0 AND last_attempt_at IS NOT NULL)
    )
);

CREATE INDEX tia_tool_audit_outbox_pending_idx
    ON tia_tool_audit_outbox(created_at, outbox_id)
    WHERE delivery_state = 'PENDING';

CREATE INDEX tia_tool_audit_outbox_quarantine_idx
    ON tia_tool_audit_outbox(held_at, outbox_id)
    WHERE delivery_state = 'QUARANTINED';

CREATE OR REPLACE FUNCTION tia_guard_tool_audit_outbox_insert()
RETURNS trigger
LANGUAGE plpgsql
AS '
BEGIN
    IF NEW.delivery_state <> ''PENDING''
       OR NEW.attempt_count <> 0
       OR NEW.last_attempt_at IS NOT NULL
       OR NEW.foundation_content_sha256 IS NOT NULL
       OR NEW.delivered_at IS NOT NULL
       OR NEW.hold_code IS NOT NULL
       OR NEW.held_at IS NOT NULL THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_INITIAL_STATE_INVALID'';
    END IF;
    RETURN NEW;
END;
';

CREATE TRIGGER tia_tool_audit_outbox_insert_guard
BEFORE INSERT ON tia_tool_audit_outbox
FOR EACH ROW EXECUTE FUNCTION tia_guard_tool_audit_outbox_insert();

CREATE OR REPLACE FUNCTION tia_guard_tool_audit_outbox_update()
RETURNS trigger
LANGUAGE plpgsql
AS '
BEGIN
    IF ROW(
        OLD.outbox_id, OLD.transition_key_sha256, OLD.source_system,
        OLD.source_event_id, OLD.schema_version, OLD.immutable_content, OLD.created_at
    ) IS DISTINCT FROM ROW(
        NEW.outbox_id, NEW.transition_key_sha256, NEW.source_system,
        NEW.source_event_id, NEW.schema_version, NEW.immutable_content, NEW.created_at
    ) THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_SOURCE_PREIMAGE_IMMUTABLE'';
    END IF;

    IF NEW.attempt_count < OLD.attempt_count
       OR (OLD.last_attempt_at IS NOT NULL AND
           (NEW.last_attempt_at IS NULL OR NEW.last_attempt_at < OLD.last_attempt_at)) THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_ATTEMPT_METADATA_NOT_MONOTONIC'';
    END IF;

    IF OLD.delivery_state = NEW.delivery_state THEN
        IF ROW(
            OLD.foundation_content_sha256, OLD.delivered_at, OLD.hold_code, OLD.held_at
        ) IS DISTINCT FROM ROW(
            NEW.foundation_content_sha256, NEW.delivered_at, NEW.hold_code, NEW.held_at
        ) THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_TERMINAL_METADATA_IMMUTABLE'';
        END IF;
        IF OLD.delivery_state <> ''PENDING''
           AND ROW(OLD.attempt_count, OLD.last_attempt_at)
               IS DISTINCT FROM ROW(NEW.attempt_count, NEW.last_attempt_at) THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_TERMINAL_ATTEMPTS_IMMUTABLE'';
        END IF;
        RETURN NEW;
    END IF;

    IF OLD.delivery_state <> ''PENDING'' THEN
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_TERMINAL_STATE_IMMUTABLE'';
    END IF;

    IF NEW.delivery_state = ''DELIVERED'' THEN
        IF NEW.foundation_content_sha256 IS NULL
           OR NEW.delivered_at IS NULL
           OR NEW.hold_code IS NOT NULL
           OR NEW.held_at IS NOT NULL THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_DELIVERED_METADATA_INVALID'';
        END IF;
    ELSIF NEW.delivery_state = ''QUARANTINED'' THEN
        IF NEW.foundation_content_sha256 IS NOT NULL
           OR NEW.delivered_at IS NOT NULL
           OR NEW.hold_code IS NULL
           OR NEW.held_at IS NULL THEN
            RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_QUARANTINE_METADATA_INVALID'';
        END IF;
    ELSE
        RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_STATE_TRANSITION_INVALID'';
    END IF;
    RETURN NEW;
END;
';

CREATE TRIGGER tia_tool_audit_outbox_update_guard
BEFORE UPDATE ON tia_tool_audit_outbox
FOR EACH ROW EXECUTE FUNCTION tia_guard_tool_audit_outbox_update();

CREATE OR REPLACE FUNCTION tia_reject_tool_audit_outbox_delete()
RETURNS trigger
LANGUAGE plpgsql
AS '
BEGIN
    RAISE EXCEPTION ''TIA_TOOL_AUDIT_OUTBOX_DELETE_FORBIDDEN'';
END;
';

CREATE TRIGGER tia_tool_audit_outbox_delete_guard
BEFORE DELETE ON tia_tool_audit_outbox
FOR EACH ROW EXECUTE FUNCTION tia_reject_tool_audit_outbox_delete();
