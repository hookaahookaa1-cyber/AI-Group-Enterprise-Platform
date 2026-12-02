"""Checksummed baseline migration for Foundation decision and policy records."""


def _governance_record_specs():
    return (
        {
            "table": "decisions",
            "id_column": "decision_id",
            "columns": (
                ("decision_id", "TEXT", 0, 1),
                ("version", "INTEGER", 1, 0),
                ("decision_type", "TEXT", 1, 0),
                ("status", "TEXT", 1, 0),
                ("scope_key", "TEXT", 1, 0),
                ("requester_id", "TEXT", 1, 0),
                ("preparer_id", "TEXT", 1, 0),
                ("reviewer_id", "TEXT", 0, 0),
                ("approver_id", "TEXT", 0, 0),
                ("content", "TEXT", 1, 0),
                ("rationale", "TEXT", 1, 0),
                ("evidence_refs", "TEXT", 1, 0),
                ("linked_requirement_ids", "TEXT", 1, 0),
                ("effective_at", "TEXT", 0, 0),
                ("expires_at", "TEXT", 0, 0),
                ("review_at", "TEXT", 0, 0),
                ("supersedes_decision_id", "TEXT", 0, 0),
                ("created_at", "TEXT", 1, 0),
                ("updated_at", "TEXT", 1, 0),
            ),
            "nullable_text": (
                "reviewer_id", "approver_id", "effective_at", "expires_at",
                "review_at", "supersedes_decision_id",
            ),
            "integer_columns": ("version",),
            "status_values": (
                "draft", "submitted", "under_review", "approved",
                "rejected", "deferred", "superseded", "withdrawn",
            ),
            "ddl": """
                CREATE TABLE IF NOT EXISTS decisions (
                    decision_id TEXT PRIMARY KEY, version INTEGER NOT NULL,
                    decision_type TEXT NOT NULL, status TEXT NOT NULL, scope_key TEXT NOT NULL,
                    requester_id TEXT NOT NULL, preparer_id TEXT NOT NULL,
                    reviewer_id TEXT, approver_id TEXT, content TEXT NOT NULL, rationale TEXT NOT NULL,
                    evidence_refs TEXT NOT NULL, linked_requirement_ids TEXT NOT NULL,
                    effective_at TEXT, expires_at TEXT, review_at TEXT,
                    supersedes_decision_id TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                )
            """,
        },
        {
            "table": "policies",
            "id_column": "policy_id",
            "columns": (
                ("policy_id", "TEXT", 0, 1),
                ("version", "INTEGER", 1, 0),
                ("title", "TEXT", 1, 0),
                ("status", "TEXT", 1, 0),
                ("scope_key", "TEXT", 1, 0),
                ("owner_id", "TEXT", 1, 0),
                ("statement", "TEXT", 1, 0),
                ("rationale", "TEXT", 1, 0),
                ("effective_at", "TEXT", 0, 0),
                ("expires_at", "TEXT", 0, 0),
                ("review_at", "TEXT", 0, 0),
                ("supersedes_policy_id", "TEXT", 0, 0),
                ("created_at", "TEXT", 1, 0),
                ("updated_at", "TEXT", 1, 0),
            ),
            "nullable_text": (
                "effective_at", "expires_at", "review_at", "supersedes_policy_id",
            ),
            "integer_columns": ("version",),
            "status_values": ("draft", "active", "inactive", "retired"),
            "ddl": """
                CREATE TABLE IF NOT EXISTS policies (
                    policy_id TEXT PRIMARY KEY, version INTEGER NOT NULL, title TEXT NOT NULL,
                    status TEXT NOT NULL, scope_key TEXT NOT NULL, owner_id TEXT NOT NULL,
                    statement TEXT NOT NULL, rationale TEXT NOT NULL,
                    effective_at TEXT, expires_at TEXT, review_at TEXT,
                    supersedes_policy_id TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                )
            """,
        },
    )


def _governance_record_verification_queries(spec):
    table = spec["table"]
    id_column = spec["id_column"]
    columns = spec["columns"]
    nullable_text = set(spec["nullable_text"])
    status_values = spec["status_values"]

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

    text_columns = [name for name, declared_type, _, _ in columns if declared_type == "TEXT"]
    invalid_types = [
        f"(\"{name}\" IS NOT NULL AND typeof(\"{name}\")<>'text')"
        if name == id_column or name in nullable_text
        else f"typeof(\"{name}\")<>'text'"
        for name in text_columns
    ]
    for name in spec["integer_columns"]:
        invalid_types.append(f"typeof(\"{name}\")<>'integer'")
    invalid_types.append(
        f"\"status\" NOT IN ({', '.join(repr(value) for value in status_values)})"
    )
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
        f"SELECT COUNT(*)=0 FROM pragma_foreign_key_list('{table}')",
        f"""
        SELECT COUNT(*)=0
        FROM sqlite_master
        WHERE type='trigger' AND tbl_name='{table}'
        """,
        storage_query,
        f"""
        SELECT COUNT(*)=1
        FROM sqlite_master
        WHERE type='table' AND name='{table}' AND sql IS NOT NULL
        """,
    )


def _governance_record_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

    specs = _governance_record_specs()
    return (
        SchemaMigration(
            version=1,
            name="baseline_governance_records",
            statements=tuple(spec["ddl"] for spec in specs),
            verification_queries=tuple(
                query
                for spec in specs
                for query in _governance_record_verification_queries(spec)
            ),
            preflight_name="validate_exact_legacy_governance_records",
        ),
    )


def _governance_record_preflight(connection) -> None:
    """Validate existing decision/policy schemas and values without rewriting rows."""
    import re

    from ai_group_platform.schema_migrations import SchemaMigrationPreconditionError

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

    for spec in _governance_record_specs():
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

        if connection.execute(f"PRAGMA foreign_key_list({table})").fetchall():
            raise SchemaMigrationPreconditionError(
                f"legacy {table} must not declare foreign keys"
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
        nullable_text = set(spec["nullable_text"])
        invalid_types = [
            f"(\"{name}\" IS NOT NULL AND typeof(\"{name}\")<>'text')"
            if name == spec["id_column"] or name in nullable_text
            else f"typeof(\"{name}\")<>'text'"
            for name in text_columns
        ]
        for name in spec["integer_columns"]:
            invalid_types.append(f"typeof(\"{name}\")<>'integer'")
        status_values = ", ".join(repr(value) for value in spec["status_values"])
        invalid_types.append(f"status NOT IN ({status_values})")
        invalid = connection.execute(
            f"SELECT 1 FROM {table} WHERE " + " OR ".join(invalid_types) + " LIMIT 1"
        ).fetchone()
        if invalid is not None:
            raise SchemaMigrationPreconditionError(
                f"legacy {table} contains unsupported stored-value classes"
            )


def prepare_governance_record_schema(connection) -> None:
    """Apply or read-only verify decision and policy record schemas."""
    from ai_group_platform.schema_migrations import SQLiteSchemaMigrationRunner

    runner = SQLiteSchemaMigrationRunner(connection)
    migrations = _governance_record_migrations()
    if connection.in_transaction:
        runner.verify(
            "group_foundation.governance_records",
            migrations,
            preflight=_governance_record_preflight,
        )
    else:
        runner.apply(
            "group_foundation.governance_records",
            migrations,
            preflight=_governance_record_preflight,
        )
