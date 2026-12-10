# Supabase W1 — Logical Backup/Restore Test Results

**Result:** PASS for the app-owned synthetic schema logical backup/restore probe only.  
**Workflow run:** https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48464677805  
**Branch:** `test/w1-supabase-s1-s2`  
**Target source:** disposable Supabase project `AI-Group-W1-Test` (`vbecvsoguniwydhselvt`)  
**Restore target:** separate ephemeral PostgreSQL 17 container in GitHub Actions.

## What was tested

1. Recreated only the disposable `w1_test` schema in the Supabase test project.
2. Inserted deterministic synthetic idempotency, audit, and outbox records.
3. Exported only the app-owned `w1_test` schema and its data using the Supabase CLI `db dump` command.
4. Restored the dump atomically into a separate PostgreSQL 17 database.
5. Compared row counts and verified the exact marker payloads in the restored database.
6. Removed the restore container and dropped the source `w1_test` schema in the workflow's unconditional cleanup step.

## Verified evidence

- Schema export completed.
- Data export completed.
- Restore completed without SQL errors.
- Source and restored table counts matched exactly:
  - `idempotency_records`: 2
  - `cas_records`: 1
  - `audit_events`: 11
  - `outbox_events`: 1
- Exact synthetic marker payloads were verified after restore.
- The complete workflow ended successfully.
- Post-run Supabase inspection returned no tables in `w1_test`; only the three migration-history records remain.

## Important scope limits

This is a successful logical export/import test of the app-owned schema. It is **not** proof of Supabase-managed automated backups, point-in-time recovery (PITR), a full project clone, or a disaster-recovery restore into a separate hosted Supabase project.

The Supabase CLI dump intentionally excludes platform-managed schemas such as Auth and Storage and extension-managed schemas. Those services need separate recovery/continuity treatment; this test did not validate their data or configuration. See the [Supabase CLI dump reference](https://supabase.com/docs/reference/cli/supabase-db-dump).

The restore target was an ephemeral PostgreSQL container in the same CI job. It proves that the app-owned schema dump is restorable, but it does not yet prove durable off-site retention, encryption/key recovery, independent failure-domain storage, retention policy, or a scheduled restore drill.

## Free-tier evaluation

Supabase confirms that Free projects do not receive automatic daily backups or PITR; manual CLI exports are available, and the platform recommends maintaining off-site backups. The current candidate therefore requires a separate, tested process for recurring logical exports and independent off-site storage if it is to meet the group's durability requirements. Do not treat this successful CI restore as a substitute for those controls. See the [Free-plan backup FAQ](https://supabase.com/kb/faqs/platform/free-plan-backups) and [Database Backups guide](https://supabase.com/docs/guides/platform/backups).

## Security note

RLS was disabled on the four temporary `w1_test` tables while the privileged CI probes ran. The schema was removed after the run and must not be exposed through the Data API or used for production. RLS was not automatically enabled because a correct policy depends on the eventual authorization contract.

## W1 decision

This evidence satisfies only the app-schema logical dump/restore probe. W1 remains OPEN pending durable independent backup retention and restore evidence, plus identity/authorization, audit/witness, real failure-recovery, and operational-security acceptance.
