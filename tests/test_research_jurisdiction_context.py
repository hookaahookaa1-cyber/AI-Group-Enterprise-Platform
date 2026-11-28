"""D03 research activity jurisdiction context acceptance tests."""
import sqlite3
import unittest
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, JurisdictionContextError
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


if __name__=="__main__":
    unittest.main()
