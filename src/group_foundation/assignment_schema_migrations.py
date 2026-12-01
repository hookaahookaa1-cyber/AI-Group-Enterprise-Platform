"""Checksummed Foundation assignment table and scope-trigger component."""


def _assignment_migrations():
    # Import lazily because ai_group_platform.__init__ composes Foundation/TIA.
    from ai_group_platform.schema_migrations import SchemaMigration

    return (
        SchemaMigration(
            version=1,
            name="baseline_assignments_with_group_company_business_scope",
            statements=(
                """
                CREATE TABLE IF NOT EXISTS assignments (
                    assignment_id TEXT PRIMARY KEY,
                    employee_id TEXT NOT NULL,
                    role_id TEXT NOT NULL,
                    group_id TEXT NOT NULL,
                    company_id TEXT,
                    business_id TEXT,
                    status TEXT NOT NULL,
                    FOREIGN KEY(employee_id) REFERENCES employees(employee_id),
                    FOREIGN KEY(role_id) REFERENCES job_roles(role_id),
                    FOREIGN KEY(group_id) REFERENCES groups(group_id),
                    FOREIGN KEY(company_id) REFERENCES companies(company_id),
                    FOREIGN KEY(business_id) REFERENCES businesses(business_id)
                )
                """,
                """
                CREATE TRIGGER IF NOT EXISTS assignments_scope_insert
                BEFORE INSERT ON assignments
                BEGIN
                    SELECT CASE WHEN NEW.company_id IS NOT NULL AND NOT EXISTS (
                        SELECT 1 FROM companies c
                        WHERE c.company_id=NEW.company_id AND c.group_id=NEW.group_id
                    ) THEN RAISE(ABORT, 'assignment company/group scope mismatch') END;
                    SELECT CASE WHEN NEW.business_id IS NOT NULL AND NOT EXISTS (
                        SELECT 1 FROM businesses b
                        WHERE b.business_id=NEW.business_id AND b.group_id=NEW.group_id
                          AND (NEW.company_id IS NULL OR b.company_id=NEW.company_id)
                    ) THEN RAISE(ABORT, 'assignment business scope mismatch') END;
                END
                """,
                """
                CREATE TRIGGER IF NOT EXISTS assignments_scope_update
                BEFORE UPDATE ON assignments
                BEGIN
                    SELECT CASE WHEN NEW.company_id IS NOT NULL AND NOT EXISTS (
                        SELECT 1 FROM companies c
                        WHERE c.company_id=NEW.company_id AND c.group_id=NEW.group_id
                    ) THEN RAISE(ABORT, 'assignment company/group scope mismatch') END;
                    SELECT CASE WHEN NEW.business_id IS NOT NULL AND NOT EXISTS (
                        SELECT 1 FROM businesses b
                        WHERE b.business_id=NEW.business_id AND b.group_id=NEW.group_id
                          AND (NEW.company_id IS NULL OR b.company_id=NEW.company_id)
                    ) THEN RAISE(ABORT, 'assignment business scope mismatch') END;
                END
                """,
            ),
            verification_queries=(
                """
                SELECT COUNT(*)=7
                   AND SUM(cid=0 AND name='assignment_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=1 AND dflt_value IS NULL)=1
                   AND SUM(cid=1 AND name='employee_id' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=2 AND name='role_id' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=3 AND name='group_id' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=4 AND name='company_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=5 AND name='business_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=6 AND name='status' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                FROM pragma_table_info('assignments')
                """,
                """
                SELECT COUNT(*)=1 AND SUM("unique"=1)=1 AND SUM(origin='pk')=1
                FROM pragma_index_list('assignments')
                """,
                """
                SELECT COUNT(*)=5
                   AND SUM("table"='employees' AND "from"='employee_id' AND "to"='employee_id'
                           AND on_update='NO ACTION' AND on_delete='NO ACTION' AND match='NONE')=1
                   AND SUM("table"='job_roles' AND "from"='role_id' AND "to"='role_id'
                           AND on_update='NO ACTION' AND on_delete='NO ACTION' AND match='NONE')=1
                   AND SUM("table"='groups' AND "from"='group_id' AND "to"='group_id'
                           AND on_update='NO ACTION' AND on_delete='NO ACTION' AND match='NONE')=1
                   AND SUM("table"='companies' AND "from"='company_id' AND "to"='company_id'
                           AND on_update='NO ACTION' AND on_delete='NO ACTION' AND match='NONE')=1
                   AND SUM("table"='businesses' AND "from"='business_id' AND "to"='business_id'
                           AND on_update='NO ACTION' AND on_delete='NO ACTION' AND match='NONE')=1
                FROM pragma_foreign_key_list('assignments')
                """,
                """
                SELECT COUNT(*)=0
                FROM sqlite_master
                WHERE type='trigger' AND tbl_name='assignments'
                  AND name NOT IN ('assignments_scope_insert', 'assignments_scope_update')
                """,
                """
                SELECT COUNT(*)=2
                FROM sqlite_master
                WHERE type='trigger' AND tbl_name='assignments'
                """,
                """
                SELECT COUNT(*)=1
                FROM sqlite_master
                WHERE type='trigger' AND name='assignments_scope_insert'
                  AND tbl_name='assignments'
                  AND instr(sql, 'BEFORE INSERT ON assignments')>0
                  AND instr(sql, 'NEW.company_id IS NOT NULL AND NOT EXISTS')>0
                  AND instr(sql, 'c.company_id=NEW.company_id AND c.group_id=NEW.group_id')>0
                  AND instr(sql, 'assignment company/group scope mismatch')>0
                  AND instr(sql, 'NEW.business_id IS NOT NULL AND NOT EXISTS')>0
                  AND instr(sql, 'b.business_id=NEW.business_id AND b.group_id=NEW.group_id')>0
                  AND instr(sql, 'NEW.company_id IS NULL OR b.company_id=NEW.company_id')>0
                  AND instr(sql, 'assignment business scope mismatch')>0
                  AND length(sql)-length(replace(sql, 'RAISE(ABORT', ''))=2*length('RAISE(ABORT')
                """,
                """
                SELECT COUNT(*)=1
                FROM sqlite_master
                WHERE type='trigger' AND name='assignments_scope_update'
                  AND tbl_name='assignments'
                  AND instr(sql, 'BEFORE UPDATE ON assignments')>0
                  AND instr(sql, 'NEW.company_id IS NOT NULL AND NOT EXISTS')>0
                  AND instr(sql, 'c.company_id=NEW.company_id AND c.group_id=NEW.group_id')>0
                  AND instr(sql, 'assignment company/group scope mismatch')>0
                  AND instr(sql, 'NEW.business_id IS NOT NULL AND NOT EXISTS')>0
                  AND instr(sql, 'b.business_id=NEW.business_id AND b.group_id=NEW.group_id')>0
                  AND instr(sql, 'NEW.company_id IS NULL OR b.company_id=NEW.company_id')>0
                  AND instr(sql, 'assignment business scope mismatch')>0
                  AND length(sql)-length(replace(sql, 'RAISE(ABORT', ''))=2*length('RAISE(ABORT')
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM sqlite_master
                    WHERE type='table' AND name='assignments'
                      AND upper(sql) LIKE '%CHECK%'
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM assignments
                    WHERE typeof(assignment_id)<>'text'
                       OR typeof(employee_id)<>'text'
                       OR typeof(role_id)<>'text'
                       OR typeof(group_id)<>'text'
                       OR typeof(status)<>'text'
                       OR (company_id IS NOT NULL AND typeof(company_id)<>'text')
                       OR (business_id IS NOT NULL AND typeof(business_id)<>'text')
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM assignments
                    WHERE status NOT IN (
                        'draft', 'assigned', 'accepted', 'in_progress',
                        'pending_review', 'pending_approval', 'blocked',
                        'completed', 'cancelled'
                    )
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1
                    FROM assignments a
                    LEFT JOIN employees e ON e.employee_id=a.employee_id
                    LEFT JOIN job_roles r ON r.role_id=a.role_id
                    LEFT JOIN groups g ON g.group_id=a.group_id
                    WHERE e.employee_id IS NULL OR r.role_id IS NULL OR g.group_id IS NULL
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1
                    FROM assignments a
                    LEFT JOIN companies c
                      ON c.company_id=a.company_id AND c.group_id=a.group_id
                    WHERE a.company_id IS NOT NULL AND c.company_id IS NULL
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1
                    FROM assignments a
                    LEFT JOIN businesses b
                      ON b.business_id=a.business_id AND b.group_id=a.group_id
                     AND (a.company_id IS NULL OR b.company_id=a.company_id)
                    WHERE a.business_id IS NOT NULL AND b.business_id IS NULL
                )
                """,
            ),
        ),
    )


def prepare_assignment_schema(connection) -> None:
    """Apply or read-only verify the assignments table and scope-trigger component."""
    from ai_group_platform.schema_migrations import SQLiteSchemaMigrationRunner

    runner = SQLiteSchemaMigrationRunner(connection)
    migrations = _assignment_migrations()
    if connection.in_transaction:
        runner.verify("group_foundation.assignments", migrations)
    else:
        runner.apply("group_foundation.assignments", migrations)
