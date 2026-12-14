import sqlite3
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from group_foundation.models import Scope
from tia.agents.contracts import AgentTaskEnvelope, AgentTaskResult, AgentTaskStatus
from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
from tia.agents.model_routing import DataClassification
from tia.agents.task_store import (
    AgentTaskConflict, AgentTaskLeaseError, SQLiteAgentTaskStore, StoredTaskState,
)
from tia.agents.invocation_ledger import SQLiteTIAToolInvocationLedger


class SQLiteAgentTaskStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.store = SQLiteAgentTaskStore(self.db, lease_seconds=10, max_attempts=2)
        self.now = datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc)
        self.task = AgentTaskEnvelope(
            task_id="TASK-1", role_id="tia.agent.discovery",
            scope=Scope("GROUP-1", "COMPANY-1", "BUSINESS-TIA"),
            correlation_id="corr-1", request_id="REQ-1",
            input_contract="DiscoveryProfile", input_payload={"product": "fish oil"},
            expected_output_contract="SourcedCandidateSet", idempotency_key="discover:REQ-1",
            created_at=self.now, deadline_at=self.now + timedelta(minutes=5),
            requested_capabilities=("approved_source.search",),
        )

    def tearDown(self):
        self.db.close()

    def test_task_store_exposes_provider_neutral_connection_identity(self):
        self.assertIs(self.store.connection, self.db)

    def test_fenced_invocation_claim_accepts_task_store_port_without_sqlite_db_attribute(self):
        ledger = SQLiteTIAToolInvocationLedger(self.db)
        self.db.commit()

        class LeaseValidator:
            connection = self.db

            def is_attempt_current(
                self, task_id, worker_id, attempt_id, fencing_generation,
            ):
                return (
                    task_id == "TASK-PORT"
                    and worker_id == "EMP-1"
                    and attempt_id == "ATTEMPT-1"
                    and fencing_generation == 1
                )

        result = ledger.claim_fenced(
            task_id="TASK-PORT", scope=self.task.scope,
            tool_ref="tia.test.tool:1", idempotency_key="idem-port",
            payload_digest="a" * 64, allow_completed_replay=False,
            lease_validator=LeaseValidator(), fencing_generation=1,
            worker_id="EMP-1", attempt_id="ATTEMPT-1",
        )
        self.assertIsNone(result)
        row = self.db.execute(
            "SELECT status FROM tia_tool_invocations WHERE task_id=?",
            ("TASK-PORT",),
        ).fetchone()
        self.assertEqual(row[0], "started")

    def _result(self):
        return AgentTaskResult(
            task_id=self.task.task_id, role_id=self.task.role_id, scope=self.task.scope,
            correlation_id=self.task.correlation_id, status=AgentTaskStatus.SUCCEEDED,
            output_contract=self.task.expected_output_contract, output_payload={"candidates": []},
            evidence_ids=("EVID-1",), warnings=(),
            started_at=self.now, finished_at=self.now + timedelta(seconds=1),
            usage_metadata={
                "input_tokens": 10,
                "usage_receipt_trust": "unverified_adapter_reported_diagnostic_only",
                "usage_receipt": {
                    "provider_id": "test-provider",
                    "model_id": "test-model-v1",
                    "provider_request_id": "request-1",
                    "actual_cost": "0.0123",
                    "currency": "USD",
                },
            },
        )

    def test_non_default_task_classification_roundtrips_without_changing_legacy_default(self):
        internal = replace(self.task, data_classification=DataClassification.INTERNAL)
        self.store.enqueue(internal, now=self.now)
        stored = self.store.get(internal.task_id)
        self.assertEqual(stored.task.data_classification, DataClassification.INTERNAL)
        lease = self.store.claim(now=self.now)[0]
        self.assertEqual(lease.task.data_classification, DataClassification.INTERNAL)

        # Existing tasks without the field retain the conservative confidential default.
        from tia.agents.task_store import _decode_task
        legacy = _decode_task('{"task_id":"legacy","role_id":"tia.agent.discovery","scope":{"group_id":"G","company_id":"C","business_id":"B"},"correlation_id":"c","request_id":"r","input_contract":"DiscoveryProfile","input_payload":{},"expected_output_contract":"SourcedCandidateSet","idempotency_key":"i","created_at":"2026-11-27T12:00:00+00:00","deadline_at":"2026-11-27T13:00:00+00:00","attempt_limit":3,"constraints":[],"requested_capabilities":[]}')
        self.assertEqual(legacy.data_classification, DataClassification.BUSINESS_CONFIDENTIAL)

    def test_enqueue_is_idempotent_for_identical_task(self):
        self.assertTrue(self.store.enqueue(self.task, now=self.now))
        self.assertFalse(self.store.enqueue(self.task, now=self.now))
        self.assertEqual(self.store.get("TASK-1").state, StoredTaskState.PENDING)

    def test_idempotency_key_cannot_be_reused_for_different_payload(self):
        self.store.enqueue(self.task, now=self.now)
        changed = AgentTaskEnvelope(
            task_id="TASK-2", role_id=self.task.role_id, scope=self.task.scope,
            correlation_id=self.task.correlation_id, request_id=self.task.request_id,
            input_contract=self.task.input_contract, input_payload={"product": "other"},
            expected_output_contract=self.task.expected_output_contract,
            idempotency_key=self.task.idempotency_key, created_at=self.task.created_at,
            deadline_at=self.task.deadline_at,
            requested_capabilities=self.task.requested_capabilities,
        )
        with self.assertRaises(AgentTaskConflict):
            self.store.enqueue(changed, now=self.now)

    def test_execution_policy_roundtrips_and_is_part_of_task_idempotency(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=(self.task.role_id,), max_same_worker_retries=1,
            max_failovers=1, retry_backoff_seconds=(5, 10),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        task = replace(self.task, execution_policy=policy)
        self.store.enqueue(task, now=self.now)
        lease = self.store.claim(now=self.now, worker_id="EMP-PRIMARY")[0]
        self.assertEqual(lease.task.execution_policy, policy)
        self.assertEqual(lease.worker_id, "EMP-PRIMARY")
        self.assertTrue(lease.attempt_id)
        stored = self.store.get(task.task_id)
        self.assertEqual(stored.task.execution_policy, policy)
        self.assertEqual(stored.selected_worker_id, "EMP-PRIMARY")
        self.assertEqual(stored.last_attempt_id, lease.attempt_id)

        changed_policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-OTHER",
            allowed_alternate_worker_ids=(), allowed_role_ids=(self.task.role_id,),
        )
        with self.assertRaises(AgentTaskConflict):
            self.store.enqueue(replace(task, execution_policy=changed_policy), now=self.now)

    def test_attempt_lease_validation_binds_worker_attempt_and_generation(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=(self.task.role_id,),
        )
        task = replace(
            self.task, task_id="TASK-ATTEMPT-FENCE",
            idempotency_key="attempt-fence", execution_policy=policy,
        )
        self.store.enqueue(task, now=self.now)
        lease = self.store.claim(now=self.now, worker_id="EMP-PRIMARY")[0]
        self.assertTrue(self.store.is_attempt_current(
            task.task_id, "EMP-PRIMARY", lease.attempt_id,
            lease.fencing_generation, now=self.now,
        ))
        self.assertFalse(self.store.is_attempt_current(
            task.task_id, "EMP-ALTERNATE", lease.attempt_id,
            lease.fencing_generation, now=self.now,
        ))
        self.assertFalse(self.store.is_attempt_current(
            task.task_id, "EMP-PRIMARY", "different-attempt",
            lease.fencing_generation, now=self.now,
        ))
        self.assertFalse(self.store.is_attempt_current(
            task.task_id, "EMP-PRIMARY", lease.attempt_id,
            lease.fencing_generation + 1, now=self.now,
        ))
        self.store.complete(
            task.task_id, lease.claim_token, replace(self._result(), task_id=task.task_id),
            now=self.now + timedelta(seconds=1),
            fencing_generation=lease.fencing_generation,
        )
        self.assertFalse(self.store.is_attempt_current(
            task.task_id, "EMP-PRIMARY", lease.attempt_id,
            lease.fencing_generation, now=self.now + timedelta(seconds=1),
        ))

    def test_policy_bound_claim_requires_primary_and_pins_retries(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=(self.task.role_id,), max_same_worker_retries=1,
            max_failovers=1, retry_backoff_seconds=(5,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        task = replace(self.task, task_id="TASK-POLICY-CLAIM", idempotency_key="policy-claim", execution_policy=policy)
        self.store.enqueue(task, now=self.now)
        self.assertEqual(self.store.claim(now=self.now), ())
        self.assertEqual(self.store.claim(now=self.now, worker_id="EMP-ALTERNATE"), ())
        first = self.store.claim(now=self.now, worker_id="EMP-PRIMARY")[0]
        self.assertEqual(first.worker_id, "EMP-PRIMARY")
        self.assertTrue(first.attempt_id)
        self.store.retry(
            task.task_id, first.claim_token, error_code="SAFE_PRE_ENTRY_RETRY",
            now=self.now + timedelta(seconds=1), fencing_generation=first.fencing_generation,
        )
        self.assertEqual(self.store.claim(now=self.now + timedelta(seconds=2), worker_id="EMP-ALTERNATE"), ())
        second = self.store.claim(now=self.now + timedelta(seconds=2), worker_id="EMP-PRIMARY")[0]
        self.assertEqual(second.worker_id, "EMP-PRIMARY")
        self.assertNotEqual(second.attempt_id, first.attempt_id)
        self.assertEqual(self.store.get(task.task_id).selected_worker_id, "EMP-PRIMARY")

    def test_unmanaged_tasks_are_not_claimed_by_worker_identity_processes(self):
        self.store.enqueue(self.task, now=self.now)
        self.assertEqual(self.store.claim(now=self.now, worker_id="EMP-PRIMARY"), ())
        self.assertEqual(len(self.store.claim(now=self.now)), 1)

    def test_expired_policy_task_is_dead_lettered_even_for_non_primary_worker(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=("EMP-ALTERNATE",),
            allowed_role_ids=(self.task.role_id,),
        )
        task = replace(
            self.task, task_id="TASK-EXPIRED-POLICY", idempotency_key="expired-policy",
            deadline_at=self.now + timedelta(seconds=1), execution_policy=policy,
        )
        self.store.enqueue(task, now=self.now)
        self.assertEqual(
            self.store.claim(now=self.now + timedelta(seconds=2), worker_id="EMP-OTHER"), (),
        )
        self.assertEqual(self.store.get(task.task_id).state, StoredTaskState.DEAD_LETTER)

    def test_legacy_task_json_omits_absent_policy_for_digest_compatibility(self):
        self.store.enqueue(self.task, now=self.now)
        row = self.db.execute(
            "SELECT task_json FROM tia_agent_tasks WHERE task_id=?", (self.task.task_id,),
        ).fetchone()
        self.assertNotIn("execution_policy", row["task_json"])
        self.assertFalse(self.store.enqueue(self.task, now=self.now))

    def test_claim_and_complete_persist_validated_result(self):
        self.store.enqueue(self.task, now=self.now)
        lease = self.store.claim(now=self.now)[0]
        self.assertEqual(lease.attempts, 1)
        self.store.complete(self.task.task_id, lease.claim_token, self._result(), now=self.now + timedelta(seconds=2))
        stored = self.store.get(self.task.task_id)
        self.assertEqual(stored.state, StoredTaskState.SUCCEEDED)
        self.assertEqual(stored.result.output_payload["candidates"], [])
        self.assertEqual(stored.result.usage_metadata["input_tokens"], 10)
        self.assertEqual(
            stored.result.usage_metadata["usage_receipt"]["provider_request_id"], "request-1",
        )
        self.assertEqual(
            stored.result.usage_metadata["usage_receipt_trust"],
            "unverified_adapter_reported_diagnostic_only",
        )

    def test_fencing_generation_increments_and_rejects_stale_owner(self):
        self.store.enqueue(self.task, now=self.now)
        first = self.store.claim(now=self.now)[0]
        self.assertEqual(first.fencing_generation, 1)
        self.assertTrue(self.store.is_lease_current(
            self.task.task_id, first.fencing_generation, now=self.now,
        ))
        self.store.retry(
            self.task.task_id, first.claim_token, error_code="SAFE_PRE_ENTRY_RETRY",
            now=self.now + timedelta(seconds=1), fencing_generation=first.fencing_generation,
        )
        second = self.store.claim(now=self.now + timedelta(seconds=2))[0]
        self.assertEqual(second.fencing_generation, 2)
        self.assertFalse(self.store.is_lease_current(
            self.task.task_id, first.fencing_generation, now=self.now + timedelta(seconds=2),
        ))
        self.assertTrue(self.store.is_lease_current(
            self.task.task_id, second.fencing_generation, now=self.now + timedelta(seconds=2),
        ))
        with self.assertRaises(AgentTaskLeaseError):
            self.store.renew(
                self.task.task_id, second.claim_token, now=self.now + timedelta(seconds=3),
                fencing_generation=first.fencing_generation,
            )

    def test_legacy_task_table_migrates_fencing_generation(self):
        legacy = sqlite3.connect(":memory:")
        legacy.execute("""CREATE TABLE tia_agent_tasks (
            task_id TEXT PRIMARY KEY, business_id TEXT NOT NULL, idempotency_key TEXT NOT NULL,
            task_json TEXT NOT NULL, task_digest TEXT NOT NULL, state TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0, max_attempts INTEGER NOT NULL,
            available_at TEXT NOT NULL, claim_token TEXT, lease_expires_at TEXT,
            result_json TEXT, last_error TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            UNIQUE(business_id, idempotency_key)
        )""")
        SQLiteAgentTaskStore(legacy)
        columns = {row[1] for row in legacy.execute("PRAGMA table_info(tia_agent_tasks)")}
        self.assertIn("fencing_generation", columns)
        self.assertIn("selected_worker_id", columns)
        self.assertIn("last_attempt_id", columns)
        legacy.close()

    def test_attempt_history_is_append_only_and_tracks_retries_and_completion(self):
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id="EMP-PRIMARY",
            allowed_alternate_worker_ids=(), allowed_role_ids=(self.task.role_id,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        governed_task = replace(self.task, execution_policy=policy)
        self.store.enqueue(governed_task, now=self.now)
        first = self.store.claim(now=self.now, worker_id="EMP-PRIMARY")[0]
        self.store.renew(
            self.task.task_id, first.claim_token,
            now=self.now + timedelta(seconds=1), fencing_generation=first.fencing_generation,
        )
        self.store.retry(
            self.task.task_id, first.claim_token, error_code="SAFE_PRE_ENTRY_RETRY",
            now=self.now + timedelta(seconds=2), fencing_generation=first.fencing_generation,
        )
        second = self.store.claim(now=self.now + timedelta(seconds=3), worker_id="EMP-PRIMARY")[0]
        self.store.complete(
            self.task.task_id, second.claim_token, self._result(),
            now=self.now + timedelta(seconds=4), fencing_generation=second.fencing_generation,
        )

        events = self.store.list_attempt_events(self.task.task_id)
        self.assertEqual(
            [event.event_type for event in events],
            ["claimed", "lease_renewed", "retry_scheduled", "claimed", "completed"],
        )
        self.assertEqual(events[0].attempt_number, 1)
        self.assertEqual(events[3].attempt_number, 2)
        self.assertEqual(events[0].worker_id, "EMP-PRIMARY")
        self.assertEqual(events[3].worker_id, "EMP-PRIMARY")
        self.assertNotEqual(events[0].attempt_id, events[3].attempt_id)
        self.assertTrue(all(event.fencing_generation in (1, 2) for event in events))
        self.assertEqual(
            len(self.store.list_attempt_events(self.task.task_id, attempt_id=events[0].attempt_id)),
            3,
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE tia_agent_task_attempt_events SET event_type='rewritten' WHERE event_id=?",
                (events[0].event_id,),
            )
        self.db.rollback()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "DELETE FROM tia_agent_task_attempt_events WHERE event_id=?",
                (events[0].event_id,),
            )
        self.db.rollback()

    def test_attempt_history_insert_failure_rolls_back_claim_and_retry_transitions(self):
        self.store.enqueue(self.task, now=self.now)
        self.db.execute("""
            CREATE TRIGGER reject_attempt_claim
            BEFORE INSERT ON tia_agent_task_attempt_events
            WHEN NEW.event_type='claimed'
            BEGIN SELECT RAISE(ABORT, 'attempt history unavailable'); END
        """)
        with self.assertRaisesRegex(sqlite3.IntegrityError, "attempt history unavailable"):
            self.store.claim(now=self.now)
        stored = self.store.get(self.task.task_id)
        self.assertEqual(stored.state, StoredTaskState.PENDING)
        self.assertEqual(stored.attempts, 0)
        self.assertEqual(self.store.list_attempt_events(self.task.task_id), ())

        self.db.execute("DROP TRIGGER reject_attempt_claim")
        lease = self.store.claim(now=self.now)[0]
        self.db.execute("""
            CREATE TRIGGER reject_attempt_retry
            BEFORE INSERT ON tia_agent_task_attempt_events
            WHEN NEW.event_type='retry_scheduled'
            BEGIN SELECT RAISE(ABORT, 'attempt history unavailable'); END
        """)
        with self.assertRaisesRegex(sqlite3.IntegrityError, "attempt history unavailable"):
            self.store.retry(
                self.task.task_id, lease.claim_token, error_code="SAFE_PRE_ENTRY_RETRY",
                now=self.now + timedelta(seconds=1),
            )
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.IN_PROGRESS)
        self.assertEqual(
            [event.event_type for event in self.store.list_attempt_events(self.task.task_id)],
            ["claimed"],
        )

    def test_live_lease_can_be_renewed_but_expired_lease_cannot(self):
        self.store.enqueue(self.task, now=self.now)
        lease = self.store.claim(now=self.now)[0]
        renewed = self.store.renew(
            self.task.task_id, lease.claim_token,
            now=self.now + timedelta(seconds=5),
        )
        self.assertEqual(renewed, self.now + timedelta(seconds=15))
        with self.assertRaises(AgentTaskLeaseError):
            self.store.renew(
                self.task.task_id, lease.claim_token,
                now=self.now + timedelta(seconds=16),
            )

    def test_cross_business_result_is_rejected(self):
        self.store.enqueue(self.task, now=self.now)
        lease = self.store.claim(now=self.now)[0]
        bad = AgentTaskResult(
            task_id=self.task.task_id, role_id=self.task.role_id,
            scope=Scope("GROUP-1", "COMPANY-1", "OTHER-BUSINESS"),
            correlation_id=self.task.correlation_id, status=AgentTaskStatus.SUCCEEDED,
            output_contract=self.task.expected_output_contract, output_payload={"candidates": []},
            evidence_ids=("EVID-1",), warnings=(), started_at=self.now,
            finished_at=self.now + timedelta(seconds=1),
        )
        with self.assertRaises(ValueError):
            self.store.complete(self.task.task_id, lease.claim_token, bad, now=self.now + timedelta(seconds=1))
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.IN_PROGRESS)

    def test_expired_lease_moves_to_review_and_is_never_reclaimed_automatically(self):
        self.store.enqueue(self.task, now=self.now)
        first = self.store.claim(now=self.now)[0]
        second = self.store.claim(now=self.now + timedelta(seconds=11))
        self.assertEqual(second, ())
        stored = self.store.get(self.task.task_id)
        self.assertEqual(stored.state, StoredTaskState.NEEDS_REVIEW)
        self.assertEqual(stored.last_error, "LEASE_EXPIRED_OUTCOME_UNKNOWN")
        with self.assertRaises(AgentTaskLeaseError):
            self.store.complete(self.task.task_id, first.claim_token, self._result(), now=self.now + timedelta(seconds=12))
        self.assertEqual(self.store.claim(now=self.now + timedelta(seconds=20)), ())

    def test_require_review_clears_lease_and_blocks_replay(self):
        self.store.enqueue(self.task, now=self.now)
        lease = self.store.claim(now=self.now)[0]
        self.store.require_review(
            self.task.task_id, lease.claim_token,
            error_code="EXECUTION_TIMEOUT_OUTCOME_UNKNOWN",
            now=self.now + timedelta(seconds=1),
        )
        stored = self.store.get(self.task.task_id)
        self.assertEqual(stored.state, StoredTaskState.NEEDS_REVIEW)
        self.assertEqual(stored.last_error, "EXECUTION_TIMEOUT_OUTCOME_UNKNOWN")
        self.assertEqual(self.store.claim(now=self.now + timedelta(seconds=2)), ())

    def test_retry_is_bounded_and_dead_letters_after_max_attempts(self):
        self.store.enqueue(self.task, now=self.now)
        first = self.store.claim(now=self.now)[0]
        self.assertEqual(self.store.retry(self.task.task_id, first.claim_token, error_code="MODEL_TIMEOUT", now=self.now + timedelta(seconds=1)), StoredTaskState.PENDING)
        second = self.store.claim(now=self.now + timedelta(seconds=1))[0]
        self.assertEqual(self.store.retry(self.task.task_id, second.claim_token, error_code="MODEL_TIMEOUT", now=self.now + timedelta(seconds=2)), StoredTaskState.DEAD_LETTER)
        stored = self.store.get(self.task.task_id)
        self.assertEqual(stored.attempts, 2)
        self.assertEqual(stored.last_error, "MODEL_TIMEOUT")

    def test_task_attempt_limit_caps_store_retry_policy(self):
        limited = AgentTaskEnvelope(
            task_id="TASK-LIMIT", role_id=self.task.role_id, scope=self.task.scope,
            correlation_id=self.task.correlation_id, request_id=self.task.request_id,
            input_contract=self.task.input_contract, input_payload=dict(self.task.input_payload),
            expected_output_contract=self.task.expected_output_contract,
            idempotency_key="limited-task", created_at=self.now,
            deadline_at=self.task.deadline_at, attempt_limit=1,
            requested_capabilities=self.task.requested_capabilities,
        )
        self.store.enqueue(limited, now=self.now)
        lease = self.store.claim(now=self.now)[0]
        self.assertEqual(self.store.retry(limited.task_id, lease.claim_token, error_code="FAILED", now=self.now + timedelta(seconds=1)), StoredTaskState.DEAD_LETTER)

    def test_expired_task_deadline_is_not_executed(self):
        self.store.enqueue(self.task, now=self.now)
        leases = self.store.claim(now=self.now + timedelta(minutes=6))
        self.assertEqual(leases, ())
        self.assertEqual(self.store.get(self.task.task_id).state, StoredTaskState.DEAD_LETTER)


if __name__ == "__main__":
    unittest.main()
