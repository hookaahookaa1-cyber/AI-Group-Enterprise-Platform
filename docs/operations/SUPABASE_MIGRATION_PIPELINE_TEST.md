# Supabase Migration Pipeline Test

Status: disposable infrastructure test; not an application database decision.

## Isolation

- Git branch: `test/supabase-migration-pipeline`
- Supabase project: `AI-Group-Pipeline-Test`
- Supabase project ref: `ddcxdiiegpfjvcdgffkd`
- Target schema: `pipeline_test`
- Target table: `pipeline_test.deployment_probe`
- The workflow is restricted to this test branch. Do not merge this branch into `main`.

The migration does not create or modify objects in `public`, does not configure application authentication or RLS, and does not select Supabase as the authoritative AI Group persistence provider.

## One-time GitHub setup

Add a repository Actions secret named `SUPABASE_DB_URL` containing the direct PostgreSQL connection URI for the dedicated test project only. Obtain it from the Supabase Dashboard for the test project under Connect / connection string (URI). Do not paste the URI or database password into chat, commits, issues, or workflow logs.

Use the direct connection URI if available. If the local network cannot reach the direct endpoint, use the session pooler URI from the same test project. Keep the password URL-encoded as shown by Supabase.

## Run and verify

1. Add the `SUPABASE_DB_URL` Actions secret.
2. Push a change to a file under `supabase/migrations/` on this test branch, or run the workflow manually.
3. In GitHub Actions, confirm the `Deploy test migrations` job succeeds.
4. In the Supabase SQL Editor for the dedicated test project, verify: `select * from pipeline_test.deployment_probe;`

The workflow uses the Supabase CLI and applies committed migrations with `supabase db push`. It never targets the existing AI Group Supabase project.

## Cleanup after successful verification

Create and deploy a follow-up migration that drops only the disposable schema:

```sql
drop schema if exists pipeline_test cascade;
```

Then remove the GitHub Actions secret and delete the dedicated Supabase test project when the test is complete. Keep the test branch and documentation only if they are useful as a reusable template; otherwise delete the branch after preserving the result you want.
