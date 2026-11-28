"""Authorized Marketing & Communications operating workflows.

Creative generation and marketplace publication are ports/manual steps only;
this service does not activate paid campaigns or publish listings externally.
"""
from __future__ import annotations
from dataclasses import replace
from decimal import Decimal
from typing import Callable
from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, JurisdictionContextError, validate_context_transition
from .models import (
    BrandProfile,MarketingStatus,ProductMarketingBrief,CreativeAssetRecord,AssetRightsStatus,
    CampaignPlan,CampaignPerformanceSnapshot,MarketplaceListing,ListingStatus,
    MarketingLeadRecord,LeadStatus,
)
from .repository import SQLiteMarketingRepository


class MarketingServiceError(RuntimeError): pass


class MarketingApplicationService:
    def __init__(self,*,context_verifier,authorizer,approval_verifier,content_reviewer,
                 product_evidence_verifier,asset_rights_verifier,asset_output_verifier,
                 budget_verifier,platform_policy_verifier,publication_verifier,
                 consent_verifier,performance_verifier,repository:SQLiteMarketingRepository,
                 audit_sink,transaction_context:Callable[[],object],permission_refs:dict[str,str],
                 clock:Callable[[],str]):
        required={"brand.create","brand.approve","product_brief.create","product_brief.review",
            "asset.create","asset.render_record","asset.review","asset.approve",
            "campaign.create","campaign.review","campaign.approve",
            "listing.create","listing.submit","listing.review","listing.approve","listing.record_publication",
            "lead.create","lead.read","performance.record","marketing.read"}
        if not isinstance(permission_refs,dict) or set(permission_refs)!=required:
            raise ValueError("Exact Marketing permission references are required")
        self.context_verifier=context_verifier; self.authorizer=authorizer
        self.approval_verifier=approval_verifier; self.content_reviewer=content_reviewer
        self.product_evidence_verifier=product_evidence_verifier
        self.asset_rights_verifier=asset_rights_verifier; self.asset_output_verifier=asset_output_verifier
        self.budget_verifier=budget_verifier; self.platform_policy_verifier=platform_policy_verifier
        self.publication_verifier=publication_verifier; self.consent_verifier=consent_verifier
        self.performance_verifier=performance_verifier; self.repository=repository
        self.audit_sink=audit_sink; self.transaction_context=transaction_context
        self.permission_refs=dict(permission_refs); self.clock=clock

    def _trusted(self,context):
        if not isinstance(context,TrustedRequestContext): raise MarketingServiceError("Trusted context required")
        trusted=self.context_verifier.verify(context)
        if not isinstance(trusted,TrustedRequestContext): raise MarketingServiceError("Invalid trusted context")
        return trusted

    def _authorize(self,trusted,key,scope):
        self.authorizer.require_scope(trusted.principal.employee_id,self.permission_refs[key],scope)

    def _audit(self,trusted,record,record_type,action,correlation_id):
        record_id=(getattr(record,"brand_id",None) if record_type=="brand" else None)
        record_id=record_id or getattr(record,"product_brief_id",None) or getattr(record,"asset_id",None)
        record_id=record_id or getattr(record,"campaign_id",None) or getattr(record,"listing_id",None)
        record_id=record_id or getattr(record,"lead_id",None) or getattr(record,"snapshot_id",None)
        status=getattr(record,"status",getattr(record,"rights_status",None))
        self.audit_sink.record_marketing_event(principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,scope=record.scope,record_type=record_type,
            record_id=record_id,status=status.value if hasattr(status,"value") else "recorded",
            action=action,version=record.version,correlation_id=correlation_id)

    def create_brand_draft(self,context,brand:BrandProfile,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"brand.create",brand.scope)
        if brand.created_by!=trusted.principal.employee_id or brand.status!=MarketingStatus.DRAFT:
            raise MarketingServiceError("Only the authenticated preparer may create a Draft brand")
        with self.transaction_context():
            saved=self.repository.create("brand",brand); self._audit(trusted,saved,"brand","brand.created",correlation_id)
        return saved

    def approve_brand(self,context,brand_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); brand=self.repository.get("brand",brand_id)
        self._authorize(trusted,"brand.approve",brand.scope)
        if brand.status!=MarketingStatus.DRAFT or trusted.principal.employee_id==brand.created_by:
            raise MarketingServiceError("Brand approval requires independent Owner authority")
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=brand_id,scope=brand.scope):
            raise MarketingServiceError("Owner approval evidence is not verified")
        approved=replace(brand,status=MarketingStatus.APPROVED,approval_ref=approval_ref,version=brand.version+1)
        with self.transaction_context():
            saved=self.repository.save("brand",approved,expected_version=brand.version)
            self._audit(trusted,saved,"brand","brand.approved",correlation_id)
        return saved

    def create_product_brief(self,context,brief:ProductMarketingBrief,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"product_brief.create",brief.scope)
        if brief.prepared_by!=trusted.principal.employee_id or brief.status!=MarketingStatus.DRAFT:
            raise MarketingServiceError("Only the authenticated preparer may create a Draft product brief")
        brand=self.repository.get("brand",brief.brand_id)
        if brand.scope!=brief.scope or brand.status!=MarketingStatus.APPROVED:
            raise MarketingServiceError("Product marketing requires an approved brand in exact scope")
        if not self.product_evidence_verifier.verify_product_claims(
            brief.product_ref,brief.attributes,brief.claim_evidence_refs,brief.source_refs,scope=brief.scope
        ):
            raise MarketingServiceError("Product facts and marketing claims are not evidence-verified")
        with self.transaction_context():
            saved=self.repository.create("product_brief",brief)
            self._audit(trusted,saved,"product_brief","product_brief.created",correlation_id)
        return saved

    def review_product_brief(self,context,brief_id,*,correlation_id):
        trusted=self._trusted(context); brief=self.repository.get("product_brief",brief_id)
        self._authorize(trusted,"product_brief.review",brief.scope)
        if brief.status!=MarketingStatus.DRAFT or trusted.principal.employee_id==brief.prepared_by:
            raise MarketingServiceError("Product brief requires independent review")
        if not self.content_reviewer.is_marketing_reviewer(trusted.principal.employee_id,scope=brief.scope):
            raise MarketingServiceError("Marketing reviewer assignment is not verified")
        reviewed=replace(brief,status=MarketingStatus.REVIEWED,reviewed_by=trusted.principal.employee_id,
            reviewed_at=self.clock(),version=brief.version+1)
        with self.transaction_context():
            saved=self.repository.save("product_brief",reviewed,expected_version=brief.version)
            self._audit(trusted,saved,"product_brief","product_brief.reviewed",correlation_id)
        return saved

    def create_asset_request(self,context,asset:CreativeAssetRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"asset.create",asset.scope)
        if asset.created_by!=trusted.principal.employee_id or asset.status!=MarketingStatus.DRAFT:
            raise MarketingServiceError("Only the authenticated preparer may create a Draft creative request")
        brief=self.repository.get("product_brief",asset.product_brief_id)
        if brief.scope!=asset.scope or brief.status!=MarketingStatus.REVIEWED or brief.brand_id!=asset.brand_id:
            raise MarketingServiceError("Creative request requires reviewed product facts and matching brand")
        with self.transaction_context():
            saved=self.repository.create("asset",asset); self._audit(trusted,saved,"asset","asset.requested",correlation_id)
        return saved

    def record_rendered_asset(self,context,asset_id,*,rendered_asset_ref,correlation_id):
        trusted=self._trusted(context); asset=self.repository.get("asset",asset_id)
        self._authorize(trusted,"asset.render_record",asset.scope)
        if asset.status!=MarketingStatus.DRAFT:
            raise MarketingServiceError("Only a Draft creative request can receive rendered output")
        if not self.asset_output_verifier.verify_rendered_asset(rendered_asset_ref,
            prompt=asset.creative_prompt,scope=asset.scope,product_brief_id=asset.product_brief_id):
            raise MarketingServiceError("Rendered creative output is not verified")
        if not self.asset_rights_verifier.verify_asset_rights(asset.rights_evidence_refs,
            source_refs=asset.source_refs,scope=asset.scope):
            raise MarketingServiceError("Creative asset usage rights are not verified")
        updated=replace(asset,rendered_asset_ref=rendered_asset_ref,
            rights_status=AssetRightsStatus.VERIFIED,status=MarketingStatus.UNDER_REVIEW,
            version=asset.version+1)
        with self.transaction_context():
            saved=self.repository.save("asset",updated,expected_version=asset.version)
            self._audit(trusted,saved,"asset","asset.render_recorded",correlation_id)
        return saved

    def review_asset(self,context,asset_id,*,correlation_id):
        trusted=self._trusted(context); asset=self.repository.get("asset",asset_id)
        self._authorize(trusted,"asset.review",asset.scope)
        if asset.status!=MarketingStatus.UNDER_REVIEW or trusted.principal.employee_id==asset.created_by:
            raise MarketingServiceError("Creative asset requires independent review")
        if not self.content_reviewer.is_marketing_reviewer(trusted.principal.employee_id,scope=asset.scope):
            raise MarketingServiceError("Marketing reviewer assignment is not verified")
        reviewed=replace(asset,status=MarketingStatus.REVIEWED,reviewed_by=trusted.principal.employee_id,
            reviewed_at=self.clock(),version=asset.version+1)
        with self.transaction_context():
            saved=self.repository.save("asset",reviewed,expected_version=asset.version)
            self._audit(trusted,saved,"asset","asset.reviewed",correlation_id)
        return saved

    def approve_asset(self,context,asset_id,*,correlation_id):
        trusted=self._trusted(context); asset=self.repository.get("asset",asset_id)
        self._authorize(trusted,"asset.approve",asset.scope)
        if asset.status!=MarketingStatus.REVIEWED or asset.rights_status!=AssetRightsStatus.VERIFIED or not asset.rendered_asset_ref:
            raise MarketingServiceError("Only reviewed assets with verified rights/output can be approved")
        if trusted.principal.employee_id==asset.reviewed_by:
            raise MarketingServiceError("Creative asset reviewer cannot approve their own review")
        approved=replace(asset,status=MarketingStatus.APPROVED,version=asset.version+1)
        with self.transaction_context():
            saved=self.repository.save("asset",approved,expected_version=asset.version)
            self._audit(trusted,saved,"asset","asset.approved",correlation_id)
        return saved

    def create_campaign(self,context,campaign:CampaignPlan,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"campaign.create",campaign.scope)
        if campaign.created_by!=trusted.principal.employee_id or campaign.status!=MarketingStatus.DRAFT:
            raise MarketingServiceError("Only the authenticated preparer may create a Draft campaign")
        brand=self.repository.get("brand",campaign.brand_id)
        if brand.scope!=campaign.scope or brand.status!=MarketingStatus.APPROVED:
            raise MarketingServiceError("Campaign requires an approved brand in exact scope")
        assets=[self.repository.get("asset",ref) for ref in campaign.content_asset_refs]
        if any(x.scope!=campaign.scope or x.status!=MarketingStatus.APPROVED for x in assets):
            raise MarketingServiceError("Campaign content must consist of approved assets in exact scope")
        if not self.budget_verifier.verify_approved_budget(campaign.approved_budget_ref,
            scope=campaign.scope,currency=campaign.currency,amount=campaign.budget_amount,
            period_start=campaign.planned_start,period_end=campaign.planned_end):
            raise MarketingServiceError("Campaign budget is not approved or sufficient")
        with self.transaction_context():
            saved=self.repository.create("campaign",campaign)
            self._audit(trusted,saved,"campaign","campaign.created",correlation_id)
        return saved

    def review_campaign(self,context,campaign_id,*,finance_review_ref,correlation_id):
        trusted=self._trusted(context); campaign=self.repository.get("campaign",campaign_id)
        self._authorize(trusted,"campaign.review",campaign.scope)
        if campaign.status!=MarketingStatus.DRAFT or trusted.principal.employee_id==campaign.created_by:
            raise MarketingServiceError("Campaign requires independent Marketing/Finance review")
        if not self.content_reviewer.is_marketing_reviewer(trusted.principal.employee_id,scope=campaign.scope):
            raise MarketingServiceError("Marketing reviewer assignment is not verified")
        if not self.budget_verifier.verify_finance_review(finance_review_ref,
            budget_ref=campaign.approved_budget_ref,scope=campaign.scope,amount=campaign.budget_amount):
            raise MarketingServiceError("Finance budget review evidence is not verified")
        reviewed=replace(campaign,status=MarketingStatus.REVIEWED,finance_review_ref=finance_review_ref,
            version=campaign.version+1)
        with self.transaction_context():
            saved=self.repository.save("campaign",reviewed,expected_version=campaign.version)
            self._audit(trusted,saved,"campaign","campaign.reviewed",correlation_id)
        return saved

    def approve_campaign(self,context,campaign_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); campaign=self.repository.get("campaign",campaign_id)
        self._authorize(trusted,"campaign.approve",campaign.scope)
        if campaign.status!=MarketingStatus.REVIEWED:
            raise MarketingServiceError("Campaign requires Marketing and Finance review")
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=campaign_id,scope=campaign.scope):
            raise MarketingServiceError("Owner approval evidence is not verified")
        try:
            campaign.jurisdiction_context.require_determined()
        except JurisdictionContextError as exc:
            raise MarketingServiceError("Cross-border jurisdiction review is required before campaign approval") from exc
        approved=replace(campaign,status=MarketingStatus.APPROVED,owner_approval_ref=approval_ref,
            version=campaign.version+1)
        with self.transaction_context():
            saved=self.repository.save("campaign",approved,expected_version=campaign.version)
            self._audit(trusted,saved,"campaign","campaign.approved",correlation_id)
        return saved

    def determine_marketing_jurisdiction(self,context,record_type,record_id,*,determined_context,approval_ref,correlation_id):
        trusted=self._trusted(context)
        if record_type not in {"campaign","listing"}:
            raise MarketingServiceError("Only campaign and marketplace-listing activity contexts may be determined here")
        record=self.repository.get(record_type,record_id)
        permission_key="campaign.approve" if record_type=="campaign" else "listing.approve"
        self._authorize(trusted,permission_key,record.scope)
        if not isinstance(determined_context,ActivityJurisdictionContext):
            raise MarketingServiceError("A complete activity jurisdiction context is required")
        if determined_context.reviewed_by!=trusted.principal.employee_id:
            raise MarketingServiceError("Jurisdiction reviewer must match the authenticated employee")
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=record_id,scope=record.scope):
            raise MarketingServiceError("Owner approval evidence for jurisdiction determination is not verified")
        if determined_context.owner_approval_ref!=approval_ref:
            raise MarketingServiceError("Determined context must retain the verified Owner approval reference")
        try:
            validate_context_transition(record.jurisdiction_context,determined_context)
        except JurisdictionContextError as exc:
            raise MarketingServiceError("Marketing jurisdiction determination transition is invalid") from exc
        updated=replace(record,jurisdiction_context=determined_context,version=record.version+1)
        with self.transaction_context():
            saved=self.repository.save(record_type,updated,expected_version=record.version)
            self._audit(trusted,saved,record_type,"marketing.jurisdiction_determined",correlation_id)
        return saved

    def create_listing(self,context,listing:MarketplaceListing,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"listing.create",listing.scope)
        if listing.prepared_by!=trusted.principal.employee_id or listing.status!=ListingStatus.DRAFT:
            raise MarketingServiceError("Only the authenticated preparer may create a Draft listing")
        brand=self.repository.get("brand",listing.brand_id)
        brief=self.repository.get("product_brief",listing.product_brief_id)
        if brand.scope!=listing.scope or brand.status!=MarketingStatus.APPROVED or brief.scope!=listing.scope or brief.status!=MarketingStatus.REVIEWED:
            raise MarketingServiceError("Listing requires approved brand and reviewed product facts")
        assets=[self.repository.get("asset",ref) for ref in listing.asset_refs]
        if any(x.scope!=listing.scope or x.status!=MarketingStatus.APPROVED for x in assets):
            raise MarketingServiceError("Listing assets must be approved and in exact scope")
        if not self.product_evidence_verifier.verify_product_claims(
            brief.product_ref,brief.attributes,listing.claim_evidence_refs,brief.source_refs,scope=listing.scope):
            raise MarketingServiceError("Listing claims do not match verified product facts")
        with self.transaction_context():
            saved=self.repository.create("listing",listing)
            self._audit(trusted,saved,"listing","listing.created",correlation_id)
        return saved

    def submit_listing(self,context,listing_id,*,expected_version,correlation_id):
        trusted=self._trusted(context); listing=self.repository.get("listing",listing_id)
        self._authorize(trusted,"listing.submit",listing.scope)
        if listing.prepared_by!=trusted.principal.employee_id or listing.status!=ListingStatus.DRAFT or listing.version!=expected_version:
            raise MarketingServiceError("Only the listing preparer may submit the expected Draft")
        updated=replace(listing,status=ListingStatus.UNDER_REVIEW,version=listing.version+1)
        with self.transaction_context():
            saved=self.repository.save("listing",updated,expected_version=expected_version)
            self._audit(trusted,saved,"listing","listing.submitted",correlation_id)
        return saved

    def review_listing(self,context,listing_id,*,review_ref,correlation_id):
        trusted=self._trusted(context); listing=self.repository.get("listing",listing_id)
        self._authorize(trusted,"listing.review",listing.scope)
        if listing.status!=ListingStatus.UNDER_REVIEW or trusted.principal.employee_id==listing.prepared_by:
            raise MarketingServiceError("Marketplace listing requires independent review")
        if not self.content_reviewer.is_marketing_reviewer(trusted.principal.employee_id,scope=listing.scope):
            raise MarketingServiceError("Marketing reviewer assignment is not verified")
        if not isinstance(review_ref,str) or not review_ref.strip() or not self.content_reviewer.verify_listing_review_record(
            review_ref,listing_id=listing_id,reviewer_ref=trusted.principal.employee_id,scope=listing.scope
        ):
            raise MarketingServiceError("Marketplace listing review evidence is not verified")
        if not self.platform_policy_verifier.verify_listing_compliance(listing.platform,
            category=listing.category,title=listing.title,description=listing.description,
            asset_refs=listing.asset_refs,claim_evidence_refs=listing.claim_evidence_refs,scope=listing.scope):
            raise MarketingServiceError("Marketplace listing does not pass current channel policy review")
        reviewed=replace(listing,status=ListingStatus.REVIEWED,review_ref=review_ref,version=listing.version+1)
        with self.transaction_context():
            saved=self.repository.save("listing",reviewed,expected_version=listing.version)
            self._audit(trusted,saved,"listing","listing.reviewed",correlation_id)
        return saved

    def approve_listing(self,context,listing_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); listing=self.repository.get("listing",listing_id)
        self._authorize(trusted,"listing.approve",listing.scope)
        if listing.status!=ListingStatus.REVIEWED:
            raise MarketingServiceError("Only reviewed marketplace listings may be approved")
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=listing_id,scope=listing.scope):
            raise MarketingServiceError("Owner approval evidence is not verified")
        try:
            listing.jurisdiction_context.require_determined()
        except JurisdictionContextError as exc:
            raise MarketingServiceError("Cross-border jurisdiction review is required before listing approval") from exc
        ready=replace(listing,status=ListingStatus.READY_FOR_OWNER,owner_approval_ref=approval_ref,
            version=listing.version+1)
        with self.transaction_context():
            saved=self.repository.save("listing",ready,expected_version=listing.version)
            self._audit(trusted,saved,"listing","listing.ready_for_owner",correlation_id)
        return saved

    def record_manual_publication(self,context,listing_id,*,publication_evidence_ref,correlation_id):
        trusted=self._trusted(context); listing=self.repository.get("listing",listing_id)
        self._authorize(trusted,"listing.record_publication",listing.scope)
        if listing.status!=ListingStatus.READY_FOR_OWNER:
            raise MarketingServiceError("Only an Owner-approved listing may be recorded as manually published")
        try:
            listing.jurisdiction_context.require_determined()
        except JurisdictionContextError as exc:
            raise MarketingServiceError("Cross-border jurisdiction review is required before publication") from exc
        publication=self.publication_verifier.verify_manual_publication(
            publication_evidence_ref,platform=listing.platform,listing_id=listing_id,scope=listing.scope)
        if not isinstance(publication,dict) or not all(
            isinstance(publication.get(k),str) and publication.get(k).strip()
            for k in ("external_listing_ref","published_at")):
            raise MarketingServiceError("Verified manual publication evidence is required")
        published=replace(listing,status=ListingStatus.PUBLISHED,
            publication_evidence_ref=publication_evidence_ref,
            external_listing_ref=publication["external_listing_ref"],published_at=publication["published_at"],
            version=listing.version+1)
        with self.transaction_context():
            saved=self.repository.save("listing",published,expected_version=listing.version)
            self._audit(trusted,saved,"listing","listing.manual_publication_recorded",correlation_id)
        return saved

    def create_lead(self,context,lead:MarketingLeadRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"lead.create",lead.scope)
        if lead.captured_by!=trusted.principal.employee_id:
            raise MarketingServiceError("Lead capture actor must match authenticated employee")
        if not self.consent_verifier.verify_consent(lead.consent_basis,lead.consent_evidence_ref,
            source_ref=lead.source_ref,scope=lead.scope):
            raise MarketingServiceError("Lead consent/provenance is not verified")
        if not self.content_reviewer.is_lead_owner_authorized(lead.assigned_owner_ref,scope=lead.scope):
            raise MarketingServiceError("Lead owner is not authorized for this Business")
        with self.transaction_context():
            saved=self.repository.create("lead",lead)
            self._audit(trusted,saved,"lead","lead.captured",correlation_id)
        return saved

    def record_campaign_performance(self,context,snapshot:CampaignPerformanceSnapshot,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"performance.record",snapshot.scope)
        campaign=self.repository.get("campaign",snapshot.campaign_id)
        if campaign.scope!=snapshot.scope or campaign.status not in {MarketingStatus.APPROVED,MarketingStatus.ACTIVE,MarketingStatus.COMPLETED}:
            raise MarketingServiceError("Performance metrics require an approved campaign in exact scope")
        if campaign.currency!=snapshot.currency:
            raise MarketingServiceError("Performance currency must match the approved campaign currency")
        if campaign.jurisdiction_context!=snapshot.jurisdiction_context:
            raise MarketingServiceError("Performance snapshot must preserve the campaign activity jurisdiction context")
        existing=self.repository.list_for_scope("performance",snapshot.scope,limit=500)
        related=[x for x in existing if x.campaign_id==snapshot.campaign_id]
        if len(existing)>=500:
            raise MarketingServiceError("Performance history limit reached; complete pagination is required")
        if any(not (snapshot.period_end < x.period_start or snapshot.period_start > x.period_end) for x in related):
            raise MarketingServiceError("Campaign performance periods cannot overlap")
        if sum((x.spend for x in related),Decimal("0"))+snapshot.spend>campaign.budget_amount:
            raise MarketingServiceError("Cumulative reported campaign spend exceeds approved budget")
        if not self.performance_verifier.verify_performance_sources(snapshot.source_evidence_refs,
            campaign_id=snapshot.campaign_id,scope=snapshot.scope,period_start=snapshot.period_start,
            period_end=snapshot.period_end):
            raise MarketingServiceError("Campaign performance source evidence is not verified")
        with self.transaction_context():
            saved=self.repository.create("performance",snapshot)
            self._audit(trusted,saved,"performance","campaign.performance_recorded",correlation_id)
        return saved

    def list_leads(self,context,scope,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"lead.read",scope)
        with self.transaction_context():
            records=self.repository.list_for_scope("lead",scope,limit=500)
            if len(records)>=500:
                raise MarketingServiceError("Lead result limit reached; complete pagination is required")
            self.audit_sink.record_marketing_read(principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,scope=scope,record_type="lead",
                result_count=len(records),correlation_id=correlation_id)
        return records

    def list_campaigns(self,context,scope,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"marketing.read",scope)
        with self.transaction_context():
            records=self.repository.list_for_scope("campaign",scope,limit=500)
            if len(records)>=500:
                raise MarketingServiceError("Campaign result limit reached; complete pagination is required")
            self.audit_sink.record_marketing_read(principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,scope=scope,record_type="campaign",
                result_count=len(records),correlation_id=correlation_id)
        return records
