"""Prepared final-batch acceptance tests for D07 Strategy & Business Development."""
import sqlite3
import unittest
from decimal import Decimal
from dataclasses import replace
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, JurisdictionContextError
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal,TrustedRequestContext
from group_operating_systems.strategy import (
    StrategicObjective,ObjectiveStatus,OpportunityRecord,OpportunityStage,
    MarketSizingAssessment,AssessmentStatus,BusinessCase,OpportunityRevenueEvidence,
    RevenueStage,SQLiteStrategyRepository,StrategyApplicationService,StrategyServiceError,StrategyRecordConflict,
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


class _Qualified:
    def is_qualified_reviewer(self,employee,*,review_type,scope): return employee=="EMP-RESEARCH"


class _DepartmentReviewer:
    def is_department_reviewer(self,employee,*,department,scope):
        return {"Finance":"EMP-FIN","Legal":"EMP-LEGAL","Operations":"EMP-OPS"}.get(department)==employee
    def verify_review_record(self,ref,*,department,scope,case_id):
        return bool(ref) and ref.endswith("-REVIEW-001") or ref in {"F1","L1","O1"}


class _Evidence:
    def verify_discovery_evidence(self,sources,evidence,*,scope,opportunity_id):
        return bool(sources) and bool(evidence) and all(x.startswith("source://") for x in sources)
    def verify_market_sizing_sources(self,refs,*,scope,opportunity_id):
        return bool(refs) and all(x.startswith("evidence://market/") for x in refs)
    def verify_business_case_evidence(self,refs,*,scope,opportunity_id):
        return bool(refs) and all(x.startswith("evidence://") for x in refs)
    def verify_stage_evidence(self,refs,*,stage,scope,opportunity_id):
        return bool(refs) and all(x.startswith("evidence://") for x in refs)
    def verify_revenue_source(self,stage,source,evidence,*,scope,opportunity_id):
        return source.startswith("source://") and evidence.startswith("evidence://revenue/")


class _Audit:
    def __init__(self): self.events=[]
    def record_strategy_event(self,**event): self.events.append(event)
    def record_strategy_read(self,**event): self.events.append(event)


class StrategyApplicationAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.scope=Scope("GRP-001",company_id="CO-001",business_id="BUS-001")
        self.repo=SQLiteStrategyRepository(self.db)
        self.audit=_Audit()
        self.service=StrategyApplicationService(
            context_verifier=_Context(),authorizer=_Authorizer(),approval_verifier=_Approval(),
            qualified_reviewer=_Qualified(),department_reviewer=_DepartmentReviewer(),
            evidence_verifier=_Evidence(),repository=self.repo,audit_sink=self.audit,
            transaction_context=lambda:self.db,
            permission_refs={
                "objective.create":"p.objective.create","objective.approve":"p.objective.approve","objective.read":"p.objective.read",
                "opportunity.create":"p.opportunity.create","opportunity.advance":"p.opportunity.advance","opportunity.read":"p.opportunity.read",
                "market_sizing.create":"p.market.create","market_sizing.review":"p.market.review",
                "business_case.create":"p.case.create","business_case.review":"p.case.review","business_case.approve":"p.case.approve",
                "revenue.record":"p.revenue.record","portfolio.read":"p.portfolio.read"},
            clock=lambda:"2026-11-28T15:00:00Z")

    def tearDown(self): self.db.close()

    def create_opportunity(self):
        record=OpportunityRecord("OPP-001",self.scope,"Regional supply opportunity","Industrial inputs",
            "North Africa","Buyers need reliable supply","Industrial distributors","Verified multi-source supply",
            ("source://market-signal/1",),("evidence://buyer-need/1",),Decimal("250000"),"USD",
            "EMP-STRATEGY","2026-11-28T09:00:00Z")
        self.service.create_opportunity(_actor("EMP-STRATEGY","p-strategy"),record,correlation_id="c1")
        return record

    def test_objective_requires_owner_approval(self):
        objective=StrategicObjective("OBJ-001",self.scope,"Expand validated supplier network",
            "Build evidence-backed partner coverage","EMP-STRATEGY","2026-01-01","2026-12-31",
            "qualified_partners",Decimal("0"),Decimal("20"),"partners","EMP-STRATEGY","2026-11-28T09:00:00Z")
        self.service.create_objective(_actor("EMP-STRATEGY","p-strategy"),objective,correlation_id="c2")
        approved=self.service.approve_objective(_actor("EMP-OWNER","p-owner"),"OBJ-001",
            approval_ref="APR-OWNER-OBJ-001",correlation_id="c3")
        self.assertEqual(approved.status,ObjectiveStatus.APPROVED)

    def test_opportunity_requires_reviewed_sizing_and_three_department_business_case_reviews(self):
        opportunity=self.create_opportunity()
        sizing=MarketSizingAssessment("MS-001","OPP-001",self.scope,"bottom_up","USD",
            Decimal("1000000"),Decimal("400000"),Decimal("100000"),
            ("Buyer count x annual spend","Serviceable geography assumption"),
            ("evidence://market/source-1",),"EMP-STRATEGY","2026-11-28T10:00:00Z")
        self.service.create_market_sizing(_actor("EMP-STRATEGY","p-strategy"),sizing,correlation_id="c4")
        reviewed_sizing=self.service.review_market_sizing(_actor("EMP-RESEARCH","p-research"),"MS-001",correlation_id="c5")
        self.assertEqual(reviewed_sizing.status,AssessmentStatus.REVIEWED)
        case=BusinessCase("BC-001","OPP-001",self.scope,"B2B distribution",
            Decimal("250000"),Decimal("30000"),Decimal("120000"),"USD",
            ("Demand estimate based on sourced buyer evidence","Cost assumptions require Finance validation"),
            ("evidence://market/source-1","evidence://cost/estimate-1"),
            "EMP-STRATEGY","2026-11-28T10:30:00Z")
        self.service.create_business_case(_actor("EMP-STRATEGY","p-strategy"),case,
            market_sizing_ref="MS-001",correlation_id="c6")
        with self.assertRaises(StrategyServiceError):
            self.service.approve_business_case(_actor("EMP-OWNER","p-owner"),"BC-001",
                approval_ref="APR-OWNER-BC-001",correlation_id="c7")
        self.service.record_business_case_review(_actor("EMP-FIN","p-fin"),"BC-001",
            department="Finance",review_ref="FIN-REVIEW-001",correlation_id="c8")
        self.service.record_business_case_review(_actor("EMP-LEGAL","p-legal"),"BC-001",
            department="Legal",review_ref="LEGAL-REVIEW-001",correlation_id="c9")
        reviewed_case=self.service.record_business_case_review(_actor("EMP-OPS","p-ops"),"BC-001",
            department="Operations",review_ref="OPS-REVIEW-001",correlation_id="c10")
        self.assertEqual(reviewed_case.status,AssessmentStatus.REVIEWED)
        approved_case=self.service.approve_business_case(_actor("EMP-OWNER","p-owner"),"BC-001",
            approval_ref="APR-OWNER-BC-001",correlation_id="c11")
        self.assertEqual(approved_case.status,AssessmentStatus.APPROVED)

    def test_opportunity_revenue_stages_do_not_confuse_forecast_with_collected_revenue(self):
        self.create_opportunity()
        sizing=MarketSizingAssessment("MS-001","OPP-001",self.scope,"bottom_up","USD",
            Decimal("1000000"),Decimal("400000"),Decimal("100000"),
            ("assumption A",),("evidence://market/source-1",),"EMP-STRATEGY","2026-11-28T10:00:00Z")
        self.service.create_market_sizing(_actor("EMP-STRATEGY","p-strategy"),sizing,correlation_id="c2")
        self.service.review_market_sizing(_actor("EMP-RESEARCH","p-research"),"MS-001",correlation_id="c3")
        case=BusinessCase("BC-001","OPP-001",self.scope,"B2B",
            Decimal("250000"),Decimal("30000"),Decimal("120000"),"USD",
            ("assumption A",),("evidence://market/source-1",),"EMP-STRATEGY","2026-11-28T10:30:00Z")
        self.service.create_business_case(_actor("EMP-STRATEGY","p-strategy"),case,market_sizing_ref="MS-001",correlation_id="c4")
        for emp,dept,ref in (("EMP-FIN","Finance","F1"),("EMP-LEGAL","Legal","L1"),("EMP-OPS","Operations","O1")):
            self.service.record_business_case_review(_actor(emp,"p-"+emp), "BC-001",department=dept,review_ref=ref,correlation_id="c5-"+dept)
        self.service.approve_business_case(_actor("EMP-OWNER","p-owner"),"BC-001",approval_ref="APR-OWNER-BC-001",correlation_id="c6")
        for stage,refs,kwargs in (
            (OpportunityStage.RESEARCH,("evidence://research/1",),{}),
            (OpportunityStage.QUALIFIED,("evidence://buyer-fit/1",),{}),
            (OpportunityStage.BUSINESS_CASE,("evidence://case/1",),{"market_sizing_ref":"MS-001","business_case_ref":"BC-001"}),
            (OpportunityStage.OWNER_REVIEW,("evidence://review/1",),{}),
            (OpportunityStage.APPROVED,("evidence://owner-decision/1",),{"approval_ref":"APR-OWNER-OPP-001"}),
            (OpportunityStage.ACTIVE,("evidence://activation/1",),{}),
        ):
            self.service.advance_opportunity(_actor("EMP-STRATEGY","p-strategy"),"OPP-001",
                target_stage=stage,stage_evidence_refs=refs,correlation_id="advance-"+stage.value,**kwargs)
        with self.assertRaises(StrategyServiceError):
            self.service.record_revenue_evidence(_actor("EMP-FIN","p-fin"),
                OpportunityRevenueEvidence("REV-PIPE","OPP-001",self.scope,RevenueStage.PIPELINE,
                    Decimal("1"),"USD","source://pipeline/1","evidence://revenue/1","EMP-FIN","2026-11-28T12:00:00Z"),
                correlation_id="pipeline")
        self.service.record_revenue_evidence(_actor("EMP-FIN","p-fin"),
            OpportunityRevenueEvidence("REV-C-001","OPP-001",self.scope,RevenueStage.CONTRACTED,
                Decimal("100000"),"USD","source://contract/1","evidence://revenue/contract/1","EMP-FIN","2026-11-28T12:00:00Z"),
            correlation_id="contracted")
        self.service.record_revenue_evidence(_actor("EMP-FIN","p-fin"),
            OpportunityRevenueEvidence("REV-I-001","OPP-001",self.scope,RevenueStage.INVOICED,
                Decimal("80000"),"USD","source://invoice/1","evidence://revenue/invoice/1","EMP-FIN","2026-11-28T12:10:00Z"),
            correlation_id="invoiced")
        with self.assertRaises(StrategyServiceError):
            self.service.record_revenue_evidence(_actor("EMP-FIN","p-fin"),
                OpportunityRevenueEvidence("REV-I-DUP","OPP-001",self.scope,RevenueStage.INVOICED,
                    Decimal("1000"),"USD","source://invoice/1","evidence://revenue/invoice/dup","EMP-FIN","2026-11-28T12:11:00Z"),
                correlation_id="duplicate-invoice")
        with self.assertRaises(StrategyServiceError):
            self.service.record_revenue_evidence(_actor("EMP-FIN","p-fin"),
                OpportunityRevenueEvidence("REV-I-OVER","OPP-001",self.scope,RevenueStage.INVOICED,
                    Decimal("30000"),"USD","source://invoice/2","evidence://revenue/invoice/2","EMP-FIN","2026-11-28T12:12:00Z"),
                correlation_id="over-invoiced")
        self.service.record_revenue_evidence(_actor("EMP-FIN","p-fin"),
            OpportunityRevenueEvidence("REV-R-001","OPP-001",self.scope,RevenueStage.COLLECTED,
                Decimal("60000"),"USD","source://receipt/1","evidence://revenue/receipt/1","EMP-FIN","2026-11-28T12:20:00Z"),
            correlation_id="collected")
        snapshot=self.service.portfolio_snapshot(_actor("EMP-OWNER","p-owner"),self.scope,currency="USD",correlation_id="portfolio")
        self.assertEqual(snapshot.open_pipeline_forecast,Decimal("250000"))
        self.assertEqual(snapshot.contracted_value,Decimal("100000"))
        self.assertEqual(snapshot.invoiced_value,Decimal("80000"))
        self.assertEqual(snapshot.collected_value,Decimal("60000"))
        self.service.advance_opportunity(_actor("EMP-STRATEGY","p-strategy"),"OPP-001",
            target_stage=OpportunityStage.WON,stage_evidence_refs=("evidence://signed-contract/1",),
            correlation_id="won")


    def test_opportunity_cross_border_context_persists_blocks_qualification_until_owner_approved_determination(self):
        pending = ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "SA"),
            connection_type="Egypt-based sourcing with Saudi buyer delivery",
            evidence_refs=("scope://opportunity/xb-1", "source://cross-border/xb-1"),
        )
        record = OpportunityRecord(
            "OPP-XB-1", self.scope, "Cross-border buyer opportunity", "Industrial inputs",
            "Egypt and Saudi Arabia", "Buyer requires verified regional supply",
            "Saudi industrial distributors", "Evidence-led sourcing and fulfilment",
            ("source://buyer/xb-1",), ("evidence://buyer/xb-1",),
            Decimal("125000"), "USD", "EMP-STRATEGY", "2026-11-28T09:00:00Z",
            jurisdiction_context=pending,
        )
        self.service.create_opportunity(_actor("EMP-STRATEGY", "p-strategy"), record, correlation_id="xb-create")
        restored = self.repo.get("opportunity", "OPP-XB-1")
        self.assertEqual(restored.jurisdiction_context, pending)
        self.service.advance_opportunity(
            _actor("EMP-STRATEGY", "p-strategy"), "OPP-XB-1",
            target_stage=OpportunityStage.RESEARCH,
            stage_evidence_refs=("evidence://research/xb-1",), correlation_id="xb-research",
        )
        with self.assertRaisesRegex(StrategyServiceError, "must be determined"):
            self.service.advance_opportunity(
                _actor("EMP-STRATEGY", "p-strategy"), "OPP-XB-1",
                target_stage=OpportunityStage.QUALIFIED,
                stage_evidence_refs=("evidence://qualification/xb-1",), correlation_id="xb-block",
            )
        determined = ActivityJurisdictionContext.cross_border_determined(
            country_codes=("EG", "SA"),
            connection_type="Egypt-based sourcing with Saudi buyer delivery",
            evidence_refs=("scope://opportunity/xb-1", "source://cross-border/xb-1"),
            reviewed_by="EMP-LEGAL", determination_ref="DET-OPP-XB-1",
            owner_approval_ref="APR-OWNER-OPP-XB-1",
        )
        self.service.determine_opportunity_jurisdiction(
            _actor("EMP-LEGAL", "p-legal"), "OPP-XB-1",
            determined_context=determined, approval_ref="APR-OWNER-OPP-XB-1",
            correlation_id="xb-determined",
        )
        qualified = self.service.advance_opportunity(
            _actor("EMP-STRATEGY", "p-strategy"), "OPP-XB-1",
            target_stage=OpportunityStage.QUALIFIED,
            stage_evidence_refs=("evidence://qualification/xb-1",), correlation_id="xb-qualified",
        )
        self.assertEqual(qualified.stage, OpportunityStage.QUALIFIED)
        self.assertEqual(qualified.jurisdiction_context, determined)

    def test_strategy_context_rejects_implicit_foreign_country_or_mutated_activity_facts(self):
        with self.assertRaises(JurisdictionContextError):
            ActivityJurisdictionContext(country_codes=("SA",))
        pending = ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "SA"), connection_type="regional supply",
            evidence_refs=("scope://1",),
        )
        self.create_opportunity()
        current = self.repo.get("opportunity", "OPP-001")
        with self.assertRaises(StrategyRecordConflict):
            self.repo.save("opportunity", replace(current, jurisdiction_context=pending, version=2), expected_version=1)

    def test_market_sizing_rejects_invalid_tam_sam_som_order(self):
        with self.assertRaisesRegex(ValueError,"TAM must be"):
            MarketSizingAssessment("MS-BAD","OPP-001",self.scope,"bottom_up","USD",
                Decimal("10"),Decimal("20"),Decimal("5"),("assumption",),("evidence://market/1",),
                "EMP-STRATEGY","2026-11-28T10:00:00Z")

    def test_opportunity_records_are_exact_business_scoped(self):
        self.create_opportunity()
        other=Scope("GRP-001",company_id="CO-001",business_id="BUS-002")
        self.assertEqual(self.repo.list_for_scope("opportunity",other),())


if __name__=="__main__":
    unittest.main()
