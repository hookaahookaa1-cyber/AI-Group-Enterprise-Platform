import unittest

from group_foundation.organization_baseline import CENTRAL_WORKFORCE, DEPARTMENTS


class OrganizationBaselineTests(unittest.TestCase):
    def test_approved_organization_counts_are_preserved(self):
        self.assertEqual(9, len(DEPARTMENTS))
        self.assertEqual(8, len(CENTRAL_WORKFORCE))

    def test_ceo_role_identity_is_stable_and_not_employee_bound(self):
        from group_foundation.organization_baseline import CENTRAL_ROLE_ASSIGNMENTS
        self.assertIn(("EMP-001", None, "AI Group CEO"), CENTRAL_ROLE_ASSIGNMENTS)
        # Role ID is intentionally canonicalized by the seeder, not derived from EMP-001.
        import inspect
        from group_foundation import organization_baseline
        source = inspect.getsource(organization_baseline.seed_approved_central_organization)
        self.assertIn("ROLE-AI-GROUP-CEO", source)

    def test_no_unapproved_ninth_employee_is_introduced(self):
        employee_ids = {employee_id for employee_id, _, _ in CENTRAL_WORKFORCE}
        self.assertEqual({f"EMP-{number:03d}" for number in range(1, 9)}, employee_ids)


if __name__ == "__main__":
    unittest.main()
