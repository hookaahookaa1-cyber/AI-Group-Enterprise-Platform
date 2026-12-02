import sqlite3
import unittest
from datetime import datetime,timezone
from ai_group_platform.contracts import EventContract,EventContractRegistry,JsonKind
from ai_group_platform.events import EventEnvelope,EventStatus
from ai_group_platform.runtime import PlatformRuntime,RuntimeOptions
from ai_group_platform.scheduler import RecurringSchedule,MisfirePolicy
from ai_group_platform.usage import SQLiteProviderUsageGuard

class HandledRepository:
    def __init__(self, connection): self.connection = connection
    def record(self, event):
        self.connection.execute("INSERT INTO handled(event_id,business_id) VALUES(?,?)", (event.event_id,event.business_id))

class PlatformRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE handled(event_id TEXT PRIMARY KEY, business_id TEXT NOT NULL)")
        registry=EventContractRegistry()
        registry.register(EventContract("platform.task",1,{"task":JsonKind.STRING}))
        repository = HandledRepository(self.db)
        def handler(unit_of_work,event):
            unit_of_work.repository("handled").record(event)
        self.runtime=PlatformRuntime(
            self.db,consumer_name="runtime-test",contracts=registry,
            handlers={"platform.task":handler},
            options=RuntimeOptions(base_backoff_seconds=0),
            consumer_repositories={"handled":repository},
        )
        self.now=datetime(2026,11,27,12,0,tzinfo=timezone.utc)
    def tearDown(self): self.db.close()
    def test_runtime_rejects_caller_transaction_before_composing_stores(self):
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS constructor_guard_sentinel (value TEXT PRIMARY KEY)"
        )
        self.db.commit()
        self.db.execute("BEGIN")
        self.db.execute(
            "INSERT INTO constructor_guard_sentinel (value) VALUES (?)", ("preserve-me",)
        )

        with self.assertRaisesRegex(RuntimeError, "idle connection"):
            PlatformRuntime(
                self.db, consumer_name="transaction-guard",
                contracts=self.runtime.contracts, handlers={},
            )

        self.assertTrue(self.db.in_transaction)
        self.assertEqual(
            "preserve-me",
            self.db.execute(
                "SELECT value FROM constructor_guard_sentinel"
            ).fetchone()[0],
        )
        self.db.rollback()
        self.assertIsNone(self.db.execute(
            "SELECT value FROM constructor_guard_sentinel"
        ).fetchone())

    def test_runtime_wires_publish_worker_and_inbox_end_to_end(self):
        event=EventEnvelope("platform.task","TIA",{"task":"verify"},"corr-runtime")
        self.assertTrue(self.runtime.publish(event,idempotency_key="task-1",available_at=self.now))
        result=self.runtime.run_worker_once(now=self.now)
        self.assertEqual(result.acknowledged,1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM handled").fetchone()[0],1)
        self.assertEqual(self.runtime.outbox.get(event.event_id).status,EventStatus.ACKNOWLEDGED)
        self.assertEqual(self.runtime.worker_heartbeat.snapshot().completed_runs,1)
    def test_runtime_rejects_handlers_without_registered_event_contracts(self):
        with self.assertRaises(ValueError):
            PlatformRuntime(self.db,consumer_name="invalid",contracts=self.runtime.contracts,handlers={"unknown.event":lambda db,event:None})

    def test_runtime_rejects_unregistered_events_before_persistence(self):
        event=EventEnvelope("unregistered","TIA",{},"corr-runtime")
        with self.assertRaises(ValueError): self.runtime.publish(event,idempotency_key="bad")
        self.assertIsNone(self.runtime.outbox.get(event.event_id))
    def test_runtime_persists_worker_heartbeat_and_exposes_freshness_probe(self):
        from ai_group_platform.worker import SQLiteWorkerHeartbeatStore
        self.assertIsInstance(self.runtime.worker_heartbeat, SQLiteWorkerHeartbeatStore)
        before = self.runtime.check_worker_health(now=self.now)
        self.assertEqual(before.snapshot.state.value, "DEGRADED")
        event=EventEnvelope("platform.task","TIA",{"task":"heartbeat"}, "corr-heartbeat")
        self.runtime.publish(event,idempotency_key="heartbeat-task",available_at=self.now)
        result=self.runtime.run_worker_once(now=self.now)
        self.assertEqual(result.acknowledged,1)
        after=self.runtime.check_worker_health(now=self.now)
        self.assertEqual(after.snapshot.state.value,"HEALTHY")
        self.assertEqual(after.completed_runs,1)

    def test_runtime_health_probe_reports_ready(self):
        result=self.runtime.check_health()
        self.assertTrue(result.snapshot.ready)
    def test_runtime_exposes_scheduler_health_probe(self):
        schedule=RecurringSchedule('schedule-1','TIA','platform.task',{'task':'scheduled'},'corr-schedule',60,self.now,misfire_policy=MisfirePolicy.COALESCE)
        self.runtime.scheduler.create(schedule)
        result=self.runtime.check_scheduler_health(now=self.now)
        self.assertEqual(result.enabled_schedules,1)
        self.assertEqual(result.overdue_schedules,1)
        self.assertEqual(result.snapshot.state.value,'DEGRADED')

    def test_runtime_rejects_invalid_scheduler_health_thresholds(self):
        with self.assertRaises(ValueError): RuntimeOptions(scheduler_warning_overdue=5,scheduler_critical_overdue=5)

    def test_runtime_combines_outbox_scheduler_and_worker_readiness(self):
        snapshot=self.runtime.check_all_health(max_age_seconds=30,now=self.now)
        self.assertFalse(snapshot.ready)
        self.assertEqual(len(snapshot.checks),3)
        self.assertEqual(snapshot.state.value,'DEGRADED')
        self.assertIn("WORKER_NOT_RUN",{check.reason_code for check in snapshot.checks})
        self.runtime.run_worker_once(now=self.now)
        ready=self.runtime.check_all_health(max_age_seconds=30,now=self.now)
        self.assertTrue(ready.ready)
        self.assertEqual(ready.state.value,'HEALTHY')

    def test_unified_readiness_fails_closed_when_database_is_unavailable(self):
        self.db.close()
        snapshot=self.runtime.check_all_health(max_age_seconds=30)
        self.assertFalse(snapshot.ready)
        self.assertEqual(snapshot.state.value,'UNHEALTHY')
        self.assertEqual({check.reason_code for check in snapshot.checks},{'OUTBOX_UNAVAILABLE','SCHEDULER_UNAVAILABLE','WORKER_HEARTBEAT_UNAVAILABLE'})

    def test_runtime_components_share_the_supplied_connection(self):
        self.assertIs(self.runtime.outbox.db,self.db)
        self.assertIs(self.runtime.inbox.db,self.db)
        self.assertIs(self.runtime.scheduler.db,self.db)
        self.assertIs(self.runtime.worker_heartbeat.db,self.db)
        self.assertIsInstance(self.runtime.usage_guard,SQLiteProviderUsageGuard)
        from ai_group_platform.model_registry import SQLiteModelConfigurationStore
        self.assertIsInstance(self.runtime.model_configurations,SQLiteModelConfigurationStore)
    def test_metrics_can_be_disabled_without_disabling_health(self):
        self.db.close()
        other=sqlite3.connect(":memory:")
        registry=EventContractRegistry()
        registry.register(EventContract("platform.task",1,{"task":JsonKind.STRING}))
        runtime=PlatformRuntime(other,consumer_name="no-metrics",contracts=registry,handlers={},options=RuntimeOptions(metrics_enabled=False))
        self.assertIsNone(runtime.metrics)
        self.assertTrue(runtime.check_health().snapshot.ready)
        other.close()

    def test_file_backed_runtime_survives_backup_restore_and_reopen(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            source_path=root/"runtime.sqlite"
            backup_path=root/"runtime-backup.sqlite"
            restored_path=root/"runtime-restored.sqlite"
            db=sqlite3.connect(source_path)
            db.execute("CREATE TABLE handled(event_id TEXT PRIMARY KEY,business_id TEXT NOT NULL)")
            registry=EventContractRegistry()
            registry.register(EventContract("platform.task",1,{"task":JsonKind.STRING}))
            repository = HandledRepository(db)
            def handler(unit_of_work,event):
                unit_of_work.repository("handled").record(event)
            runtime=PlatformRuntime(
                db,consumer_name="recovery-test",contracts=registry,
                handlers={"platform.task":handler},options=RuntimeOptions(base_backoff_seconds=0),
                consumer_repositories={"handled":repository},
            )
            event=EventEnvelope("platform.task","TIA",{"task":"persist"},"corr-recovery")
            runtime.publish(event,idempotency_key="recovery-task",available_at=self.now)
            self.assertEqual(runtime.run_worker_once(now=self.now).acknowledged,1)
            manifest=runtime.backups.create_backup(db,backup_path)
            db.close()
            verified=runtime.backups.verify_backup(backup_path,expected_sha256=manifest.sha256)
            restored_manifest=runtime.backups.restore_backup(backup_path,restored_path,expected_sha256=verified.sha256)
            self.assertEqual(restored_manifest.integrity_result,"ok")
            reopened=sqlite3.connect(restored_path)
            reopened_repository = HandledRepository(reopened)
            def reopened_handler(unit_of_work,event):
                unit_of_work.repository("handled").record(event)
            reopened_runtime=PlatformRuntime(
                reopened,consumer_name="recovery-test",contracts=registry,
                handlers={"platform.task":reopened_handler},options=RuntimeOptions(base_backoff_seconds=0),
                consumer_repositories={"handled":reopened_repository},
            )
            self.assertEqual(reopened_runtime.outbox.get(event.event_id).status,EventStatus.ACKNOWLEDGED)
            self.assertTrue(reopened_runtime.inbox.was_processed("recovery-test",event.event_id))
            self.assertEqual(reopened.execute("SELECT COUNT(*) FROM handled").fetchone()[0],1)
            self.assertTrue(reopened_runtime.check_health().snapshot.ready)
            self.assertEqual(reopened_runtime.worker_heartbeat.snapshot().completed_runs,1)
            self.assertTrue(reopened_runtime.check_all_health(now=self.now).ready)
            reopened.close()

if __name__=="__main__": unittest.main()
