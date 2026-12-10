# Supabase W1 S1/S2 — Isolated Conformance Test

**Status:** Execution trigger commit; verify the repository Actions secret and workflow result before treating any test as passed.  
**Branch:** `test/w1-supabase-s1-s2`  
**Target project:** `AI-Group-W1-Test` (`vbecvsoguniwydhselvt`)  
**Primary AI Group project:** explicitly out of scope.

## Scope

- S1: ordered, versioned migrations and a second `db push` to check replay/no-op behavior.
- S2: unique-key idempotency under concurrent writers, optimistic compare-and-swap, atomic rollback across audit/outbox rows, duplicate identity behavior, and post-commit acknowledgement-loss reconciliation.

The Python tests use synthetic records only. They exercise PostgreSQL behavior through independent connections. They do **not** yet prove the application's repository/unit-of-work adapter, exact Supabase CLI failure-repair semantics, network-level lost-COMMIT acknowledgement, connection-pool exhaustion, database failover, or the full Foundation audit contract.

## Secret required

Add a GitHub Actions repository secret named:

`SUPABASE_W1_TEST_DB_URL`

Its value must be the PostgreSQL URI for **only** the disposable project `AI-Group-W1-Test`. Obtain it from that project's Dashboard > Connect. Do not paste the URI or password into chat, source files, issue comments, or logs. URL-encode special characters in the password as required by the URI format.

Settings URL: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/settings/secrets/actions

## Execution

After the secret exists, push a change to this branch under `supabase/`, `tests/integration/supabase_w1/`, or the workflow file, or run the workflow manually. The workflow applies migrations, runs a second push, and executes the S2 probes.

## Pass criteria

- Both migrations are recorded and the schema is at the expected shape.
- The second migration push succeeds without reapplying or mutating the schema.
- Concurrent duplicate requests produce one row.
- Two concurrent compare-and-swap attempts from version zero produce exactly one winner.
- An injected pre-commit failure leaves neither the audit row nor the outbox row.
- Repeated insertion of the same event identity does not create duplicate rows.
- A commit whose acknowledgement is treated as lost can be reconciled by exact identity from a fresh connection.

A failed, missing, or ambiguous observation is not a pass.

## Cleanup

After evidence is captured, run a dedicated cleanup migration that drops only schema `w1_test`, verify it is absent, then remove the Actions secret and delete this disposable Supabase project. Keep the test report and migration/test harness in GitHub as reusable non-secret evidence. Do not merge this branch or touch the primary project without explicit approval.
