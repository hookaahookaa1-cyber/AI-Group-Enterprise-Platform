# Supabase W1 S1/S2 — Test Results

**Final conformance run:** https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48464677805  
**Branch:** `test/w1-supabase-s1-s2`  
**Final tested commit:** `cf27f609204503c8e32b508c790012ad1908760e`  
**Target:** disposable Supabase project `AI-Group-W1-Test` (`vbecvsoguniwydhselvt`)  
**Result:** PASS for the defined S1/S2 test scope only. The final workflow run also includes the logical backup/restore probe and passed all steps.

## Evidence

- GitHub Actions conformance job completed successfully.
- Migration preview succeeded and identified both expected migrations.
- Both migrations applied successfully.
- A second `supabase db push` reported: `Remote database is up to date.`
- Pytest result: `16 passed in 52.39s` in the final run.
- Supabase migration history confirms:
  - `20261210010000_w1_s1_s2_test_schema`
  - `20261210020000_w1_s1_s2_schema_evolution`
- Live schema inspection confirms all four expected tables and the `result_state` CHECK constraint.

## Scope and limitations

The seven passing tests cover the implemented concurrent idempotency, compare-and-swap, atomic rollback, duplicate event identity, post-commit acknowledgement reconciliation, and server-side PostgreSQL backend termination before commit (which verified that the uncommitted audit/outbox pair rolled back atomically).

The post-commit acknowledgement-loss case is a controlled application-level simulation. It is not a network-level lost-COMMIT fault injection. The added backend-termination probe kills a real PostgreSQL backend before COMMIT; it does not simulate loss of the network acknowledgement after a successful COMMIT. These tests do not prove the production application repository adapter, failover behavior, connection-pool exhaustion, backup/restore, or the full Foundation audit/witness and authorization contracts. The separate logical backup/restore evidence is documented in [SUPABASE_W1_BACKUP_RESTORE_RESULTS.md](SUPABASE_W1_BACKUP_RESTORE_RESULTS.md).

## Security observation

Supabase's table inspection returned an advisory that RLS is disabled on the four `w1_test` tables. This is a synthetic, disposable test schema; no real application data was inserted. Do not expose this schema through the Data API or use it for production. RLS remediation has deliberately not been auto-applied because enabling RLS without a reviewed policy can block intended test access. Confirm schema exposure and decide the test-only access policy before any broader use.

## Cleanup verification

- Added cleanup migration \`20261210031327_w1_s1_s2_test_cleanup.sql\` to drop only the disposable \`w1_test\` schema.
- Final workflow recreates the isolated schema only for the probes, then drops it in an \`if: always()\` cleanup step.
- Final conformance run #16 completed successfully, including the cleanup step and the logical backup/restore probe.
- Live Supabase inspection after the run returned no tables in \`w1_test\`; migration history retains all three migration records.
- The disposable Supabase project and GitHub Actions secret remain available for the next W1 test suites; no production project was touched.

## W1 status

S1/S2 and the app-schema logical backup/restore probe are passed for this isolated test harness. W1 remains OPEN: identity/authorization, audit/witness semantics, recovery under real failure modes, backup/restore, and operational security still require separate acceptance evidence. No changes were made to the primary Supabase project or `main`, and no PR was merged.
