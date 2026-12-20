"""End-to-end contract test for the WP-1 and D03 provenance composition."""

import unittest
from types import SimpleNamespace

from tia.products.review import ProductDiscoveryCounterpartyReviewPacket
from tia.products.research import build_product_discovery_provenance_review_packets
from tia.research_integration.discovery_evidence import link_discovery_candidates_to_d03_evidence

from tests.test_tia_discovery_evidence_linkage import candidate, evidence, page


class ProductD03ProvenanceCompositionTests(unittest.TestCase):
    def test_real_d03_link_satisfies_wp1_adapter_contract(self):
        lead = candidate()
        d03_links = link_discovery_candidates_to_d03_evidence(
            (lead,),
            page((evidence(),)),
            request_id="REQ-1",
            project_id="PROJ-1",
            scope=lead.scope,
        )
        review = ProductDiscoveryCounterpartyReviewPacket(
            lead=SimpleNamespace(
                request_id="REQ-1",
                discovery_candidate=SimpleNamespace(candidate_id=lead.candidate_id),
            ),
            counterparty_reviews=(),
            gaps=(),
            warnings=(),
        )

        packet, = build_product_discovery_provenance_review_packets(
            (review,),
            source_links=d03_links,
        )

        self.assertTrue(packet.has_exact_source_evidence)
        self.assertEqual(packet.source_link.project_id, "PROJ-1")
        self.assertIn("exact_source_url_link_is_provenance_only", packet.warnings)
        self.assertIn(
            "d03_source_provenance_does_not_verify_product_capability_or_supplier",
            packet.warnings,
        )
        self.assertTrue(packet.assembled)


if __name__ == "__main__":
    unittest.main()
