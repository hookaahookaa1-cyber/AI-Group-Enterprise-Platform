-- Disposable, synthetic-only S1/S2 conformance schema.
-- All objects are isolated under w1_test and are safe to drop with the test project.
create schema if not exists w1_test;

create table w1_test.idempotency_records (
    id uuid primary key default gen_random_uuid(),
    idempotency_key text not null unique,
    payload text not null,
    created_at timestamptz not null default now()
);

create table w1_test.cas_records (
    id uuid primary key default gen_random_uuid(),
    record_key text not null unique,
    version bigint not null default 0,
    payload text not null
);

create table w1_test.audit_events (
    id uuid primary key default gen_random_uuid(),
    source_system text not null,
    source_event_id text not null,
    immutable_content jsonb not null,
    created_at timestamptz not null default now(),
    unique (source_system, source_event_id)
);

create table w1_test.outbox_events (
    id uuid primary key default gen_random_uuid(),
    source_system text not null,
    source_event_id text not null,
    payload jsonb not null,
    created_at timestamptz not null default now(),
    unique (source_system, source_event_id),
    foreign key (source_system, source_event_id)
        references w1_test.audit_events (source_system, source_event_id)
);
