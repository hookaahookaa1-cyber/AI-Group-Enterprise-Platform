import unittest

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError
from group_foundation.models import Business, Company, Group
from group_foundation.repository import AuditEvent, InMemoryRegistryRepository


class RegistryApplicationTests(unittest.TestCase):
    def setUp(self):
        self.app = FoundationApplication()
        self.app.create_group("GRP-001", "AI Group")
        self.app.create_company("CMP-001", "GRP-001", "TIA Operating Company")
        self.app.create_business("BUS-TIA", "GRP-001", "CMP-001", "Trade Intelligence Agent")
        self.app.create_business("BUS-INV", "GRP-001", "CMP-001", "Investment Research Activity")

    def test_realistic_registry_scenario_lists_two_separate_businesses(self):
        businesses = self.app.list_businesses(company_id="CMP-001")
        self.assertEqual({"BUS-TIA", "BUS-INV"}, {item.business_id for item in businesses})
        self.assertNotEqual(businesses[0].business_id, businesses[1].business_id)

    def test_user_granted_access_to_one_business_cannot_access_the_other(self):
        self.app.grant_business_access(
            grant_id="GRANT-TIA-READ",
            subject_id="EMP-002",
            permission="business:read",
            business_id="BUS-TIA",
            approved_by="OWNER",
        )
        self.app.check_business_access(
            actor_id="EMP-002", permission="business:read", business_id="BUS-TIA"
        )
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access(
                actor_id="EMP-002", permission="business:read", business_id="BUS-INV"
            )

    def test_revocation_removes_access_and_is_audited(self):
        self.app.grant_business_access(
            grant_id="GRANT-INV-READ",
            subject_id="EMP-002",
            permission="business:read",
            business_id="BUS-INV",
            approved_by="OWNER",
        )
        self.app.revoke_business_access(grant_id="GRANT-INV-READ", actor_id="OWNER")
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access(
                actor_id="EMP-002", permission="business:read", business_id="BUS-INV"
            )
        events = self.app.repository.audit_events
        self.assertTrue(any(event.action == "access.revoke" for event in events))
        self.assertTrue(any(event.outcome == "denied" for event in events))

    def test_unfiltered_business_listing_is_rejected(self):
        with self.assertRaises(ValueError):
            self.app.list_businesses()

    def test_list_companies_is_group_scoped(self):
        self.assertEqual(
            ["CMP-001"],
            [item.company_id for item in self.app.list_companies("GRP-001")]
        )


if __name__ == "__main__":
    unittest.main()
