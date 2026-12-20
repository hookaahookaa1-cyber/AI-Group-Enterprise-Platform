"""Tests for exact-source WP-2 capability to D03 evidence provenance linkage."""

import unittest

from group_foundation.models import Scope
from tia.capabilities.models import CapabilityFamily, CounterpartyCapabilityAssertion
from tia.evidence.models import EvidenceItem, EvidencePolarity
from tia.research_integration.capability_evidence import (
    CapabilityEvidenceLinkError,
    link_capability_assertion_to_d03_evidence,
)
from tia.research_integration.contracts import (
    D03EvidenceStatus,
    ResearchEvidenceReference,
    ResearchReadOutcome,
    ResearchReadPage,
)


SCOPE = Scope("GRP-001", business_id="BUS-TIA")


def capability_assertion(**overrides):
    values = dict(
        assertion_id="CAP-001",
        scope=SCOPE,
        counterparty_id="CP-001",
        family=CapabilityFamily.GOODS_SUPPLY_MANUFACTURE,
        activity="supplies crude fish oil",
        claim_key="goods_supply.crude_fish_oil",
        source_wording="The company states that it supplies crude fish oil.",
        evidence_ids=("TIA-EV-001",),
    )
    values.update(overrides)
    return CounterpartyCapabilityAssertion(**values)


def tia_evidence(**overrides):
    values = dict(
        evidence_id="TIA-EV-001",
        scope=SCOPE,
        subject_type="counterparty",
        subject_id="CP-001",
        claim_key="goods_supply.crude_fish_oil",
        source_url="https://supplier.example/capabilities",
        source_name="Supplier capability page",
        collected_at="2026-12-20T10:00:00Z",
        observation="The company states that it supplies crude fish oil.",
        polarity=EvidencePolarity.SUPPORTS,
        source_published_at="2026-12-18T00:00:00Z",
    )
    values.update(overrides)
    return EvidenceItem(**values)


def d03_evidence(**overrides):
    values = dict(
        evidence_id="D03-EV-001",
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


def evidence_page(items, **overrides):
    values = dict(
        outcome=ResearchReadOutcome.COMPLETE,
        scope=SCOPE,
        query_fingerprint="query:capability-source-evidence",
        snapshot_ref="snapshot:001",
        ordering="evidence_id ASC, version ASC",
        terminal_page=True,
        next_cursor=None,
        items=items,
    )
    values.update(overrides)
    return ResearchReadPage(**values)


class CapabilityD03EvidenceLinkTests(unittest.TestCase):
    def link(self, assertion=None, evidence_items=None, page=None, **kwargs):
        return link_capability_assertion_to_d03_evidence(
            assertion or capability_assertion(),
            evidence_items if evidence_items is not None else (tia_evidence(),),
            page or evidence_page((d03_evidence(),)),
            project_id=kwargs.get("project_id", "PROJ-001"),
            scope=kwargs.get("scope", SCOPE),
        )

    def test_exact_source_url_links_provenance_without_claim_verification(self):
        packet = self.link()
        self.assertTrue(packet.has_exact_source_evidence)
        self.assertEqual(packet.assertion_id, "CAP-001")
        self.assertEqual(packet.source_links[0].tia_evidence_id, "TIA-EV-001")
        self.assertEqual(packet.source_links[0].d03_evidence[0].evidence_id, "D03-EV-001")
        self.assertIn("exact_source_url_link_is_provenance_only", packet.warnings)
        self.assertIn("d03_evidence_status_is_not_tia_claim_or_supplier_verification", packet.warnings)
        self.assertIn("source_url_match_does_not_establish_claim_support_or_current_capability", packet.warnings)

    def test_multiple_d03_versions_for_exact_url_are_preserved(self):
        newer = d03_evidence(evidence_id="D03-EV-002", version=2, source_version="web-snapshot-v2")
        packet = self.link(page=evidence_page((d03_evidence(), newer)))
        self.assertEqual(
            tuple(item.evidence_id for item in packet.source_links[0].d03_evidence),
            ("D03-EV-001", "D03-EV-002"),
        )

    def test_url_mismatch_is_an_explicit_gap_without_normalization(self):
        packet = self.link(
            evidence_items=(tia_evidence(source_url="https://supplier.example/capabilities/"),),
        )
        self.assertFalse(packet.has_exact_source_evidence)
        self.assertEqual(packet.gaps, ("exact_d03_source_url_evidence_missing:TIA-EV-001",))

    def test_captured_and_rejected_d03_statuses_remain_warnings(self):
        page = evidence_page((
            d03_evidence(status=D03EvidenceStatus.CAPTURED),
            d03_evidence(evidence_id="D03-EV-002", status=D03EvidenceStatus.REJECTED),
        ))
        packet = self.link(page=page)
        self.assertIn("linked_d03_evidence_includes_captured_unverified_record", packet.warnings)
        self.assertIn("linked_d03_evidence_includes_rejected_record", packet.warnings)

    def test_incomplete_d03_page_is_rejected(self):
        with self.assertRaisesRegex(CapabilityEvidenceLinkError, "COMPLETE"):
            self.link(page=evidence_page((), outcome=ResearchReadOutcome.INCOMPLETE,
                snapshot_ref=None, ordering=None, terminal_page=False, next_cursor="next"))

    def test_other_project_or_scope_is_rejected(self):
        with self.assertRaisesRegex(CapabilityEvidenceLinkError, "project"):
            self.link(page=evidence_page((d03_evidence(project_id="PROJ-OTHER"),)))
        with self.assertRaisesRegex(CapabilityEvidenceLinkError, "exact scope"):
            self.link(scope=Scope("GRP-001", business_id="BUS-OTHER"))

    def test_duplicate_d03_evidence_ids_are_rejected(self):
        duplicate = d03_evidence(evidence_id="D03-EV-001", version=2)
        with self.assertRaisesRegex(CapabilityEvidenceLinkError, "unique"):
            self.link(page=evidence_page((d03_evidence(), duplicate)))

    def test_tia_evidence_must_match_exact_counterparty_claim_and_scope(self):
        with self.assertRaisesRegex(CapabilityEvidenceLinkError, "exact capability claim"):
            self.link(evidence_items=(tia_evidence(claim_key="goods_supply.other"),))
        with self.assertRaisesRegex(CapabilityEvidenceLinkError, "exact capability claim"):
            self.link(evidence_items=(tia_evidence(subject_id="CP-OTHER"),))

    def test_missing_tia_evidence_is_a_gap_not_a_false_link(self):
        packet = self.link(evidence_items=())
        self.assertFalse(packet.has_exact_source_evidence)
        self.assertEqual(packet.gaps, ("tia_capability_evidence_missing:TIA-EV-001",))

    def test_duplicate_tia_evidence_ids_are_rejected(self):
        with self.assertRaisesRegex(CapabilityEvidenceLinkError, "duplicate TIA"):
            self.link(evidence_items=(tia_evidence(), tia_evidence()))


if __name__ == "__main__":
    unittest.main()
