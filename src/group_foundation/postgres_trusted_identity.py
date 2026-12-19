"""PostgreSQL workload-credential replay guard.

Schema initialization uses the shared checksummed migration runner. When the
connection is idle, the runner owns the apply transaction and commit; inside a
caller-owned transaction, the adapter performs verification only and never
applies DDL or commits the caller's transaction. Each consume call separately
requires an idle connection and owns its cleanup + unique-insert commit
boundary, matching the Foundation SQLite reference contract.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .trusted_identity import WorkloadCredentialReplayStore


def _workload_credential_replay_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

    return (
        SchemaMigration(
            version=1,
            name="baseline_workload_credential_replays",
            statements=(
                """CREATE TABLE IF NOT EXISTS workload_credential_replays (
                    issuer TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    credential_id TEXT NOT NULL,
                    expires_at BIGINT NOT NULL,
                    PRIMARY KEY (issuer,subject,credential_id)
                )""",
            ),
            verification_queries=(
                """SELECT COUNT(*)=4
                    AND SUM(CASE WHEN column_name='issuer' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='subject' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='credential_id' AND data_type='text' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                    AND SUM(CASE WHEN column_name='expires_at' AND data_type='bigint' AND is_nullable='NO' THEN 1 ELSE 0 END)=1
                   FROM information_schema.columns
                   WHERE table_schema=current_schema() AND table_name='workload_credential_replays'""",
                """SELECT COUNT(*)=1
                    AND COUNT(*) FILTER (
                        WHERE contype='p'
                          AND pg_get_constraintdef(oid)='PRIMARY KEY (issuer, subject, credential_id)'
                    )=1
                   FROM pg_constraint
                   WHERE conrelid=to_regclass('workload_credential_replays')""",
                """SELECT NOT EXISTS (
                    SELECT 1 FROM workload_credential_replays
                    WHERE issuer IS NULL OR btrim(issuer)=''
                       OR subject IS NULL OR btrim(subject)=''
                       OR credential_id IS NULL OR btrim(credential_id)=''
                       OR expires_at<=0
                )""",
                """SELECT NOT EXISTS (
                    SELECT 1 FROM pg_trigger
                    WHERE tgrelid=to_regclass('workload_credential_replays')
                      AND NOT tgisinternal
                )""",
            ),
        ),
    )


def _apply_or_verify_replay_migration(connection: Any) -> None:
    from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner

    runner = PostgresSchemaMigrationRunner(connection)
    migrations = _workload_credential_replay_migrations()
    if connection.info.transaction_status == 0:
        runner.apply("group_foundation.workload_credential_replays", migrations)
    else:
        runner.verify("group_foundation.workload_credential_replays", migrations)


class PostgreSQLWorkloadCredentialReplayStore(WorkloadCredentialReplayStore):
    """PostgreSQL adapter for one-time (issuer, subject, credential_id) use."""

    def __init__(self, connection: Any) -> None:
        if (
            not callable(getattr(connection, "cursor", None))
            or not callable(getattr(connection, "transaction", None))
            or not hasattr(connection, "info")
        ):
            raise TypeError("a psycopg connection is required")
        self.connection = connection
        _apply_or_verify_replay_migration(connection)

    def consume(self, issuer: str, subject: str, credential_id: str, expires_at: int) -> bool:
        if self.connection.info.transaction_status != 0:
            raise RuntimeError(
                "Workload replay consumption requires an idle connection; "
                "the replay guard owns its atomic commit boundary"
            )
        if any(not isinstance(value, str) or not value.strip() for value in (
            issuer, subject, credential_id,
        )):
            raise ValueError("issuer, subject and credential_id must be non-empty text")
        if isinstance(expires_at, bool) or not isinstance(expires_at, int) or expires_at <= 0:
            raise ValueError("expires_at must be a positive Unix timestamp")
        now = int(datetime.now(timezone.utc).timestamp())
        try:
            with self.connection.transaction():
                with self.connection.cursor() as cur:
                    cur.execute(
                        "DELETE FROM workload_credential_replays WHERE expires_at <= %s",
                        (now,),
                    )
                    cur.execute(
                        """INSERT INTO workload_credential_replays
                        (issuer,subject,credential_id,expires_at) VALUES (%s,%s,%s,%s)""",
                        (issuer, subject, credential_id, expires_at),
                    )
            return True
        except Exception as exc:
            if getattr(exc, "sqlstate", None) == "23505":
                return False
            raise
