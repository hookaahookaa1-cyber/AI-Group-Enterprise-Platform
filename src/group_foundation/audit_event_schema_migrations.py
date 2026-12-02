"""Checksummed baseline adoption for the legacy-compatible Foundation audit table."""


def _audit_event_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

    return (
        SchemaMigration(
            version=1,
            name="adopt_legacy_compatible_audit_events_baseline",
            statements=("SELECT 1",),
            verification_queries=(
                """
                SELECT COUNT(*)=10
                   AND SUM(name='event_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=1 AND dflt_value IS NULL)=1
                   AND SUM(name='actor_id' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(name='action' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(name='resource_type' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(name='resource_id' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(name='scope_key' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(name='outcome' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(name='reason' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(name='occurred_at' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value=(char(39)||char(39)))=1
                   AND SUM(name='correlation_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=0 AND dflt_value IS NULL)=1
                FROM pragma_table_info('audit_events')
                """,
                """
                SELECT COUNT(*)=1 AND SUM("unique"=1)=1
                   AND SUM(origin='pk')=1 AND SUM(partial=0)=1
                FROM pragma_index_list('audit_events')
                """,
                """
                SELECT COUNT(*)=1
                   AND SUM(index_columns.seqno=0 AND index_columns.name='event_id')=1
                FROM pragma_index_list('audit_events') AS indexes
                JOIN pragma_index_info(indexes.name) AS index_columns
                WHERE indexes.origin='pk'
                """,
                "SELECT COUNT(*)=0 FROM pragma_foreign_key_list('audit_events')",
                """
                SELECT COUNT(*)=0
                FROM sqlite_master
                WHERE type='trigger' AND tbl_name='audit_events'
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM audit_events
                    WHERE (event_id IS NOT NULL AND typeof(event_id)<>'text')
                       OR typeof(actor_id)<>'text'
                       OR typeof(action)<>'text'
                       OR typeof(resource_type)<>'text'
                       OR typeof(resource_id)<>'text'
                       OR typeof(scope_key)<>'text'
                       OR typeof(outcome)<>'text'
                       OR typeof(reason)<>'text'
                       OR typeof(occurred_at)<>'text'
                       OR (correlation_id IS NOT NULL AND typeof(correlation_id)<>'text')
                )
                """,
                """
                SELECT COUNT(*)=1
                FROM sqlite_master
                WHERE type='table' AND name='audit_events' AND sql IS NOT NULL
                """,
            ),
            preflight_name="validate_exact_legacy_compatible_audit_events",
        ),
    )


def _audit_event_preflight(connection) -> None:
    """Verify the completed legacy-compatible schema without touching event rows."""
    import re

    from ai_group_platform.schema_migrations import SchemaMigrationPreconditionError

    table = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='audit_events'"
    ).fetchone()
    if table is None:
        raise SchemaMigrationPreconditionError(
            "audit_events must be created by the existing Foundation compatibility initializer"
        )

    base = """
        CREATE TABLE audit_events (
            event_id TEXT PRIMARY KEY,
            actor_id TEXT NOT NULL,
            action TEXT NOT NULL,
            resource_type TEXT NOT NULL,
            resource_id TEXT NOT NULL,
            scope_key TEXT NOT NULL,
            outcome TEXT NOT NULL,
            reason TEXT NOT NULL
        )
    """
    allowed = (
        base.replace(
            "reason TEXT NOT NULL",
            "reason TEXT NOT NULL, occurred_at TEXT NOT NULL DEFAULT '', correlation_id TEXT",
        ),
        base.replace(
            "reason TEXT NOT NULL",
            "reason TEXT NOT NULL, correlation_id TEXT, occurred_at TEXT NOT NULL DEFAULT ''",
        ),
    )

    def normalize(sql: str) -> str:
        return (
            re.sub(r"\s+", "", sql)
            .replace("\"", "")
            .replace("`", "")
            .replace("[", "")
            .replace("]", "")
            .rstrip(";")
            .upper()
        )

    if normalize(table[0]) not in {normalize(item) for item in allowed}:
        raise SchemaMigrationPreconditionError(
            "audit_events DDL differs from the exact legacy-compatible ten-column baseline"
        )

    actual_columns = tuple(
        (row[1], row[2].upper(), row[3], row[5], row[4])
        for row in connection.execute("PRAGMA table_info(audit_events)").fetchall()
    )
    base_columns = (
        ("event_id", "TEXT", 0, 1, None),
        ("actor_id", "TEXT", 1, 0, None),
        ("action", "TEXT", 1, 0, None),
        ("resource_type", "TEXT", 1, 0, None),
        ("resource_id", "TEXT", 1, 0, None),
        ("scope_key", "TEXT", 1, 0, None),
        ("outcome", "TEXT", 1, 0, None),
        ("reason", "TEXT", 1, 0, None),
    )
    tails = (
        (("occurred_at", "TEXT", 1, 0, "''"), ("correlation_id", "TEXT", 0, 0, None)),
        (("correlation_id", "TEXT", 0, 0, None), ("occurred_at", "TEXT", 1, 0, "''")),
    )
    if len(actual_columns) != 10 or actual_columns[:8] != base_columns or actual_columns[8:] not in tails:
        raise SchemaMigrationPreconditionError(
            "audit_events column order, type, nullability or defaults differ from the supported baseline"
        )

    indexes = connection.execute("PRAGMA index_list(audit_events)").fetchall()
    if len(indexes) != 1 or indexes[0][2] != 1 or indexes[0][3] != "pk" or indexes[0][4] != 0:
        raise SchemaMigrationPreconditionError(
            "audit_events must contain only its event_id primary-key index"
        )
    index_columns = connection.execute(
        f"PRAGMA index_info({indexes[0][1]!r})"
    ).fetchall()
    if tuple(row[2] for row in index_columns) != ("event_id",):
        raise SchemaMigrationPreconditionError(
            "audit_events primary key must cover event_id only"
        )
    if connection.execute("PRAGMA foreign_key_list(audit_events)").fetchall():
        raise SchemaMigrationPreconditionError("audit_events must not declare foreign keys")
    if connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='trigger' AND tbl_name='audit_events' LIMIT 1"
    ).fetchone():
        raise SchemaMigrationPreconditionError(
            "audit_events must not have database triggers"
        )

    invalid = connection.execute(
        """
        SELECT 1 FROM audit_events
        WHERE (event_id IS NOT NULL AND typeof(event_id)<>'text')
           OR typeof(actor_id)<>'text'
           OR typeof(action)<>'text'
           OR typeof(resource_type)<>'text'
           OR typeof(resource_id)<>'text'
           OR typeof(scope_key)<>'text'
           OR typeof(outcome)<>'text'
           OR typeof(reason)<>'text'
           OR typeof(occurred_at)<>'text'
           OR (correlation_id IS NOT NULL AND typeof(correlation_id)<>'text')
        LIMIT 1
        """
    ).fetchone()
    if invalid is not None:
        raise SchemaMigrationPreconditionError(
            "audit_events contains unsupported stored-value classes"
        )


def prepare_audit_event_schema(connection) -> None:
    """Record and verify the final audit schema after legacy additive compatibility runs."""
    from ai_group_platform.schema_migrations import SQLiteSchemaMigrationRunner

    runner = SQLiteSchemaMigrationRunner(connection)
    migrations = _audit_event_migrations()
    if connection.in_transaction:
        runner.verify(
            "group_foundation.audit_events",
            migrations,
            preflight=_audit_event_preflight,
        )
    else:
        runner.apply(
            "group_foundation.audit_events",
            migrations,
            preflight=_audit_event_preflight,
        )
