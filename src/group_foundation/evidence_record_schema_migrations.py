"""Checksummed metadata-only baseline migration for Foundation evidence records."""


def _evidence_record_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

    return (
        SchemaMigration(
            version=1,
            name="baseline_evidence_records",
            statements=(
                """
                CREATE TABLE IF NOT EXISTS evidence_records (
                    evidence_id TEXT PRIMARY KEY,
                    evidence_ref TEXT NOT NULL UNIQUE,
                    resource_type TEXT NOT NULL,
                    resource_id TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    declared_media_type TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL CHECK(size_bytes > 0),
                    sha256 TEXT NOT NULL,
                    storage_key TEXT NOT NULL UNIQUE,
                    uploaded_by TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    verified_at TEXT,
                    verification_note TEXT NOT NULL,
                    FOREIGN KEY(uploaded_by) REFERENCES employees(employee_id)
                )
                """,
            ),
            verification_queries=(
                """
                SELECT COUNT(*)=14
                   AND SUM(cid=0 AND name='evidence_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=1 AND dflt_value IS NULL)=1
                   AND SUM(cid=1 AND name='evidence_ref' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=2 AND name='resource_type' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=3 AND name='resource_id' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=4 AND name='filename' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=5 AND name='declared_media_type' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=6 AND name='size_bytes' AND type='INTEGER'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=7 AND name='sha256' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=8 AND name='storage_key' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=9 AND name='uploaded_by' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=10 AND name='status' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=11 AND name='created_at' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=12 AND name='verified_at' AND type='TEXT'
                           AND "notnull"=0 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=13 AND name='verification_note' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                FROM pragma_table_info('evidence_records')
                """,
                """
                SELECT COUNT(*)=3
                   AND SUM("unique"=1)=3
                   AND SUM(origin='pk')=1
                   AND SUM(origin='u')=2
                   AND SUM(partial=0)=3
                FROM pragma_index_list('evidence_records')
                """,
                """
                SELECT COUNT(*)=3
                   AND SUM(indexes.origin='pk' AND index_columns.seqno=0
                           AND index_columns.name='evidence_id')=1
                   AND SUM(indexes.origin='u' AND index_columns.seqno=0
                           AND index_columns.name='evidence_ref')=1
                   AND SUM(indexes.origin='u' AND index_columns.seqno=0
                           AND index_columns.name='storage_key')=1
                FROM pragma_index_list('evidence_records') AS indexes
                JOIN pragma_index_info(indexes.name) AS index_columns
                """,
                """
                SELECT COUNT(*)=1
                   AND SUM("table"='employees'
                           AND "from"='uploaded_by'
                           AND "to"='employee_id'
                           AND seq=0
                           AND on_update='NO ACTION'
                           AND on_delete='NO ACTION'
                           AND match='NONE')=1
                FROM pragma_foreign_key_list('evidence_records')
                """,
                """
                SELECT COUNT(*)=0
                FROM sqlite_master
                WHERE type='trigger' AND tbl_name='evidence_records'
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM evidence_records
                    WHERE (evidence_id IS NOT NULL AND typeof(evidence_id)<>'text')
                       OR typeof(evidence_ref)<>'text'
                       OR typeof(resource_type)<>'text'
                       OR typeof(resource_id)<>'text'
                       OR typeof(filename)<>'text'
                       OR typeof(declared_media_type)<>'text'
                       OR typeof(size_bytes)<>'integer'
                       OR size_bytes<=0
                       OR typeof(sha256)<>'text'
                       OR typeof(storage_key)<>'text'
                       OR typeof(uploaded_by)<>'text'
                       OR typeof(status)<>'text'
                       OR status NOT IN ('stored_unverified', 'integrity_verified', 'integrity_failed')
                       OR typeof(created_at)<>'text'
                       OR (verified_at IS NOT NULL AND typeof(verified_at)<>'text')
                       OR typeof(verification_note)<>'text'
                )
                """,
                "SELECT COUNT(*)=0 FROM pragma_foreign_key_check('evidence_records')",
                """
                SELECT COUNT(*)=1
                FROM sqlite_master
                WHERE type='table' AND name='evidence_records' AND sql IS NOT NULL
                """,
            ),
            preflight_name="validate_exact_legacy_evidence_records",
        ),
    )


def _evidence_record_preflight(connection) -> None:
    """Validate metadata schema and rows only; never access external evidence bytes."""
    import re

    from ai_group_platform.schema_migrations import SchemaMigrationPreconditionError

    parent = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='employees'"
    ).fetchone()
    if parent is None:
        raise SchemaMigrationPreconditionError(
            "evidence record migration requires the employees parent table"
        )

    table = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='evidence_records'"
    ).fetchone()
    if table is None:
        return

    expected = """
        CREATE TABLE evidence_records (
            evidence_id TEXT PRIMARY KEY,
            evidence_ref TEXT NOT NULL UNIQUE,
            resource_type TEXT NOT NULL,
            resource_id TEXT NOT NULL,
            filename TEXT NOT NULL,
            declared_media_type TEXT NOT NULL,
            size_bytes INTEGER NOT NULL CHECK(size_bytes > 0),
            sha256 TEXT NOT NULL,
            storage_key TEXT NOT NULL UNIQUE,
            uploaded_by TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            verified_at TEXT,
            verification_note TEXT NOT NULL,
            FOREIGN KEY(uploaded_by) REFERENCES employees(employee_id)
        )
    """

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

    if normalize(table[0]) != normalize(expected):
        raise SchemaMigrationPreconditionError(
            "legacy evidence_records DDL differs from the exact approved baseline"
        )

    actual_columns = tuple(
        (row[1], row[2].upper(), row[3], row[5], row[4])
        for row in connection.execute("PRAGMA table_info(evidence_records)").fetchall()
    )
    expected_columns = (
        ("evidence_id", "TEXT", 0, 1, None),
        ("evidence_ref", "TEXT", 1, 0, None),
        ("resource_type", "TEXT", 1, 0, None),
        ("resource_id", "TEXT", 1, 0, None),
        ("filename", "TEXT", 1, 0, None),
        ("declared_media_type", "TEXT", 1, 0, None),
        ("size_bytes", "INTEGER", 1, 0, None),
        ("sha256", "TEXT", 1, 0, None),
        ("storage_key", "TEXT", 1, 0, None),
        ("uploaded_by", "TEXT", 1, 0, None),
        ("status", "TEXT", 1, 0, None),
        ("created_at", "TEXT", 1, 0, None),
        ("verified_at", "TEXT", 0, 0, None),
        ("verification_note", "TEXT", 1, 0, None),
    )
    if actual_columns != expected_columns:
        raise SchemaMigrationPreconditionError(
            "legacy evidence_records columns or constraints differ from the exact baseline"
        )

    indexes = connection.execute("PRAGMA index_list(evidence_records)").fetchall()
    descriptors = []
    for index in indexes:
        index_columns = connection.execute(
            f"PRAGMA index_info({index[1]!r})"
        ).fetchall()
        descriptors.append((
            index[2], index[3], index[4], tuple(row[2] for row in index_columns)
        ))
    expected_indexes = sorted((
        (1, "pk", 0, ("evidence_id",)),
        (1, "u", 0, ("evidence_ref",)),
        (1, "u", 0, ("storage_key",)),
    ))
    if sorted(descriptors) != expected_indexes:
        raise SchemaMigrationPreconditionError(
            "legacy evidence_records indexes differ from the exact PK/UNIQUE contract"
        )

    actual_foreign_keys = tuple(sorted(
        (row[2], row[3], row[4], row[5], row[6], row[7])
        for row in connection.execute("PRAGMA foreign_key_list(evidence_records)").fetchall()
    ))
    expected_foreign_keys = ((
        "employees", "uploaded_by", "employee_id",
        "NO ACTION", "NO ACTION", "NONE",
    ),)
    if actual_foreign_keys != expected_foreign_keys:
        raise SchemaMigrationPreconditionError(
            "legacy evidence_records foreign key differs from the exact baseline"
        )

    if connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='trigger' AND tbl_name='evidence_records' LIMIT 1"
    ).fetchone():
        raise SchemaMigrationPreconditionError(
            "legacy evidence_records must not have triggers"
        )

    invalid = connection.execute(
        """
        SELECT 1 FROM evidence_records
        WHERE (evidence_id IS NOT NULL AND typeof(evidence_id)<>'text')
           OR typeof(evidence_ref)<>'text'
           OR typeof(resource_type)<>'text'
           OR typeof(resource_id)<>'text'
           OR typeof(filename)<>'text'
           OR typeof(declared_media_type)<>'text'
           OR typeof(size_bytes)<>'integer'
           OR size_bytes<=0
           OR typeof(sha256)<>'text'
           OR typeof(storage_key)<>'text'
           OR typeof(uploaded_by)<>'text'
           OR typeof(status)<>'text'
           OR status NOT IN ('stored_unverified', 'integrity_verified', 'integrity_failed')
           OR typeof(created_at)<>'text'
           OR (verified_at IS NOT NULL AND typeof(verified_at)<>'text')
           OR typeof(verification_note)<>'text'
        LIMIT 1
        """
    ).fetchone()
    if invalid is not None:
        raise SchemaMigrationPreconditionError(
            "legacy evidence_records contains unsupported stored values"
        )

    try:
        foreign_key_errors = connection.execute(
            "PRAGMA foreign_key_check(evidence_records)"
        ).fetchall()
    except Exception as error:
        raise SchemaMigrationPreconditionError(
            "legacy evidence uploader FK integrity could not be verified"
        ) from error
    if foreign_key_errors:
        raise SchemaMigrationPreconditionError(
            "legacy evidence records reference missing employees"
        )


def prepare_evidence_record_schema(connection) -> None:
    """Apply or read-only verify evidence metadata schema; content remains untouched."""
    from ai_group_platform.schema_migrations import SQLiteSchemaMigrationRunner

    runner = SQLiteSchemaMigrationRunner(connection)
    migrations = _evidence_record_migrations()
    if connection.in_transaction:
        runner.verify(
            "group_foundation.evidence_records",
            migrations,
            preflight=_evidence_record_preflight,
        )
    else:
        runner.apply(
            "group_foundation.evidence_records",
            migrations,
            preflight=_evidence_record_preflight,
        )
