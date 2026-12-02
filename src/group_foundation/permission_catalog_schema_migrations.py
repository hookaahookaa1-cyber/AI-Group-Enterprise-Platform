"""Checksummed baseline migration for the Foundation permission catalogue.

The migration adopts an exact legacy table without rewriting catalogue rows.
Any schema or stored-value drift fails closed before migration history commits.
"""


def _permission_catalog_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

    return (
        SchemaMigration(
            version=1,
            name="baseline_permission_catalog",
            statements=(
                """
                CREATE TABLE IF NOT EXISTS permission_catalog (
                    permission_id TEXT PRIMARY KEY,
                    description TEXT NOT NULL,
                    owner_reserved INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    approved_by TEXT NOT NULL
                )
                """,
            ),
            verification_queries=(
                """
                SELECT COUNT(*)=5
                   AND SUM(cid=0 AND name='permission_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=1 AND dflt_value IS NULL)=1
                   AND SUM(cid=1 AND name='description' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=2 AND name='owner_reserved' AND type='INTEGER'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=3 AND name='status' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=4 AND name='approved_by' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                FROM pragma_table_info('permission_catalog')
                """,
                """
                SELECT COUNT(*)=1 AND SUM("unique"=1)=1
                   AND SUM(origin='pk')=1 AND SUM(partial=0)=1
                FROM pragma_index_list('permission_catalog')
                """,
                """
                SELECT COUNT(*)=1
                   AND SUM(columns.seqno=0 AND columns.name='permission_id')=1
                FROM pragma_index_list('permission_catalog') AS indexes
                JOIN pragma_index_info(indexes.name) AS columns
                WHERE indexes.origin='pk'
                """,
                "SELECT COUNT(*)=0 FROM pragma_foreign_key_list('permission_catalog')",
                """
                SELECT COUNT(*)=0
                FROM sqlite_master
                WHERE type='trigger' AND tbl_name='permission_catalog'
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM permission_catalog
                    WHERE typeof(permission_id)<>'text'
                       OR typeof(description)<>'text'
                       OR typeof(owner_reserved)<>'integer'
                       OR typeof(status)<>'text'
                       OR typeof(approved_by)<>'text'
                       OR status NOT IN ('draft', 'active', 'retired')
                )
                """,
                """
                SELECT COUNT(*)=1
                FROM sqlite_master
                WHERE type='table' AND name='permission_catalog'
                  AND sql IS NOT NULL
                """,
            ),
            preflight_name="validate_exact_legacy_permission_catalog",
        ),
    )


def _permission_catalog_preflight(connection) -> None:
    """Read-only validation of a legacy/current table before adoption or verify."""
    import re

    from ai_group_platform.schema_migrations import SchemaMigrationPreconditionError

    table = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='permission_catalog'"
    ).fetchone()
    if table is None:
        return

    expected = (
        "CREATE TABLE permission_catalog ("
        "permission_id TEXT PRIMARY KEY,"
        "description TEXT NOT NULL,"
        "owner_reserved INTEGER NOT NULL,"
        "status TEXT NOT NULL,"
        "approved_by TEXT NOT NULL)"
    )

    def normalize(sql: str) -> str:
        return re.sub(r"\s+", "", sql).replace("\"", "").replace("`", "").replace("[", "").replace("]", "").rstrip(";").upper()

    if normalize(table[0]) != normalize(expected):
        raise SchemaMigrationPreconditionError(
            "legacy permission_catalog DDL differs from the exact approved baseline"
        )

    columns = connection.execute(
        "PRAGMA table_info(permission_catalog)"
    ).fetchall()
    expected_columns = (
        ("permission_id", "TEXT", 0, 1, None),
        ("description", "TEXT", 1, 0, None),
        ("owner_reserved", "INTEGER", 1, 0, None),
        ("status", "TEXT", 1, 0, None),
        ("approved_by", "TEXT", 1, 0, None),
    )
    actual_columns = tuple(
        (row[1], row[2].upper(), row[3], row[5], row[4]) for row in columns
    )
    if actual_columns != expected_columns:
        raise SchemaMigrationPreconditionError(
            "legacy permission_catalog columns or constraints differ from the exact baseline"
        )

    indexes = connection.execute(
        "PRAGMA index_list(permission_catalog)"
    ).fetchall()
    if len(indexes) != 1 or indexes[0][2] != 1 or indexes[0][3] != "pk" or indexes[0][4] != 0:
        raise SchemaMigrationPreconditionError(
            "legacy permission_catalog must contain only its primary-key index"
        )
    index_columns = connection.execute(
        f"PRAGMA index_info({indexes[0][1]!r})"
    ).fetchall()
    if tuple(row[2] for row in index_columns) != ("permission_id",):
        raise SchemaMigrationPreconditionError(
            "legacy permission_catalog primary key must cover permission_id only"
        )
    if connection.execute("PRAGMA foreign_key_list(permission_catalog)").fetchall():
        raise SchemaMigrationPreconditionError(
            "legacy permission_catalog must not declare foreign keys"
        )
    if connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='trigger' AND tbl_name='permission_catalog' LIMIT 1"
    ).fetchone():
        raise SchemaMigrationPreconditionError(
            "legacy permission_catalog must not have triggers"
        )

    invalid = connection.execute(
        """
        SELECT 1 FROM permission_catalog
        WHERE typeof(permission_id)<>'text'
           OR typeof(description)<>'text'
           OR typeof(owner_reserved)<>'integer'
           OR typeof(status)<>'text'
           OR typeof(approved_by)<>'text'
           OR status NOT IN ('draft', 'active', 'retired')
        LIMIT 1
        """
    ).fetchone()
    if invalid:
        raise SchemaMigrationPreconditionError(
            "legacy permission_catalog contains unsupported stored values"
        )


def prepare_permission_catalog_schema(connection) -> None:
    """Apply or read-only verify the permission catalogue schema component."""
    from ai_group_platform.schema_migrations import SQLiteSchemaMigrationRunner

    runner = SQLiteSchemaMigrationRunner(connection)
    migrations = _permission_catalog_migrations()
    if connection.in_transaction:
        runner.verify(
            "group_foundation.permission_catalog",
            migrations,
            preflight=_permission_catalog_preflight,
        )
    else:
        runner.apply(
            "group_foundation.permission_catalog",
            migrations,
            preflight=_permission_catalog_preflight,
        )
