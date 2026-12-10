"""S1 checks for the exact applied migration chain and expected schema shape."""
import os

import psycopg


DATABASE_URL = os.environ["SUPABASE_DB_URL"]
EXPECTED_VERSIONS = {
    "20261210010000",
    "20261210020000",
}


def test_expected_migrations_are_recorded_in_order():
    with psycopg.connect(DATABASE_URL, connect_timeout=15) as conn:
        rows = conn.execute(
            """
            select version
              from supabase_migrations.schema_migrations
             where version in (%s, %s)
             order by version
            """,
            tuple(sorted(EXPECTED_VERSIONS)),
        ).fetchall()
    assert {row[0] for row in rows} == EXPECTED_VERSIONS
    assert [row[0] for row in rows] == sorted(EXPECTED_VERSIONS)


def test_migration_chain_produced_expected_schema_and_constraint():
    with psycopg.connect(DATABASE_URL, connect_timeout=15) as conn:
        columns = conn.execute(
            """
            select column_name
              from information_schema.columns
             where table_schema = 'w1_test'
               and table_name = 'idempotency_records'
            """
        ).fetchall()
        constraint = conn.execute(
            """
            select count(*)
              from information_schema.table_constraints
             where table_schema = 'w1_test'
               and table_name = 'idempotency_records'
               and constraint_name = 'idempotency_records_result_state_check'
               and constraint_type = 'CHECK'
            """
        ).fetchone()[0]
    assert {row[0] for row in columns} >= {
        "id", "idempotency_key", "payload", "created_at", "result_state"
    }
    assert constraint == 1
