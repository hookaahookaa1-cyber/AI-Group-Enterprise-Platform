"""Prepared final-batch acceptance tests for D04 knowledge governance and learning."""
import sqlite3
import unittest
from decimal import Decimal
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal,TrustedRequestContext
from group_operating_systems.knowledge import (
    KnowledgeClassification,KnowledgeRecord,KnowledgeStatus,SQLiteKnowledgeRepository,
    KnowledgeApplicationService,KnowledgeServiceError,LearningModule,LearningAssessment,
    LearningPath,LearningAssignment,LearningResult,LearningStatus,LearningAssignmentStatus,
    LearnerType,SQLiteLearningRepository,LearningManagementApplicationService,LearningServiceError,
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


class _KnowledgeOwner:
    def is_authorized_owner(self,owner,*,category,scope): return owner=="EMP-KNOWLEDGE-OWNER"


class _SourceEvidence:
    def verify_sources(self,sources,evidence,*,scope,category):
        return bool(sources) and bool(evidence)
    def verify_market_sizing_sources(self,*args,**kwargs): return True


class _Documents:
    def verify_scanned_documents(self,refs,*,scope,classification): return all(x.startswith("object://scanned/") for x in refs)


class _Qualified:
    def is_qualified_reviewer(self,employee,*,category,scope): return employee=="EMP-KNOWLEDGE-REVIEWER"


class _Approval:
    def verify_approved_request(self,ref,*,task_id,scope): return ref=="APR-OWNER-"+task_id


class _Classification:
    def verify_audience(self,classification,audience,*,scope): return bool(audience)
    def can_read(self,employee,classification,audience,*,scope):
        return classification==KnowledgeClassification.PUBLIC or employee in audience


class _Audit:
    def __init__(self): self.events=[]
    def record_knowledge_event(self,**event): self.events.append(event)
    def record_knowledge_read(self,**event): self.events.append(event)
    def record_learning_event(self,**event): self.events.append(event)
    def record_learning_read(self,**event): self.events.append(event)


class _LearnerDirectory:
    def is_active_learner(self,learner,*,learner_type,scope):
        return learner in {"EMP-LEARNER","agent:001","EMP-FAILED"}
    def is_known_learner(self,learner,*,scope):
        return learner in {"EMP-LEARNER","agent:001","EMP-FAILED"}


class _LearningReviewer:
    def is_learning_reviewer(self,employee,*,scope): return employee=="EMP-LEARNING-REVIEWER"


class _AssessmentRunner:
    def verify_evaluation_run(self,run_ref,*,assessment,learner_ref,assignment_id,module_id,scope):
        score={"RUN-FAIL":Decimal("40"),"RUN-PASS":Decimal("90"),
            "RUN-AI":Decimal("95"),"RUN-FAIL-1":Decimal("30"),"RUN-FAIL-2":Decimal("35")}[run_ref]
        return {"score":score,"evidence_refs":("fixture://evaluation/"+run_ref,),
            "evaluated_by":"evaluation-runner-v1","evaluated_at":"2026-11-28T15:00:00Z"}


class _AssignmentReviewer:
    def is_qualified_reviewer(self,employee,*,scope): return employee=="EMP-LEARNING-REVIEWER"
    def verify_completion(self,refs,*,learner_ref,scope): return bool(refs)


class KnowledgeAndLearningAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.scope=Scope("GROUP-001")
        self.knowledge=SQLiteKnowledgeRepository(self.db)
        self.learning=SQLiteLearningRepository(self.db)
        self.audit=_Audit()
        self.knowledge_service=KnowledgeApplicationService(
            context_verifier=_Context(),authorizer=_Authorizer(),knowledge_owner_verifier=_KnowledgeOwner(),
            source_evidence_verifier=_SourceEvidence(),document_verifier=_Documents(),
            qualified_reviewer=_Qualified(),approval_verifier=_Approval(),
            classification_access_verifier=_Classification(),repository=self.knowledge,audit_sink=self.audit,
            transaction_context=lambda:self.db,
            permission_refs={key:"p."+key for key in ("knowledge.create","knowledge.review","knowledge.publish",
                "knowledge.supersede","knowledge.archive","knowledge.read")},
            clock=lambda:"2026-11-28T15:00:00Z")
        self.learning_service=LearningManagementApplicationService(
            context_verifier=_Context(),authorizer=_Authorizer(),knowledge_repository=self.knowledge,
            learner_directory=_LearnerDirectory(),content_reviewer=_LearningReviewer(),
            approval_verifier=_Approval(),assessment_runner=_AssessmentRunner(),
            assignment_reviewer=_AssignmentReviewer(),repository=self.learning,audit_sink=self.audit,
            transaction_context=lambda:self.db,
            permission_refs={key:"p."+key for key in (
                "module.create","module.review","module.publish","assessment.create","assessment.review","assessment.publish",
                "path.create","path.review","path.publish","assignment.create","assignment.start",
                "assessment.evaluate","assignment.verify","learning.read")},
            clock=lambda:"2026-11-28T15:00:00Z")

    def tearDown(self): self.db.close()

    def publish_knowledge(self):
        record=KnowledgeRecord("KNOW-001",self.scope,"Approved operating procedure","operations",
            "EMP-KNOWLEDGE-OWNER","Evidence-backed procedure summary",
            ("source://procedure/official",),("fixture://evidence/procedure",),("operations","sop"),
            classification=KnowledgeClassification.CONFIDENTIAL,audience_refs=("EMP-READER",),
            document_refs=("object://scanned/procedure-001",),retention_until="2028-11-28",
            created_at="2026-11-28T09:00:00Z")
        self.knowledge_service.create_draft(_actor("EMP-KNOWLEDGE-OWNER","p-owner"),record,correlation_id="k1")
        reviewed=self.knowledge_service.review(_actor("EMP-KNOWLEDGE-REVIEWER","p-reviewer"),"KNOW-001",correlation_id="k2")
        self.assertEqual(reviewed.status,KnowledgeStatus.REVIEWED)
        published=self.knowledge_service.publish(_actor("EMP-OWNER","p-owner"),"KNOW-001",
            approval_ref="APR-OWNER-KNOW-001",correlation_id="k3")
        self.assertEqual(published.status,KnowledgeStatus.PUBLISHED)
        return published

    def test_knowledge_publication_requires_review_owner_approval_and_classification_access(self):
        self.publish_knowledge()
        read=self.knowledge_service.read(_actor("EMP-READER","p-reader"),"KNOW-001",
            purpose="operational_reference",correlation_id="k4")
        self.assertEqual(read.status,KnowledgeStatus.PUBLISHED)
        with self.assertRaises(KnowledgeServiceError):
            self.knowledge_service.read(_actor("EMP-OTHER","p-other"),"KNOW-001",
                purpose="unauthorized",correlation_id="k5")

    def prepare_learning_path(self):
        self.publish_knowledge()
        module=LearningModule("MOD-001",self.scope,"Operations evidence handling",
            "Learn source and evidence verification",("KNOW-001",),("evidence_assessment",),
            90,"EMP-LEARNING-DESIGNER","2026-11-28T10:00:00Z")
        self.learning_service.create_module(_actor("EMP-LEARNING-DESIGNER","p-designer"),module,correlation_id="l1")
        assessment=LearningAssessment("ASSESS-001","MOD-001",self.scope,"rubric://evidence-v1",
            "suite://evidence-assessment","1.0.0",Decimal("80"),2,"assessor-policy://v1",
            "EMP-LEARNING-DESIGNER","2026-11-28T10:10:00Z")
        self.learning_service.create_assessment(_actor("EMP-LEARNING-DESIGNER","p-designer"),assessment,correlation_id="l2")
        self.learning_service.review_assessment(_actor("EMP-LEARNING-REVIEWER","p-reviewer"),"ASSESS-001",correlation_id="l3")
        self.learning_service.publish_assessment(_actor("EMP-OWNER","p-owner"),"ASSESS-001",
            approval_ref="APR-OWNER-ASSESS-001",correlation_id="l4")
        self.learning_service.review_module(_actor("EMP-LEARNING-REVIEWER","p-reviewer"),"MOD-001",
            assessment_ref="ASSESS-001",correlation_id="l5")
        self.learning_service.publish_module(_actor("EMP-OWNER","p-owner"),"MOD-001",
            approval_ref="APR-OWNER-MOD-001",correlation_id="l6")
        path=LearningPath("PATH-001",self.scope,"Operations onboarding path",
            "Evidence and task quality learning",("ROLE-OPS",),
            (("evidence_assessment","proficient"),),("MOD-001",),
            "EMP-LEARNING-DESIGNER","2026-11-28T11:00:00Z")
        self.learning_service.create_path(_actor("EMP-LEARNING-DESIGNER","p-designer"),path,correlation_id="l7")
        self.learning_service.review_path(_actor("EMP-LEARNING-REVIEWER","p-reviewer"),"PATH-001",correlation_id="l8")
        self.learning_service.publish_path(_actor("EMP-OWNER","p-owner"),"PATH-001",
            approval_ref="APR-OWNER-PATH-001",correlation_id="l9")

    def test_learning_path_requires_published_knowledge_assessment_and_owner_approval(self):
        self.prepare_learning_path()
        assignment=LearningAssignment("ASSIGN-001","EMP-LEARNER",LearnerType.HUMAN,
            self.scope,"PATH-001","EMP-HR","2026-12-15T00:00:00Z","2026-11-28T12:00:00Z")
        self.learning_service.assign_path(_actor("EMP-HR","p-hr"),assignment,correlation_id="l10")
        self.learning_service.start_assignment(_actor("EMP-LEARNER","EMP-LEARNER"),"ASSIGN-001",correlation_id="l11")
        failed=self.learning_service.record_assessment_result(_actor("EMP-LEARNER","EMP-LEARNER"),
            "ASSIGN-001","MOD-001",evaluation_run_ref="RUN-FAIL",correlation_id="l12")
        self.assertFalse(failed.passed)
        passed=self.learning_service.record_assessment_result(_actor("EMP-LEARNER","EMP-LEARNER"),
            "ASSIGN-001","MOD-001",evaluation_run_ref="RUN-PASS",correlation_id="l13")
        self.assertTrue(passed.passed)
        verified=self.learning_service.verify_assignment(_actor("EMP-LEARNING-REVIEWER","p-reviewer"),
            "ASSIGN-001",correlation_id="l14")
        self.assertEqual(verified.status,LearningAssignmentStatus.VERIFIED)

    def test_learning_supports_ai_agents_and_exhausted_attempts(self):
        self.prepare_learning_path()
        ai=LearningAssignment("ASSIGN-AI","agent:001",LearnerType.AI_AGENT,self.scope,
            "PATH-001","EMP-HR","2026-12-15T00:00:00Z","2026-11-28T12:00:00Z")
        self.learning_service.assign_path(_actor("EMP-HR","p-hr"),ai,correlation_id="l15")
        self.learning_service.start_assignment(_actor("EMP-AI","agent:001"),"ASSIGN-AI",correlation_id="l16")
        result=self.learning_service.record_assessment_result(_actor("EMP-AI","agent:001"),
            "ASSIGN-AI","MOD-001",evaluation_run_ref="RUN-AI",correlation_id="l17")
        self.assertTrue(result.passed)
        failed=LearningAssignment("ASSIGN-FAIL","EMP-FAILED",LearnerType.HUMAN,self.scope,
            "PATH-001","EMP-HR","2026-12-15T00:00:00Z","2026-11-28T12:00:00Z")
        self.learning_service.assign_path(_actor("EMP-HR","p-hr"),failed,correlation_id="l18")
        self.learning_service.start_assignment(_actor("EMP-FAILED","EMP-FAILED"),"ASSIGN-FAIL",correlation_id="l19")
        self.learning_service.record_assessment_result(_actor("EMP-FAILED","EMP-FAILED"),
            "ASSIGN-FAIL","MOD-001",evaluation_run_ref="RUN-FAIL-1",correlation_id="l20")
        self.learning_service.record_assessment_result(_actor("EMP-FAILED","EMP-FAILED"),
            "ASSIGN-FAIL","MOD-001",evaluation_run_ref="RUN-FAIL-2",correlation_id="l21")
        self.assertEqual(self.learning.get("assignment","ASSIGN-FAIL").status,LearningAssignmentStatus.FAILED)


if __name__=="__main__":
    unittest.main()
