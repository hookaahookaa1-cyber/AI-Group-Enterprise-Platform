"""Owner-approved shared proficiency rubric and fail-closed semantics."""
import unittest

from group_foundation.models import Scope
from group_operating_systems.workforce.competency import (
    PROFICIENCY_DEFINITIONS,
    PROFICIENCY_RANK,
    ProficiencyLevel,
)
from group_operating_systems.hr.models import (
    CompetencyEvidence,
    EvidenceSource,
    EvidenceStatus,
)
from group_operating_systems.workforce.agent_models import (
    AgentCompetencyEvidence,
    AgentEvidenceStatus,
)


class ProficiencyScaleTests(unittest.TestCase):
    def test_approved_six_point_scale_has_exact_order_and_definitions(self):
        self.assertEqual(PROFICIENCY_RANK[ProficiencyLevel.NOT_ASSESSED], 0)
        self.assertEqual(PROFICIENCY_RANK[ProficiencyLevel.NOVICE], 1)
        self.assertEqual(PROFICIENCY_RANK[ProficiencyLevel.BASIC], 2)
        self.assertEqual(PROFICIENCY_RANK[ProficiencyLevel.INTERMEDIATE], 3)
        self.assertEqual(PROFICIENCY_RANK[ProficiencyLevel.ADVANCED], 4)
        self.assertEqual(PROFICIENCY_RANK[ProficiencyLevel.EXPERT], 5)
        self.assertEqual(set(PROFICIENCY_DEFINITIONS), set(ProficiencyLevel))
        self.assertIn("No evidence", PROFICIENCY_DEFINITIONS[ProficiencyLevel.NOT_ASSESSED])
        self.assertIn("Foundational knowledge", PROFICIENCY_DEFINITIONS[ProficiencyLevel.NOVICE])
        self.assertIn("periodic review", PROFICIENCY_DEFINITIONS[ProficiencyLevel.BASIC])
        self.assertIn("Independently handles", PROFICIENCY_DEFINITIONS[ProficiencyLevel.INTERMEDIATE])
        self.assertIn("reviews others", PROFICIENCY_DEFINITIONS[ProficiencyLevel.ADVANCED])
        self.assertIn("Recognized specialist", PROFICIENCY_DEFINITIONS[ProficiencyLevel.EXPERT])

    def test_not_assessed_is_absence_of_human_evidence_not_a_verified_level(self):
        with self.assertRaisesRegex(ValueError, "absent competency evidence"):
            CompetencyEvidence(
                competency_id="market_analysis",
                proficiency=ProficiencyLevel.NOT_ASSESSED,
                source=EvidenceSource.ASSESSMENT,
                status=EvidenceStatus.VERIFIED,
                evidence_refs=("evidence://assessment/none",),
                assessor_ref="EMP-HR-001",
                verified_at="2026-12-01T00:00:00+00:00",
            )

    def test_not_assessed_is_absence_of_agent_evidence_not_a_capability_claim(self):
        with self.assertRaisesRegex(ValueError, "absent agent competency evidence"):
            AgentCompetencyEvidence(
                competency_id="market_analysis",
                proficiency=ProficiencyLevel.NOT_ASSESSED,
                evaluation_suite_ref="suite@1.0.0",
                evaluation_run_ref="run:1",
                evidence_refs=("evidence://evaluation/none",),
                status=AgentEvidenceStatus.VERIFIED,
                evaluated_at="2026-12-01T00:00:00+00:00",
                expires_at="2027-01-01T00:00:00+00:00",
            )

    def test_unassessed_is_not_a_valid_minimum_task_threshold(self):
        from group_operating_systems.catalog.models import DepartmentTaskDefinition, ScopePolicy
        with self.assertRaisesRegex(ValueError, "level from 1 through 5"):
            DepartmentTaskDefinition(
                task_definition_id="TASK-001", version="1.0.0", department_id="D07",
                service_id="SVC-001", task_type="analysis", purpose="Test",
                scope_policy=ScopePolicy.GROUP, input_contract_ref="Input@1",
                output_contract_ref="Output@1", workflow_ref="workflow@1",
                required_competencies=("market_analysis",), required_capabilities=(),
                required_permission_refs=(), allowed_role_ids=("role.analyst",),
                allowed_tool_refs=(), prompt_package_id="prompt", prompt_package_version="1",
                evaluation_suite_id="suite", evaluation_suite_version="1",
                acceptance_criteria=("evidence",), owner_ref="OWNER",
                required_competency_levels={"market_analysis": ProficiencyLevel.NOT_ASSESSED},
            )


if __name__ == "__main__":
    unittest.main()
