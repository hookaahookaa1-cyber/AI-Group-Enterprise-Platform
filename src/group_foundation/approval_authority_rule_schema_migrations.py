"""Checksummed baseline migration for Foundation approval authority rules."""


def _approval_authority_rule_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

    return (
        SchemaMigration(
            version=1,
            name="baseline_approval_authority_rules",
            statements=(
                """
                CREATE TABLE IF NOT EXISTS approval_authority_rules (
                    rule_id TEXT PRIMARY KEY,
                    action TEXT NOT NULL,
                    scope_key TEXT NOT NULL,
                    approver_type TEXT NOT NULL,
                    independent_review_required INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    approved_by TEXT NOT NULL
                )
                """,
            ),
            verification_queries=(
                """
                SELECT COUNT(*)=7
                   AND SUM(cid=0 AND name='rule_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=1 AND dflt_value IS NULL)=1
                   AND SUM(cid=1 AND name='action' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=2 AND name='scope_key' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=3 AND name='approver_type' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=4 AND name='independent_review_required' AND type='INTEGER'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=5 AND name='status' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=6 AND name='approved_by' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                FROM pragma_table_info('approval_authority_rules')
                """,
                """
                SELECT COUNT(*)=1 AND SUM("unique"=1)=1
                   AND SUM(origin='pk')=1 AND SUM(partial=0)=1
                FROM pragma_index_list('approval_authority_rules')
                """,
                """
                SELECT COUNT(*)=1
                   AND SUM(index_columns.seqno=0 AND index_columns.name='rule_id')=1
                FROM pragma_index_list('approval_authority_rules') AS indexes
                JOIN pragma_index_info(indexes.name) AS index_columns
                WHERE indexes.origin='pk'
                """,
                "SELECT COUNT(*)=0 FROM pragma_foreign_key_list('approval_authority_rules')",
                """
                SELECT COUNT(*)=0
                FROM sqlite_master
                WHERE type='trigger' AND tbl_name='approval_authority_rules'
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM approval_authority_rules
                    WHERE (rule_id IS NOT NULL AND typeof(rule_id)<>'text')
                       OR typeof(action)<>'text'
                       OR typeof(scope_key)<>'text'
                       OR typeof(approver_type)<>'text'
                       OR typeof(independent_review_required)<>'integer'
                       OR typeof(status)<>'text'
                       OR status NOT IN ('draft', 'active', 'retired')
                       OR typeof(approved_by)<>'text'
                )
                """,
                """
                SELECT COUNT(*)=1
                FROM sqlite_master
                WHERE type='table' AND name='approval_authority_rules'
                  AND sql IS NOT NULL
                """,
            ),
            preflight_name="validate_exact_legacy_approval_authority_rules",
        ),
    )


def _approval_authority_rule_preflight(connection) -> None:
    """Read-only exact legacy validation; no rule rows are rewritten."""
    import re

    from ai_group_platform.schema_migrations import SchemaMigrationPreconditionError

    table = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='approval_authority_rules'"
    ).fetchone()
    if table is None:
        return

    expected = """
        CREATE TABLE approval_authority_rules (
            rule_id TEXT PRIMARY KEY,
            action TEXT NOT NULL,
            scope_key TEXT NOT NULL,
            approver_type TEXT NOT NULL,
            independent_review_required INTEGER NOT NULL,
            status TEXT NOT NULL,
            approved_by TEXT NOT NULL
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
            "legacy approval_authority_rules DDL differs from the exact approved baseline"
        )

    actual_columns = tuple(
        (row[1], row[2].upper(), row[3], row[5], row[4])
        for row in connection.execute("PRAGMA table_info(approval_authority_rules)").fetchall()
    )
    expected_columns = (
        ("rule_id", "TEXT", 0, 1, None),
        ("action", "TEXT", 1, 0, None),
        ("scope_key", "TEXT", 1, 0, None),
        ("approver_type", "TEXT", 1, 0, None),
        ("independent_review_required", "INTEGER", 1, 0, None),
        ("status", "TEXT", 1, 0, None),
        ("approved_by", "TEXT", 1, 0, None),
    )
    if actual_columns != expected_columns:
        raise SchemaMigrationPreconditionError(
            "legacy approval_authority_rules columns or constraints differ from the exact baseline"
        )

    indexes = connection.execute("PRAGMA index_list(approval_authority_rules)").fetchall()
    if len(indexes) != 1 or indexes[0][2] != 1 or indexes[0][3] != "pk" or indexes[0][4] != 0:
        raise SchemaMigrationPreconditionError(
            "legacy approval_authority_rules must contain only its primary-key index"
        )
    index_columns = connection.execute(
        f"PRAGMA index_info({indexes[0][1]!r})"
    ).fetchall()
    if tuple(row[2] for row in index_columns) != ("rule_id",):
        raise SchemaMigrationPreconditionError(
            "legacy approval_authority_rules primary key must cover rule_id only"
        )
    if connection.execute("PRAGMA foreign_key_list(approval_authority_rules)").fetchall():
        raise SchemaMigrationPreconditionError(
            "legacy approval_authority_rules must not declare foreign keys"
        )
    if connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='trigger' AND tbl_name='approval_authority_rules' LIMIT 1"
    ).fetchone():
        raise SchemaMigrationPreconditionError(
            "legacy approval_authority_rules must not have triggers"
        )

    invalid = connection.execute(
        """
        SELECT 1 FROM approval_authority_rules
        WHERE (rule_id IS NOT NULL AND typeof(rule_id)<>'text')
           OR typeof(action)<>'text'
           OR typeof(scope_key)<>'text'
           OR typeof(approver_type)<>'text'
           OR typeof(independent_review_required)<>'integer'
           OR typeof(status)<>'text'
           OR status NOT IN ('draft', 'active', 'retired')
           OR typeof(approved_by)<>'text'
        LIMIT 1
        """
    ).fetchone()
    if invalid is not None:
        raise SchemaMigrationPreconditionError(
            "legacy approval_authority_rules contains unsupported stored values"
        )


def prepare_approval_authority_rule_schema(connection) -> None:
    """Apply or read-only verify the approval authority rule schema component."""
    from ai_group_platform.schema_migrations import SQLiteSchemaMigrationRunner

    runner = SQLiteSchemaMigrationRunner(connection)
    migrations = _approval_authority_rule_migrations()
    if connection.in_transaction:
        runner.verify(
            "group_foundation.approval_authority_rules",
            migrations,
            preflight=_approval_authority_rule_preflight,
        )
    else:
        runner.apply(
            "group_foundation.approval_authority_rules",
            migrations,
            preflight=_approval_authority_rule_preflight,
        )
