import unittest

from group_foundation.organization_baseline import CENTRAL_WORKFORCE, DEPARTMENTS


class OrganizationBaselineTests(unittest.TestCase):
    def test_approved_organization_counts_are_preserved(self):
        self.assertEqual(9, len(DEPARTMENTS))
        self.assertEqual(8, len(CENTRAL_WORKFORCE))

    def test_ceo_role_identity_is_stable_and_not_employee_bound(self):
        from group_foundation.application import FoundationApplication
        from group_foundation.organization_baseline import seed_approved_central_organization

        app = FoundationApplication()
        app.create_group("GRP-001", "AI Group")
        seed_approved_central_organization(app)
        self.assertIn("ROLE-AI-GROUP-CEO", app.repository.roles)
        self.assertNotIn("ROLE-EMP-001-EXEC", app.repository.roles)
        ceo_assignment = next(
            item for item in app.repository.assignments.values()
            if item.role_id == "ROLE-AI-GROUP-CEO"
        )
        self.assertEqual("EMP-001", ceo_assignment.employee_id)

    def test_no_unapproved_ninth_employee_is_introduced(self):
        employee_ids = {employee_id for employee_id, _, _ in CENTRAL_WORKFORCE}
        self.assertEqual({f"EMP-{number:03d}" for number in range(1, 9)}, employee_ids)


if __name__ == "__main__":
    unittest.main()
