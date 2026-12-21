-- Platform operational incidents and internal notification inbox (PostgreSQL authoritative adapters).
CREATE TABLE platform_incidents (
    incident_id TEXT PRIMARY KEY,
    business_id TEXT NOT NULL,
    service_id TEXT NOT NULL,
    fingerprint TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('CRITICAL','HIGH','MEDIUM','LOW')),
    status TEXT NOT NULL CHECK (status IN ('OPEN','ACKNOWLEDGED','MITIGATING','RESOLVED','CLOSED')),
    reason_code TEXT NOT NULL CHECK (reason_code ~ '^[A-Z][A-Z0-9_]{0,63}$'),
    opened_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    acknowledged_by TEXT,
    resolved_by TEXT,
    resolution_code TEXT
);
CREATE UNIQUE INDEX idx_platform_incident_active_fingerprint
    ON platform_incidents(business_id,service_id,fingerprint)
    WHERE status IN ('OPEN','ACKNOWLEDGED','MITIGATING');
CREATE INDEX idx_platform_incident_business_status
    ON platform_incidents(business_id,status,updated_at);

CREATE TABLE platform_incident_events (
    event_sequence BIGINT GENERATED ALWAYS AS IDENTITY UNIQUE NOT NULL,
    event_id TEXT PRIMARY KEY,
    incident_id TEXT NOT NULL REFERENCES platform_incidents(incident_id) ON DELETE RESTRICT,
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL,
    reason_code TEXT NOT NULL CHECK (reason_code ~ '^[A-Z][A-Z0-9_]{0,63}$'),
    occurred_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX idx_platform_incident_events_incident
    ON platform_incident_events(incident_id,event_sequence);

CREATE TABLE platform_internal_notifications (
    notification_id TEXT PRIMARY KEY,
    source_event_id TEXT NOT NULL,
    business_id TEXT NOT NULL,
    group_id TEXT NOT NULL,
    company_id TEXT NOT NULL,
    recipient_kind TEXT NOT NULL CHECK (recipient_kind IN ('ROLE_QUEUE','EMPLOYEE')),
    recipient_ref TEXT NOT NULL,
    incident_id TEXT NOT NULL,
    notification_type TEXT NOT NULL CHECK (notification_type ~ '^[A-Z][A-Z0-9_]{0,63}$'),
    status TEXT NOT NULL CHECK (status IN ('NEW','ACKNOWLEDGED','RESOLVED')),
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    acknowledged_by TEXT,
    resolved_by TEXT,
    resolution_code TEXT,
    version INTEGER NOT NULL DEFAULT 1 CHECK (version > 0),
    UNIQUE(source_event_id,recipient_kind,recipient_ref)
);
CREATE INDEX idx_internal_notification_inbox
    ON platform_internal_notifications(business_id,recipient_kind,recipient_ref,status,created_at);

CREATE TABLE platform_internal_notification_actions (
    action_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    notification_id TEXT NOT NULL REFERENCES platform_internal_notifications(notification_id) ON DELETE RESTRICT,
    idempotency_key TEXT NOT NULL,
    actor_employee_id TEXT NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('ACKNOWLEDGED','RESOLVED')),
    reason_code TEXT NOT NULL CHECK (length(btrim(reason_code)) BETWEEN 1 AND 64),
    occurred_at TIMESTAMPTZ NOT NULL,
    resulting_version INTEGER NOT NULL CHECK (resulting_version > 1),
    request_digest TEXT,
    UNIQUE(notification_id,idempotency_key)
);
