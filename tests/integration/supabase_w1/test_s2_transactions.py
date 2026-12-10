"""S2 database-behavior probes against a disposable Supabase project.

These tests verify PostgreSQL primitives only. They do not claim that the
application's provider adapter or the complete W1 contract is conformant.
"""
import os
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest
from psycopg.types.json import Jsonb


DATABASE_URL = os.environ["SUPABASE_DB_URL"]


def connect():
    return psycopg.connect(DATABASE_URL, connect_timeout=15)


def append_event_reference_probe(event_id, immutable_content):
    """Small reference probe for insert-or-exact-compare semantics; not the app adapter."""
    with connect() as conn:
        inserted = conn.execute(
            """
            insert into w1_test.audit_events
                (source_system, source_event_id, immutable_content)
            values ('w1-contract-probe', %s, %s)
            on conflict (source_system, source_event_id) do nothing
            returning id
            """,
            (event_id, Jsonb(immutable_content)),
        ).fetchone()
        if inserted is not None:
            return "inserted"

        existing = conn.execute(
            """
            select immutable_content from w1_test.audit_events
             where source_system='w1-contract-probe' and source_event_id=%s
            """,
            (event_id,),
        ).fetchone()

    if existing is None:
        return "unknown"
    return "found_match" if existing[0] == immutable_content else "found_conflict"


def test_concurrent_idempotency_key_has_one_winner():
    key = f"idem-{uuid.uuid4()}"
    barrier = threading.Barrier(8)

    def insert_once(index):
        with connect() as conn:
            barrier.wait(timeout=15)
            row = conn.execute(
                """
                insert into w1_test.idempotency_records
                    (idempotency_key, payload)
                values (%s, %s)
                on conflict (idempotency_key) do nothing
                returning id
                """,
                (key, f"payload-{index}"),
            ).fetchone()
            return row is not None

    with ThreadPoolExecutor(max_workers=8) as pool:
        winners = list(pool.map(insert_once, range(8)))

    assert sum(winners) == 1
    with connect() as conn:
        count = conn.execute(
            "select count(*) from w1_test.idempotency_records where idempotency_key=%s",
            (key,),
        ).fetchone()[0]
    assert count == 1


def test_compare_and_swap_allows_only_one_concurrent_writer():
    record_key = f"cas-{uuid.uuid4()}"
    with connect() as conn:
        record_id = conn.execute(
            "insert into w1_test.cas_records (record_key, payload) values (%s, 'initial') returning id",
            (record_key,),
        ).fetchone()[0]

    barrier = threading.Barrier(2)

    def update(payload):
        with connect() as conn:
            barrier.wait(timeout=15)
            row = conn.execute(
                """
                update w1_test.cas_records
                   set version = version + 1, payload = %s
                 where id = %s and version = 0
                returning version
                """,
                (payload, record_id),
            ).fetchone()
            return row is not None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(update, ["writer-a", "writer-b"]))

    assert sum(results) == 1
    with connect() as conn:
        version = conn.execute(
            "select version from w1_test.cas_records where id=%s", (record_id,)
        ).fetchone()[0]
    assert version == 1


def test_multi_record_transaction_rolls_back_atomically():
    event_id = f"rollback-{uuid.uuid4()}"
    with pytest.raises(RuntimeError):
        with connect() as conn:
            with conn.transaction():
                conn.execute(
                    """
                    insert into w1_test.audit_events
                        (source_system, source_event_id, immutable_content)
                    values ('w1-test', %s, '{"state":"staged"}')
                    """,
                    (event_id,),
                )
                conn.execute(
                    """
                    insert into w1_test.outbox_events
                        (source_system, source_event_id, payload)
                    values ('w1-test', %s, '{"deliver":true}')
                    """,
                    (event_id,),
                )
                raise RuntimeError("injected failure before commit")

    with connect() as conn:
        audit_count = conn.execute(
            "select count(*) from w1_test.audit_events where source_system='w1-test' and source_event_id=%s",
            (event_id,),
        ).fetchone()[0]
        outbox_count = conn.execute(
            "select count(*) from w1_test.outbox_events where source_system='w1-test' and source_event_id=%s",
            (event_id,),
        ).fetchone()[0]
    assert audit_count == 0
    assert outbox_count == 0


def test_duplicate_event_identity_same_content_is_one_row():
    event_id = f"duplicate-{uuid.uuid4()}"
    content = {
        "actor": "synthetic-actor",
        "actor_kind": "human",
        "scope": "company:test",
        "action": "synthetic-action",
        "resource": "record:test",
        "outcome": "ok",
        "source_time": "2026-12-10T00:00:00Z",
        "correlation": "corr:test",
    }

    assert append_event_reference_probe(event_id, content) == "inserted"
    assert append_event_reference_probe(event_id, content) == "found_match"

    with connect() as conn:
        row = conn.execute(
            """
            select count(*), min(immutable_content::text)
              from w1_test.audit_events
             where source_system='w1-contract-probe' and source_event_id=%s
            """,
            (event_id,),
        ).fetchone()
    assert row[0] == 1
    assert row[1] is not None


@pytest.mark.parametrize(
    ("field", "changed_value"),
    [
        ("actor", "different-actor"),
        ("actor_kind", "service"),
        ("scope", "company:other"),
        ("action", "different-action"),
        ("resource", "record:other"),
        ("outcome", "rejected"),
        ("source_time", "2026-12-10T00:01:00Z"),
        ("correlation", "corr:other"),
    ],
)
def test_same_event_identity_changed_immutable_content_is_conflict(field, changed_value):
    event_id = f"conflict-{uuid.uuid4()}"
    original = {
        "actor": "synthetic-actor",
        "actor_kind": "human",
        "scope": "company:test",
        "action": "synthetic-action",
        "resource": "record:test",
        "outcome": "ok",
        "source_time": "2026-12-10T00:00:00Z",
        "correlation": "corr:test",
    }
    changed = {**original, field: changed_value}

    assert append_event_reference_probe(event_id, original) == "inserted"
    assert append_event_reference_probe(event_id, changed) == "found_conflict"

    with connect() as conn:
        row = conn.execute(
            """
            select immutable_content
              from w1_test.audit_events
             where source_system='w1-contract-probe' and source_event_id=%s
            """,
            (event_id,),
        ).fetchone()
    assert row is not None
    assert row[0] == original


def test_backend_termination_before_commit_rolls_back_audit_and_outbox():
    """Kill the actual PostgreSQL backend before COMMIT and verify atomic rollback."""
    event_id = f"backend-kill-{uuid.uuid4()}"
    victim = connect()
    try:
        backend_pid = victim.execute("select pg_backend_pid()").fetchone()[0]
        victim.execute(
            """
            insert into w1_test.audit_events
                (source_system, source_event_id, immutable_content)
            values ('w1-backend-kill', %s, '{"state":"uncommitted"}')
            """,
            (event_id,),
        )
        victim.execute(
            """
            insert into w1_test.outbox_events
                (source_system, source_event_id, payload)
            values ('w1-backend-kill', %s, '{"deliver":true}')
            """,
            (event_id,),
        )

        with connect() as killer:
            terminated = killer.execute(
                "select pg_terminate_backend(%s)", (backend_pid,)
            ).fetchone()[0]
        assert terminated is True

        with pytest.raises(psycopg.OperationalError):
            victim.commit()
    finally:
        victim.close()

    # A new session must observe neither half of the interrupted transaction.
    with connect() as fresh:
        audit_count = fresh.execute(
            """
            select count(*) from w1_test.audit_events
             where source_system='w1-backend-kill' and source_event_id=%s
            """,
            (event_id,),
        ).fetchone()[0]
        outbox_count = fresh.execute(
            """
            select count(*) from w1_test.outbox_events
             where source_system='w1-backend-kill' and source_event_id=%s
            """,
            (event_id,),
        ).fetchone()[0]
    assert audit_count == 0
    assert outbox_count == 0


def test_commit_result_can_be_reconciled_after_simulated_lost_ack():
    """Deterministic post-commit acknowledgement-loss simulation, not a network fault."""
    event_id = f"ack-loss-{uuid.uuid4()}"
    with connect() as conn:
        with conn.transaction():
            conn.execute(
                """
                insert into w1_test.audit_events
                    (source_system, source_event_id, immutable_content)
                values ('w1-test', %s, '{"result":"committed"}')
                """,
                (event_id,),
            )
        # Simulate the caller losing the success response after the server commit.

    # Reconcile from a fresh connection using the exact source identity and content.
    with connect() as fresh:
        row = fresh.execute(
            """
            select immutable_content
              from w1_test.audit_events
             where source_system='w1-test' and source_event_id=%s
            """,
            (event_id,),
        ).fetchone()
    assert row is not None
    assert row[0] == {"result": "committed"}
