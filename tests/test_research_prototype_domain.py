import unittest
from datetime import datetime, timezone

from group_foundation.models import Scope
from group_operating_systems.research.experimentation import ExperimentEnvironment
from group_operating_systems.research.prototype import PrototypeRecord, PrototypeStatus


class PrototypeRecordTests(unittest.TestCase):
    def setUp(self):
        self.scope = Scope("GROUP-001", company_id="CO-001", business_id="BUS-001")
        self.created = datetime(2026, 12, 20, 1, tzinfo=timezone.utc)

    def record(self, **changes):
        values = dict(
            prototype_id="PROTO-001", prototype_version="0.1.0",
            scope=self.scope, title="Synthetic workflow prototype",
            intended_user_or_need="Internal operator workflow",
            design_summary="A bounded synthetic representation of the proposed workflow",
            constraints="No production data, external providers or deployment",
            environment=ExperimentEnvironment.SYNTHETIC,
            evidence_refs=("EVD-PROTOTYPE-001",), prepared_by="EMP-RESEARCHER",
            created_at=self.created,
        )
        values.update(changes)
        return PrototypeRecord(**values)

    def test_prototype_is_distinct_immutable_record(self):
        record = self.record()
        self.assertEqual(record.status, PrototypeStatus.DRAFT)
        with self.assertRaises(Exception):
            record.title = "mutated"
        self.assertFalse(record.production_readiness_proven)
        self.assertFalse(record.approved_product_or_service)

    def test_requires_exact_scope_and_nonproduction_environment(self):
        with self.assertRaises(ValueError):
            self.record(scope="BUS-001")
        with self.assertRaises(ValueError):
            self.record(environment="production")

    def test_requires_evidence_and_aware_utc_timestamp(self):
        with self.assertRaises(ValueError):
            self.record(evidence_refs=())
        with self.assertRaises(ValueError):
            self.record(created_at=datetime(2026, 12, 20, 1))

    def test_rejects_duplicate_evidence_and_invalid_status(self):
        with self.assertRaises(ValueError):
            self.record(evidence_refs=("EVD-1", "EVD-1"))
        with self.assertRaises(ValueError):
            self.record(status="deployed")

    def test_optional_canonical_references_are_validated(self):
        record = self.record(originating_poc_id="POC-001", related_research_project_id="RPROJ-001")
        self.assertEqual(record.originating_poc_id, "POC-001")
        with self.assertRaises(ValueError):
            self.record(originating_poc_id=" ")


if __name__ == "__main__":
    unittest.main()
