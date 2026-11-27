import sqlite3
import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from datetime import datetime, timezone

from ai_group_platform.model_catalog import ModelCandidate, ModelSource, SQLiteModelCandidateCatalog
from ai_group_platform.authorized_model_catalog import (
    AuthorizedModelCatalogService, ModelCatalogAccessDenied,
)


class FakeRequestGuard:
    def __init__(self, actor_id):
        self.actor_id = actor_id

    @contextmanager
    def bind(self, request):
        yield SimpleNamespace(principal=SimpleNamespace(employee_id=self.actor_id))


class AuthorizedModelCatalogTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.catalog = SQLiteModelCandidateCatalog(self.db)
        self.catalog.save(
            ModelCandidate(
                candidate_id="candidate-1", provider_id="provider",
                model_id="model-v1", tier="unknown",
                sources=(ModelSource("https://example.org/model", "source", datetime.now(timezone.utc)),),
            ),
            actor_id="OWNER-1", change_reason="research", expected_version=0,
        )

    def tearDown(self):
        self.db.close()

    def test_only_verified_owner_can_read_catalogue(self):
        service = AuthorizedModelCatalogService(
            self.catalog, FakeRequestGuard("OWNER-1"), owner_id="OWNER-1",
        )
        self.assertEqual(service.list_current(object())[0].candidate.candidate_id, "candidate-1")
        self.assertEqual(service.get_current(object(), candidate_id="candidate-1").version, 1)

    def test_non_owner_is_denied_even_for_read_only_access(self):
        service = AuthorizedModelCatalogService(
            self.catalog, FakeRequestGuard("EMPLOYEE-2"), owner_id="OWNER-1",
        )
        with self.assertRaises(ModelCatalogAccessDenied):
            service.list_current(object())
        with self.assertRaises(ModelCatalogAccessDenied):
            service.get_current(object(), candidate_id="candidate-1")


if __name__ == "__main__":
    unittest.main()
