import json
import sqlite3
import unittest

from ai_group_platform.model_registry import (
    ModelConfigurationConflict,
    ModelConfigurationNotFound,
    SQLiteModelConfigurationStore,
)
from tia.agents.model_routing import DataClassification, ModelRoute, ModelTarget, ModelTier


class SQLiteModelConfigurationStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.store = SQLiteModelConfigurationStore(self.db)
        self.targets = (
            ModelTarget("gemini", "google", "gemini-flash-lite", ModelTier.FREE,
                        (DataClassification.PUBLIC, DataClassification.INTERNAL),
                        provider_account_id="google-account-a", provider_project_id="google-project-a",
                        quota_scope_id="google-project-a", api_surface="gemini.generateContent",
                        secret_reference_id="secret://group/tia/google-gemini"),
            ModelTarget("gpt", "openai", "gpt-model", ModelTier.PAID,
                        (DataClassification.PUBLIC, DataClassification.INTERNAL, DataClassification.BUSINESS_CONFIDENTIAL)),
        )
        self.routes = (ModelRoute("tia.outreach", "gemini", ("gpt",)),)

    def tearDown(self):
        self.db.close()

    def test_constructor_rejects_caller_owned_transaction_before_schema_or_row_factory_change(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute("CREATE TABLE sentinel(value TEXT)")
            connection.execute("INSERT INTO sentinel(value) VALUES('preserve')")
            self.assertTrue(connection.in_transaction)
            original_row_factory = connection.row_factory

            with self.assertRaisesRegex(RuntimeError, "idle connection"):
                SQLiteModelConfigurationStore(connection)

            self.assertTrue(connection.in_transaction)
            self.assertIs(connection.row_factory, original_row_factory)
            for table in (
                "ai_model_config_versions",
                "ai_model_config_heads",
                "ai_model_config_audit",
            ):
                self.assertIsNone(connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                    (table,),
                ).fetchone())
            self.assertEqual(
                connection.execute("SELECT value FROM sentinel").fetchone()[0],
                "preserve",
            )
            connection.rollback()
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM sentinel").fetchone()[0],
                0,
            )
        finally:
            connection.close()

    def save(self, expected=0, reason="initial config"):
        return self.store.save(
            scope_id="GROUP-1", targets=self.targets, routes=self.routes,
            actor_id="OWNER-1", change_reason=reason, expected_version=expected,
        )

    def test_versioned_save_and_current_snapshot(self):
        saved = self.save()
        self.assertEqual(saved.version, 1)
        current = self.store.get_current("GROUP-1")
        self.assertEqual(current.version, 1)
        self.assertEqual(current.routes, self.routes)
        self.assertEqual(current.created_by, "OWNER-1")
        target = current.targets[0]
        self.assertEqual(target.provider_account_id, "google-account-a")
        self.assertEqual(target.provider_project_id, "google-project-a")
        self.assertEqual(target.quota_scope_id, "google-project-a")
        self.assertEqual(target.api_surface, "gemini.generateContent")
        self.assertEqual(target.secret_reference_id, "secret://group/tia/google-gemini")

    def test_optimistic_concurrency_rejects_stale_admin_screen(self):
        self.save()
        with self.assertRaises(ModelConfigurationConflict):
            self.save(expected=0)

    def test_rollback_creates_new_version_without_rewriting_history(self):
        first = self.save()
        changed = (ModelRoute("tia.outreach", "gpt"),)
        self.store.save(
            scope_id="GROUP-1", targets=self.targets, routes=changed,
            actor_id="OWNER-1", change_reason="try stronger model", expected_version=1,
        )
        rolled = self.store.rollback(
            scope_id="GROUP-1", to_version=first.version, actor_id="OWNER-1",
            change_reason="restore known route", expected_version=2,
        )
        self.assertEqual(rolled.version, 3)
        self.assertEqual(rolled.routes, first.routes)
        self.assertEqual(self.store.get_version("GROUP-1", 2).routes, changed)

    def test_audit_is_written_for_every_change(self):
        self.save()
        self.store.rollback(
            scope_id="GROUP-1", to_version=1, actor_id="OWNER-1",
            change_reason="restore", expected_version=1,
        )
        audit = self.store.list_audit("GROUP-1")
        self.assertEqual([item["action"] for item in audit], ["rollback:1", "save"])

    def test_legacy_snapshot_without_provider_identity_remains_readable(self):
        payload = {
            "targets": [{
                "target_id": "legacy-local",
                "provider_id": "local",
                "model_id": "legacy-model",
                "tier": "local",
                "allowed_classifications": ["public"],
                "enabled": True,
            }],
            "routes": [{
                "workload_id": "legacy-workload",
                "primary_target_id": "legacy-local",
                "fallback_target_ids": [],
            }],
        }
        self.db.execute(
            "INSERT INTO ai_model_config_versions VALUES (?,?,?,?,?,?,?)",
            ("LEGACY", 1, json.dumps(payload), "2026-12-01T00:00:00+00:00",
             "OWNER-1", "legacy snapshot", "save"),
        )
        snapshot = self.store.get_version("LEGACY", 1)
        self.assertIsNone(snapshot.targets[0].quota_scope_id)
        self.assertIsNone(snapshot.targets[0].secret_reference_id)

    def test_missing_scope_and_invalid_versions_fail_clearly(self):
        with self.assertRaises(ModelConfigurationNotFound):
            self.store.get_current("UNKNOWN")
        with self.assertRaises(ValueError):
            self.store.get_version("GROUP-1", 0)


if __name__ == "__main__":
    unittest.main()
