"""Checksummed schema baseline for Foundation's base workforce catalog."""


def _workforce_catalog_migrations():
    # Import lazily because ai_group_platform.__init__ composes Foundation/TIA.
    from ai_group_platform.schema_migrations import SchemaMigration

    return (
        SchemaMigration(
            version=1,
            name="baseline_departments_employees_job_roles",
            statements=(
                """
                CREATE TABLE IF NOT EXISTS departments (
                    department_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS employees (
                    employee_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    workforce_type TEXT NOT NULL
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS job_roles (
                    role_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    department_id TEXT,
                    FOREIGN KEY(department_id) REFERENCES departments(department_id)
                )
                """,
            ),
            verification_queries=(
                """
                SELECT COUNT(*)=2
                   AND SUM(cid=0 AND name='department_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=1 AND dflt_value IS NULL)=1
                   AND SUM(cid=1 AND name='name' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                FROM pragma_table_info('departments')
                """,
                """
                SELECT COUNT(*)=3
                   AND SUM(cid=0 AND name='employee_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=1 AND dflt_value IS NULL)=1
                   AND SUM(cid=1 AND name='name' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=2 AND name='workforce_type' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                FROM pragma_table_info('employees')
                """,
                """
                SELECT COUNT(*)=3
                   AND SUM(cid=0 AND name='role_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=1 AND dflt_value IS NULL)=1
                   AND SUM(cid=1 AND name='title' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=2 AND name='department_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=0 AND dflt_value IS NULL)=1
                FROM pragma_table_info('job_roles')
                """,
                """
                SELECT COUNT(*)=1 AND SUM("unique"=1)=1 AND SUM(origin='pk')=1
                FROM pragma_index_list('departments')
                """,
                """
                SELECT COUNT(*)=1 AND SUM("unique"=1)=1 AND SUM(origin='pk')=1
                FROM pragma_index_list('employees')
                """,
                """
                SELECT COUNT(*)=1 AND SUM("unique"=1)=1 AND SUM(origin='pk')=1
                FROM pragma_index_list('job_roles')
                """,
                """
                SELECT COUNT(*)=0 FROM pragma_foreign_key_list('departments')
                """,
                """
                SELECT COUNT(*)=0 FROM pragma_foreign_key_list('employees')
                """,
                """
                SELECT COUNT(*)=1
                   AND SUM("table"='departments' AND "from"='department_id'
                           AND "to"='department_id' AND on_update='NO ACTION'
                           AND on_delete='NO ACTION' AND match='NONE')=1
                FROM pragma_foreign_key_list('job_roles')
                """,
                """
                SELECT COUNT(*)=0
                FROM sqlite_master
                WHERE type='trigger'
                  AND tbl_name IN ('departments', 'employees', 'job_roles')
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM sqlite_master
                    WHERE type='table'
                      AND name IN ('departments', 'employees', 'job_roles')
                      AND upper(sql) LIKE '%CHECK%'
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM departments
                    WHERE typeof(department_id)<>'text' OR typeof(name)<>'text'
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM employees
                    WHERE typeof(employee_id)<>'text' OR typeof(name)<>'text'
                       OR typeof(workforce_type)<>'text'
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM job_roles
                    WHERE typeof(role_id)<>'text' OR typeof(title)<>'text'
                       OR (department_id IS NOT NULL AND typeof(department_id)<>'text')
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1
                    FROM job_roles r
                    LEFT JOIN departments d ON d.department_id=r.department_id
                    WHERE r.department_id IS NOT NULL AND d.department_id IS NULL
                )
                """,
            ),
        ),
    )


def prepare_workforce_catalog_schema(connection) -> None:
    """Apply or read-only verify the base workforce catalog component."""
    from ai_group_platform.schema_migrations import SQLiteSchemaMigrationRunner

    runner = SQLiteSchemaMigrationRunner(connection)
    migrations = _workforce_catalog_migrations()
    if connection.in_transaction:
        runner.verify("group_foundation.workforce_catalog", migrations)
    else:
        runner.apply("group_foundation.workforce_catalog", migrations)
