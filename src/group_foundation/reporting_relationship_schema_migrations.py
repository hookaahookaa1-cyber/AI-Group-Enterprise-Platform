"""Checksummed schema baseline for Foundation reporting relationships."""


def _reporting_relationship_migrations():
    # Import lazily because ai_group_platform.__init__ composes Foundation/TIA.
    from ai_group_platform.schema_migrations import SchemaMigration

    return (
        SchemaMigration(
            version=1,
            name="baseline_reporting_relationships",
            statements=(
                """
                CREATE TABLE IF NOT EXISTS reporting_relationships (
                    relationship_id TEXT PRIMARY KEY,
                    manager_employee_id TEXT NOT NULL,
                    report_employee_id TEXT NOT NULL,
                    group_id TEXT NOT NULL,
                    relationship_type TEXT NOT NULL,
                    active INTEGER NOT NULL,
                    CHECK(manager_employee_id <> report_employee_id),
                    UNIQUE(manager_employee_id, report_employee_id, relationship_type),
                    FOREIGN KEY(manager_employee_id) REFERENCES employees(employee_id),
                    FOREIGN KEY(report_employee_id) REFERENCES employees(employee_id),
                    FOREIGN KEY(group_id) REFERENCES groups(group_id)
                )
                """,
            ),
            verification_queries=(
                """
                SELECT COUNT(*)=6
                   AND SUM(cid=0 AND name='relationship_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=1 AND dflt_value IS NULL)=1
                   AND SUM(cid=1 AND name='manager_employee_id' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=2 AND name='report_employee_id' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=3 AND name='group_id' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=4 AND name='relationship_type' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=5 AND name='active' AND type='INTEGER'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                FROM pragma_table_info('reporting_relationships')
                """,
                """
                SELECT COUNT(*)=2 AND SUM("unique"=1)=2
                   AND SUM(origin='pk')=1 AND SUM(origin='u')=1
                FROM pragma_index_list('reporting_relationships')
                """,
                """
                SELECT COUNT(*)=1
                FROM pragma_index_list('reporting_relationships') AS indexes
                WHERE indexes."unique"=1 AND indexes.origin='u'
                  AND (SELECT COUNT(*) FROM pragma_index_info(indexes.name))=3
                  AND (SELECT COUNT(*) FROM pragma_index_info(indexes.name)
                       WHERE seqno=0 AND name='manager_employee_id')=1
                  AND (SELECT COUNT(*) FROM pragma_index_info(indexes.name)
                       WHERE seqno=1 AND name='report_employee_id')=1
                  AND (SELECT COUNT(*) FROM pragma_index_info(indexes.name)
                       WHERE seqno=2 AND name='relationship_type')=1
                """,
                """
                SELECT COUNT(*)=3
                   AND SUM("table"='employees' AND "from"='manager_employee_id'
                           AND "to"='employee_id' AND on_update='NO ACTION'
                           AND on_delete='NO ACTION' AND match='NONE')=1
                   AND SUM("table"='employees' AND "from"='report_employee_id'
                           AND "to"='employee_id' AND on_update='NO ACTION'
                           AND on_delete='NO ACTION' AND match='NONE')=1
                   AND SUM("table"='groups' AND "from"='group_id'
                           AND "to"='group_id' AND on_update='NO ACTION'
                           AND on_delete='NO ACTION' AND match='NONE')=1
                FROM pragma_foreign_key_list('reporting_relationships')
                """,
                """
                SELECT COUNT(*)=0
                FROM sqlite_master
                WHERE type='trigger' AND tbl_name='reporting_relationships'
                """,
                """
                SELECT COUNT(*)=1
                FROM sqlite_master
                WHERE type='table' AND name='reporting_relationships'
                  AND instr(sql, 'CHECK(manager_employee_id <> report_employee_id)')>0
                  AND length(upper(sql))-length(replace(upper(sql), 'CHECK(', ''))=length('CHECK(')
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM reporting_relationships
                    WHERE typeof(relationship_id)<>'text'
                       OR typeof(manager_employee_id)<>'text'
                       OR typeof(report_employee_id)<>'text'
                       OR typeof(group_id)<>'text'
                       OR typeof(relationship_type)<>'text'
                       OR typeof(active)<>'integer'
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM reporting_relationships
                    WHERE manager_employee_id=report_employee_id
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1
                    FROM reporting_relationships r
                    LEFT JOIN employees m ON m.employee_id=r.manager_employee_id
                    LEFT JOIN employees e ON e.employee_id=r.report_employee_id
                    LEFT JOIN groups g ON g.group_id=r.group_id
                    WHERE m.employee_id IS NULL OR e.employee_id IS NULL OR g.group_id IS NULL
                )
                """,
            ),
        ),
    )


def prepare_reporting_relationship_schema(connection) -> None:
    """Apply or read-only verify the reporting relationship schema component."""
    from ai_group_platform.schema_migrations import SQLiteSchemaMigrationRunner

    runner = SQLiteSchemaMigrationRunner(connection)
    migrations = _reporting_relationship_migrations()
    if connection.in_transaction:
        runner.verify("group_foundation.reporting_relationships", migrations)
    else:
        runner.apply("group_foundation.reporting_relationships", migrations)
