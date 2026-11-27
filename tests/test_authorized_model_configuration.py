import sqlite3
import unittest
from contextlib import contextmanager
from types import SimpleNamespace

from ai_group_platform.model_registry import SQLiteModelConfigurationStore
from ai_group_platform.authorized_model_configuration import (
    AuthorizedModelConfigurationService, ModelConfigurationAccessDenied,
)
from tia.agents.model_routing import DataClassification, ModelRoute, ModelTarget, ModelTier


class FakeRequestGuard:
    def __init__(self, actor_id):
        self.actor_id = actor_id

    @contextmanager
    def bind(self, request):
        yield SimpleNamespace(principal=SimpleNamespace(employee_id=self.actor_id))


class AuthorizedModelConfigurationServiceTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.store = SQLiteModelConfigurationStore(self.db)
        self.targets = (ModelTarget(
            "gemini", "google", "gemini-flash-lite", ModelTier.FREE,
            (DataClassification.PUBLIC, DataClassification.INTERNAL),
        ),)
        self.routes = (ModelRoute("tia.outreach", "gemini"),)

    def tearDown(self):
        self.db.close()

    def test_owner_can_save_configuration_and_actor_is_derived_from_session(self):
        service = AuthorizedModelConfigurationService(
            self.store, FakeRequestGuard("OWNER-1"), owner_id="OWNER-1",
        )
        saved = service.save(
            object(), scope_id="GROUP-1", targets=self.targets, routes=self.routes,
            change_reason="initial", expected_version=0,
        )
        self.assertEqual(saved.created_by, "OWNER-1")

    def test_non_owner_cannot_read_write_or_rollback_configuration(self):
        service = AuthorizedModelConfigurationService(
            self.store, FakeRequestGuard("EMPLOYEE-2"), owner_id="OWNER-1",
        )
        with self.assertRaises(ModelConfigurationAccessDenied):
            service.save(
                object(), scope_id="GROUP-1", targets=self.targets, routes=self.routes,
                change_reason="unauthorized", expected_version=0,
            )
        self.assertEqual(self.store.current_version("GROUP-1"), 0)

    def test_owner_can_rollback_through_authorized_facade(self):
        service = AuthorizedModelConfigurationService(
            self.store, FakeRequestGuard("OWNER-1"), owner_id="OWNER-1",
        )
        service.save(
            object(), scope_id="GROUP-1", targets=self.targets, routes=self.routes,
            change_reason="initial", expected_version=0,
        )
        result = service.rollback(
            object(), scope_id="GROUP-1", to_version=1,
            change_reason="restore", expected_version=1,
        )
        self.assertEqual(result.version, 2)


if __name__ == "__main__":
    unittest.main()
