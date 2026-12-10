-- Disposable migration-pipeline verification only.
-- Creates an isolated schema; does not touch public or application schemas.
create schema if not exists pipeline_test;

create table if not exists pipeline_test.deployment_probe (
    id uuid primary key default gen_random_uuid(),
    marker text not null,
    created_at timestamptz not null default now()
);

comment on schema pipeline_test is
    'Temporary schema used only to verify GitHub Actions to Supabase migration deployment.';

comment on table pipeline_test.deployment_probe is
    'Disposable deployment-pipeline probe; safe to remove after verification.';
