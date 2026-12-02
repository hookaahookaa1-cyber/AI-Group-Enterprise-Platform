"""Checksummed baseline migration for Foundation authorization grant tables.

The three existing grant families remain distinct domain gates. This component
only adopts their exact SQLite schemas and never rewrites grant rows.
"""


def _grant_table_specs():
    return (
        {
            "table": "role_permission_grants",
            "id_column": "mapping_id",
            "columns": (
                ("mapping_id", "TEXT", 0, 1),
                ("role_id", "TEXT", 1, 0),
                ("permission", "TEXT", 1, 0),
                ("group_id", "TEXT", 1, 0),
                ("company_id", "TEXT", 0, 0),
                ("business_id", "TEXT", 0, 0),
                ("approved_by", "TEXT", 1, 0),
                ("active", "INTEGER", 1, 0),
            ),
            "foreign_keys": (
                ("job_roles", "role_id", "role_id"),
                ("groups", "group_id", "group_id"),
                ("companies", "company_id", "company_id"),
                ("businesses", "business_id", "business_id"),
            ),
            "ddl": """
                CREATE TABLE IF NOT EXISTS role_permission_grants (
                    mapping_id TEXT PRIMARY KEY,
                    role_id TEXT NOT NULL,
                    permission TEXT NOT NULL,
                    group_id TEXT NOT NULL,
                    company_id TEXT,
                    business_id TEXT,
                    approved_by TEXT NOT NULL,
                    active INTEGER NOT NULL,
                    FOREIGN KEY(role_id) REFERENCES job_roles(role_id),
                    FOREIGN KEY(group_id) REFERENCES groups(group_id),
                    FOREIGN KEY(company_id) REFERENCES companies(company_id),
                    FOREIGN KEY(business_id) REFERENCES businesses(business_id)
                )
            """,
        },
        {
            "table": "permission_grants",
            "id_column": "grant_id",
            "columns": (
                ("grant_id", "TEXT", 0, 1),
                ("subject_id", "TEXT", 1, 0),
                ("permission", "TEXT", 1, 0),
                ("business_id", "TEXT", 1, 0),
                ("approved_by", "TEXT", 1, 0),
                ("active", "INTEGER", 1, 0),
            ),
            "foreign_keys": (
                ("businesses", "business_id", "business_id"),
            ),
            "ddl": """
                CREATE TABLE IF NOT EXISTS permission_grants (
                    grant_id TEXT PRIMARY KEY,
                    subject_id TEXT NOT NULL,
                    permission TEXT NOT NULL,
                    business_id TEXT NOT NULL,
                    approved_by TEXT NOT NULL,
                    active INTEGER NOT NULL,
                    FOREIGN KEY(business_id) REFERENCES businesses(business_id)
                )
            """,
        },
        {
            "table": "scoped_permission_grants",
            "id_column": "grant_id",
            "columns": (
                ("grant_id", "TEXT", 0, 1),
                ("subject_id", "TEXT", 1, 0),
                ("permission", "TEXT", 1, 0),
                ("group_id", "TEXT", 1, 0),
                ("company_id", "TEXT", 0, 0),
                ("business_id", "TEXT", 0, 0),
                ("approved_by", "TEXT", 1, 0),
                ("active", "INTEGER", 1, 0),
            ),
            "foreign_keys": (
                ("groups", "group_id", "group_id"),
                ("companies", "company_id", "company_id"),
                ("businesses", "business_id", "business_id"),
            ),
            "ddl": """
                CREATE TABLE IF NOT EXISTS scoped_permission_grants (
                    grant_id TEXT PRIMARY KEY,
                    subject_id TEXT NOT NULL,
                    permission TEXT NOT NULL,
                    group_id TEXT NOT NULL,
                    company_id TEXT,
                    business_id TEXT,
                    approved_by TEXT NOT NULL,
                    active INTEGER NOT NULL,
                    FOREIGN KEY(group_id) REFERENCES groups(group_id),
                    FOREIGN KEY(company_id) REFERENCES companies(company_id),
                    FOREIGN KEY(business_id) REFERENCES businesses(business_id)
                )
            """,
        },
    )


def _table_verification_queries(spec):
    table = spec["table"]
    id_column = spec["id_column"]
    columns = spec["columns"]
    foreign_keys = spec["foreign_keys"]

    column_checks = [
        f' SUM(cid={index} AND name=\'{name}\' AND type=\'{declared_type}\' '
        f'AND "notnull"={notnull} AND pk={pk} AND dflt_value IS NULL)=1'
        for index, (name, declared_type, notnull, pk) in enumerate(columns)
    ]
    column_query = (
        f"SELECT COUNT(*)={len(columns)} AND"
        + " AND".join(column_checks)
        + f" FROM pragma_table_info('{table}')"
    )

    fk_checks = [
        f' SUM("table"=\'{parent}\' AND "from"=\'{source}\' AND "to"=\'{target}\' '
        "AND seq=0 AND on_update='NO ACTION' AND on_delete='NO ACTION' AND match='NONE')=1"
        for parent, source, target in foreign_keys
    ]
    fk_query = (
        f"SELECT COUNT(*)={len(foreign_keys)} AND"
        + " AND".join(fk_checks)
        + f" FROM pragma_foreign_key_list('{table}')"
    )

    text_columns = [
        name for name, declared_type, _, _ in columns if declared_type == "TEXT"
    ]
    nullable_text_columns = {
        name for name, declared_type, notnull, _ in columns
        if declared_type == "TEXT" and notnull == 0 and name != id_column
    }
    invalid_types = [
        f"(\"{name}\" IS NOT NULL AND typeof(\"{name}\")<>'text')"
        if name == id_column or name in nullable_text_columns
        else f"typeof(\"{name}\")<>'text'"
        for name in text_columns
    ]
    invalid_types.append("typeof(active)<>'integer'")
    storage_query = (
        "SELECT NOT EXISTS (SELECT 1 FROM "
        + table
        + " WHERE "
        + " OR ".join(invalid_types)
        + ")"
    )

    return (
        column_query,
        f"""
        SELECT COUNT(*)=1 AND SUM("unique"=1)=1
           AND SUM(origin='pk')=1 AND SUM(partial=0)=1
        FROM pragma_index_list('{table}')
        """,
        f"""
        SELECT COUNT(*)=1 AND SUM(index_columns.seqno=0
                                  AND index_columns.name='{id_column}')=1
        FROM pragma_index_list('{table}') AS indexes
        JOIN pragma_index_info(indexes.name) AS index_columns
        WHERE indexes.origin='pk'
        """,
        fk_query,
        f"""
        SELECT COUNT(*)=0
        FROM sqlite_master
        WHERE type='trigger' AND tbl_name='{table}'
        """,
        storage_query,
        f"SELECT COUNT(*)=0 FROM pragma_foreign_key_check('{table}')",
        f"""
        SELECT COUNT(*)=1
        FROM sqlite_master
        WHERE type='table' AND name='{table}' AND sql IS NOT NULL
        """,
    )


def _authorization_grants_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

    specs = _grant_table_specs()
    return (
        SchemaMigration(
            version=1,
            name="baseline_authorization_grants",
            statements=tuple(spec["ddl"] for spec in specs),
            verification_queries=tuple(
                query
                for spec in specs
                for query in _table_verification_queries(spec)
            ),
            preflight_name="validate_exact_legacy_authorization_grants",
        ),
    )


def _authorization_grants_preflight(connection) -> None:
    """Validate existing grant tables before adoption without mutating rows."""
    import re

    from ai_group_platform.schema_migrations import SchemaMigrationPreconditionError

    required_parents = ("job_roles", "groups", "companies", "businesses")
    for parent in required_parents:
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
            (parent,),
        ).fetchone()
        if exists is None:
            raise SchemaMigrationPreconditionError(
                f"authorization grant migration requires parent table {parent!r}"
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

    for spec in _grant_table_specs():
        table = spec["table"]
        row = connection.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name=?",
            (table,),
        ).fetchone()
        if row is None:
            continue

        if normalize(row[0]) != normalize(spec["ddl"].replace("IF NOT EXISTS ", "")):
            raise SchemaMigrationPreconditionError(
                f"legacy {table} DDL differs from the exact approved baseline"
            )

        actual_columns = tuple(
            (item[1], item[2].upper(), item[3], item[5], item[4])
            for item in connection.execute(f"PRAGMA table_info({table})").fetchall()
        )
        expected_columns = tuple(
            (name, declared_type, notnull, pk, None)
            for name, declared_type, notnull, pk in spec["columns"]
        )
        if actual_columns != expected_columns:
            raise SchemaMigrationPreconditionError(
                f"legacy {table} columns or constraints differ from the exact baseline"
            )

        indexes = connection.execute(f"PRAGMA index_list({table})").fetchall()
        if (
            len(indexes) != 1
            or indexes[0][2] != 1
            or indexes[0][3] != "pk"
            or indexes[0][4] != 0
        ):
            raise SchemaMigrationPreconditionError(
                f"legacy {table} must contain only its primary-key index"
            )
        index_columns = connection.execute(
            f"PRAGMA index_info({indexes[0][1]!r})"
        ).fetchall()
        if tuple(item[2] for item in index_columns) != (spec["id_column"],):
            raise SchemaMigrationPreconditionError(
                f"legacy {table} primary key must cover {spec['id_column']} only"
            )

        actual_foreign_keys = tuple(sorted(
            (item[2], item[3], item[4], item[5], item[6], item[7])
            for item in connection.execute(f"PRAGMA foreign_key_list({table})").fetchall()
        ))
        expected_foreign_keys = tuple(sorted(
            (parent, source, target, "NO ACTION", "NO ACTION", "NONE")
            for parent, source, target in spec["foreign_keys"]
        ))
        if actual_foreign_keys != expected_foreign_keys:
            raise SchemaMigrationPreconditionError(
                f"legacy {table} foreign-key set differs from the exact approved baseline"
            )

        if connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='trigger' AND tbl_name=? LIMIT 1",
            (table,),
        ).fetchone():
            raise SchemaMigrationPreconditionError(
                f"legacy {table} must not have triggers"
            )

        text_columns = [
            name for name, declared_type, _, _ in spec["columns"]
            if declared_type == "TEXT"
        ]
        nullable_text_columns = {
            name for name, declared_type, notnull, _ in spec["columns"]
            if declared_type == "TEXT" and notnull == 0 and name != spec["id_column"]
        }
        invalid_types = [
            f"(\"{name}\" IS NOT NULL AND typeof(\"{name}\")<>'text')"
            if name == spec["id_column"] or name in nullable_text_columns
            else f"typeof(\"{name}\")<>'text'"
            for name in text_columns
        ]
        invalid_types.append("typeof(active)<>'integer'")
        invalid = connection.execute(
            f"SELECT 1 FROM {table} WHERE " + " OR ".join(invalid_types) + " LIMIT 1"
        ).fetchone()
        if invalid is not None:
            raise SchemaMigrationPreconditionError(
                f"legacy {table} contains unsupported stored-value classes"
            )

        try:
            foreign_key_errors = connection.execute(
                f"PRAGMA foreign_key_check({table})"
            ).fetchall()
        except Exception as error:
            raise SchemaMigrationPreconditionError(
                f"legacy {table} foreign-key integrity could not be verified"
            ) from error
        if foreign_key_errors:
            raise SchemaMigrationPreconditionError(
                f"legacy {table} contains rows violating its declared foreign keys"
            )


def prepare_authorization_grants_schema(connection) -> None:
    """Apply or read-only verify the three-table authorization grant component."""
    from ai_group_platform.schema_migrations import SQLiteSchemaMigrationRunner

    runner = SQLiteSchemaMigrationRunner(connection)
    migrations = _authorization_grants_migrations()
    if connection.in_transaction:
        runner.verify(
            "group_foundation.authorization_grants",
            migrations,
            preflight=_authorization_grants_preflight,
        )
    else:
        runner.apply(
            "group_foundation.authorization_grants",
            migrations,
            preflight=_authorization_grants_preflight,
        )
