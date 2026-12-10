#!/usr/bin/env bash
set -euo pipefail

: "${SUPABASE_DB_URL:?SUPABASE_DB_URL is required}"

container_name="w1-restore-target"
restore_password="w1-restore-only-password"
restore_db="w1_restore"

cleanup() {
  docker rm -f "$container_name" >/dev/null 2>&1 || true
  rm -f roles.sql schema.sql data.sql
}
trap cleanup EXIT

docker rm -f "$container_name" >/dev/null 2>&1 || true
docker run -d --name "$container_name" \
  -e POSTGRES_PASSWORD="$restore_password" \
  -e POSTGRES_DB="$restore_db" \
  -p 127.0.0.1:5433:5432 \
  postgres:17

ready=0
for _ in $(seq 1 40); do
  if docker exec "$container_name" pg_isready -U postgres -d "$restore_db" >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 2
done
test "$ready" = "1"

# Seed known synthetic rows so the restore can be verified independently.
python - <<'PY'
import os
import psycopg

url = os.environ["SUPABASE_DB_URL"]
with psycopg.connect(url) as conn:
    conn.execute(
        """
        insert into w1_test.idempotency_records (idempotency_key, payload)
        values ('backup-restore-probe', 'synthetic-backup-payload')
        on conflict (idempotency_key) do update
          set payload = excluded.payload
        """
    )
    conn.execute(
        """
        insert into w1_test.audit_events
            (source_system, source_event_id, immutable_content)
        values ('w1-backup-test', 'backup-restore-probe',
                '{"kind":"synthetic-backup-restore","version":1}'::jsonb)
        on conflict (source_system, source_event_id) do nothing
        """
    )
    conn.execute(
        """
        insert into w1_test.outbox_events
            (source_system, source_event_id, payload)
        values ('w1-backup-test', 'backup-restore-probe',
                '{"delivery":"synthetic-only"}'::jsonb)
        on conflict (source_system, source_event_id) do nothing
        """
    )
PY

# Supabase CLI applies its platform-specific dump filters; raw pg_dump is not used.
supabase db dump --db-url "$SUPABASE_DB_URL" -f roles.sql --role-only
supabase db dump --db-url "$SUPABASE_DB_URL" -f schema.sql
supabase db dump --db-url "$SUPABASE_DB_URL" -f data.sql --use-copy --data-only

# Recreate Supabase platform roles referenced by grants in the exported custom schema.
# These are inert NOLOGIN roles in the isolated restore target, not live credentials.
docker exec "$container_name" psql --set ON_ERROR_STOP=1 -U postgres -d "$restore_db" \
  -c 'CREATE ROLE anon NOLOGIN;
      CREATE ROLE authenticated NOLOGIN;
      CREATE ROLE authenticator NOLOGIN;
      CREATE ROLE dashboard_user NOLOGIN;
      CREATE ROLE pgbouncer NOLOGIN;
      CREATE ROLE service_role NOLOGIN;
      CREATE ROLE supabase_admin NOLOGIN;
      CREATE ROLE supabase_auth_admin NOLOGIN;
      CREATE ROLE supabase_etl_admin NOLOGIN;
      CREATE ROLE supabase_privileged_role NOLOGIN;
      CREATE ROLE supabase_read_only_user NOLOGIN;
      CREATE ROLE supabase_realtime_admin NOLOGIN;
      CREATE ROLE supabase_replication_admin NOLOGIN;
      CREATE ROLE supabase_storage_admin NOLOGIN;'

# Restore the complete logical dump atomically into a separate PostgreSQL 17 container.
cat roles.sql schema.sql data.sql | docker exec -i "$container_name" \
  psql --single-transaction --set ON_ERROR_STOP=1 -U postgres -d "$restore_db"

# Compare table row counts and verify exact synthetic records after restore.
RESTORE_URL="postgresql://postgres:${restore_password}@127.0.0.1:5433/${restore_db}" python - <<'PY'
import os
import psycopg

source_url = os.environ["SUPABASE_DB_URL"]
restore_url = os.environ["RESTORE_URL"]
tables = (
    "idempotency_records",
    "cas_records",
    "audit_events",
    "outbox_events",
)

def counts(conn):
    return {
        table: conn.execute(f"select count(*) from w1_test.{table}").fetchone()[0]
        for table in tables
    }

with psycopg.connect(source_url) as source, psycopg.connect(restore_url) as restored:
    source_counts = counts(source)
    restored_counts = counts(restored)
    assert source_counts == restored_counts, (source_counts, restored_counts)

    idem = restored.execute(
        """
        select payload from w1_test.idempotency_records
         where idempotency_key = 'backup-restore-probe'
        """
    ).fetchone()
    audit = restored.execute(
        """
        select immutable_content from w1_test.audit_events
         where source_system = 'w1-backup-test'
           and source_event_id = 'backup-restore-probe'
        """
    ).fetchone()
    outbox = restored.execute(
        """
        select payload from w1_test.outbox_events
         where source_system = 'w1-backup-test'
           and source_event_id = 'backup-restore-probe'
        """
    ).fetchone()

    assert idem == ("synthetic-backup-payload",), idem
    assert audit == ({"kind": "synthetic-backup-restore", "version": 1},), audit
    assert outbox == ({"delivery": "synthetic-only"},), outbox

print({"source_counts": source_counts, "restored_counts": restored_counts,
       "exact_synthetic_records": "verified"})
PY
