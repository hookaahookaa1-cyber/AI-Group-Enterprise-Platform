-- Adds one deterministic marker row so the pipeline result can be verified.
insert into pipeline_test.deployment_probe (marker)
values ('github-actions-to-supabase-migration-success-check');
