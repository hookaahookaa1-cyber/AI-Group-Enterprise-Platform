"""D03 research activity jurisdiction context acceptance tests."""
import sqlite3
import unittest
from contextlib import nullcontext
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, JurisdictionContextError
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.research.service import ResearchIntelligenceApplicationService, ResearchServiceError
from group_operating_systems.research.models import ResearchProject
from group_operating_systems.research.repository import SQLiteResearchRepository


class ResearchJurisdictionContextTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.repo=SQLiteResearchRepository(self.db)
        self.scope=Scope("GROUP-001",company_id="CO-001",business_id="BUS-001")

    def tearDown(self):
        self.db.close()

    def project(self, context=None):
        return ResearchProject("PROJ-1",self.scope,"Market study","What is the market?",
            "Decision support","Industrial inputs","Gulf region","2026-01-01","2026-11-28",
            "Evidence-led desk research",("SRC-1",),"EMP-RESEARCHER","2026-11-28T10:00:00Z",
            jurisdiction_context=context or ActivityJurisdictionContext.egypt_default())

    def test_research_activity_defaults_to_egypt(self):
        project=self.project()
        self.assertEqual(project.jurisdiction_context.country_codes,("EG",))
        self.assertTrue(project.jurisdiction_context.is_determined)

    def test_research_activity_context_survives_sqlite_round_trip(self):
        context=ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG","AE"),connection_type="research commissioned for an activity in both countries",
            evidence_refs=("decision:scope-1",))
        project=self.project(context)
        self.repo.create("project",project)
        restored=self.repo.get("project","PROJ-1")
        self.assertEqual(restored.jurisdiction_context,context)
        self.assertFalse(restored.jurisdiction_context.is_determined)

    def test_pending_cross_border_research_cannot_be_activated(self):
        context=ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG","SA"),connection_type="research commissioned for an activity in both countries",
            evidence_refs=("owner-request:research-1",))
        project=self.project(context)
        with self.assertRaises(JurisdictionContextError):
            project.jurisdiction_context.require_determined()

    def _service_for_jurisdiction(self, reviewer_ok=True):
        class ContextVerifier:
            def verify(self, value): return value
        class Authorizer:
            def require_scope(self, employee, permission, scope): return None
        class Qualified:
            def is_qualified_reviewer(self, employee, *, review_type, scope):
                return reviewer_ok and employee=="EMP-REVIEWER" and review_type=="jurisdiction_determination"
        class Approval:
            def verify_approved_request(self, ref, *, task_id, scope): return ref=="APR-OWNER-"+task_id
        class Audit:
            def __init__(self): self.events=[]
            def record_research_event(self, **event): self.events.append(event)
        audit=Audit()
        keys=("source.create","source.review","source.approve","project.create","project.activate",
            "evidence.capture","evidence.verify","finding.create","finding.review",
            "report.create","report.review","report.approve","research.read")
        service=ResearchIntelligenceApplicationService(
            context_verifier=ContextVerifier(),authorizer=Authorizer(),source_policy_verifier=None,
            evidence_capture_verifier=None,document_storage_verifier=None,qualified_reviewer=Qualified(),
            finding_verifier=None,report_verifier=None,approval_verifier=Approval(),
            repository=self.repo,audit_sink=audit,transaction_context=nullcontext,
            permission_refs={key:"permission:"+key for key in keys},clock=lambda:"2026-11-28T16:00:00Z")
        return service,audit

    def _trusted_reviewer(self, employee="EMP-REVIEWER"):
        return TrustedRequestContext(
            principal=TrustedPrincipal(principal_id="P-"+employee,employee_id=employee,
                issuer="https://synthetic.invalid",subject=employee),
            authenticated_at="2026-11-28T15:00:00Z",authentication_method="synthetic",
            expires_at=1795860000,session_id="session:"+employee)

    def test_authorized_determination_preserves_facts_and_owner_approval(self):
        pending=ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG","AE"),connection_type="commissioned research for an activity in both countries",
            evidence_refs=("owner-request:research-1",))
        self.repo.create("project",self.project(pending))
        service,audit=self._service_for_jurisdiction()
        determined=ActivityJurisdictionContext.cross_border_determined(
            country_codes=("EG","AE"),connection_type="commissioned research for an activity in both countries",
            evidence_refs=("owner-request:research-1",),reviewed_by="EMP-REVIEWER",
            determination_ref="DEC-RESEARCH-1",owner_approval_ref="APR-OWNER-PROJ-1")
        updated=service.determine_project_jurisdiction(self._trusted_reviewer(),"PROJ-1",
            determined_context=determined,approval_ref="APR-OWNER-PROJ-1",correlation_id="jurisdiction-1")
        self.assertEqual(updated.jurisdiction_context,determined)
        self.assertEqual(updated.version,2)
        self.assertEqual(audit.events[-1]["action"],"research.jurisdiction_determined")
        self.assertEqual(self.repo.get("project","PROJ-1").jurisdiction_context,determined)

    def test_determination_rejects_reviewer_identity_spoofing(self):
        pending=ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG","SA"),connection_type="commissioned research for an activity in both countries",
            evidence_refs=("owner-request:research-2",))
        self.repo.create("project",self.project(pending))
        service,_=self._service_for_jurisdiction()
        determined=ActivityJurisdictionContext.cross_border_determined(
            country_codes=("EG","SA"),connection_type="commissioned research for an activity in both countries",
            evidence_refs=("owner-request:research-2",),reviewed_by="EMP-REVIEWER",
            determination_ref="DEC-RESEARCH-2",owner_approval_ref="APR-OWNER-PROJ-1")
        with self.assertRaises(ResearchServiceError):
            service.determine_project_jurisdiction(self._trusted_reviewer("EMP-OTHER"),"PROJ-1",
                determined_context=determined,approval_ref="APR-OWNER-PROJ-1",correlation_id="spoof-1")


if __name__=="__main__":
    unittest.main()
