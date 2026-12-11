"""PostgreSQL Group agent capability profile repository conformance."""
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from dataclasses import replace
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.schema_migrations import SchemaMigrationVerificationError
from ai_group_platform.unit_of_work import PostgresRepositoryUnitOfWorkFactory
from group_foundation.models import Scope
from group_foundation.postgres_audit_store import PostgreSQLFoundationAuditStore
from group_foundation.repository import AuditEvent
from group_operating_systems.workforce.agent_models import (
    AgentCapabilityEvidence, AgentCapabilityProfile, AgentCapabilityStatus,
    AgentCompetencyEvidence, AgentEvidenceStatus,
)
from group_operating_systems.workforce.agent_repository import (
    AgentCapabilityProfileExists, AgentCapabilityProfileNotFound,
    AgentCapabilityConcurrencyConflict, AgentCapabilityReservationConflict,
    AgentCapabilityRepositoryError,
)
from group_operating_systems.workforce.competency import ProficiencyLevel
from group_operating_systems.workforce.postgres_agent_repository import (
    PostgreSQLAgentCapabilityRepository,
)


DSN = os.environ.get("TIA_POSTGRES_DSN")
EVALUATED = "2026-12-11T10:00:00+00:00"
EXPIRES = "2027-12-11T10:00:00+00:00"


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLAgentCapabilityRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = psycopg.connect(DSN)
        self.schema = "agent_capability_" + uuid4().hex
        self.connection.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        self.repository = PostgreSQLAgentCapabilityRepository(self.connection)

    def tearDown(self):
        self.connection.rollback()
        self.connection.execute("SET search_path TO public")
        self.connection.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')
        self.connection.commit()
        self.connection.close()

    @staticmethod
    def profile(employee_id="EMP-001", principal_ref="principal:IDENT-001", *, version=1,
                status=AgentCapabilityStatus.ACTIVE, max_tasks=2):
        capability = AgentCapabilityEvidence(
            "tia.trade.research", "suite:capability-v1", "run:capability-001",
            ("D03-EVIDENCE-001",), AgentEvidenceStatus.VERIFIED, EVALUATED, EXPIRES,
        )
        competency = AgentCompetencyEvidence(
            "trade.research", ProficiencyLevel.BASIC, "suite:competency-v1",
            "run:competency-001", ("D03-EVIDENCE-002",),
            AgentEvidenceStatus.VERIFIED, EVALUATED, EXPIRES,
        )
        return AgentCapabilityProfile(
            employee_id=employee_id,
            principal_ref=principal_ref,
            scope=Scope("GRP-001"),
            status=status,
            capability_evidence=(capability,),
            tool_evidence=(),
            competencies=(competency,),
            supported_locales=("en", "ar"),
            max_concurrent_tasks=max_tasks,
            last_evaluated_at=EVALUATED,
            updated_at=EVALUATED,
            model_profile_ref="model-profile:trade-agent-v1",
            version=version,
        )

    def test_schema_is_exact_and_migration_is_idempotent(self):
        PostgreSQLAgentCapabilityRepository(self.connection)
        columns = self.connection.execute("""
            SELECT table_name,column_name,data_type,is_nullable
            FROM information_schema.columns
            WHERE table_schema=current_schema()
              AND table_name IN (
                'group_agent_capability_profiles',
                'group_agent_capability_profile_versions',
                'group_agent_task_reservations'
              )
            ORDER BY table_name,ordinal_position
        """).fetchall()
        self.assertEqual(14, len(columns))
        self.assertEqual(
            2, self.connection.execute(
                "SELECT COUNT(*) FROM pg_index WHERE indrelid=to_regclass('group_agent_capability_profiles')"
            ).fetchone()[0],
        )
        self.assertEqual(
            0, self.connection.execute(
                """SELECT COUNT(*) FROM pg_constraint
                   WHERE conrelid IN (
                     to_regclass('group_agent_capability_profiles'),
                     to_regclass('group_agent_capability_profile_versions'),
                     to_regclass('group_agent_task_reservations')
                   ) AND contype='f'"""
            ).fetchone()[0],
        )
        self.assertIs(self.repository.connection, self.connection)
        self.connection.commit()

    def test_create_get_get_version_and_duplicate_profile(self):
        profile = self.profile()
        self.assertEqual(profile, self.repository.create(profile))
        self.connection.commit()
        self.assertEqual(profile, self.repository.get("EMP-001"))
        self.assertEqual(profile, self.repository.get_version("EMP-001", 1))
        self.assertEqual(Scope("GRP-001"), self.repository.get_scope("EMP-001"))
        self.assertEqual(0, self.connection.info.transaction_status)
        with self.assertRaises(AgentCapabilityProfileExists):
            with self.connection.transaction():
                self.repository.create(profile)
        self.connection.commit()

    def test_profile_save_is_optimistic_and_identity_scope_are_immutable(self):
        profile = self.profile()
        self.repository.create(profile)
        self.connection.commit()
        changed = replace(profile, version=2, updated_at="2026-12-11T11:00:00+00:00")
        self.assertEqual(changed, self.repository.save(changed, expected_version=1))
        self.connection.commit()
        self.assertEqual(changed, self.repository.get_version("EMP-001", 2))
        with self.assertRaises(AgentCapabilityConcurrencyConflict):
            self.repository.save(changed, expected_version=1)
        self.connection.rollback()
        immutable_change = replace(
            changed, version=3, principal_ref="principal:OTHER",
            updated_at="2026-12-11T12:00:00+00:00",
        )
        with self.assertRaises(AgentCapabilityRepositoryError):
            self.repository.save(immutable_change, expected_version=2)
        self.connection.rollback()

    def test_task_reservations_are_idempotent_capacity_bounded_and_conflict_safe(self):
        profile = self.profile(max_tasks=2)
        other = self.profile("EMP-002", "principal:IDENT-002", max_tasks=2)
        self.repository.create(profile)
        self.repository.create(other)
        self.connection.commit()

        self.assertTrue(self.repository.reserve_task_slot(
            employee_id="EMP-001", task_id="TASK-001", scope=Scope("GRP-001"), updated_at=EVALUATED,
        ))
        self.connection.commit()
        self.assertTrue(self.repository.reserve_task_slot(
            employee_id="EMP-001", task_id="TASK-001", scope=Scope("GRP-001"), updated_at=EVALUATED,
        ))
        self.connection.commit()
        self.assertTrue(self.repository.reserve_task_slot(
            employee_id="EMP-001", task_id="TASK-002", scope=Scope("GRP-001"), updated_at=EVALUATED,
        ))
        self.connection.commit()
        self.assertFalse(self.repository.reserve_task_slot(
            employee_id="EMP-001", task_id="TASK-003", scope=Scope("GRP-001"), updated_at=EVALUATED,
        ))
        self.connection.commit()
        self.assertEqual(2, self.repository.active_task_count("EMP-001", Scope("GRP-001")))

        with self.assertRaises(AgentCapabilityReservationConflict):
            with self.connection.transaction():
                self.repository.reserve_task_slot(
                    employee_id="EMP-002", task_id="TASK-001",
                    scope=Scope("GRP-001"), updated_at=EVALUATED,
                )
        self.connection.commit()

        self.repository.release_task_slot("TASK-001", updated_at="2026-12-11T12:00:00+00:00")
        self.connection.commit()
        self.assertTrue(self.repository.reserve_task_slot(
            employee_id="EMP-001", task_id="TASK-003", scope=Scope("GRP-001"), updated_at=EVALUATED,
        ))
        self.connection.commit()

    def test_active_reservations_block_suspend_and_concurrency_reduction(self):
        profile = self.profile(max_tasks=2)
        self.repository.create(profile)
        self.connection.commit()
        self.repository.reserve_task_slot(
            employee_id="EMP-001", task_id="TASK-001", scope=Scope("GRP-001"), updated_at=EVALUATED,
        )
        self.connection.commit()
        suspended = replace(
            profile, status=AgentCapabilityStatus.SUSPENDED, version=2,
            updated_at="2026-12-11T12:00:00+00:00",
        )
        with self.assertRaises(AgentCapabilityRepositoryError):
            self.repository.save(suspended, expected_version=1)
        self.connection.rollback()
        self.repository.reserve_task_slot(
            employee_id="EMP-001", task_id="TASK-002",
            scope=Scope("GRP-001"), updated_at=EVALUATED,
        )
        self.connection.commit()
        reduced = replace(
            profile, max_concurrent_tasks=1, version=2,
            updated_at="2026-12-11T12:00:00+00:00",
        )
        with self.assertRaises(AgentCapabilityRepositoryError):
            self.repository.save(reduced, expected_version=1)
        self.connection.rollback()

    def test_capability_writes_are_caller_transaction_owned(self):
        profile = self.profile()
        self.repository.create(profile)
        self.connection.rollback()
        with self.assertRaises(AgentCapabilityProfileNotFound):
            self.repository.get("EMP-001")
        self.connection.rollback()

    def test_capability_profile_and_foundation_audit_share_one_exact_uow(self):
        audit = PostgreSQLFoundationAuditStore(self.connection)
        uow = PostgresRepositoryUnitOfWorkFactory(
            self.connection, repositories={"agent_capability": self.repository, "foundation_audit": audit},
        )
        profile = self.profile()
        with uow.transaction() as committed:
            self.repository.create(profile)
            audit.append_audit(AuditEvent(
                "agent-capability-created", "OWNER", "agent.capability.create",
                "agent_capability_profile", "EMP-001", "group:GRP-001", "allowed", "",
                EVALUATED, "corr-agent-capability",
            ))
        self.assertEqual("COMMITTED", committed.outcome.value)
        self.assertEqual(profile, self.repository.get("EMP-001"))
        self.assertEqual(
            1, self.connection.execute(
                "SELECT COUNT(*) FROM audit_events WHERE event_id='agent-capability-created'"
            ).fetchone()[0],
        )
        self.connection.commit()

        with self.assertRaises(RuntimeError):
            with uow.transaction() as rolled_back:
                updated = replace(profile, version=2, updated_at="2026-12-11T12:00:00+00:00")
                self.repository.save(updated, expected_version=1)
                audit.append_audit(AuditEvent(
                    "agent-capability-updated", "OWNER", "agent.capability.update",
                    "agent_capability_profile", "EMP-001", "group:GRP-001", "allowed", "",
                    "2026-12-11T12:00:00+00:00", "corr-agent-capability-2",
                ))
                raise RuntimeError("force coordinated rollback")
        self.assertEqual("ROLLED_BACK", rolled_back.outcome.value)
        self.assertEqual(1, self.repository.get("EMP-001").version)
        self.assertEqual(
            0, self.connection.execute(
                "SELECT COUNT(*) FROM audit_events WHERE event_id='agent-capability-updated'"
            ).fetchone()[0],
        )
        self.connection.commit()

    def test_concurrent_reservations_serialize_on_profile_row(self):
        profile = self.profile(max_tasks=1)
        self.repository.create(profile)
        self.connection.commit()

        second_connection = psycopg.connect(DSN)
        try:
            second_connection.execute(f'SET search_path TO "{self.schema}"')
            second_connection.commit()
            second_repository = PostgreSQLAgentCapabilityRepository(second_connection)
            second_connection.commit()
            barrier = Barrier(2)

            def reserve(connection, repository, task_id):
                with connection.transaction():
                    barrier.wait(timeout=10)
                    return repository.reserve_task_slot(
                        employee_id="EMP-001", task_id=task_id,
                        scope=Scope("GRP-001"), updated_at=EVALUATED,
                    )

            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(reserve, self.connection, self.repository, "TASK-RACE-1")
                second = pool.submit(reserve, second_connection, second_repository, "TASK-RACE-2")
                results = (first.result(timeout=20), second.result(timeout=20))
            self.assertEqual(1, sum(1 for value in results if value))
            self.assertEqual(1, self.repository.active_task_count("EMP-001", Scope("GRP-001")))
            self.connection.commit()
        finally:
            second_connection.rollback()
            second_connection.close()

    def test_schema_drift_fails_closed(self):
        connection = psycopg.connect(DSN)
        schema = "agent_capability_drift_" + uuid4().hex
        try:
            connection.execute(f'CREATE SCHEMA "{schema}"')
            connection.execute(f'SET search_path TO "{schema}"')
            connection.execute("""
                CREATE TABLE group_agent_capability_profiles (
                    employee_id TEXT PRIMARY KEY, principal_ref TEXT NOT NULL UNIQUE,
                    group_id TEXT NOT NULL, schema_version INTEGER NOT NULL,
                    version INTEGER NOT NULL, record_json TEXT NOT NULL,
                    unexpected TEXT
                )
            """)
            connection.commit()
            with self.assertRaises(SchemaMigrationVerificationError):
                PostgreSQLAgentCapabilityRepository(connection)
            self.assertIsNone(
                connection.execute("SELECT to_regclass('ai_group_schema_migrations')").fetchone()[0]
            )
            connection.commit()
        finally:
            connection.rollback()
            connection.execute("SET search_path TO public")
            connection.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
            connection.commit()
            connection.close()


if __name__ == "__main__":
    unittest.main()
