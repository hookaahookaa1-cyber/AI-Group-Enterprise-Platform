"""Tests for exact-source TIA discovery ↔ D03 evidence linkage."""
import unittest

from group_foundation.models import Scope
from tia.companies.models import CounterpartyRole
from tia.discovery.models import CandidateSeed, DiscoveryCandidate
from tia.requests.models import BuyerMode, ProductRequirements, TradeRequest
from tia.research_integration.contracts import (
    D03EvidenceStatus,
    ResearchEvidenceReference,
    ResearchReadOutcome,
    ResearchReadPage,
)
from tia.research_integration.discovery_evidence import (
    DiscoveryEvidenceLinkError,
    link_discovery_candidates_to_d03_evidence,
)


SCOPE = Scope("GRP-1", company_id="COMP-1", business_id="BUS-1")
REQUEST = TradeRequest(
    request_id="REQ-1",
    scope=SCOPE,
    title="Find crude fish oil suppliers",
    buyer_mode=BuyerMode.BUYER_FIRST,
    product=ProductRequirements("Crude Fish Oil"),
    target_countries=("China",),
    created_by="EMP-1",
    created_at="2026-12-20T10:00:00Z",
)


def candidate(candidate_id="CAND-1", source_url="https://registry.example/company/1"):
    return DiscoveryCandidate.from_seed(
        candidate_id=candidate_id,
        request=REQUEST,
        seed=CandidateSeed(
            legal_name="Example Exporter Ltd",
            country="Peru",
            roles=(CounterpartyRole.EXPORTER,),
            source_url=source_url,
            source_name="Official registry",
            discovered_at="2026-12-20T10:01:00Z",
        ),
    )


def evidence(evidence_id="EVD-1", source_url="https://registry.example/company/1",
             status=D03EvidenceStatus.CAPTURED, project_id="PROJ-1", scope=SCOPE):
    return ResearchEvidenceReference(
        evidence_id=evidence_id,
        project_id=project_id,
        source_id="SRC-1",
        version=1,
        status=status,
        scope=scope,
        source_url=source_url,
        document_ref=f"object://d03/{evidence_id}",
        content_hash="a" * 64,
        source_version="registry-v1",
        publisher="Official registry",
        title="Company register entry",
        published_at="2026-12-01",
        retrieved_at="2026-12-20T10:02:00Z",
    )


def page(items, outcome=ResearchReadOutcome.COMPLETE, scope=SCOPE):
    return ResearchReadPage(
        outcome=outcome,
        scope=scope,
        query_fingerprint="query-v1",
        snapshot_ref="snapshot-v1",
        ordering="evidence_id ASC",
        terminal_page=(outcome is ResearchReadOutcome.COMPLETE),
        next_cursor=None if outcome is ResearchReadOutcome.COMPLETE else "cursor-1",
        items=tuple(items),
    )


class DiscoveryEvidenceLinkageTests(unittest.TestCase):
    def test_links_only_identical_source_urls_and_preserves_status(self):
        links = link_discovery_candidates_to_d03_evidence(
            (candidate(),),
            page((evidence(status=D03EvidenceStatus.VERIFIED),)),
            request_id="REQ-1",
            project_id="PROJ-1",
            scope=SCOPE,
        )
        self.assertEqual(len(links), 1)
        self.assertEqual(tuple(item.evidence_id for item in links[0].evidence), ("EVD-1",))
        self.assertTrue(links[0].has_exact_source_evidence)
        self.assertIn("exact_source_url_link_is_provenance_only", links[0].warnings)
        self.assertIn(
            "d03_evidence_status_is_not_tia_claim_or_supplier_verification",
            links[0].warnings,
        )
        self.assertEqual(links[0].gaps, ())

    def test_does_not_match_hostname_or_company_name_when_url_differs(self):
        links = link_discovery_candidates_to_d03_evidence(
            (candidate(source_url="https://registry.example/company/1?view=full"),),
            page((evidence(),)),
            request_id="REQ-1",
            project_id="PROJ-1",
            scope=SCOPE,
        )
        self.assertFalse(links[0].has_exact_source_evidence)
        self.assertEqual(links[0].gaps, ("exact_d03_source_url_evidence_missing",))

    def test_rejected_and_captured_evidence_remain_visible_as_warnings(self):
        links = link_discovery_candidates_to_d03_evidence(
            (candidate(),),
            page((
                evidence("EVD-CAPTURED", status=D03EvidenceStatus.CAPTURED),
                evidence("EVD-REJECTED", status=D03EvidenceStatus.REJECTED),
            )),
            request_id="REQ-1",
            project_id="PROJ-1",
            scope=SCOPE,
        )
        self.assertEqual(
            {item.evidence_id for item in links[0].evidence},
            {"EVD-CAPTURED", "EVD-REJECTED"},
        )
        self.assertIn("linked_d03_evidence_includes_rejected_record", links[0].warnings)
        self.assertIn("linked_d03_evidence_includes_captured_unverified_record", links[0].warnings)

    def test_incomplete_page_is_not_used_for_linkage(self):
        with self.assertRaisesRegex(DiscoveryEvidenceLinkError, "COMPLETE"):
            link_discovery_candidates_to_d03_evidence(
                (candidate(),),
                page((evidence(),), outcome=ResearchReadOutcome.INCOMPLETE),
                request_id="REQ-1",
                project_id="PROJ-1",
                scope=SCOPE,
            )

    def test_rejects_candidate_scope_or_request_drift(self):
        wrong_request = DiscoveryCandidate.from_seed(
            candidate_id="CAND-WRONG",
            request=REQUEST,
            seed=CandidateSeed(
                legal_name="Other Exporter",
                country="Peru",
                roles=(CounterpartyRole.EXPORTER,),
                source_url="https://registry.example/company/2",
                source_name="Official registry",
                discovered_at="2026-12-20T10:01:00Z",
            ),
        )
        wrong_request = DiscoveryCandidate(
            **{**wrong_request.__dict__, "request_id": "REQ-OTHER"}
        )
        with self.assertRaisesRegex(DiscoveryEvidenceLinkError, "request ID"):
            link_discovery_candidates_to_d03_evidence(
                (wrong_request,),
                page((evidence(),)),
                request_id="REQ-1",
                project_id="PROJ-1",
                scope=SCOPE,
            )

    def test_rejects_evidence_from_another_project(self):
        with self.assertRaisesRegex(DiscoveryEvidenceLinkError, "linked project"):
            link_discovery_candidates_to_d03_evidence(
                (candidate(),),
                page((evidence(project_id="PROJ-OTHER"),)),
                request_id="REQ-1",
                project_id="PROJ-1",
                scope=SCOPE,
            )

    def test_rejects_duplicate_evidence_ids(self):
        with self.assertRaisesRegex(DiscoveryEvidenceLinkError, "unique"):
            link_discovery_candidates_to_d03_evidence(
                (candidate(),),
                page((evidence(), evidence())),
                request_id="REQ-1",
                project_id="PROJ-1",
                scope=SCOPE,
            )


if __name__ == "__main__":
    unittest.main()
