"""PostgreSQL workload-credential replay guard.

Schema initialization intentionally joins the caller's current transaction and
never commits or rolls it back. Each consume call requires an idle connection
and owns its independent cleanup + unique insert commit boundary, matching the
Foundation SQLite reference contract.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .trusted_identity import WorkloadCredentialReplayStore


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
        # psycopg autocommit connections need an explicit caller-owned BEGIN so
        # DDL remains uncommitted until the caller commits/rolls back.
        if getattr(connection, "autocommit", False) and connection.info.transaction_status == 0:
            connection.execute("BEGIN")
        with connection.cursor() as cur:
            cur.execute(
                """CREATE TABLE IF NOT EXISTS workload_credential_replays (
                    issuer TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    credential_id TEXT NOT NULL,
                    expires_at BIGINT NOT NULL,
                    PRIMARY KEY (issuer,subject,credential_id)
                )"""
            )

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
