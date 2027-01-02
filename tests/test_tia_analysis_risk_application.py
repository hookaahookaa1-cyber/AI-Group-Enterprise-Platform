"""Trusted application integration for persisted commercial analysis and risk review."""

import sqlite3
import time
import unittest
from datetime import datetime, timezone
from decimal import Decimal

from group_foundation.application import FoundationApplication
from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Employee, Group,
    IdentityStatus, JobRole, PermissionDefinition, PermissionStatus,
    PrincipalIdentity, RolePermissionGrant, Scope,
)
from group_foundation.repository import InMemoryRegistryRepository, ScopedPermissionGrant
from group_foundation.trusted_identity import ExternalIdentityBinding, VerifiedIdentityClaims
from tia.application import TIAApplication, TIAResearchIntegrationError
from tia.analysis import (
    CommercialAnalysisService, CostComponent, LandedCostScenario,
    RiskDisposition, RiskFlag, RiskReviewService, RiskSeverity,
    SQLiteCommercialAnalysisRepository, SQLiteRiskReviewRepository,
)
from tia.companies import CounterpartyProfile, CounterpartyRole, SQLiteCounterpartyRepository
from tia.discovery import DiscoveryIngestionService, SQLiteDiscoveryRepository
from tia.evidence import EvidenceItem, EvidencePolarity, SQLiteTIAEvidenceRepository
from tia.offers import Offer, OfferIntakeService, SQLiteOfferRepository
from tia.provenance.models import (
    AnalysisInputEvidenceLink, AnalysisInputKind, AnalysisInputProvenance,
    AnalysisInputValueState, FieldMappingState,
)
from tia.provenance.sqlite_repository import (
    SQLiteAnalysisInputEvidenceLinkRepository,
    SQLiteOfferFactEvidenceLinkRepository,
)
from tia.provenance.sqlite_d03_receipt_binding_repository import (
    SQLiteTIAEvidenceD03ReceiptBindingRepository,
)
from tia.agents.task_payload_provenance import (
    D03EvidenceIntegrityReceipt,
    UNPAID_EXTERNAL_MODEL_DESTINATION,
)
from tia.provenance.d03_receipt_binding import build_tia_evidence_d03_receipt_binding
from tia.research_integration.contracts import (
    D03EvidenceStatus, ResearchEvidenceReference, ResearchProjectReference,
    ResearchSourceMetadata,
)
from tia.research_integration.link_models import ResearchProjectLink
from tia.research_integration.link_repository import SQLiteResearchProjectLinkRepository
from tia.outreach import SQLiteRFQRepository
from tia.requests import BuyerMode, ProductRequirements, SQLiteTradeRequestRepository, TradeRequest
from tia.verification import CounterpartyVerificationService, SQLiteVerificationRepository
from tia.website_intelligence import WebsiteInspectionService



class FakeD03ReceiptBindingReader:
    def __init__(self, project_links):
        self.project_links = project_links

    def prepare(self, context, *, request, tia_evidence, correlation_id):
        link = self.project_links.get_for_request(
            request_id=request.request_id,
            request_version=request.version,
            scope=request.scope,
        )
        if link is None:
            return ()
        bindings = []
        for item in tia_evidence:
            d03 = ResearchEvidenceReference(
                evidence_id=f"D03-{item.evidence_id}",
                project_id=link.project_id,
                source_id="D03-SOURCE-001",
                version=3,
                status=D03EvidenceStatus.VERIFIED,
                scope=request.scope,
                source_url=item.source_url,
                document_ref=f"foundation-evidence://{request.scope.business_id}/object-1",
                content_hash="a" * 64,
                source_version="registry-revision-12",
                publisher="Official Registry",
                title="Company registration record",
                published_at="2026-11-20T00:00:00Z",
                retrieved_at="2026-11-21T00:00:00Z",
            )
            project = ResearchProjectReference(
                project_id=link.project_id,
                project_version=link.project_version,
                status="active",
                scope=request.scope,
            )
            source = ResearchSourceMetadata(
                source_id="D03-SOURCE-001",
                source_version=7,
                status="approved",
                scope=request.scope,
                trust_tier="official",
                permitted_use="internal_research",
                coverage={},
                metadata_version="source-metadata-v1",
            )
            receipt = D03EvidenceIntegrityReceipt(
                evidence_id=d03.evidence_id,
                evidence_version=d03.version,
                project_id=d03.project_id,
                source_id=d03.source_id,
                source_version=7,
                document_ref=d03.document_ref,
                content_hash=d03.content_hash,
                size_bytes=812,
                scope=request.scope,
                storage_verifier_id="foundation-filesystem-reader-v1",
                verification_ref=f"verification:{d03.evidence_id}:3",
                policy_verification_ref="policy:approved-source-7",
                transfer_authorization_ref="transfer:owner-approved",
                purpose="model_processing",
                destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
                verified_at=datetime(2026, 11, 27, 12, 25, tzinfo=timezone.utc),
            )
            bindings.append(build_tia_evidence_d03_receipt_binding(
                f"TIA-D03-BIND-{item.evidence_id}",
                item,
                d03,
                project,
                source,
                receipt,
                request_id=request.request_id,
                request_version=request.version,
                project_link=link,
            ))
        return tuple(bindings)


class StubVerifier:
    def __init__(self, claims):
        self.claims = claims

    def verify(self, credential):
        return self.claims


class TIAAnalysisRiskApplicationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        foundation_repo = InMemoryRegistryRepository()
        foundation_repo.add_group(Group("GRP-001", "AI Group"))
        foundation_repo.add_company(Company("CO-001", "GRP-001", "TIA Company"))
        foundation_repo.add_business(Business("BUS-TIA", "GRP-001", "CO-001", "TIA"))
        foundation_repo.add_employee(Employee("EMP-001", "TIA Analyst"))
        foundation_repo.add_role(JobRole("ROLE-001", "TIA Analyst", None))
        foundation_repo.add_identity(PrincipalIdentity(
            "PRINCIPAL-001", "EMP-001", status=IdentityStatus.ACTIVE,
        ))
        foundation_repo.add_assignment(Assignment(
            "ASG-001", "EMP-001", "ROLE-001",
            Scope("GRP-001", "CO-001", "BUS-TIA"), AssignmentStatus.ASSIGNED,
        ))
        permissions = (
            "tia.request.create", "tia.counterparty.create", "tia.evidence.add",
            "tia.offer.receive", "tia.offer.read", "tia.analysis.run", "tia.analysis.read", "tia.risk.review",
        )
        for permission in permissions:
            foundation_repo.add_permission_definition(PermissionDefinition(
                permission, "TIA analysis permission", False, PermissionStatus.ACTIVE, "OWNER",
            ))
            foundation_repo.add_role_permission(RolePermissionGrant(
                f"MAP-{permission}", "ROLE-001", permission,
                Scope("GRP-001", "CO-001", "BUS-TIA"), "OWNER",
            ))
            foundation_repo.add_scoped_grant(ScopedPermissionGrant(
                f"GRANT-{permission}", "EMP-001", permission,
                Scope("GRP-001", "CO-001", "BUS-TIA"), "OWNER",
            ))
        now = int(time.time())
        foundation = FoundationApplication(
            foundation_repo,
            credential_verifier=StubVerifier(VerifiedIdentityClaims(
                "https://issuer.example", "subject-001", "tia-api",
                now - 60, now + 3600, now - 30,
            )),
            expected_issuer="https://issuer.example",
            expected_audience="tia-api",
        )
        foundation.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "subject-001", "PRINCIPAL-001", "EMP-001",
        ))
        self.context = foundation.authenticate("opaque-test-credential")

        self.requests = SQLiteTradeRequestRepository(self.connection)
        self.counterparties = SQLiteCounterpartyRepository(self.connection)
        self.evidence = SQLiteTIAEvidenceRepository(self.connection)
        self.discovery = SQLiteDiscoveryRepository(self.connection)
        self.verification = SQLiteVerificationRepository(self.connection)
        self.offers = SQLiteOfferRepository(self.connection)
        self.offer_fact_evidence_links = SQLiteOfferFactEvidenceLinkRepository(self.connection)
        self.analysis_input_evidence_links = SQLiteAnalysisInputEvidenceLinkRepository(self.connection)
        self.research_project_links = SQLiteResearchProjectLinkRepository(self.connection)
        self.d03_receipt_bindings = SQLiteTIAEvidenceD03ReceiptBindingRepository(self.connection)
        self.analyses = SQLiteCommercialAnalysisRepository(self.connection)
        self.risk_records = SQLiteRiskReviewRepository(self.connection)
        offer_intake = OfferIntakeService(
            requests=self.requests, counterparties=self.counterparties,
            evidence=self.evidence, offers=self.offers,
        )
        self.app = TIAApplication(
            foundation,
            trade_requests=self.requests,
            counterparties=self.counterparties,
            evidence=self.evidence,
            discovery=DiscoveryIngestionService(self.discovery),
            verification=CounterpartyVerificationService(self.evidence, self.verification),
            website_inspection=WebsiteInspectionService(self.evidence),
            rfqs=SQLiteRFQRepository(self.connection),
            offer_intake=offer_intake,
            offers=self.offers,
            offer_fact_evidence_links=self.offer_fact_evidence_links,
            analysis_input_evidence_links=self.analysis_input_evidence_links,
            research_project_links=self.research_project_links,
            d03_receipt_bindings=self.d03_receipt_bindings,
            d03_receipt_binding_reader=FakeD03ReceiptBindingReader(self.research_project_links),
            commercial_analysis=CommercialAnalysisService(
                offers=self.offers, analyses=self.analyses,
            ),
            risk_reviews=RiskReviewService(
                offers=self.offers, evidence=self.evidence, reviews=self.risk_records,
            ),
        )

    def tearDown(self):
        self.connection.close()

    def create_offer(self):
        request = TradeRequest(
            request_id="REQ-ANL-APP-001",
            scope=Scope("GRP-001", "CO-001", "BUS-TIA"),
            title="Crude fish oil supply",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Crude Fish Oil", "Food-grade raw material"),
            target_countries=("Peru",),
            annual_quantity_tonnes=Decimal("30000"),
            created_by="CALLER",
            created_at="2026-11-27T12:00:00Z",
        )
        request = self.app.create_trade_request_as(self.context, request)
        party = CounterpartyProfile(
            counterparty_id="CP-ANL-APP-001",
            scope=request.scope,
            legal_name="Pacific Marine Oils S.A.",
            country="Peru",
            roles=(CounterpartyRole.SUPPLIER,),
            source_refs=("https://supplier.example/profile",),
            website_url="https://supplier.example",
        )
        self.app.create_counterparty_as(self.context, party)
        source = EvidenceItem(
            evidence_id="EV-ANL-APP-001",
            scope=request.scope,
            subject_type="counterparty",
            subject_id=party.counterparty_id,
            claim_key="export_activity",
            source_url="https://supplier.example/exports",
            source_name="Supplier export page",
            collected_at="2026-11-27T12:10:00Z",
            observation="Supplier page lists export activity.",
            polarity=EvidencePolarity.SUPPORTS,
        )
        self.app.add_evidence_as(self.context, source)
        item = Offer(
            offer_id="OFF-ANL-APP-001",
            request_id=request.request_id,
            counterparty_id=party.counterparty_id,
            scope=request.scope,
            source_reference="EMAIL-ANL-001",
            quoted_at="2026-11-27T12:15:00Z",
            price_per_tonne=Decimal("1250"),
            currency="USD",
            quantity_min_tonnes=Decimal("500"),
            quantity_max_tonnes=Decimal("1000"),
            incoterm_code="CIF",
            delivery_port="Shanghai",
            quality_specs=(),
            source_evidence_ids=(source.evidence_id,),
            created_by="CALLER",
            created_at="2026-11-27T12:16:00Z",
        )
        return request, party, source, self.app.receive_offer_as(self.context, item)

    def test_commercial_analysis_is_saved_under_trusted_analyst_and_audited(self):
        _, _, _, offer = self.create_offer()
        scenario = LandedCostScenario(
            offer=offer,
            base_currency="USD",
            offer_fx_rate_to_base=Decimal("1"),
            required_component_keys=("freight", "insurance"),
            cost_components=(
                CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
            ),
            analyst_id="CALLER",
            analyzed_at="CALLER",
            selling_price_per_tonne=Decimal("1600"),
            selling_price_currency="USD",
            selling_price_fx_rate_to_base=Decimal("1"),
        )
        record = self.app.analyze_offers_as(
            self.context, scenarios=(scenario,),
            analyzed_at="2026-11-27T12:30:00Z",
        )
        self.assertEqual(record.analyst_id, "EMP-001")
        self.assertEqual(record.results[0].total_landed_cost_per_tonne, Decimal("1370"))
        self.assertEqual(
            self.analyses.get_for_business(record.analysis_id, business_id="BUS-TIA"),
            record,
        )

    def test_caller_supplied_d03_receipt_binding_refs_are_discarded_before_analysis(self):
        _, _, source, offer = self.create_offer()
        self.app.record_analysis_input_evidence_link_as(
            self.context,
            AnalysisInputEvidenceLink(
                link_id="AIEL-D03-STRIP-001",
                scope=offer.scope,
                offer_id=offer.offer_id,
                offer_version=offer.version,
                input_key="freight",
                input_kind=AnalysisInputKind.FREIGHT,
                input_value_snapshot="100",
                evidence_id=source.evidence_id,
                source_locator=source.source_url,
                extraction_method="owner-reviewed-source-field",
                linked_by="UNTRUSTED-CALLER",
                linked_at="2026-11-27T12:20:00Z",
                unit="per_tonne",
                currency="USD",
                base_currency="USD",
                state=FieldMappingState.MAPPING_REVIEWED,
                mapping_reviewed_by="UNTRUSTED-CALLER",
                mapping_reviewed_at="2026-11-27T12:21:00Z",
            ),
        )
        provenance = AnalysisInputProvenance(
            provenance_id="AIP-D03-STRIP-001",
            scope=offer.scope,
            analysis_id="PENDING_SERVER_ASSIGNMENT",
            offer_id=offer.offer_id,
            input_key="freight",
            input_kind=AnalysisInputKind.FREIGHT,
            value_state=AnalysisInputValueState.SOURCE_STATED,
            value_text="100",
            recorded_by="UNTRUSTED-CALLER",
            recorded_at="2026-11-27T12:30:00Z",
            unit="per_tonne",
            currency="USD",
            base_currency="USD",
            source_reference=source.source_url,
            source_evidence_ids=(source.evidence_id,),
            source_observed_at="2026-11-27T12:10:00Z",
            collected_at="2026-11-27T12:11:00Z",
            d03_receipt_binding_refs=("CALLER-FABRICATED-BINDING",),
        )
        scenario = LandedCostScenario(
            offer=offer,
            base_currency="USD",
            offer_fx_rate_to_base=Decimal("1"),
            required_component_keys=("freight",),
            cost_components=(CostComponent("freight", Decimal("100"), "USD", Decimal("1")),),
            analyst_id="CALLER",
            analyzed_at="CALLER",
        )
        record = self.app.analyze_offers_as(
            self.context,
            scenarios=(scenario,),
            analyzed_at="2026-11-27T12:30:00Z",
            input_provenance=(provenance,),
        )
        self.assertEqual(record.input_provenance[0].source_mapping_refs, ("AIEL-D03-STRIP-001",))
        self.assertEqual(record.input_provenance[0].d03_receipt_binding_refs, ())

    def test_trusted_d03_receipt_is_persisted_and_bound_to_source_stated_analysis(self):
        request, _, source, offer = self.create_offer()
        self.research_project_links.create(ResearchProjectLink(
            link_id="TIA-D03-LINK-APP-001",
            request_id=request.request_id,
            request_version=request.version,
            project_id="D03-PROJECT-APP-001",
            project_version=5,
            scope=request.scope,
            created_by="EMP-001",
            created_at="2026-11-27T12:00:00Z",
        ))
        self.app.record_analysis_input_evidence_link_as(
            self.context,
            AnalysisInputEvidenceLink(
                link_id="AIEL-D03-TRUSTED-001",
                scope=offer.scope,
                offer_id=offer.offer_id,
                offer_version=offer.version,
                input_key="freight",
                input_kind=AnalysisInputKind.FREIGHT,
                input_value_snapshot="100",
                evidence_id=source.evidence_id,
                source_locator=source.source_url,
                extraction_method="owner-reviewed-source-field",
                linked_by="UNTRUSTED-CALLER",
                linked_at="2026-11-27T12:20:00Z",
                unit="per_tonne",
                currency="USD",
                base_currency="USD",
                state=FieldMappingState.MAPPING_REVIEWED,
                mapping_reviewed_by="UNTRUSTED-CALLER",
                mapping_reviewed_at="2026-11-27T12:21:00Z",
            ),
        )
        provenance = AnalysisInputProvenance(
            provenance_id="AIP-D03-TRUSTED-001",
            scope=offer.scope,
            analysis_id="PENDING_SERVER_ASSIGNMENT",
            offer_id=offer.offer_id,
            input_key="freight",
            input_kind=AnalysisInputKind.FREIGHT,
            value_state=AnalysisInputValueState.SOURCE_STATED,
            value_text="100",
            recorded_by="UNTRUSTED-CALLER",
            recorded_at="2026-11-27T12:30:00Z",
            unit="per_tonne",
            currency="USD",
            base_currency="USD",
            source_reference=source.source_url,
            source_evidence_ids=(source.evidence_id,),
            source_observed_at="2026-11-27T12:10:00Z",
            collected_at="2026-11-27T12:11:00Z",
        )
        scenario = LandedCostScenario(
            offer=offer,
            base_currency="USD",
            offer_fx_rate_to_base=Decimal("1"),
            required_component_keys=("freight", "insurance"),
            cost_components=(
                CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
            ),
            analyst_id="CALLER",
            analyzed_at="CALLER",
        )
        record = self.app.analyze_offers_as(
            self.context,
            scenarios=(scenario,),
            analyzed_at="2026-11-27T12:30:00Z",
            input_provenance=(provenance,),
        )
        binding_refs = record.input_provenance[0].d03_receipt_binding_refs
        self.assertEqual(binding_refs, ("TIA-D03-BIND-EV-ANL-APP-001",))
        stored = self.d03_receipt_bindings.list_for_tia_evidence(
            source.evidence_id, business_id=offer.scope.business_id,
        )
        self.assertEqual(tuple(item.binding_id for item in stored), binding_refs)
        self.assertEqual(stored[0].tia_request_id, request.request_id)
        self.assertEqual(stored[0].tia_request_version, request.version)
        self.assertEqual(stored[0].tia_project_link_id, "TIA-D03-LINK-APP-001")
        self.assertEqual(stored[0].d03_project_version, 5)
        self.assertEqual(record.input_provenance[0].value_state, AnalysisInputValueState.SOURCE_STATED)

    def test_counterparty_detail_read_rejects_same_business_wrong_group_scope(self):
        wrong_scope = Scope("GRP-OTHER", "CO-001", "BUS-TIA")
        party = CounterpartyProfile(
            counterparty_id="CP-WRONG-GROUP",
            scope=wrong_scope,
            legal_name="Wrong-scope Counterparty",
            country="Peru",
            roles=(CounterpartyRole.SUPPLIER,),
            source_refs=("https://supplier.example/profile",),
        )
        self.counterparties.create(party)
        with self.assertRaisesRegex(
            TIAResearchIntegrationError,
            "authoritative Foundation Business scope",
        ):
            self.app.get_counterparty_as(
                self.context,
                counterparty_id=party.counterparty_id,
                business_id="BUS-TIA",
            )

    def test_business_request_list_hides_rows_with_non_authoritative_group_scope(self):
        wrong_scope_request = TradeRequest(
            request_id="REQ-WRONG-GROUP",
            scope=Scope("GRP-OTHER", "CO-001", "BUS-TIA"),
            title="Wrong-scope request",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements("Fresh apples"),
            target_countries=("Poland",),
            created_by="EMP-001",
            created_at="2026-11-27T12:00:00Z",
        )
        self.requests.create(wrong_scope_request)
        records = self.app.list_trade_requests_as(
            self.context, business_id="BUS-TIA",
        )
        self.assertNotIn(wrong_scope_request.request_id, {
            item.request_id for item in records
        })

    def test_offer_evidence_mapping_read_rejects_same_business_wrong_group_link(self):
        _, _, source, offer = self.create_offer()
        wrong_scope_link = AnalysisInputEvidenceLink(
            link_id="TIA-INPUT-LINK-WRONG-SCOPE",
            scope=Scope("GRP-OTHER", "CO-001", "BUS-TIA"),
            offer_id=offer.offer_id,
            offer_version=offer.version,
            input_key="freight",
            input_kind=AnalysisInputKind.FREIGHT,
            input_value_snapshot="100 USD",
            evidence_id=source.evidence_id,
            source_locator=source.source_url,
            extraction_method="manual-review",
            linked_by="EMP-001",
            linked_at="2026-11-27T12:31:00Z",
        )
        self.analysis_input_evidence_links.add(wrong_scope_link)
        with self.assertRaisesRegex(
            TIAResearchIntegrationError,
            "exact authoritative Offer scope",
        ):
            self.app.list_offer_evidence_mappings_as(
                self.context,
                request_id=offer.request_id,
                business_id=offer.scope.business_id,
                offer_id=offer.offer_id,
            )

    def test_analysis_read_requires_distinct_permission_and_audits_exact_business_scope(self):
        _, _, _, offer = self.create_offer()
        scenario = LandedCostScenario(
            offer=offer, base_currency="USD",
            offer_fx_rate_to_base=Decimal("1"),
            required_component_keys=("freight", "insurance"),
            cost_components=(
                CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
            ),
            analyst_id="CALLER", analyzed_at="CALLER",
        )
        created = self.app.analyze_offers_as(
            self.context, scenarios=(scenario,),
            analyzed_at="2026-11-27T12:30:00Z",
        )
        loaded = self.app.read_analysis_as(
            self.context, analysis_id=created.analysis_id, business_id="BUS-TIA",
        )
        self.assertEqual(loaded, created)
        events = self.app.foundation.repository.list_audit_events(
            resource_type="commercial_analysis", resource_id=created.analysis_id,
        )
        self.assertEqual(
            [event.action for event in events],
            ["tia.analysis.run", "tia.analysis.read"],
        )
        self.assertTrue(all(event.scope_key == "business:BUS-TIA" for event in events))
        self.assertTrue(all(event.actor_id == "EMP-001" for event in events))

    def test_analysis_read_does_not_return_record_when_audit_append_fails(self):
        _, _, _, offer = self.create_offer()
        scenario = LandedCostScenario(
            offer=offer, base_currency="USD",
            offer_fx_rate_to_base=Decimal("1"),
            required_component_keys=(),
            cost_components=(),
            analyst_id="CALLER", analyzed_at="CALLER",
        )
        created = self.app.analyze_offers_as(
            self.context, scenarios=(scenario,),
            analyzed_at="2026-11-27T12:30:00Z",
        )
        repository = self.app.foundation.repository
        original_append = repository.append_audit
        def reject_append(event):
            raise RuntimeError("synthetic audit append rejection")
        repository.append_audit = reject_append
        try:
            with self.assertRaisesRegex(RuntimeError, "synthetic audit append rejection"):
                self.app.read_analysis_as(
                    self.context, analysis_id=created.analysis_id, business_id="BUS-TIA",
                )
        finally:
            repository.append_audit = original_append

    def test_analysis_read_denies_when_read_permission_is_absent(self):
        _, _, _, offer = self.create_offer()
        scenario = LandedCostScenario(
            offer=offer, base_currency="USD",
            offer_fx_rate_to_base=Decimal("1"),
            required_component_keys=(),
            cost_components=(),
            analyst_id="CALLER", analyzed_at="CALLER",
        )
        created = self.app.analyze_offers_as(
            self.context, scenarios=(scenario,),
            analyzed_at="2026-11-27T12:30:00Z",
        )
        self.app.foundation.repository.revoke_scoped_grant("GRANT-tia.analysis.read")
        with self.assertRaises(PermissionError):
            self.app.read_analysis_as(
                self.context, analysis_id=created.analysis_id, business_id="BUS-TIA",
            )

    def test_risk_review_is_saved_with_trusted_reviewer_and_manual_disposition(self):
        _, _, source, offer = self.create_offer()
        flag = RiskFlag(
            risk_key="export_activity",
            severity=RiskSeverity.MEDIUM,
            rationale="Website claim needs independent corroboration.",
            evidence_ids=(source.evidence_id,),
            mitigation="Obtain independent shipment or registry evidence.",
        )
        review = self.app.record_offer_risk_review_as(
            self.context,
            offer_id=offer.offer_id,
            business_id="BUS-TIA",
            disposition=RiskDisposition.HOLD_FOR_CLARIFICATION,
            rationale="Do not advance until corroboration is obtained.",
            flags=(flag,),
            reviewed_at="2026-11-27T12:40:00Z",
        )
        self.assertEqual(review.reviewer_id, "EMP-001")
        self.assertEqual(review.disposition, RiskDisposition.HOLD_FOR_CLARIFICATION)
        self.assertEqual(
            self.risk_records.list_for_offer(offer.offer_id, business_id="BUS-TIA"),
            (review,),
        )


if __name__ == "__main__":
    unittest.main()
