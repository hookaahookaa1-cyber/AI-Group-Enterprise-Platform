"""Checksummed baseline migration for Business/scoped approval workflow records."""


def _approval_workflow_record_specs():
    return (
        {
            "table": "approval_requests",
            "id_column": "request_id",
            "columns": (
                ("request_id", "TEXT", 0, 1),
                ("action", "TEXT", 1, 0),
                ("scope_key", "TEXT", 1, 0),
                ("business_id", "TEXT", 1, 0),
                ("requester_id", "TEXT", 1, 0),
                ("preparer_id", "TEXT", 1, 0),
                ("status", "TEXT", 1, 0),
                ("reviewer_id", "TEXT", 0, 0),
                ("reviewer_outcome", "TEXT", 0, 0),
                ("approver_id", "TEXT", 0, 0),
                ("decision_reason", "TEXT", 1, 0),
                ("evidence_refs", "TEXT", 1, 0),
                ("created_at", "TEXT", 1, 0),
                ("updated_at", "TEXT", 1, 0),
            ),
            "foreign_keys": (("businesses", "business_id", "business_id"),),
            "nullable_text": ("reviewer_id", "reviewer_outcome", "approver_id"),
            "status_column": "status",
            "ddl": """
                CREATE TABLE IF NOT EXISTS approval_requests (
                    request_id TEXT PRIMARY KEY,
                    action TEXT NOT NULL,
                    scope_key TEXT NOT NULL,
                    business_id TEXT NOT NULL,
                    requester_id TEXT NOT NULL,
                    preparer_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    reviewer_id TEXT,
                    reviewer_outcome TEXT,
                    approver_id TEXT,
                    decision_reason TEXT NOT NULL,
                    evidence_refs TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(business_id) REFERENCES businesses(business_id)
                )
            """,
        },
        {
            "table": "scoped_approval_requests",
            "id_column": "request_id",
            "columns": (
                ("request_id", "TEXT", 0, 1),
                ("action", "TEXT", 1, 0),
                ("scope_key", "TEXT", 1, 0),
                ("group_id", "TEXT", 1, 0),
                ("company_id", "TEXT", 0, 0),
                ("requester_id", "TEXT", 1, 0),
                ("preparer_id", "TEXT", 1, 0),
                ("status", "TEXT", 1, 0),
                ("reviewer_id", "TEXT", 0, 0),
                ("reviewer_outcome", "TEXT", 0, 0),
                ("approver_id", "TEXT", 0, 0),
                ("decision_reason", "TEXT", 1, 0),
                ("evidence_refs", "TEXT", 1, 0),
                ("created_at", "TEXT", 1, 0),
                ("updated_at", "TEXT", 1, 0),
            ),
            "foreign_keys": (
                ("groups", "group_id", "group_id"),
                ("companies", "company_id", "company_id"),
            ),
            "nullable_text": ("company_id", "reviewer_id", "reviewer_outcome", "approver_id"),
            "status_column": "status",
            "ddl": """
                CREATE TABLE IF NOT EXISTS scoped_approval_requests (
                    request_id TEXT PRIMARY KEY,
                    action TEXT NOT NULL,
                    scope_key TEXT NOT NULL,
                    group_id TEXT NOT NULL,
                    company_id TEXT,
                    requester_id TEXT NOT NULL,
                    preparer_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    reviewer_id TEXT,
                    reviewer_outcome TEXT,
                    approver_id TEXT,
                    decision_reason TEXT NOT NULL,
                    evidence_refs TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(group_id) REFERENCES groups(group_id),
                    FOREIGN KEY(company_id) REFERENCES companies(company_id)
                )
            """,
        },
        {
            "table": "approvals",
            "id_column": "approval_id",
            "columns": (
                ("approval_id", "TEXT", 0, 1),
                ("action", "TEXT", 1, 0),
                ("scope_key", "TEXT", 1, 0),
                ("business_id", "TEXT", 1, 0),
                ("approver_id", "TEXT", 1, 0),
                ("approved", "INTEGER", 1, 0),
                ("preparer_id", "TEXT", 0, 0),
                ("reviewer_id", "TEXT", 0, 0),
            ),
            "foreign_keys": (("businesses", "business_id", "business_id"),),
            "nullable_text": ("preparer_id", "reviewer_id"),
            "integer_columns": ("approved",),
            "ddl": """
                CREATE TABLE IF NOT EXISTS approvals (
                    approval_id TEXT PRIMARY KEY,
                    action TEXT NOT NULL,
                    scope_key TEXT NOT NULL,
                    business_id TEXT NOT NULL,
                    approver_id TEXT NOT NULL,
                    approved INTEGER NOT NULL,
                    preparer_id TEXT,
                    reviewer_id TEXT,
                    FOREIGN KEY(business_id) REFERENCES businesses(business_id)
                )
            """,
        },
        {
            "table": "scoped_approvals",
            "id_column": "approval_id",
            "columns": (
                ("approval_id", "TEXT", 0, 1),
                ("action", "TEXT", 1, 0),
                ("scope_key", "TEXT", 1, 0),
                ("group_id", "TEXT", 1, 0),
                ("company_id", "TEXT", 0, 0),
                ("approver_id", "TEXT", 1, 0),
                ("approved", "INTEGER", 1, 0),
                ("preparer_id", "TEXT", 0, 0),
                ("reviewer_id", "TEXT", 0, 0),
            ),
            "foreign_keys": (
                ("groups", "group_id", "group_id"),
                ("companies", "company_id", "company_id"),
            ),
            "nullable_text": ("company_id", "preparer_id", "reviewer_id"),
            "integer_columns": ("approved",),
            "ddl": """
                CREATE TABLE IF NOT EXISTS scoped_approvals (
                    approval_id TEXT PRIMARY KEY,
                    action TEXT NOT NULL,
                    scope_key TEXT NOT NULL,
                    group_id TEXT NOT NULL,
                    company_id TEXT,
                    approver_id TEXT NOT NULL,
                    approved INTEGER NOT NULL,
                    preparer_id TEXT,
                    reviewer_id TEXT,
                    FOREIGN KEY(group_id) REFERENCES groups(group_id),
                    FOREIGN KEY(company_id) REFERENCES companies(company_id)
                )
            """,
        },
    )


def _approval_record_verification_queries(spec):
    table = spec["table"]
    id_column = spec["id_column"]
    columns = spec["columns"]
    foreign_keys = spec["foreign_keys"]
    nullable_text = set(spec["nullable_text"])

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

    text_columns = [name for name, declared_type, _, _ in columns if declared_type == "TEXT"]
    invalid_types = [
        f"(\"{name}\" IS NOT NULL AND typeof(\"{name}\")<>'text')"
        if name == id_column or name in nullable_text
        else f"typeof(\"{name}\")<>'text'"
        for name in text_columns
    ]
    for name in spec.get("integer_columns", ()):
        invalid_types.append(f"typeof(\"{name}\")<>'integer'")
    if spec.get("status_column"):
        invalid_types.append(
            f"\"{spec['status_column']}\" NOT IN "
            "('draft', 'submitted', 'reviewed', 'approved', 'rejected', 'withdrawn')"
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


def _approval_workflow_record_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

    specs = _approval_workflow_record_specs()
    queries = [
        query
        for spec in specs
        for query in _approval_record_verification_queries(spec)
    ]
    queries.extend((
        """
        SELECT NOT EXISTS (
            SELECT 1
            FROM approval_requests a
            JOIN scoped_approval_requests s ON a.request_id IS s.request_id
        )
        """,
        """
        SELECT NOT EXISTS (
            SELECT 1
            FROM approvals a
            JOIN scoped_approvals s ON a.approval_id IS s.approval_id
        )
        """,
    ))
    return (
        SchemaMigration(
            version=1,
            name="baseline_approval_workflow_records",
            statements=tuple(spec["ddl"] for spec in specs),
            verification_queries=tuple(queries),
            preflight_name="validate_exact_legacy_approval_workflow_records",
        ),
    )


def _approval_workflow_record_preflight(connection) -> None:
    """Read-only validation of all existing request/approval stores before adoption."""
    import re

    from ai_group_platform.schema_migrations import SchemaMigrationPreconditionError

    for parent in ("businesses", "groups", "companies"):
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
            (parent,),
        ).fetchone()
        if exists is None:
            raise SchemaMigrationPreconditionError(
                f"approval workflow record migration requires parent table {parent!r}"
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

    for spec in _approval_workflow_record_specs():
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

        text_columns = [name for name, declared_type, _, _ in spec["columns"] if declared_type == "TEXT"]
        nullable_text = set(spec["nullable_text"])
        invalid_types = [
            f"(\"{name}\" IS NOT NULL AND typeof(\"{name}\")<>'text')"
            if name == spec["id_column"] or name in nullable_text
            else f"typeof(\"{name}\")<>'text'"
            for name in text_columns
        ]
        for name in spec.get("integer_columns", ()):
            invalid_types.append(f"typeof(\"{name}\")<>'integer'")
        if spec.get("status_column"):
            invalid_types.append(
                f"\"{spec['status_column']}\" NOT IN "
                "('draft', 'submitted', 'reviewed', 'approved', 'rejected', 'withdrawn')"
            )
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

    for left, right, id_column, label in (
        ("approval_requests", "scoped_approval_requests", "request_id", "approval request"),
        ("approvals", "scoped_approvals", "approval_id", "approval"),
    ):
        left_exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (left,)
        ).fetchone()
        right_exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (right,)
        ).fetchone()
        if left_exists is not None and right_exists is not None:
            duplicate = connection.execute(
                f"SELECT 1 FROM {left} a JOIN {right} b ON a.{id_column} IS b.{id_column} LIMIT 1"
            ).fetchone()
            if duplicate is not None:
                raise SchemaMigrationPreconditionError(
                    f"legacy {label} identifier is duplicated across scoped stores"
                )


def prepare_approval_workflow_record_schema(connection) -> None:
    """Apply or read-only verify the four-table approval workflow record component."""
    from ai_group_platform.schema_migrations import SQLiteSchemaMigrationRunner

    runner = SQLiteSchemaMigrationRunner(connection)
    migrations = _approval_workflow_record_migrations()
    if connection.in_transaction:
        runner.verify(
            "group_foundation.approval_workflow_records",
            migrations,
            preflight=_approval_workflow_record_preflight,
        )
    else:
        runner.apply(
            "group_foundation.approval_workflow_records",
            migrations,
            preflight=_approval_workflow_record_preflight,
        )
