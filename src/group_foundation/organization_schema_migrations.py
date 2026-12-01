"""Checksummed schema baselines for Foundation's organization registry tables.

The organization hierarchy is a parent-first component. It is initialized before
the remaining registry tables, which reference these four tables.
"""


def _organization_registry_migrations():
    # Import lazily because ai_group_platform.__init__ composes Foundation/TIA.
    from ai_group_platform.schema_migrations import SchemaMigration

    return (
        SchemaMigration(
            version=1,
            name="baseline_group_company_business_legal_entity_registry",
            statements=(
                """
                CREATE TABLE IF NOT EXISTS groups (
                    group_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS companies (
                    company_id TEXT PRIMARY KEY,
                    group_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    operating_status TEXT NOT NULL,
                    UNIQUE(company_id, group_id),
                    FOREIGN KEY(group_id) REFERENCES groups(group_id)
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS businesses (
                    business_id TEXT PRIMARY KEY,
                    group_id TEXT NOT NULL,
                    company_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    operating_status TEXT NOT NULL,
                    FOREIGN KEY(group_id) REFERENCES groups(group_id),
                    FOREIGN KEY(company_id, group_id)
                        REFERENCES companies(company_id, group_id)
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS legal_entities (
                    legal_entity_id TEXT PRIMARY KEY,
                    company_id TEXT NOT NULL,
                    registered_name TEXT NOT NULL,
                    jurisdiction TEXT NOT NULL,
                    registration_evidence_ref TEXT NOT NULL,
                    FOREIGN KEY(company_id) REFERENCES companies(company_id)
                )
                """,
            ),
            verification_queries=(
                """
                SELECT COUNT(*)=2
                   AND SUM(cid=0 AND name='group_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=1 AND dflt_value IS NULL)=1
                   AND SUM(cid=1 AND name='name' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                FROM pragma_table_info('groups')
                """,
                """
                SELECT COUNT(*)=4
                   AND SUM(cid=0 AND name='company_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=1 AND dflt_value IS NULL)=1
                   AND SUM(cid=1 AND name='group_id' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=2 AND name='name' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=3 AND name='operating_status' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                FROM pragma_table_info('companies')
                """,
                """
                SELECT COUNT(*)=5
                   AND SUM(cid=0 AND name='business_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=1 AND dflt_value IS NULL)=1
                   AND SUM(cid=1 AND name='group_id' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=2 AND name='company_id' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=3 AND name='name' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=4 AND name='operating_status' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                FROM pragma_table_info('businesses')
                """,
                """
                SELECT COUNT(*)=5
                   AND SUM(cid=0 AND name='legal_entity_id' AND type='TEXT'
                           AND "notnull"=0 AND pk=1 AND dflt_value IS NULL)=1
                   AND SUM(cid=1 AND name='company_id' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=2 AND name='registered_name' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=3 AND name='jurisdiction' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                   AND SUM(cid=4 AND name='registration_evidence_ref' AND type='TEXT'
                           AND "notnull"=1 AND pk=0 AND dflt_value IS NULL)=1
                FROM pragma_table_info('legal_entities')
                """,
                """
                SELECT COUNT(*)=1 AND SUM("unique"=1)=1 AND SUM(origin='pk')=1
                FROM pragma_index_list('groups')
                """,
                """
                SELECT COUNT(*)=2 AND SUM("unique"=1)=2
                   AND SUM(origin='pk')=1 AND SUM(origin='u')=1
                FROM pragma_index_list('companies')
                """,
                """
                SELECT COUNT(*)=1 FROM pragma_index_list('companies') AS indexes
                WHERE indexes."unique"=1 AND indexes.origin='u'
                  AND (SELECT COUNT(*) FROM pragma_index_info(indexes.name))=2
                  AND (SELECT COUNT(*) FROM pragma_index_info(indexes.name)
                       WHERE seqno=0 AND name='company_id')=1
                  AND (SELECT COUNT(*) FROM pragma_index_info(indexes.name)
                       WHERE seqno=1 AND name='group_id')=1
                """,
                """
                SELECT COUNT(*)=1 AND SUM("unique"=1)=1 AND SUM(origin='pk')=1
                FROM pragma_index_list('businesses')
                """,
                """
                SELECT COUNT(*)=1 AND SUM("unique"=1)=1 AND SUM(origin='pk')=1
                FROM pragma_index_list('legal_entities')
                """,
                """
                SELECT COUNT(*)=0 FROM pragma_foreign_key_list('groups')
                """,
                """
                SELECT COUNT(*)=1
                   AND SUM("table"='groups' AND "from"='group_id' AND "to"='group_id'
                           AND on_update='NO ACTION' AND on_delete='NO ACTION'
                           AND match='NONE')=1
                FROM pragma_foreign_key_list('companies')
                """,
                """
                SELECT COUNT(*)=3
                   AND SUM("table"='groups' AND "from"='group_id' AND "to"='group_id'
                           AND on_update='NO ACTION' AND on_delete='NO ACTION'
                           AND match='NONE')=1
                   AND (
                       SELECT COUNT(*)=1
                       FROM (
                           SELECT id
                           FROM pragma_foreign_key_list('businesses')
                           WHERE "table"='companies'
                           GROUP BY id
                           HAVING COUNT(*)=2
                              AND SUM(seq=0 AND "from"='company_id' AND "to"='company_id')=1
                              AND SUM(seq=1 AND "from"='group_id' AND "to"='group_id')=1
                       )
                   )
                FROM pragma_foreign_key_list('businesses')
                """,
                """
                SELECT COUNT(*)=1
                   AND SUM("table"='companies' AND "from"='company_id' AND "to"='company_id'
                           AND on_update='NO ACTION' AND on_delete='NO ACTION'
                           AND match='NONE')=1
                FROM pragma_foreign_key_list('legal_entities')
                """,
                """
                SELECT COUNT(*)=0
                FROM sqlite_master
                WHERE type='trigger'
                  AND tbl_name IN ('groups', 'companies', 'businesses', 'legal_entities')
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM sqlite_master
                    WHERE type='table'
                      AND name IN ('groups', 'companies', 'businesses', 'legal_entities')
                      AND upper(sql) LIKE '%CHECK%'
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM groups
                    WHERE typeof(group_id)<>'text' OR typeof(name)<>'text'
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM companies
                    WHERE typeof(company_id)<>'text' OR typeof(group_id)<>'text'
                       OR typeof(name)<>'text' OR typeof(operating_status)<>'text'
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM businesses
                    WHERE typeof(business_id)<>'text' OR typeof(group_id)<>'text'
                       OR typeof(company_id)<>'text' OR typeof(name)<>'text'
                       OR typeof(operating_status)<>'text'
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1 FROM legal_entities
                    WHERE typeof(legal_entity_id)<>'text' OR typeof(company_id)<>'text'
                       OR typeof(registered_name)<>'text' OR typeof(jurisdiction)<>'text'
                       OR typeof(registration_evidence_ref)<>'text'
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1
                    FROM companies c
                    LEFT JOIN groups g ON g.group_id=c.group_id
                    WHERE g.group_id IS NULL
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1
                    FROM businesses b
                    LEFT JOIN groups g ON g.group_id=b.group_id
                    LEFT JOIN companies c
                      ON c.company_id=b.company_id AND c.group_id=b.group_id
                    WHERE g.group_id IS NULL OR c.company_id IS NULL
                )
                """,
                """
                SELECT NOT EXISTS (
                    SELECT 1
                    FROM legal_entities e
                    LEFT JOIN companies c ON c.company_id=e.company_id
                    WHERE c.company_id IS NULL
                )
                """,
            ),
        ),
    )


def prepare_organization_registry_schema(connection) -> None:
    """Apply or read-only verify the parent-first organization schema component."""
    from ai_group_platform.schema_migrations import SQLiteSchemaMigrationRunner

    runner = SQLiteSchemaMigrationRunner(connection)
    migrations = _organization_registry_migrations()
    if connection.in_transaction:
        runner.verify("group_foundation.organization_registry", migrations)
    else:
        runner.apply("group_foundation.organization_registry", migrations)
