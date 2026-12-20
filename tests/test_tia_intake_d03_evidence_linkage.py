"""Tests for exact-source D03 provenance linkage to capability-led intake."""

import unittest

from group_foundation.models import Scope
from tia.evidence.models import EvidenceItem, EvidencePolarity
from tia.intake.models import IntakeOriginKind, IntakeSignalKind, TIAIntakeSignal
from tia.research_integration.intake_evidence import (
    IntakeEvidenceLinkError,
    link_intake_signal_to_d03_evidence,
)
from tia.research_integration.contracts import (
    D03EvidenceStatus,
    ResearchEvidenceReference,
    ResearchReadOutcome,
    ResearchReadPage,
)


SCOPE = Scope("GRP-001", business_id="BUS-TIA")


def signal(**overrides):
    values = dict(
        signal_id="SIG-001",
        scope=SCOPE,
        kind=IntakeSignalKind.CAPABILITY,
        origin_kind=IntakeOriginKind.PUBLIC_SOURCE,
        origin_reference="https://supplier.example/capabilities",
        title="Crude fish oil supply capability lead",
        statement="A public source states that the company supplies crude fish oil.",
        captured_by="EMP-001",
        captured_at="2026-12-20T10:00:00Z",
        source_evidence_ids=("TIA-SIG-EV-001",),
    )
    values.update(overrides)
    return TIAIntakeSignal(**values)


def tia_evidence(**overrides):
    values = dict(
        evidence_id="TIA-SIG-EV-001",
        scope=SCOPE,
        subject_type="intake_signal",
        subject_id="SIG-001",
        claim_key="intake.source_observation",
        source_url="https://supplier.example/capabilities",
        source_name="Supplier capability page",
        collected_at="2026-12-20T10:00:00Z",
        observation="The page states that the company supplies crude fish oil.",
        polarity=EvidencePolarity.NEUTRAL,
    )
    values.update(overrides)
    return EvidenceItem(**values)


def d03_evidence(**overrides):
    values = dict(
        evidence_id="D03-SIG-EV-001",
        project_id="PROJ-001",
        source_id="SRC-001",
        version=1,
        status=D03EvidenceStatus.VERIFIED,
        scope=SCOPE,
        source_url="https://supplier.example/capabilities",
        document_ref="doc://project-1/source-1",
        content_hash="sha256:abc123",
        source_version="web-snapshot-v1",
        publisher="Supplier",
        title="Capabilities",
        published_at="2026-12-18T00:00:00Z",
        retrieved_at="2026-12-20T10:00:00Z",
    )
    values.update(overrides)
    return ResearchEvidenceReference(**values)


def page(items, **overrides):
    values = dict(
        outcome=ResearchReadOutcome.COMPLETE,
        scope=SCOPE,
        query_fingerprint="query:intake-source-evidence",
        snapshot_ref="snapshot:001",
        ordering="evidence_id ASC, version ASC",
        terminal_page=True,
        next_cursor=None,
        items=items,
    )
    values.update(overrides)
    return ResearchReadPage(**values)


class IntakeD03EvidenceLinkTests(unittest.TestCase):
    def link(self, intake_signal=None, evidence_items=None, evidence_page=None, **kwargs):
        return link_intake_signal_to_d03_evidence(
            intake_signal or signal(),
            evidence_items if evidence_items is not None else (tia_evidence(),),
            evidence_page if evidence_page is not None else page((d03_evidence(),)),
            project_id=kwargs.get("project_id", "PROJ-001"),
            scope=kwargs.get("scope", SCOPE),
        )

    def test_exact_source_url_links_provenance_only(self):
        packet = self.link()
        self.assertTrue(packet.has_exact_source_evidence)
        self.assertTrue(packet.assembled)
        self.assertEqual(packet.signal_id, "SIG-001")
        self.assertEqual(packet.source_links[0].tia_evidence_id, "TIA-SIG-EV-001")
        self.assertEqual(packet.source_links[0].d03_evidence[0].evidence_id, "D03-SIG-EV-001")
        self.assertIn("exact_source_url_link_is_provenance_only", packet.warnings)
        self.assertIn(
            "d03_evidence_status_does_not_verify_intake_signal_or_market_hypothesis",
            packet.warnings,
        )
        self.assertIn(
            "source_url_match_does_not_establish_demand_buyer_interest_or_commercial_feasibility",
            packet.warnings,
        )

    def test_multiple_exact_url_evidence_versions_are_preserved(self):
        second = d03_evidence(
            evidence_id="D03-SIG-EV-002", version=2, source_version="web-snapshot-v2",
        )
        packet = self.link(evidence_page=page((d03_evidence(), second)))
        self.assertEqual(
            tuple(item.evidence_id for item in packet.source_links[0].d03_evidence),
            ("D03-SIG-EV-001", "D03-SIG-EV-002"),
        )

    def test_url_mismatch_is_gap_without_normalization(self):
        packet = self.link(
            evidence_items=(tia_evidence(source_url="https://supplier.example/capabilities/"),),
        )
        self.assertFalse(packet.has_exact_source_evidence)
        self.assertFalse(packet.assembled)
        self.assertEqual(packet.gaps, ("exact_d03_source_url_evidence_missing:TIA-SIG-EV-001",))

    def test_missing_tia_signal_evidence_is_explicit_gap(self):
        packet = self.link(evidence_items=())
        self.assertEqual(packet.gaps, ("tia_intake_source_evidence_missing:TIA-SIG-EV-001",))
        self.assertFalse(packet.assembled)

    def test_signal_without_source_references_is_not_assembled(self):
        internal_signal = signal(
            origin_kind=IntakeOriginKind.INTERNAL_RESEARCH,
            source_evidence_ids=(),
        )
        packet = self.link(
            intake_signal=internal_signal,
            evidence_items=(),
            evidence_page=page(()),
        )
        self.assertFalse(packet.assembled)
        self.assertEqual(
            packet.gaps,
            ("intake_signal_has_no_source_evidence_references",),
        )

    def test_captured_and_rejected_statuses_remain_warnings(self):
        packet = self.link(evidence_page=page((
            d03_evidence(status=D03EvidenceStatus.CAPTURED),
            d03_evidence(evidence_id="D03-SIG-EV-002", status=D03EvidenceStatus.REJECTED),
        )))
        self.assertIn("linked_d03_evidence_includes_captured_unverified_record", packet.warnings)
        self.assertIn("linked_d03_evidence_includes_rejected_record", packet.warnings)

    def test_incomplete_page_is_rejected(self):
        incomplete = page((), outcome=ResearchReadOutcome.INCOMPLETE,
            snapshot_ref=None, ordering=None, terminal_page=False, next_cursor="next")
        with self.assertRaisesRegex(IntakeEvidenceLinkError, "COMPLETE"):
            self.link(evidence_page=incomplete)

    def test_wrong_project_and_wrong_scope_are_rejected(self):
        with self.assertRaisesRegex(IntakeEvidenceLinkError, "project"):
            self.link(evidence_page=page((d03_evidence(project_id="PROJ-OTHER"),)))
        with self.assertRaisesRegex(IntakeEvidenceLinkError, "exact scope"):
            self.link(scope=Scope("GRP-001", business_id="BUS-OTHER"))

    def test_d03_duplicate_evidence_ids_are_rejected(self):
        duplicate = d03_evidence(evidence_id="D03-SIG-EV-001", version=2)
        with self.assertRaisesRegex(IntakeEvidenceLinkError, "unique"):
            self.link(evidence_page=page((d03_evidence(), duplicate)))

    def test_tia_evidence_must_be_explicitly_referenced_and_in_scope(self):
        with self.assertRaisesRegex(IntakeEvidenceLinkError, "not explicitly referenced"):
            self.link(evidence_items=(tia_evidence(evidence_id="UNREFERENCED"),))
        with self.assertRaisesRegex(IntakeEvidenceLinkError, "outside the exact intake scope"):
            self.link(evidence_items=(tia_evidence(scope=Scope("GRP-001", business_id="BUS-OTHER")),))

    def test_duplicate_tia_evidence_ids_are_rejected(self):
        with self.assertRaisesRegex(IntakeEvidenceLinkError, "duplicate TIA"):
            self.link(evidence_items=(tia_evidence(), tia_evidence()))


if __name__ == "__main__":
    unittest.main()
