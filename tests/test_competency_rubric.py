import unittest

from group_operating_systems.workforce.competency import (
    PROFICIENCY_RANK,
    PROFICIENCY_RUBRIC,
    ProficiencyLevel,
    is_assessed_proficiency,
)


class OwnerApprovedProficiencyRubricTests(unittest.TestCase):
    def test_shared_rubric_has_exact_six_levels_in_order(self):
        self.assertEqual(
            [PROFICIENCY_RANK[level] for level in ProficiencyLevel],
            [0, 1, 2, 3, 4, 5],
        )
        self.assertEqual(set(PROFICIENCY_RUBRIC), set(ProficiencyLevel))
        self.assertEqual(PROFICIENCY_RUBRIC[ProficiencyLevel.NOT_ASSESSED], "No evidence / not assessed.")
        self.assertEqual(PROFICIENCY_RUBRIC[ProficiencyLevel.NOVICE], "Foundational knowledge; requires close guidance.")
        self.assertEqual(PROFICIENCY_RUBRIC[ProficiencyLevel.BASIC], "Performs standard tasks with periodic review.")
        self.assertEqual(PROFICIENCY_RUBRIC[ProficiencyLevel.INTERMEDIATE], "Independently handles routine work and resolves common exceptions.")
        self.assertEqual(PROFICIENCY_RUBRIC[ProficiencyLevel.ADVANCED], "Handles complex work, reviews others and improves practice.")
        self.assertEqual(PROFICIENCY_RUBRIC[ProficiencyLevel.EXPERT], "Recognized specialist/authority; mentors and defines standards.")

    def test_level_zero_is_not_assessed_and_not_an_eligibility_level(self):
        self.assertFalse(is_assessed_proficiency(ProficiencyLevel.NOT_ASSESSED))
        self.assertTrue(is_assessed_proficiency(ProficiencyLevel.NOVICE))
        self.assertTrue(is_assessed_proficiency(ProficiencyLevel.EXPERT))
        self.assertLess(
            PROFICIENCY_RANK[ProficiencyLevel.NOT_ASSESSED],
            PROFICIENCY_RANK[ProficiencyLevel.NOVICE],
        )


if __name__ == "__main__":
    unittest.main()
