"""Tests for TIA source provenance and claim assessment."""

import sqlite3
import unittest

from group_foundation.models import Scope
from tia.evidence import (
    ClaimAssessment,
    EvidenceClassification,
    EvidenceItem,
    EvidencePolarity,
    EvidenceNotFound,
    SQLiteTIAEvidenceRepository,
)


def evidence(evidence_id="EV-001", **overrides):
    values = dict(
        evidence_id=evidence_id,
        scope=Scope("GRP-001", business_id="BUS-TIA"),
        subject_type="counterparty",
        subject_id="CP-001",
        claim_key="exports_fish_oil",
        source_url="https://example.org/export-profile",
        source_name="Official company profile",
        collected_at="2026-11-27T08:30:00Z",
        observation="The page states that the company exports fish oil.",
        polarity=EvidencePolarity.SUPPORTS,
        source_published_at="2026-10-01",
        source_context="Company export capabilities page",
    )
    values.update(overrides)
    return EvidenceItem(**values)


def assessment(**overrides):
    values = dict(
        assessment_id="ASM-001",
        scope=Scope("GRP-001", business_id="BUS-TIA"),
        subject_type="counterparty",
        subject_id="CP-001",
        claim_key="exports_fish_oil",
        classification=EvidenceClassification.UNVERIFIED,
        evidence_ids=("EV-001",),
        rationale="A source is recorded; independent corroboration and eligibility checks remain open.",
        assessed_by="EMP-002",
        assessed_at="2026-11-27T08:40:00Z",
    )
    values.update(overrides)
    return ClaimAssessment(**values)


class TIAEvidenceModelTests(unittest.TestCase):
    def test_source_requires_provenance_fields_and_http_url(self):
        with self.assertRaises(ValueError):
            evidence(source_url="javascript:alert(1)")
        with self.assertRaises(ValueError):
            evidence(source_name="")

    def test_assessment_requires_rationale_and_evidence_refs(self):
        with self.assertRaises(ValueError):
            assessment(evidence_ids=())
        with self.assertRaises(ValueError):
            assessment(rationale="")


class TIAEvidenceRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteTIAEvidenceRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def test_source_and_assessment_round_trip(self):
        item = evidence()
        self.repository.add_evidence(item)
        self.assertEqual(self.repository.get_evidence("EV-001", business_id="BUS-TIA"), item)
        record = assessment()
        self.repository.add_assessment(record)
        self.assertEqual(
            self.repository.list_assessments(
                business_id="BUS-TIA", subject_type="counterparty",
                subject_id="CP-001", claim_key="exports_fish_oil",
            ),
            (record,),
        )

    def test_assessment_cannot_reference_evidence_from_another_business(self):
        self.repository.add_evidence(evidence(
            scope=Scope("GRP-001", business_id="BUS-OTHER"),
        ))
        with self.assertRaises(EvidenceNotFound):
            self.repository.add_assessment(assessment(
                scope=Scope("GRP-001", business_id="BUS-TIA"),
            ))

    def test_evidence_read_is_business_scoped(self):
        self.repository.add_evidence(evidence())
        with self.assertRaises(EvidenceNotFound):
            self.repository.get_evidence("EV-001", business_id="BUS-OTHER")

    def test_classification_does_not_change_automatically_when_source_is_added(self):
        self.repository.add_evidence(evidence())
        record = assessment()
        self.repository.add_assessment(record)
        self.repository.add_evidence(evidence(
            "EV-002", source_name="Second source",
            source_url="https://second.example.org/profile",
            polarity=EvidencePolarity.CONTRADICTS,
            observation="The second source states that exports are not currently active.",
        ))
        latest = self.repository.list_assessments(
            business_id="BUS-TIA", subject_type="counterparty",
            subject_id="CP-001", claim_key="exports_fish_oil",
        )
        self.assertEqual(latest[0].classification, EvidenceClassification.UNVERIFIED)

    def test_duplicate_evidence_id_is_rejected(self):
        self.repository.add_evidence(evidence())
        from tia.evidence import EvidenceAlreadyExists
        with self.assertRaises(EvidenceAlreadyExists):
            self.repository.add_evidence(evidence())


if __name__ == "__main__":
    unittest.main()
