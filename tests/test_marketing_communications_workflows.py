"""Prepared final-batch acceptance tests for D08 Marketing & Communications."""
import sqlite3
import unittest
from decimal import Decimal
from group_operating_systems.jurisdiction import ActivityJurisdictionContext
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal,TrustedRequestContext
from group_operating_systems.marketing import (
    BrandProfile,MarketingStatus,ProductMarketingBrief,CreativeAssetRecord,AssetRightsStatus,
    CampaignPlan,CampaignChannel,MarketplaceListing,ListingStatus,
    CampaignPerformanceSnapshot,MarketingLeadRecord,LeadStatus,
    SQLiteMarketingRepository,MarketingApplicationService,MarketingServiceError,
)


def _actor(employee,principal):
    return TrustedRequestContext(
        principal=TrustedPrincipal(principal_id=principal,employee_id=employee,
            issuer="https://synthetic.invalid",subject=principal),
        authenticated_at="2026-11-28T10:00:00+00:00",
        authentication_method="synthetic_test_fixture",expires_at=1795860000,
        session_id="session:"+employee)


class _Context:
    def verify(self,context): return context


class _Authorizer:
    def require_scope(self,employee,permission,scope):
        if not employee or not permission or not isinstance(scope,Scope): raise PermissionError("denied")


class _Approval:
    def verify_approved_request(self,ref,*,task_id,scope): return ref=="APR-OWNER-"+task_id


class _ContentReviewer:
    def is_marketing_reviewer(self,employee,*,scope): return employee=="EMP-MKT-REVIEW"
    def verify_listing_review_record(self,ref,*,listing_id,reviewer_ref,scope): return ref=="LISTING-REVIEW-001"
    def is_lead_owner_authorized(self,owner,*,scope): return owner=="EMP-SALES"


class _ProductEvidence:
    def verify_product_claims(self,product_ref,attributes,claims,sources,*,scope):
        return bool(product_ref) and bool(attributes) and bool(claims) and bool(sources)


class _AssetRights:
    def verify_asset_rights(self,refs,*,source_refs,scope):
        return bool(refs) and all(x.startswith("rights://") for x in refs)


class _AssetOutput:
    def verify_rendered_asset(self,ref,*,prompt,scope,product_brief_id):
        return ref.startswith("asset://rendered/")


class _Budget:
    def verify_approved_budget(self,ref,*,scope,currency,amount,period_start,period_end):
        return ref=="BUD-001" and currency=="USD" and amount<=Decimal("500")
    def verify_finance_review(self,ref,*,budget_ref,scope,amount):
        return ref=="FIN-REVIEW-001"


class _PlatformPolicy:
    def verify_listing_compliance(self,platform,*,category,title,description,asset_refs,claim_evidence_refs,scope):
        return platform=="OpenSooq" and bool(title) and bool(description) and bool(asset_refs) and bool(claim_evidence_refs)


class _Publication:
    def verify_manual_publication(self,ref,*,platform,listing_id,scope):
        if ref!="fixture://publication/owner-proof": return None
        return {"external_listing_ref":"OPENSOOQ-LISTING-001","published_at":"2026-11-28T14:00:00Z"}


class _Consent:
    def verify_consent(self,basis,evidence,*,source_ref,scope):
        return basis=="documented_business_contact_consent" and evidence.startswith("fixture://consent/")


class _Performance:
    def verify_performance_sources(self,refs,*,campaign_id,scope,period_start,period_end):
        return bool(refs) and all(x.startswith("fixture://platform-metrics/") for x in refs)


class _Audit:
    def __init__(self): self.events=[]
    def record_marketing_event(self,**event): self.events.append(event)
    def record_marketing_read(self,**event): self.events.append(event)


class MarketingApplicationAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.scope=Scope("GRP-001",company_id="CO-001",business_id="BUS-001")
        self.repo=SQLiteMarketingRepository(self.db)
        self.audit=_Audit()
        self.service=MarketingApplicationService(
            context_verifier=_Context(),authorizer=_Authorizer(),approval_verifier=_Approval(),
            content_reviewer=_ContentReviewer(),product_evidence_verifier=_ProductEvidence(),
            asset_rights_verifier=_AssetRights(),asset_output_verifier=_AssetOutput(),
            budget_verifier=_Budget(),platform_policy_verifier=_PlatformPolicy(),
            publication_verifier=_Publication(),consent_verifier=_Consent(),
            performance_verifier=_Performance(),repository=self.repo,audit_sink=self.audit,
            transaction_context=lambda:self.db,
            permission_refs={key:"permission."+key for key in (
                "brand.create","brand.approve","product_brief.create","product_brief.review",
                "asset.create","asset.render_record","asset.review","asset.approve",
                "campaign.create","campaign.review","campaign.approve",
                "listing.create","listing.submit","listing.review","listing.approve","listing.record_publication",
                "lead.create","lead.read","performance.record","marketing.read")},
            clock=lambda:"2026-11-28T15:00:00Z")

    def tearDown(self): self.db.close()

    def prepare_brand_product_asset(self):
        brand=BrandProfile("BRAND-001",self.scope,"Group Trading Brand","Reliable sourcing",
            "Industrial buyers","Clear factual professional voice",("Verified specification only",),
            "fixture://brand/guidelines","EMP-MKT","2026-11-28T09:00:00Z")
        self.service.create_brand_draft(_actor("EMP-MKT","p-mkt"),brand,correlation_id="c1")
        self.service.approve_brand(_actor("EMP-OWNER","p-owner"),"BRAND-001",
            approval_ref="APR-OWNER-BRAND-001",correlation_id="c2")
        brief=ProductMarketingBrief("PROD-BRIEF-001",self.scope,"BRAND-001","PRODUCT-001",
            "Industrial component","Industrial supplies","Verified component description",
            (("material","verified alloy"),("grade","Grade A")),
            ("fixture://product-claim/specification",),("fixture://product-source/catalogue",),
            "EMP-MKT","2026-11-28T10:00:00Z")
        self.service.create_product_brief(_actor("EMP-MKT","p-mkt"),brief,correlation_id="c3")
        self.service.review_product_brief(_actor("EMP-MKT-REVIEW","p-review"),"PROD-BRIEF-001",correlation_id="c4")
        asset=CreativeAssetRecord("ASSET-001",self.scope,"BRAND-001","PROD-BRIEF-001",
            "product_image","Create a truthful product image from verified source facts",
            ("fixture://product-source/image",),("rights://owned/product-image",),
            "EMP-MKT","2026-11-28T11:00:00Z")
        self.service.create_asset_request(_actor("EMP-MKT","p-mkt"),asset,correlation_id="c5")
        self.service.record_rendered_asset(_actor("EMP-MKT","p-mkt"),"ASSET-001",
            rendered_asset_ref="asset://rendered/product-001",correlation_id="c6")
        self.service.review_asset(_actor("EMP-MKT-REVIEW","p-review"),"ASSET-001",correlation_id="c7")
        approved=self.service.approve_asset(_actor("EMP-OWNER","p-owner"),"ASSET-001",correlation_id="c8")
        self.assertEqual(approved.status,MarketingStatus.APPROVED)

    def test_product_claims_asset_rights_and_campaign_budget_approval(self):
        self.prepare_brand_product_asset()
        campaign=CampaignPlan("CAMP-001",self.scope,"BRAND-001","Generate qualified buyer enquiries",
            "Industrial distributors",CampaignChannel.PAID_SOCIAL,"2026-12-01","2026-12-15",
            Decimal("400"),"USD","BUD-001",("ASSET-001",),"EMP-MKT","2026-11-28T12:00:00Z")
        self.service.create_campaign(_actor("EMP-MKT","p-mkt"),campaign,correlation_id="c9")
        reviewed=self.service.review_campaign(_actor("EMP-MKT-REVIEW","p-review"),"CAMP-001",
            finance_review_ref="FIN-REVIEW-001",correlation_id="c10")
        self.assertEqual(reviewed.status,MarketingStatus.REVIEWED)
        approved=self.service.approve_campaign(_actor("EMP-OWNER","p-owner"),"CAMP-001",
            approval_ref="APR-OWNER-CAMP-001",correlation_id="c11")
        self.assertEqual(approved.status,MarketingStatus.APPROVED)


    def test_cross_border_campaign_requires_determination_before_owner_approval(self):
        self.prepare_brand_product_asset()
        pending = ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "AE"),
            connection_type="campaign execution and paid media operations across Egypt and UAE",
            evidence_refs=("campaign-scope:CAMP-XB", "media-plan:CAMP-XB"),
        )
        campaign = CampaignPlan(
            "CAMP-XB", self.scope, "BRAND-001", "Generate qualified regional buyer enquiries",
            "Industrial buyers in Egypt and UAE", CampaignChannel.PAID_SOCIAL,
            "2026-12-01", "2026-12-15", Decimal("400"), "USD", "BUD-001",
            ("ASSET-001",), "EMP-MKT", "2026-11-28T12:00:00Z",
            jurisdiction_context=pending,
        )
        self.service.create_campaign(_actor("EMP-MKT", "p-mkt"), campaign, correlation_id="xb-campaign")
        self.assertEqual(self.repo.get("campaign", "CAMP-XB").jurisdiction_context, pending)
        self.service.review_campaign(_actor("EMP-MKT-REVIEW", "p-review"), "CAMP-XB",
            finance_review_ref="FIN-REVIEW-001", correlation_id="xb-review")
        with self.assertRaisesRegex(MarketingServiceError, "Cross-border jurisdiction review"):
            self.service.approve_campaign(_actor("EMP-OWNER", "p-owner"), "CAMP-XB",
                approval_ref="APR-OWNER-CAMP-XB", correlation_id="xb-block")
        determined = ActivityJurisdictionContext.cross_border_determined(
            country_codes=("EG", "AE"),
            connection_type="campaign execution and paid media operations across Egypt and UAE",
            evidence_refs=("campaign-scope:CAMP-XB", "media-plan:CAMP-XB"),
            reviewed_by="EMP-LEGAL", determination_ref="DET-CAMP-XB",
            owner_approval_ref="APR-OWNER-CAMP-XB",
        )
        self.service.determine_marketing_jurisdiction(
            _actor("EMP-LEGAL", "p-legal"), "campaign", "CAMP-XB",
            determined_context=determined, approval_ref="APR-OWNER-CAMP-XB",
            correlation_id="xb-determined",
        )
        approved = self.service.approve_campaign(_actor("EMP-OWNER", "p-owner"), "CAMP-XB",
            approval_ref="APR-OWNER-CAMP-XB", correlation_id="xb-approved")
        self.assertEqual(approved.status, MarketingStatus.APPROVED)
        self.assertEqual(approved.jurisdiction_context, determined)

    def test_marketplace_listing_is_manual_and_requires_owner_approval_and_publication_proof(self):
        self.prepare_brand_product_asset()
        listing=MarketplaceListing("LIST-001",self.scope,"OpenSooq","BRAND-001","PROD-BRIEF-001",
            "Industrial component Grade A","Evidence-backed product description","Industrial supplies",
            Decimal("125"),"USD",("ASSET-001",),("fixture://product-claim/specification",),
            "EMP-MKT","2026-11-28T12:00:00Z")
        self.service.create_listing(_actor("EMP-MKT","p-mkt"),listing,correlation_id="c12")
        pending=self.service.submit_listing(_actor("EMP-MKT","p-mkt"),"LIST-001",
            expected_version=1,correlation_id="c13")
        reviewed=self.service.review_listing(_actor("EMP-MKT-REVIEW","p-review"),"LIST-001",
            review_ref="LISTING-REVIEW-001",correlation_id="c14")
        self.assertEqual(reviewed.status,ListingStatus.REVIEWED)
        ready=self.service.approve_listing(_actor("EMP-OWNER","p-owner"),"LIST-001",
            approval_ref="APR-OWNER-LIST-001",correlation_id="c15")
        self.assertEqual(ready.status,ListingStatus.READY_FOR_OWNER)
        published=self.service.record_manual_publication(_actor("EMP-OWNER","p-owner"),"LIST-001",
            publication_evidence_ref="fixture://publication/owner-proof",correlation_id="c16")
        self.assertEqual(published.status,ListingStatus.PUBLISHED)
        self.assertEqual(published.publication_mode,"manual")

    def test_lead_requires_consent_and_exact_scope_and_is_not_raw_pii(self):
        lead=MarketingLeadRecord("LEAD-001",self.scope,"marketplace","fixture://lead/source",
            "secure-contact-ref-001","documented_business_contact_consent",
            "fixture://consent/record-001","PRODUCT-001","EMP-SALES","EMP-MKT",
            "2026-11-28T12:00:00Z","2027-11-28")
        saved=self.service.create_lead(_actor("EMP-MKT","p-mkt"),lead,correlation_id="c17")
        self.assertEqual(saved.status,LeadStatus.NEW)
        other=Scope("GRP-001",company_id="CO-001",business_id="BUS-002")
        self.assertEqual(self.repo.list_for_scope("lead",other),())
        self.assertEqual(self.service.list_leads(_actor("EMP-SALES","p-sales"),self.scope,correlation_id="c18"),(lead,))

    def test_campaign_performance_metrics_are_evidence_backed_and_cumulative_spend_capped(self):
        self.prepare_brand_product_asset()
        campaign=CampaignPlan("CAMP-001",self.scope,"BRAND-001","Generate qualified buyer enquiries",
            "Industrial distributors",CampaignChannel.PAID_SOCIAL,"2026-12-01","2026-12-15",
            Decimal("400"),"USD","BUD-001",("ASSET-001",),"EMP-MKT","2026-11-28T12:00:00Z")
        self.service.create_campaign(_actor("EMP-MKT","p-mkt"),campaign,correlation_id="c19")
        self.service.review_campaign(_actor("EMP-MKT-REVIEW","p-review"),"CAMP-001",
            finance_review_ref="FIN-REVIEW-001",correlation_id="c20")
        self.service.approve_campaign(_actor("EMP-OWNER","p-owner"),"CAMP-001",
            approval_ref="APR-OWNER-CAMP-001",correlation_id="c21")
        snapshot=CampaignPerformanceSnapshot("CAMP-001",self.scope,"2026-12-01","2026-12-07",
            1000,100,10,2,Decimal("250"),"USD",("fixture://platform-metrics/week-1",),
            "2026-12-08T00:00:00Z",snapshot_id="PERF-001")
        self.service.record_campaign_performance(_actor("EMP-MKT","p-mkt"),snapshot,correlation_id="c22")
        over=CampaignPerformanceSnapshot("CAMP-001",self.scope,"2026-12-08","2026-12-15",
            1000,100,10,2,Decimal("200"),"USD",("fixture://platform-metrics/week-2",),
            "2026-12-16T00:00:00Z",snapshot_id="PERF-002")
        with self.assertRaises(MarketingServiceError):
            self.service.record_campaign_performance(_actor("EMP-MKT","p-mkt"),over,correlation_id="c23")


if __name__=="__main__":
    unittest.main()
