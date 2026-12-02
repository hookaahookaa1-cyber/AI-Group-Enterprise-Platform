"""Checksummed baseline migration for exact-case provider usage-overrun artifacts."""


def _provider_usage_overrun_migrations():
    from ai_group_platform.schema_migrations import SchemaMigration

    return (
        SchemaMigration(
            version=1,
            name="baseline_provider_usage_overrun_approvals",
            statements=(
                """
                CREATE TABLE IF NOT EXISTS provider_usage_overrun_approvals (
                    artifact_id TEXT PRIMARY KEY,
                    approval_request_id TEXT NOT NULL UNIQUE,
                    state TEXT NOT NULL CHECK(state IN ('pending', 'approved', 'revoked')),
                    payload_json TEXT NOT NULL,
                    FOREIGN KEY(approval_request_id) REFERENCES approval_requests(request_id)
                )
                """,
            ),
            verification_queries=(
                """
                SELECT COUNT(*)=4
                   AND SUM(cid=0 AND name='artifact_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=1 AND dflt_value IS NULL)=1
                   AND SUM(cid=1 AND name='approval_request_id' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=2 AND name='state' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=3 AND name='payload_json' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                FROM pragma_table_info('provider_usage_overrun_approvals')
                """,
                """
                SELECT COUNT(*)=2
                   AND SUM("unique"=1)=2
                   AND SUM(origin='pk')=1
                   AND SUM(origin='u')=1
                   AND SUM(partial=0)=2
                FROM pragma_index_list('provider_usage_overrun_approvals')
                """,
                """
                SELECT COUNT(*)=2
                   AND SUM(indexes.origin='pk' AND index_columns.seqno=0
                           AND index_columns.name='artifact_id')=1
                   AND SUM(indexes.origin='u' AND index_columns.seqno=0
                           AND index_columns.name='approval_request_id')=1
                FROM pragma_index_list('provider_usage_overrun_approvals') AS indexes
                JOIN pragma_index_info(indexes.name) AS index_columns
                """,
                """
                SELECT COUNT(*)=1
                   AND SUM("table"='approval_requests'
                           AND "from"='approval_request_id'
                           AND "to"='request_id'
                           AND seq=0
                           AND on_update='NO ACTION'
                           AND on_delete='NO ACTION'
                           AND match='NONE')=1
                FROM pragma_foreign_key_list('provider_usage_overrun_approvals')
                """,
                """
                SELECT COUNT(*)=0
                FROM sqlite_master
                WHERE type='trigger' AND tbl_name='provider_usage_overrun_approvals'
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM provider_usage_overrun_approvals
                    WHERE (artifact_id IS NOT NULL AND typeof(artifact_id)<>'text')
                       OR typeof(approval_request_id)<>'text'
                       OR typeof(state)<>'text'
                       OR state NOT IN ('pending', 'approved', 'revoked')
                       OR typeof(payload_json)<>'text'
                )
                """,
                """
                SELECT COUNT(*)=0
                FROM pragma_foreign_key_check('provider_usage_overrun_approvals')
                """,
                """
                SELECT COUNT(*)=1
                FROM sqlite_master
                WHERE type='table' AND name='provider_usage_overrun_approvals'
                  AND sql IS NOT NULL
                """,
            ),
            preflight_name="validate_exact_legacy_provider_usage_overrun_artifacts",
        ),
    )


def _canonical_provider_usage_payload(artifact) -> str:
    import json

    from .usage_overrun_approval import UsageOverrunApprovalState

    payload = {
        field: (
            getattr(artifact, field).value
            if field == "state" and isinstance(getattr(artifact, field), UsageOverrunApprovalState)
            else getattr(artifact, field)
        )
        for field in artifact.__dataclass_fields__
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def _provider_usage_overrun_preflight(connection) -> None:
    """Validate exact legacy DDL and payload/index consistency without mutation."""
    import json
    import re

    from ai_group_platform.schema_migrations import SchemaMigrationPreconditionError
    from .usage_overrun_approval import ProviderUsageOverrunApproval, UsageOverrunApprovalState

    parent = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='approval_requests'"
    ).fetchone()
    if parent is None:
        raise SchemaMigrationPreconditionError(
            "provider usage-overrun migration requires approval_requests"
        )

    table = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='provider_usage_overrun_approvals'"
    ).fetchone()
    if table is None:
        return

    expected = """
        CREATE TABLE provider_usage_overrun_approvals (
            artifact_id TEXT PRIMARY KEY,
            approval_request_id TEXT NOT NULL UNIQUE,
            state TEXT NOT NULL CHECK(state IN ('pending', 'approved', 'revoked')),
            payload_json TEXT NOT NULL,
            FOREIGN KEY(approval_request_id) REFERENCES approval_requests(request_id)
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
            "legacy provider_usage_overrun_approvals DDL differs from the exact approved baseline"
        )

    actual_columns = tuple(
        (row[1], row[2].upper(), row[3], row[5], row[4])
        for row in connection.execute(
            "PRAGMA table_info(provider_usage_overrun_approvals)"
        ).fetchall()
    )
    expected_columns = (
        ("artifact_id", "TEXT", 0, 1, None),
        ("approval_request_id", "TEXT", 1, 0, None),
        ("state", "TEXT", 1, 0, None),
        ("payload_json", "TEXT", 1, 0, None),
    )
    if actual_columns != expected_columns:
        raise SchemaMigrationPreconditionError(
            "legacy provider usage-overrun columns or constraints differ from the exact baseline"
        )

    indexes = connection.execute(
        "PRAGMA index_list(provider_usage_overrun_approvals)"
    ).fetchall()
    descriptors = []
    for index in indexes:
        index_columns = connection.execute(
            f"PRAGMA index_info({index[1]!r})"
        ).fetchall()
        descriptors.append((
            index[2], index[3], index[4], tuple(item[2] for item in index_columns)
        ))
    expected_indexes = sorted((
        (1, "pk", 0, ("artifact_id",)),
        (1, "u", 0, ("approval_request_id",)),
    ))
    if sorted(descriptors) != expected_indexes:
        raise SchemaMigrationPreconditionError(
            "legacy provider usage-overrun indexes differ from the exact PK/UNIQUE contract"
        )

    actual_foreign_keys = tuple(sorted(
        (row[2], row[3], row[4], row[5], row[6], row[7])
        for row in connection.execute(
            "PRAGMA foreign_key_list(provider_usage_overrun_approvals)"
        ).fetchall()
    ))
    expected_foreign_keys = ((
        "approval_requests", "approval_request_id", "request_id",
        "NO ACTION", "NO ACTION", "NONE",
    ),)
    if actual_foreign_keys != expected_foreign_keys:
        raise SchemaMigrationPreconditionError(
            "legacy provider usage-overrun foreign key differs from the exact baseline"
        )

    if connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='trigger' "
        "AND tbl_name='provider_usage_overrun_approvals' LIMIT 1"
    ).fetchone():
        raise SchemaMigrationPreconditionError(
            "legacy provider usage-overrun table must not have triggers"
        )

    try:
        rows = connection.execute(
            "SELECT artifact_id, approval_request_id, state, payload_json "
            "FROM provider_usage_overrun_approvals"
        ).fetchall()
        for row in rows:
            if (
                (row[0] is not None and not isinstance(row[0], str))
                or not isinstance(row[1], str)
                or not isinstance(row[2], str)
                or not isinstance(row[3], str)
                or row[2] not in {item.value for item in UsageOverrunApprovalState}
            ):
                raise ValueError("indexed columns have unsupported storage classes or state")
            payload = json.loads(row[3])
            if not isinstance(payload, dict):
                raise ValueError("payload_json must contain a JSON object")
            payload["state"] = UsageOverrunApprovalState(payload["state"])
            artifact = ProviderUsageOverrunApproval(**payload)
            if artifact.artifact_id != row[0]:
                raise ValueError("artifact_id index does not match canonical payload")
            if artifact.approval_request_id != row[1]:
                raise ValueError("approval_request_id index does not match canonical payload")
            if artifact.state.value != row[2]:
                raise ValueError("state index does not match canonical payload")
            if _canonical_provider_usage_payload(artifact) != row[3]:
                raise ValueError("payload_json is not in the canonical persisted representation")
    except Exception as error:
        raise SchemaMigrationPreconditionError(
            "legacy provider usage-overrun payload or indexed fields are inconsistent"
        ) from error

    try:
        foreign_key_errors = connection.execute(
            "PRAGMA foreign_key_check(provider_usage_overrun_approvals)"
        ).fetchall()
    except Exception as error:
        raise SchemaMigrationPreconditionError(
            "legacy provider usage-overrun foreign-key integrity could not be verified"
        ) from error
    if foreign_key_errors:
        raise SchemaMigrationPreconditionError(
            "legacy provider usage-overrun artifacts reference missing approval requests"
        )


def prepare_provider_usage_overrun_schema(connection) -> None:
    """Apply or read-only verify provider usage-overrun artifact persistence."""
    from ai_group_platform.schema_migrations import SQLiteSchemaMigrationRunner

    runner = SQLiteSchemaMigrationRunner(connection)
    migrations = _provider_usage_overrun_migrations()
    if connection.in_transaction:
        runner.verify(
            "group_foundation.provider_usage_overrun_approvals",
            migrations,
            preflight=_provider_usage_overrun_preflight,
        )
    else:
        runner.apply(
            "group_foundation.provider_usage_overrun_approvals",
            migrations,
            preflight=_provider_usage_overrun_preflight,
        )
