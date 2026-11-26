import unittest

from group_foundation.organization_baseline import CENTRAL_WORKFORCE, DEPARTMENTS


class OrganizationBaselineTests(unittest.TestCase):
    def test_approved_organization_counts_are_preserved(self):
        self.assertEqual(9, len(DEPARTMENTS))
        self.assertEqual(8, len(CENTRAL_WORKFORCE))

    def test_no_unapproved_ninth_employee_is_introduced(self):
        employee_ids = {employee_id for employee_id, _, _ in CENTRAL_WORKFORCE}
        self.assertEqual({f"EMP-{number:03d}" for number in range(1, 9)}, employee_ids)


if __name__ == "__main__":
    unittest.main()
