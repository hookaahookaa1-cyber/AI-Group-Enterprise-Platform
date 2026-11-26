import unittest

from group_foundation.application import FoundationApplication
from group_foundation.errors import InvalidRecordError
from group_foundation.models import Business, Company, Group
from group_foundation.repository import DuplicateRecordError


class RegistryIntegrityTests(unittest.TestCase):
    def test_duplicate_ids_are_rejected(self):
        app = FoundationApplication()
        app.create_group("GRP-001", "AI Group")
        with self.assertRaises(DuplicateRecordError):
            app.create_group("GRP-001", "Duplicate Group")

    def test_cross_group_company_business_link_is_rejected(self):
        app = FoundationApplication()
        app.create_group("GRP-001", "Group One")
        app.create_group("GRP-002", "Group Two")
        app.create_company("CMP-002", "GRP-002", "Company Two")
        with self.assertRaises(InvalidRecordError):
            app.create_business(
                "BUS-INVALID", "GRP-001", "CMP-002", "Invalid Cross Group Business"
            )


if __name__ == "__main__":
    unittest.main()
