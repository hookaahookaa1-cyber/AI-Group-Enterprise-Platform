"""Authorized Strategy & Business Development portfolio workflows."""
from __future__ import annotations
from dataclasses import replace
from decimal import Decimal
from typing import Callable
from group_foundation.trusted_identity import TrustedRequestContext
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, JurisdictionContextError, validate_context_transition
from .models import (
    StrategicObjective,ObjectiveStatus,OpportunityRecord,OpportunityStage,
    MarketSizingAssessment,AssessmentStatus,BusinessCase,OpportunityRevenueEvidence,
    RevenueStage,OpportunityPortfolioSnapshot,
)
from .repository import SQLiteStrategyRepository


class StrategyServiceError(RuntimeError): pass


class StrategyApplicationService:
    def __init__(self,*,context_verifier,authorizer,approval_verifier,
                 qualified_reviewer,department_reviewer,evidence_verifier,
                 repository:SQLiteStrategyRepository,audit_sink,transaction_context:Callable[[],object],
                 permission_refs:dict[str,str],clock:Callable[[],str]):
        required={"objective.create","objective.approve","objective.read","opportunity.create",
            "opportunity.advance","opportunity.read","market_sizing.create","market_sizing.review",
            "business_case.create","business_case.review","business_case.approve",
            "revenue.record","portfolio.read"}
        if not isinstance(permission_refs,dict) or set(permission_refs)!=required:
            raise ValueError("Exact Strategy permission references are required")
        self.context_verifier=context_verifier; self.authorizer=authorizer
        self.approval_verifier=approval_verifier; self.qualified_reviewer=qualified_reviewer
        self.department_reviewer=department_reviewer; self.evidence_verifier=evidence_verifier
        self.repository=repository; self.audit_sink=audit_sink
        self.transaction_context=transaction_context; self.permission_refs=dict(permission_refs); self.clock=clock

    def _trusted(self,context):
        if not isinstance(context,TrustedRequestContext): raise StrategyServiceError("Trusted context required")
        trusted=self.context_verifier.verify(context)
        if not isinstance(trusted,TrustedRequestContext): raise StrategyServiceError("Invalid trusted context")
        return trusted

    def _authorize(self,trusted,key,scope):
        self.authorizer.require_scope(trusted.principal.employee_id,self.permission_refs[key],scope)

    def _audit(self,trusted,record,record_type,action,correlation_id):
        record_id=(getattr(record,"objective_id",None) or getattr(record,"opportunity_id",None)
            or getattr(record,"assessment_id",None) or getattr(record,"case_id",None)
            or record.revenue_record_id)
        status=getattr(record,"status",getattr(record,"stage",None))
        self.audit_sink.record_strategy_event(principal_id=trusted.principal.principal_id,
            employee_id=trusted.principal.employee_id,scope=record.scope,record_type=record_type,
            record_id=record_id,action=action,status=status.value,version=record.version,
            correlation_id=correlation_id)

    def create_objective(self,context,record:StrategicObjective,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"objective.create",record.scope)
        if record.created_by!=trusted.principal.employee_id or record.status!=ObjectiveStatus.DRAFT:
            raise StrategyServiceError("Only the authenticated preparer may create a Draft objective")
        with self.transaction_context():
            saved=self.repository.create("objective",record); self._audit(trusted,saved,"objective","objective.created",correlation_id)
        return saved

    def approve_objective(self,context,objective_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); record=self.repository.get("objective",objective_id)
        self._authorize(trusted,"objective.approve",record.scope)
        if record.status!=ObjectiveStatus.DRAFT or trusted.principal.employee_id==record.created_by:
            raise StrategyServiceError("Strategic objective approval requires independent Owner authority")
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=objective_id,scope=record.scope):
            raise StrategyServiceError("Owner approval evidence is not verified")
        approved=replace(record,status=ObjectiveStatus.APPROVED,approval_ref=approval_ref,version=record.version+1)
        with self.transaction_context():
            saved=self.repository.save("objective",approved,expected_version=record.version)
            self._audit(trusted,saved,"objective","objective.approved",correlation_id)
        return saved

    def create_opportunity(self,context,record:OpportunityRecord,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"opportunity.create",record.scope)
        if record.created_by!=trusted.principal.employee_id or record.stage!=OpportunityStage.DISCOVERED:
            raise StrategyServiceError("Only the authenticated preparer may create a Discovered opportunity")
        if not record.source_refs or not record.evidence_refs or not self.evidence_verifier.verify_discovery_evidence(
            record.source_refs,record.evidence_refs,scope=record.scope,opportunity_id=record.opportunity_id
        ):
            raise StrategyServiceError("Opportunity discovery requires verified source and evidence references")
        if record.linked_objective_ref:
            objective=self.repository.get("objective",record.linked_objective_ref)
            if objective.scope!=record.scope or objective.status not in {ObjectiveStatus.APPROVED,ObjectiveStatus.ACTIVE}:
                raise StrategyServiceError("Linked strategic objective must be approved and in exact scope")
        with self.transaction_context():
            saved=self.repository.create("opportunity",record)
            self._audit(trusted,saved,"opportunity","opportunity.discovered",correlation_id)
        return saved

    def create_market_sizing(self,context,assessment:MarketSizingAssessment,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"market_sizing.create",assessment.scope)
        if assessment.prepared_by!=trusted.principal.employee_id or assessment.status!=AssessmentStatus.DRAFT:
            raise StrategyServiceError("Only the authenticated analyst may create Draft market sizing")
        opportunity=self.repository.get("opportunity",assessment.opportunity_id)
        if opportunity.scope!=assessment.scope:
            raise StrategyServiceError("Market sizing opportunity scope mismatch")
        if opportunity.jurisdiction_context!=assessment.jurisdiction_context:
            raise StrategyServiceError("Market sizing must preserve the opportunity activity jurisdiction context")
        if not self.evidence_verifier.verify_market_sizing_sources(
            assessment.evidence_refs,scope=assessment.scope,opportunity_id=assessment.opportunity_id
        ):
            raise StrategyServiceError("Market sizing source evidence is not verified")
        with self.transaction_context():
            saved=self.repository.create("market_sizing",assessment)
            self._audit(trusted,saved,"market_sizing","market_sizing.created",correlation_id)
        return saved

    def review_market_sizing(self,context,assessment_id,*,correlation_id):
        trusted=self._trusted(context); record=self.repository.get("market_sizing",assessment_id)
        self._authorize(trusted,"market_sizing.review",record.scope)
        if record.status!=AssessmentStatus.DRAFT or trusted.principal.employee_id==record.prepared_by:
            raise StrategyServiceError("Market sizing requires an independent reviewer")
        if not self.qualified_reviewer.is_qualified_reviewer(trusted.principal.employee_id,review_type="market_sizing",scope=record.scope):
            raise StrategyServiceError("Market sizing reviewer qualification is not verified")
        reviewed=replace(record,status=AssessmentStatus.REVIEWED,reviewed_by=trusted.principal.employee_id,
            reviewed_at=self.clock(),version=record.version+1)
        with self.transaction_context():
            saved=self.repository.save("market_sizing",reviewed,expected_version=record.version)
            self._audit(trusted,saved,"market_sizing","market_sizing.reviewed",correlation_id)
        return saved

    def create_business_case(self,context,case:BusinessCase,*,market_sizing_ref,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"business_case.create",case.scope)
        if case.prepared_by!=trusted.principal.employee_id or case.status!=AssessmentStatus.DRAFT:
            raise StrategyServiceError("Only the authenticated analyst may create a Draft business case")
        opportunity=self.repository.get("opportunity",case.opportunity_id)
        sizing=self.repository.get("market_sizing",market_sizing_ref)
        if opportunity.scope!=case.scope or sizing.scope!=case.scope or sizing.opportunity_id!=case.opportunity_id:
            raise StrategyServiceError("Business case, opportunity and market sizing scope must match")
        if opportunity.jurisdiction_context!=case.jurisdiction_context or sizing.jurisdiction_context!=case.jurisdiction_context:
            raise StrategyServiceError("Business case, opportunity and market sizing must share the same activity jurisdiction context")
        if sizing.status!=AssessmentStatus.REVIEWED:
            raise StrategyServiceError("Business case requires independently reviewed market sizing")
        if not self.evidence_verifier.verify_business_case_evidence(
            case.evidence_refs,scope=case.scope,opportunity_id=case.opportunity_id
        ):
            raise StrategyServiceError("Business case evidence is not verified")
        with self.transaction_context():
            saved=self.repository.create("business_case",case)
            self._audit(trusted,saved,"business_case","business_case.created",correlation_id)
        return saved

    def record_business_case_review(self,context,case_id,*,department,review_ref,correlation_id):
        trusted=self._trusted(context); case=self.repository.get("business_case",case_id)
        self._authorize(trusted,"business_case.review",case.scope)
        if case.status!=AssessmentStatus.DRAFT or trusted.principal.employee_id==case.prepared_by:
            raise StrategyServiceError("Business case review requires an independent department reviewer")
        if department not in {"Finance","Legal","Operations"} or not isinstance(review_ref,str) or not review_ref.strip():
            raise StrategyServiceError("A valid Finance, Legal or Operations review reference is required")
        if not self.department_reviewer.is_department_reviewer(trusted.principal.employee_id,
            department=department,scope=case.scope):
            raise StrategyServiceError("Department reviewer assignment is not verified")
        if not self.department_reviewer.verify_review_record(review_ref,department=department,
            scope=case.scope,case_id=case_id):
            raise StrategyServiceError("Department review evidence is not verified")
        field={"Finance":"finance_review_ref","Legal":"legal_review_ref","Operations":"operations_review_ref"}[department]
        reviewer_field={"Finance":"finance_reviewed_by","Legal":"legal_reviewed_by","Operations":"operations_reviewed_by"}[department]
        if getattr(case,field):
            raise StrategyServiceError("This department review has already been recorded")
        if trusted.principal.employee_id in {
            case.finance_reviewed_by,case.legal_reviewed_by,case.operations_reviewed_by
        }:
            raise StrategyServiceError("Finance, Legal and Operations reviews require distinct reviewers")
        changes={field:review_ref,reviewer_field:trusted.principal.employee_id,"version":case.version+1}
        candidate=replace(case,**changes)
        if all((candidate.finance_review_ref,candidate.legal_review_ref,candidate.operations_review_ref)):
            candidate=replace(candidate,status=AssessmentStatus.REVIEWED)
        with self.transaction_context():
            saved=self.repository.save("business_case",candidate,expected_version=case.version)
            self._audit(trusted,saved,"business_case",f"business_case.reviewed_by_{department.lower()}",correlation_id)
        return saved

    def approve_business_case(self,context,case_id,*,approval_ref,correlation_id):
        trusted=self._trusted(context); case=self.repository.get("business_case",case_id)
        self._authorize(trusted,"business_case.approve",case.scope)
        if case.status!=AssessmentStatus.REVIEWED:
            raise StrategyServiceError("Business case requires Finance, Legal and Operations review")
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=case_id,scope=case.scope):
            raise StrategyServiceError("Owner approval evidence is not verified")
        approved=replace(case,status=AssessmentStatus.APPROVED,owner_approval_ref=approval_ref,version=case.version+1)
        with self.transaction_context():
            saved=self.repository.save("business_case",approved,expected_version=case.version)
            self._audit(trusted,saved,"business_case","business_case.approved",correlation_id)
        return saved

    def determine_opportunity_jurisdiction(self,context,opportunity_id,*,determined_context,approval_ref,correlation_id):
        trusted=self._trusted(context)
        opportunity=self.repository.get("opportunity",opportunity_id)
        self._authorize(trusted,"opportunity.advance",opportunity.scope)
        if not isinstance(determined_context,ActivityJurisdictionContext):
            raise StrategyServiceError("A complete activity jurisdiction context is required")
        if determined_context.reviewed_by!=trusted.principal.employee_id:
            raise StrategyServiceError("Jurisdiction determination reviewer must match the authenticated employee")
        if not self.approval_verifier.verify_approved_request(approval_ref,task_id=opportunity_id,scope=opportunity.scope):
            raise StrategyServiceError("Owner approval evidence for jurisdiction determination is not verified")
        if determined_context.owner_approval_ref!=approval_ref:
            raise StrategyServiceError("Determined jurisdiction context must retain the verified Owner approval reference")
        try:
            validate_context_transition(opportunity.jurisdiction_context,determined_context)
        except JurisdictionContextError as exc:
            raise StrategyServiceError("Opportunity jurisdiction determination transition is invalid") from exc
        updated=replace(opportunity,jurisdiction_context=determined_context,version=opportunity.version+1)
        with self.transaction_context():
            saved=self.repository.save("opportunity",updated,expected_version=opportunity.version)
            self._audit(trusted,saved,"opportunity","opportunity.jurisdiction_determined",correlation_id)
        return saved

    def advance_opportunity(self,context,opportunity_id,*,target_stage,stage_evidence_refs,
                            reason="",approval_ref=None,market_sizing_ref=None,business_case_ref=None,
                            correlation_id):
        trusted=self._trusted(context); opportunity=self.repository.get("opportunity",opportunity_id)
        self._authorize(trusted,"opportunity.advance",opportunity.scope)
        target=OpportunityStage(target_stage)
        if target in {OpportunityStage.QUALIFIED,OpportunityStage.BUSINESS_CASE,OpportunityStage.OWNER_REVIEW,
                      OpportunityStage.APPROVED,OpportunityStage.ACTIVE,OpportunityStage.WON}:
            try:
                opportunity.jurisdiction_context.require_determined()
            except JurisdictionContextError as exc:
                raise StrategyServiceError("Cross-border activity must be determined before qualification or commercial progression") from exc
        allowed={
            OpportunityStage.DISCOVERED:{OpportunityStage.RESEARCH,OpportunityStage.REJECTED},
            OpportunityStage.RESEARCH:{OpportunityStage.QUALIFIED,OpportunityStage.REJECTED},
            OpportunityStage.QUALIFIED:{OpportunityStage.BUSINESS_CASE,OpportunityStage.REJECTED},
            OpportunityStage.BUSINESS_CASE:{OpportunityStage.OWNER_REVIEW,OpportunityStage.REJECTED},
            OpportunityStage.OWNER_REVIEW:{OpportunityStage.APPROVED,OpportunityStage.REJECTED},
            OpportunityStage.APPROVED:{OpportunityStage.ACTIVE,OpportunityStage.REJECTED},
            OpportunityStage.ACTIVE:{OpportunityStage.WON,OpportunityStage.LOST},
        }
        if target not in allowed.get(opportunity.stage,set()):
            raise StrategyServiceError(f"Invalid opportunity transition {opportunity.stage.value} -> {target.value}")
        refs=tuple(stage_evidence_refs)
        if not refs or any(not isinstance(x,str) or not x.strip() for x in refs):
            raise StrategyServiceError("Every opportunity stage transition requires evidence references")
        if not self.evidence_verifier.verify_stage_evidence(
            refs,stage=target,scope=opportunity.scope,opportunity_id=opportunity_id
        ):
            raise StrategyServiceError("Opportunity stage evidence is not verified")
        if target in {OpportunityStage.LOST,OpportunityStage.REJECTED} and not reason.strip():
            raise StrategyServiceError("Lost/rejected opportunity requires a reason")
        changes={"stage":target,"stage_evidence_refs":refs,"stage_reason":reason,
            "stage_updated_by":trusted.principal.employee_id,"stage_updated_at":self.clock(),
            "version":opportunity.version+1}
        if target==OpportunityStage.BUSINESS_CASE:
            if not market_sizing_ref or not business_case_ref:
                raise StrategyServiceError("Business-case stage requires linked market sizing and business case")
            sizing=self.repository.get("market_sizing",market_sizing_ref)
            case=self.repository.get("business_case",business_case_ref)
            if sizing.status!=AssessmentStatus.REVIEWED or case.status not in {AssessmentStatus.REVIEWED,AssessmentStatus.APPROVED}:
                raise StrategyServiceError("Market sizing and business case must be independently reviewed")
            if sizing.opportunity_id!=opportunity_id or case.opportunity_id!=opportunity_id:
                raise StrategyServiceError("Linked assessments belong to a different opportunity")
            changes.update(market_sizing_ref=market_sizing_ref,business_case_ref=business_case_ref)
        if target==OpportunityStage.OWNER_REVIEW:
            if not opportunity.business_case_ref:
                raise StrategyServiceError("Owner review requires a linked business case")
            case=self.repository.get("business_case",opportunity.business_case_ref)
            if case.status not in {AssessmentStatus.REVIEWED,AssessmentStatus.APPROVED}:
                raise StrategyServiceError("Owner review requires all Finance, Legal and Operations sign-offs")
        if target in {OpportunityStage.APPROVED,OpportunityStage.ACTIVE}:
            if target==OpportunityStage.APPROVED:
                if not opportunity.business_case_ref:
                    raise StrategyServiceError("Opportunity approval requires a linked business case")
                case=self.repository.get("business_case",opportunity.business_case_ref)
                if case.status!=AssessmentStatus.APPROVED:
                    raise StrategyServiceError("Business case must receive Owner approval before opportunity approval")
                if not approval_ref or not self.approval_verifier.verify_approved_request(
                    approval_ref,task_id=opportunity_id,scope=opportunity.scope):
                    raise StrategyServiceError("Owner approval is required to approve an opportunity")
                changes["owner_approval_ref"]=approval_ref
            elif not opportunity.owner_approval_ref:
                raise StrategyServiceError("Opportunity cannot activate before Owner approval")
        if target==OpportunityStage.WON:
            records=self.repository.list_for_scope("revenue",opportunity.scope,limit=500)
            if not any(x.opportunity_id==opportunity_id and x.stage==RevenueStage.CONTRACTED for x in records):
                raise StrategyServiceError("Won stage requires verified contracted-value evidence")
            if not opportunity.owner_approval_ref:
                raise StrategyServiceError("Won stage requires prior Owner approval")
        updated=replace(opportunity,**changes)
        with self.transaction_context():
            saved=self.repository.save("opportunity",updated,expected_version=opportunity.version)
            self._audit(trusted,saved,"opportunity",f"opportunity.stage_{target.value}",correlation_id)
        return saved

    def record_revenue_evidence(self,context,record:OpportunityRevenueEvidence,*,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"revenue.record",record.scope)
        if record.recorded_by!=trusted.principal.employee_id:
            raise StrategyServiceError("Revenue evidence recorder must match authenticated employee")
        opportunity=self.repository.get("opportunity",record.opportunity_id)
        if opportunity.scope!=record.scope or opportunity.currency!=record.currency:
            raise StrategyServiceError("Revenue evidence must match exact opportunity scope and currency")
        if opportunity.jurisdiction_context!=record.jurisdiction_context:
            raise StrategyServiceError("Revenue evidence must preserve the opportunity activity jurisdiction context")
        if record.stage in {RevenueStage.CONTRACTED,RevenueStage.INVOICED,RevenueStage.COLLECTED}:
            try:
                record.jurisdiction_context.require_determined()
            except JurisdictionContextError as exc:
                raise StrategyServiceError("Cross-border jurisdiction review is required before revenue evidence is recorded") from exc
        if opportunity.stage in {OpportunityStage.LOST,OpportunityStage.REJECTED}:
            raise StrategyServiceError("Closed-lost/rejected opportunities cannot receive revenue evidence")
        if record.stage==RevenueStage.CONTRACTED and opportunity.stage not in {OpportunityStage.APPROVED,OpportunityStage.ACTIVE,OpportunityStage.WON}:
            raise StrategyServiceError("Contracted value requires an Owner-approved opportunity")
        if record.stage in {RevenueStage.INVOICED,RevenueStage.COLLECTED} and opportunity.stage not in {OpportunityStage.ACTIVE,OpportunityStage.WON}:
            raise StrategyServiceError("Invoice/collection evidence requires an active or won opportunity")
        if record.stage==RevenueStage.PIPELINE:
            raise StrategyServiceError("Pipeline forecasts belong to the opportunity forecast field, not realized revenue evidence")
        if not self.evidence_verifier.verify_revenue_source(record.stage,record.source_record_ref,
            record.evidence_ref,scope=record.scope,opportunity_id=record.opportunity_id):
            raise StrategyServiceError("Revenue source/evidence is not verified")
        existing=self.repository.list_for_scope("revenue",record.scope,limit=500)
        if len(existing)>=500:
            raise StrategyServiceError("Revenue evidence limit reached; paginated reconciliation is required")
        related=[x for x in existing if x.opportunity_id==record.opportunity_id and x.currency==record.currency]
        contracted=sum((x.amount for x in related if x.stage==RevenueStage.CONTRACTED),Decimal("0"))
        invoiced=sum((x.amount for x in related if x.stage==RevenueStage.INVOICED),Decimal("0"))
        collected=sum((x.amount for x in related if x.stage==RevenueStage.COLLECTED),Decimal("0"))
        if any(x.stage==record.stage and x.source_record_ref==record.source_record_ref for x in related):
            raise StrategyServiceError("The same source record cannot be counted twice at one revenue stage")
        if record.stage==RevenueStage.CONTRACTED and contracted+record.amount<invoiced:
            raise StrategyServiceError("Contracted value cannot fall below previously invoiced value")
        if record.stage==RevenueStage.INVOICED and invoiced+record.amount>contracted:
            raise StrategyServiceError("Invoiced value cannot exceed verified contracted value")
        if record.stage==RevenueStage.COLLECTED and collected+record.amount>invoiced:
            raise StrategyServiceError("Collected value cannot exceed verified invoiced value")
        with self.transaction_context():
            saved=self.repository.create("revenue",record)
            self._audit(trusted,saved,"revenue",f"revenue.{record.stage.value}",correlation_id)
        return saved

    def portfolio_snapshot(self,context,scope,*,currency,correlation_id):
        trusted=self._trusted(context); self._authorize(trusted,"portfolio.read",scope)
        with self.transaction_context():
            opportunities=self.repository.list_for_scope("opportunity",scope,limit=500)
            revenues=self.repository.list_for_scope("revenue",scope,limit=500)
            if len(opportunities)>=500 or len(revenues)>=500:
                raise StrategyServiceError("Portfolio result limit reached; complete pagination is required")
            open_forecast=sum((x.forecast_value for x in opportunities
                if x.currency==currency and x.stage not in {OpportunityStage.WON,OpportunityStage.LOST,OpportunityStage.REJECTED}),Decimal("0"))
            related=[x for x in revenues if x.currency==currency]
            contracted=sum((x.amount for x in related if x.stage==RevenueStage.CONTRACTED),Decimal("0"))
            invoiced=sum((x.amount for x in related if x.stage==RevenueStage.INVOICED),Decimal("0"))
            collected=sum((x.amount for x in related if x.stage==RevenueStage.COLLECTED),Decimal("0"))
            self.audit_sink.record_strategy_read(principal_id=trusted.principal.principal_id,
                employee_id=trusted.principal.employee_id,scope=scope,currency=currency,
                opportunity_count=len(opportunities),correlation_id=correlation_id)
        return OpportunityPortfolioSnapshot(scope,self.clock(),open_forecast,contracted,invoiced,collected,
            len(opportunities),tuple(x.revenue_record_id for x in related))
