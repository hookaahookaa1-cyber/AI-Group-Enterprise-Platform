from permission_fixtures import seed_permission_catalogue
import unittest

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError, InvalidRecordError
from group_foundation.models import AssignmentStatus, RolePermissionGrant, Scope
from group_foundation.repository import ApprovalRecord


class RegistryApplicationTests(unittest.TestCase):
    def setUp(self):
        self.app = FoundationApplication()
        seed_permission_catalogue(self.app)
        self.app.create_group("GRP-001", "AI Group")
        self.app.create_company("CMP-001", "GRP-001", "TIA Operating Company")
        self.app.create_business("BUS-TIA", "GRP-001", "CMP-001", "Trade Intelligence Agent")
        self.app.create_business("BUS-INV", "GRP-001", "CMP-001", "Investment Research Activity")
        self.app.create_employee("EMP-002", "Assigned Employee")
        self.app.create_role("ROLE-EMP-002", "Assigned Role")
        self.app.create_assignment("ASN-EMP-002", "EMP-002", "ROLE-EMP-002", Scope("GRP-001"), AssignmentStatus.ASSIGNED)
        for permission in ("business:read", "finance.commit", "legal.execute",
                           "contract.bind", "subscription.activate",
                           "strategy.restructure", "production.launch"):
            self.app.grant_role_permission(
                mapping_id=f"RPM-{permission}", role_id="ROLE-EMP-002",
                permission=permission, scope=Scope("GRP-001"), approved_by="OWNER",
            )

    def test_realistic_registry_scenario_lists_two_separate_businesses(self):
        businesses = self.app.list_businesses(company_id="CMP-001")
        self.assertEqual({"BUS-TIA", "BUS-INV"}, {item.business_id for item in businesses})
        self.assertNotEqual(businesses[0].business_id, businesses[1].business_id)

    def test_application_does_not_expose_raw_actor_authorization_facade(self):
        self.assertFalse(hasattr(self.app, "check_business_access"))

    def test_user_granted_access_to_one_business_cannot_access_the_other(self):
        self.app.grant_business_access(
            grant_id="GRANT-TIA-READ", subject_id="EMP-002",
            permission="business:read", business_id="BUS-TIA", approved_by="OWNER",
        )
        self.app.access.require(
            actor_id="EMP-002", permission="business:read", business_id="BUS-TIA"
        )
        with self.assertRaises(AccessDeniedError):
            self.app.access.require(
                actor_id="EMP-002", permission="business:read", business_id="BUS-INV"
            )

    def test_revocation_removes_access_and_is_audited(self):
        self.app.grant_business_access(
            grant_id="GRANT-INV-READ", subject_id="EMP-002",
            permission="business:read", business_id="BUS-INV", approved_by="OWNER",
        )
        self.app.revoke_business_access(grant_id="GRANT-INV-READ", actor_id="OWNER")
        with self.assertRaises(AccessDeniedError):
            self.app.access.require(
                actor_id="EMP-002", permission="business:read", business_id="BUS-INV"
            )
        events = self.app.repository.audit_events
        self.assertTrue(any(event.action == "access.revoke" for event in events))
        self.assertTrue(any(event.outcome == "denied" for event in events))

    def test_non_owner_cannot_revoke_a_grant(self):
        self.app.grant_business_access(
            grant_id="GRANT-INV-READ", subject_id="EMP-002",
            permission="business:read", business_id="BUS-INV", approved_by="OWNER",
        )
        with self.assertRaises(AccessDeniedError):
            self.app.revoke_business_access(grant_id="GRANT-INV-READ", actor_id="EMP-001")
        self.app.access.require(
            actor_id="EMP-002", permission="business:read", business_id="BUS-INV"
        )

    def test_owner_approval_rejects_unregistered_action_and_scope(self):
        with self.assertRaises(AccessDeniedError):
            self.app.create_approval_request(
                request_id="APR-1", action="arbitrary.action", business_id="BUS-TIA",
                requester_id="EMP-002", preparer_id="EMP-002",
            )
        with self.assertRaises(AccessDeniedError):
            self.app.access.record_owner_approval(
                ApprovalRecord("APR-2", "finance.commit", "business:BUS-TIA", "OWNER", True)
            )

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
