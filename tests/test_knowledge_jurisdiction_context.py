"""Acceptance tests for Egypt-default context in D04 knowledge and learning records."""
import unittest
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext
from group_operating_systems.knowledge.models import KnowledgeRecord
from group_operating_systems.knowledge.learning_models import LearningAssessment, LearningModule, LearningPath


class KnowledgeJurisdictionContextTests(unittest.TestCase):
    def setUp(self):
        self.scope=Scope("GRP-001")

    def test_knowledge_record_defaults_to_egypt(self):
        record=KnowledgeRecord("KN-001",self.scope,"Egypt VAT overview","tax","EMP-OWNER")
        self.assertEqual(record.jurisdiction_context.country_codes,("EG",))

    def test_learning_module_and_path_default_to_egypt(self):
        module=LearningModule("LM-001",self.scope,"Egypt compliance basics","Overview",
            ("KN-001",),("COMP-001",),30,"EMP-HR","2026-11-28T10:00:00Z")
        path=LearningPath("LP-001",self.scope,"Egypt finance onboarding","Role learning",
            ("ROLE-FINANCE",),(("COMP-001","intermediate"),),("LM-001",),
            "EMP-HR","2026-11-28T10:00:00Z")
        self.assertEqual(module.jurisdiction_context.country_codes,("EG",))
        self.assertEqual(path.jurisdiction_context.country_codes,("EG",))


    def test_learning_assessment_defaults_to_egypt(self):
        from decimal import Decimal
        assessment=LearningAssessment("LA-001","LM-001",self.scope,"RUBRIC-001",
            "SUITE-001","1.0",Decimal("80"),3,"ASSESSOR-POLICY","EMP-HR",
            "2026-11-28T10:00:00Z")
        self.assertEqual(assessment.jurisdiction_context.country_codes,("EG",))

    def test_cross_border_knowledge_context_is_preserved(self):
        context=ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG","AE"),connection_type="regulatory_training",
            evidence_refs=("curriculum:1",))
        record=KnowledgeRecord("KN-XB",self.scope,"Cross-border compliance","legal","EMP-OWNER",
            jurisdiction_context=context)
        self.assertFalse(record.jurisdiction_context.is_determined)


if __name__=="__main__":
    unittest.main()
