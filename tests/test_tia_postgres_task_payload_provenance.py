"""Disposable PostgreSQL conformance for immutable task provenance plan storage."""
import os
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from group_foundation.models import Scope
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.model_routing import DataClassification
from tia.agents.postgres_task_store import PostgreSQLAgentTaskStore
from tia.agents.postgres_task_provenance import (
    PostgreSQLTaskPayloadProvenancePlanStore,
    TaskPayloadProvenancePlanConflict,
    build_postgres_d03_task_provenance_composition,
)
from tia.agents.task_payload_provenance import ManifestTaskClassificationResolver
from tia.agents.task_payload_classification import canonical_payload_digest
from tia.agents.task_payload_provenance import TaskPayloadProvenanceError
from tia.agents.task_payload_provenance_attestor import (
    TaskPayloadEvidencePlan,
    TaskPayloadFieldPlan,
    TaskPayloadProvenancePlan,
)

DSN = os.environ.get("TIA_POSTGRES_DSN")


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLTaskPayloadProvenancePlanStoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.connection = psycopg.connect(DSN)
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_agent_task_provenance_plans CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_agent_task_attempt_events CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_agent_tasks CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_agent_attempt_event_mutation() CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_task_provenance_plan_mutation() CASCADE")
            cur.execute(Path("db/migrations/tia/0013_create_tia_agent_tasks.sql").read_text())
            cur.execute(Path("db/migrations/tia/0022_create_tia_agent_task_provenance_plans.sql").read_text())
        cls.connection.commit()
        cls.now = datetime(2026, 12, 23, 18, tzinfo=timezone.utc)
        cls.task = AgentTaskEnvelope(
            task_id="PG-PROVENANCE-TASK-1",
            role_id="tia.agent.discovery",
            scope=Scope("GROUP-1", "COMPANY-1", "BUSINESS-1"),
            correlation_id="pg-provenance-corr-1",
            request_id="PG-PROVENANCE-REQ-1",
            input_contract="DiscoveryProfile",
            input_payload={"product": "fish oil", "country": "EG"},
            expected_output_contract="SourcedCandidateSet",
            idempotency_key="pg-provenance-idem-1",
            created_at=cls.now,
            deadline_at=cls.now + timedelta(minutes=5),
            requested_capabilities=("approved_source.search",),
        )

    @classmethod
    def tearDownClass(cls):
        with cls.connection.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS tia_agent_task_provenance_plans CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_agent_task_attempt_events CASCADE")
            cur.execute("DROP TABLE IF EXISTS tia_agent_tasks CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_task_provenance_plan_mutation() CASCADE")
            cur.execute("DROP FUNCTION IF EXISTS tia_reject_agent_attempt_event_mutation() CASCADE")
        cls.connection.commit()
        cls.connection.close()

    def setUp(self):
        with self.connection.cursor() as cur:
            cur.execute("TRUNCATE tia_agent_task_provenance_plans,tia_agent_task_attempt_events,tia_agent_tasks CASCADE")
        self.connection.commit()
        self.task_store = PostgreSQLAgentTaskStore(self.connection, clock=lambda: self.now)
        self.plan_store = PostgreSQLTaskPayloadProvenancePlanStore(
            self.connection, clock=lambda: self.now,
        )

    def _plan(self, task=None, *, plan_ref="plan-pg-1"):
        task = task or self.task
        return TaskPayloadProvenancePlan(
            plan_ref=plan_ref,
            planner_id="trusted-intake-planner-v1",
            task_id=task.task_id,
            request_id=task.request_id,
            role_id=task.role_id,
            input_contract=task.input_contract,
            scope=task.scope,
            payload_sha256=canonical_payload_digest(task.input_payload),
            issued_at=self.now - timedelta(seconds=20),
            expires_at=self.now + timedelta(minutes=4),
            field_plans=(
                TaskPayloadFieldPlan(
                    payload_path="/product",
                    source_id="SRC-1",
                    source_version=2,
                    project_id="PROJ-1",
                    evidence=(TaskPayloadEvidencePlan(
                        "EVD-1", 1, "object://d03/evidence/1", "a" * 64,
                    ),),
                    classification=DataClassification.PUBLIC,
                ),
                TaskPayloadFieldPlan(
                    payload_path="/country",
                    source_id="SRC-2",
                    source_version=3,
                    project_id="PROJ-2",
                    evidence=(TaskPayloadEvidencePlan(
                        "EVD-2", 2, "object://d03/evidence/2", "b" * 64,
                    ),),
                    classification=DataClassification.BUSINESS_CONFIDENTIAL,
                ),
            ),
        )

    def test_postgres_d03_composition_binds_plan_store_to_exact_task_store_connection(self):
        class ContextProvider:
            def context_for_task(self, task, *, execution_context=None):
                return object()

            def close_context(self, context):
                return None

        class D03ApplicationService:
            def read_model_processing_evidence_object(self, context, **kwargs):
                raise AssertionError("no read-back during composition")

            def read_model_processing_evidence_objects(self, context, **kwargs):
                raise AssertionError("no read-back during composition")

        composition = build_postgres_d03_task_provenance_composition(
            task_store=self.task_store,
            context_provider=ContextProvider(),
            research_application_service=D03ApplicationService(),
            attestor_id="tia-d03-provenance-attestor-v1",
            clock=lambda: self.now,
        )
        self.assertIs(composition.plan_store.connection, self.task_store.connection)
        self.assertIsInstance(
            composition.classification_resolver,
            ManifestTaskClassificationResolver,
        )

    def test_atomic_enqueue_persists_exact_immutable_plan_and_provider_reads_it(self):
        plan = self._plan()
        self.assertTrue(self.task_store.enqueue_with_provenance(
            self.task, plan, provenance_store=self.plan_store, now=self.now,
        ))
        self.assertEqual(self.plan_store.plan_task_payload(self.task), plan)
        self.assertFalse(self.task_store.enqueue_with_provenance(
            self.task, plan, provenance_store=self.plan_store, now=self.now,
        ))

    def test_changed_plan_conflicts_and_preserves_original(self):
        plan = self._plan()
        self.task_store.enqueue_with_provenance(
            self.task, plan, provenance_store=self.plan_store, now=self.now,
        )
        changed = self._plan(plan_ref="different-plan")
        with self.assertRaises(TaskPayloadProvenancePlanConflict):
            self.task_store.enqueue_with_provenance(
                self.task, changed, provenance_store=self.plan_store, now=self.now,
            )
        self.assertEqual(self.plan_store.plan_task_payload(self.task), plan)

    def test_plan_mismatch_is_rejected_before_task_enqueue(self):
        plan = self._plan()
        changed_task = replace(
            self.task,
            input_payload={"product": "changed", "country": "EG"},
        )
        with self.assertRaises(TaskPayloadProvenanceError):
            self.task_store.enqueue_with_provenance(
                changed_task, plan, provenance_store=self.plan_store, now=self.now,
            )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM tia_agent_tasks WHERE task_id=%s",
                (changed_task.task_id,),
            ).fetchone()[0],
            0,
        )

    def test_provenance_failure_rolls_back_task_enqueue(self):
        class FailingStore:
            connection = self.connection

            def save_for_task(self, task, plan):
                raise RuntimeError("synthetic provenance persistence failure")

        with self.assertRaises(RuntimeError):
            self.task_store.enqueue_with_provenance(
                self.task, self._plan(), provenance_store=FailingStore(), now=self.now,
            )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM tia_agent_tasks WHERE task_id=%s",
                (self.task.task_id,),
            ).fetchone()[0],
            0,
        )

    def test_exact_connection_and_immutable_database_row(self):
        other = psycopg.connect(DSN)
        try:
            other_store = PostgreSQLTaskPayloadProvenancePlanStore(other)
            with self.assertRaises(ValueError):
                self.task_store.enqueue_with_provenance(
                    self.task, self._plan(), provenance_store=other_store, now=self.now,
                )
        finally:
            other.close()
        self.task_store.enqueue_with_provenance(
            self.task, self._plan(), provenance_store=self.plan_store, now=self.now,
        )
        with self.assertRaises(psycopg.errors.RaiseException):
            self.connection.execute(
                "UPDATE tia_agent_task_provenance_plans SET planner_id='tampered' WHERE task_id=%s",
                (self.task.task_id,),
            )
        self.connection.rollback()

    def test_missing_plan_and_task_payload_mutation_fail_closed(self):
        with self.assertRaises(TaskPayloadProvenanceError):
            self.plan_store.plan_task_payload(self.task)
        self.task_store.enqueue_with_provenance(
            self.task, self._plan(), provenance_store=self.plan_store, now=self.now,
        )
        changed_task = replace(
            self.task,
            input_payload={"product": "changed", "country": "EG"},
        )
        with self.assertRaises(TaskPayloadProvenanceError):
            self.plan_store.plan_task_payload(changed_task)


if __name__ == "__main__":
    unittest.main()
