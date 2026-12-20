"""Tests for the WP-1 ↔ D03 read-only provenance composition."""

import unittest
from dataclasses import dataclass
from types import SimpleNamespace

from tia.products.review import ProductDiscoveryCounterpartyReviewPacket
from tia.products.research import (
    ProductDiscoveryProvenanceError,
    build_product_discovery_provenance_review_packets,
)


@dataclass(frozen=True)
class FakeD03Link:
    request_id: str = "REQ-1"
    candidate_id: str = "DCR-1"
    project_id: str = "PROJ-1"
    evidence: tuple = ("D03-EV-1",)
    gaps: tuple = ()
    warnings: tuple = ("exact_source_url_link_is_provenance_only",)
    has_exact_source_evidence: bool = True


def review(request_id="REQ-1", candidate_id="DCR-1", gaps=(), warnings=()):
    lead = SimpleNamespace(
        request_id=request_id,
        discovery_candidate=SimpleNamespace(candidate_id=candidate_id),
    )
    return ProductDiscoveryCounterpartyReviewPacket(
        lead=lead,
        counterparty_reviews=(),
        gaps=gaps,
        warnings=warnings,
    )


class ProductDiscoveryProvenanceTests(unittest.TestCase):
    def test_joins_only_exact_request_and_candidate_ids_and_preserves_d03_warning(self):
        packets = build_product_discovery_provenance_review_packets(
            (review(),),
            source_links=(FakeD03Link(),),
        )
        self.assertEqual(len(packets), 1)
        self.assertEqual(packets[0].source_link.project_id, "PROJ-1")
        self.assertTrue(packets[0].has_exact_source_evidence)
        self.assertIn("exact_source_url_link_is_provenance_only", packets[0].warnings)
        self.assertIn(
            "d03_source_provenance_does_not_verify_product_capability_or_supplier",
            packets[0].warnings,
        )
        self.assertTrue(packets[0].assembled)

    def test_missing_d03_link_is_an_explicit_gap(self):
        packet = build_product_discovery_provenance_review_packets(
            (review(),), source_links=()
        )[0]
        self.assertIsNone(packet.source_link)
        self.assertIn("d03_exact_source_provenance_link_missing", packet.gaps)
        self.assertFalse(packet.assembled)

    def test_d03_gaps_and_warnings_are_preserved_without_promotion(self):
        link = FakeD03Link(
            evidence=(),
            gaps=("exact_d03_source_url_evidence_missing",),
            warnings=("d03_evidence_status_is_not_tia_claim_or_supplier_verification",),
            has_exact_source_evidence=False,
        )
        packet = build_product_discovery_provenance_review_packets(
            (review(gaps=("product_specific_capability_evidence_missing",)),),
            source_links=(link,),
        )[0]
        self.assertIn("exact_d03_source_url_evidence_missing", packet.gaps)
        self.assertIn("product_specific_capability_evidence_missing", packet.gaps)
        self.assertIn("d03_link_contains_no_exact_source_evidence", packet.warnings)
        self.assertFalse(packet.has_exact_source_evidence)

    def test_rejects_wrong_candidate_or_request_link(self):
        with self.assertRaises(ProductDiscoveryProvenanceError):
            build_product_discovery_provenance_review_packets(
                (review(),),
                source_links=(FakeD03Link(candidate_id="DCR-OTHER"),),
            )

    def test_rejects_duplicate_d03_links(self):
        with self.assertRaises(ProductDiscoveryProvenanceError):
            build_product_discovery_provenance_review_packets(
                (review(),),
                source_links=(FakeD03Link(), FakeD03Link(project_id="PROJ-2")),
            )

    def test_rejects_unmatched_extra_d03_links(self):
        with self.assertRaises(ProductDiscoveryProvenanceError):
            build_product_discovery_provenance_review_packets(
                (review(),),
                source_links=(FakeD03Link(), FakeD03Link(candidate_id="DCR-2")),
            )


if __name__ == "__main__":
    unittest.main()
