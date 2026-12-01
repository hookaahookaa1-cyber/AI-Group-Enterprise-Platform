"""Checksummed schema baseline for Foundation principal workforce identities."""


def _principal_identity_migrations():
    # Import lazily because ai_group_platform.__init__ composes Foundation/TIA.
    from ai_group_platform.schema_migrations import SchemaMigration

    return (
        SchemaMigration(
            version=1,
            name="baseline_principal_identities",
            statements=(
                """
                CREATE TABLE IF NOT EXISTS principal_identities (
                    identity_id TEXT PRIMARY KEY,
                    employee_id TEXT NOT NULL UNIQUE,
                    principal_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    FOREIGN KEY(employee_id) REFERENCES employees(employee_id)
                )
                """,
            ),
            verification_queries=(
                """
                SELECT COUNT(*)=4
                   AND SUM(cid=0 AND name='identity_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=1 AND dflt_value IS NULL)=1
                   AND SUM(cid=1 AND name='employee_id' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=2 AND name='principal_type' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=3 AND name='status' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                FROM pragma_table_info('principal_identities')
                """,
                """
                SELECT COUNT(*)=2 AND SUM("unique"=1)=2
                   AND SUM(origin='pk')=1 AND SUM(origin='u')=1
                FROM pragma_index_list('principal_identities')
                """,
                """
                SELECT COUNT(*)=1
                FROM pragma_index_list('principal_identities') AS indexes
                WHERE indexes."unique"=1 AND indexes.origin='u'
                  AND (SELECT COUNT(*) FROM pragma_index_info(indexes.name))=1
                  AND (SELECT COUNT(*) FROM pragma_index_info(indexes.name)
                       WHERE seqno=0 AND name='employee_id')=1
                """,
                """
                SELECT COUNT(*)=1
                   AND SUM("table"='employees' AND "from"='employee_id'
                           AND "to"='employee_id' AND on_update='NO ACTION'
                           AND on_delete='NO ACTION' AND match='NONE')=1
                FROM pragma_foreign_key_list('principal_identities')
                """,
                """
                SELECT COUNT(*)=0
                FROM sqlite_master
                WHERE type='trigger' AND tbl_name='principal_identities'
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM sqlite_master
                    WHERE type='table' AND name='principal_identities'
                      AND upper(sql) LIKE '%CHECK%'
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM principal_identities
                    WHERE typeof(identity_id)<>'text'
                       OR typeof(employee_id)<>'text'
                       OR typeof(principal_type)<>'text'
                       OR typeof(status)<>'text'
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM principal_identities
                    WHERE status NOT IN (
                        'planned', 'provisioned', 'active', 'suspended', 'revoked'
                    )
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1
                    FROM principal_identities p
                    LEFT JOIN employees e ON e.employee_id=p.employee_id
                    WHERE e.employee_id IS NULL
                )
                """,
            ),
        ),
    )


def prepare_principal_identity_schema(connection) -> None:
    """Apply or read-only verify the principal identity schema component."""
    from ai_group_platform.schema_migrations import SQLiteSchemaMigrationRunner

    runner = SQLiteSchemaMigrationRunner(connection)
    migrations = _principal_identity_migrations()
    if connection.in_transaction:
        runner.verify("group_foundation.principal_identities", migrations)
    else:
        runner.apply("group_foundation.principal_identities", migrations)
