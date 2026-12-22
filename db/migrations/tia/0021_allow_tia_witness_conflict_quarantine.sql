-- Extend the TIA ToolBroker source-outbox quarantine vocabulary for
-- immutable TIA EC-08 witness conflicts. Existing rows and source preimages
-- are unchanged; only the bounded terminal hold-code allowlist is extended.

ALTER TABLE tia_tool_audit_outbox
    DROP CONSTRAINT tia_tool_audit_outbox_delivery_ck;

ALTER TABLE tia_tool_audit_outbox
    ADD CONSTRAINT tia_tool_audit_outbox_delivery_ck CHECK (
        (delivery_state = 'PENDING'
         AND foundation_content_sha256 IS NULL
         AND delivered_at IS NULL
         AND hold_code IS NULL
         AND held_at IS NULL)
        OR
        (delivery_state = 'DELIVERED'
         AND foundation_content_sha256 IS NOT NULL
         AND length(foundation_content_sha256) = 64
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
             'FOUNDATION_RECEIPT_MISMATCH',
             'TIA_WITNESS_CONFLICT'
         )
         AND held_at IS NOT NULL)
    );
