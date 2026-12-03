"""Business-scoped SQLite reference repository for TIA counterparties."""

from __future__ import annotations

import json
import sqlite3

from ai_group_platform.schema_migrations import SchemaMigration, SQLiteSchemaMigrationRunner
from group_foundation.models import Scope

from .models import CounterpartyProfile, CounterpartyRole, CounterpartyStatus


class CounterpartyRepositoryError(RuntimeError):
    pass


class CounterpartyAlreadyExists(CounterpartyRepositoryError):
    pass


class CounterpartyNotFound(CounterpartyRepositoryError):
    pass


_COUNTERPARTY_SCHEMA_COMPONENT = "tia.counterparties"
_COUNTERPARTY_SCHEMA_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="baseline_tia_counterparties",
        statements=(
            """
            CREATE TABLE IF NOT EXISTS tia_counterparties (
                counterparty_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                company_id TEXT NULL,
                business_id TEXT NOT NULL,
                normalized_name TEXT NOT NULL,
                country TEXT NOT NULL,
                record_json TEXT NOT NULL,
                UNIQUE (business_id, normalized_name, country)
            )
            """,
        ),
        verification_queries=(
            """
            SELECT COUNT(*)=7
               AND SUM(name='counterparty_id' AND type='TEXT' AND "notnull"=0 AND pk=1)=1
               AND SUM(name='group_id' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='company_id' AND type='TEXT' AND "notnull"=0 AND pk=0)=1
               AND SUM(name='business_id' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='normalized_name' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='country' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
               AND SUM(name='record_json' AND type='TEXT' AND "notnull"=1 AND pk=0)=1
            FROM pragma_table_info('tia_counterparties')
            """,
            """
            SELECT COUNT(*)=2
               AND SUM("unique"=1 AND origin='pk' AND partial=0)=1
               AND SUM("unique"=1 AND origin='u' AND partial=0)=1
            FROM pragma_index_list('tia_counterparties')
            """,
            """
            SELECT COUNT(*)=7 AND SUM(hidden=0)=7 AND SUM(dflt_value IS NULL)=7
            FROM pragma_table_xinfo('tia_counterparties')
            """,
            """
            SELECT COUNT(*)=0
            FROM sqlite_master
            WHERE type='trigger' AND tbl_name='tia_counterparties'
            """,
            """
            SELECT COUNT(*)=0
            FROM pragma_foreign_key_list('tia_counterparties')
            """,
            """
            SELECT COUNT(*)=3
               AND SUM(seqno=0 AND name='business_id' AND "desc"=0 AND coll='BINARY' AND key=1)=1
               AND SUM(seqno=1 AND name='normalized_name' AND "desc"=0 AND coll='BINARY' AND key=1)=1
               AND SUM(seqno=2 AND name='country' AND "desc"=0 AND coll='BINARY' AND key=1)=1
            FROM pragma_index_xinfo('sqlite_autoindex_tia_counterparties_2')
            WHERE key=1
            """,
            """
            SELECT COUNT(*)=0
            FROM tia_counterparties
            WHERE CASE
                WHEN json_valid(record_json)=0 THEN 1
                WHEN json_type(record_json)!='object' THEN 1
                WHEN json_type(record_json, '$.scope')!='object' THEN 1
                WHEN json_type(record_json, '$.counterparty_id')!='text' OR length(trim(json_extract(record_json, '$.counterparty_id')))=0 THEN 1
                WHEN json_type(record_json, '$.scope.group_id')!='text' OR length(trim(json_extract(record_json, '$.scope.group_id')))=0 THEN 1
                WHEN json_type(record_json, '$.scope.business_id')!='text' OR length(trim(json_extract(record_json, '$.scope.business_id')))=0 THEN 1
                WHEN json_type(record_json, '$.scope.company_id') NOT IN ('text', 'null') THEN 1
                WHEN json_type(record_json, '$.legal_name')!='text' OR length(trim(json_extract(record_json, '$.legal_name')))=0 THEN 1
                WHEN json_type(record_json, '$.country')!='text' OR length(trim(json_extract(record_json, '$.country')))=0 THEN 1
                WHEN json_type(record_json, '$.normalized_name')!='text' OR length(trim(json_extract(record_json, '$.normalized_name')))=0 THEN 1
                WHEN json_type(record_json, '$.roles')!='array' OR json_array_length(record_json, '$.roles')=0 THEN 1
                WHEN EXISTS (SELECT 1 FROM json_each(record_json, '$.roles') WHERE type!='text' OR value NOT IN ('buyer', 'supplier', 'manufacturer', 'exporter', 'importer', 'distributor', 'logistics_provider')) THEN 1
                WHEN json_type(record_json, '$.source_refs')!='array' OR json_array_length(record_json, '$.source_refs')=0 THEN 1
                WHEN EXISTS (SELECT 1 FROM json_each(record_json, '$.source_refs') WHERE type!='text' OR length(trim(value))=0) THEN 1
                WHEN json_type(record_json, '$.status')!='text' OR json_extract(record_json, '$.status') NOT IN ('discovered', 'under_review', 'verified', 'rejected', 'archived') THEN 1
                WHEN json_type(record_json, '$.website_url')='text' AND NOT (json_extract(record_json, '$.website_url') LIKE 'http://%' OR json_extract(record_json, '$.website_url') LIKE 'https://%') THEN 1
                WHEN json_extract(record_json, '$.counterparty_id') IS NOT counterparty_id THEN 1
                WHEN json_extract(record_json, '$.scope.group_id') IS NOT group_id THEN 1
                WHEN json_extract(record_json, '$.scope.company_id') IS NOT company_id THEN 1
                WHEN json_extract(record_json, '$.scope.business_id') IS NOT business_id THEN 1
                WHEN json_extract(record_json, '$.normalized_name') IS NOT normalized_name THEN 1
                WHEN json_extract(record_json, '$.country') IS NOT country THEN 1
                ELSE 0
            END=1
            """,
        ),
    ),
)

class SQLiteCounterpartyRepository:
    """Persists external party profiles; authorization is enforced by the caller."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        migration_runner = SQLiteSchemaMigrationRunner(connection)
        if connection.in_transaction:
            # Only verify an already-adopted schema inside a caller-owned UoW.
            migration_runner.verify(
                _COUNTERPARTY_SCHEMA_COMPONENT,
                _COUNTERPARTY_SCHEMA_MIGRATIONS,
            )
        else:
            migration_runner.apply(
                _COUNTERPARTY_SCHEMA_COMPONENT,
                _COUNTERPARTY_SCHEMA_MIGRATIONS,
            )

    @staticmethod
    def _dump(item: CounterpartyProfile) -> str:
        return json.dumps({
            "counterparty_id": item.counterparty_id,
            "scope": {
                "group_id": item.scope.group_id,
                "company_id": item.scope.company_id,
                "business_id": item.scope.business_id,
            },
            "legal_name": item.legal_name,
            "country": item.country,
            "roles": [role.value for role in item.roles],
            "source_refs": list(item.source_refs),
            "website_url": item.website_url,
            "status": item.status.value,
            "normalized_name": item.normalized_name,
        }, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _load(raw: str) -> CounterpartyProfile:
        data = json.loads(raw)
        scope = data["scope"]
        return CounterpartyProfile(
            counterparty_id=data["counterparty_id"],
            scope=Scope(
                scope["group_id"], company_id=scope.get("company_id"),
                business_id=scope.get("business_id"),
            ),
            legal_name=data["legal_name"],
            country=data["country"],
            roles=tuple(CounterpartyRole(item) for item in data["roles"]),
            source_refs=tuple(data["source_refs"]),
            website_url=data.get("website_url"),
            status=CounterpartyStatus(data["status"]),
            normalized_name=data["normalized_name"],
        )

    def create(self, item: CounterpartyProfile) -> CounterpartyProfile:
        if not isinstance(item, CounterpartyProfile):
            raise TypeError("item must be a CounterpartyProfile")
        try:
            self._connection.execute(
                """
                INSERT INTO tia_counterparties
                    (counterparty_id, group_id, company_id, business_id,
                     normalized_name, country, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.counterparty_id, item.scope.group_id, item.scope.company_id,
                    item.scope.business_id, item.normalized_name, item.country,
                    self._dump(item),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise CounterpartyAlreadyExists(
                "Counterparty ID or exact business/name/country identity already exists"
            ) from exc
        return item

    def get(self, counterparty_id: str, *, business_id: str) -> CounterpartyProfile:
        row = self._connection.execute(
            """
            SELECT record_json FROM tia_counterparties
             WHERE counterparty_id = ? AND business_id = ?
            """,
            (counterparty_id, business_id),
        ).fetchone()
        if row is None:
            raise CounterpartyNotFound(counterparty_id)
        return self._load(row[0])

    def list_for_business(self, business_id: str, *, limit: int = 100) -> tuple[CounterpartyProfile, ...]:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_counterparties
             WHERE business_id = ?
             ORDER BY normalized_name, country, counterparty_id
             LIMIT ?
            """,
            (business_id, limit),
        ).fetchall()
        return tuple(self._load(row[0]) for row in rows)
