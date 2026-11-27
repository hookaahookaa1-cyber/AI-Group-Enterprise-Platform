from permission_fixtures import seed_permission_catalogue
import tempfile
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError
from group_foundation.models import Scope
from group_foundation.organization_baseline import seed_approved_central_organization
from group_foundation.repository import ApprovalRecord
from group_foundation.sqlite_repository import SQLiteRegistryRepository


class PhaseOneAcceptanceScenarioTests(unittest.TestCase):
    def test_holding_foundation_minimum_acceptance_scenario(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "phase1-acceptance.sqlite3"
            repository = SQLiteRegistryRepository(database)
            app = FoundationApplication(repository)

            # One organizational company, two distinct operating businesses.
            app.create_group("GRP-ACCEPT", "Acceptance Group")
            app.create_company("CMP-ACCEPT", "GRP-ACCEPT", "Acceptance Company")
            app.create_business("BUS-A", "GRP-ACCEPT", "CMP-ACCEPT", "Business A")
            app.create_business("BUS-B", "GRP-ACCEPT", "CMP-ACCEPT", "Business B")
            seed_permission_catalogue(app)
            seed_approved_central_organization(app, "GRP-ACCEPT")
            # Seeded workforce records are Planned; activate the two simulated
            # operators explicitly before testing business authorization.
            for identity_id in ("ID-EMP-002", "ID-EMP-003"):
                app.transition_identity(identity_id, target="provisioned", actor_id="OWNER")
                app.transition_identity(identity_id, target="active", actor_id="OWNER")
            app.create_assignment(
                "ASN-EMP002-BUSA", "EMP-002", "ROLE-EMP-002-DEP-001",
                Scope("GRP-ACCEPT", "CMP-ACCEPT", "BUS-A"),
            )
            app.grant_role_permission(
                mapping_id="RPM-EMP002-READ", role_id="ROLE-EMP-002-DEP-001",
                permission="business:read", scope=Scope("GRP-ACCEPT"), approved_by="OWNER",
            )
            app.grant_role_permission(
                mapping_id="RPM-EMP003-FIN", role_id="ROLE-EMP-003-DEP-002",
                permission="finance.commit", scope=Scope("GRP-ACCEPT"), approved_by="OWNER",
            )

            self.assertEqual(9, len(repository.departments))
            self.assertEqual(8, len(repository.employees))
            self.assertEqual(11, len(repository.assignments))
            self.assertEqual({}, repository.legal_entities)
            self.assertIn("ASN-EMP002-BUSA", repository.assignments)
            self.assertFalse(any(
                item.employee_id == "EMP-002" and item.scope.business_id == "BUS-B"
                for item in repository.assignments.values()
            ))

            # An actor assigned to A and granted access there has no implicit access to B.
            app.grant_business_access(
                grant_id="GR-A", subject_id="EMP-002",
                permission="business:read", business_id="BUS-A", approved_by="OWNER",
            )
            app.check_business_access(
                actor_id="EMP-002", permission="business:read", business_id="BUS-A"
            )
            with self.assertRaises(AccessDeniedError):
                app.check_business_access(
                    actor_id="EMP-002", permission="business:read", business_id="BUS-B"
                )

            # Cross-business access requires a separate explicit Owner grant and is revocable.
            app.grant_business_access(
                grant_id="GR-B", subject_id="EMP-002",
                permission="business:read", business_id="BUS-B", approved_by="OWNER",
            )
            app.check_business_access(
                actor_id="EMP-002", permission="business:read", business_id="BUS-B"
            )
            app.revoke_business_access(grant_id="GR-B", actor_id="OWNER")
            with self.assertRaises(AccessDeniedError):
                app.check_business_access(
                    actor_id="EMP-002", permission="business:read", business_id="BUS-B"
                )

            # A reserved action remains blocked until a separate Owner approval exists.
            app.grant_business_access(
                grant_id="GR-FIN", subject_id="EMP-003",
                permission="finance.commit", business_id="BUS-A", approved_by="OWNER",
            )
            with self.assertRaises(AccessDeniedError):
                app.check_business_access(
                    actor_id="EMP-003", permission="finance.commit", business_id="BUS-A"
                )
            app.create_approval_request(
                request_id="APR-FIN", action="finance.commit", business_id="BUS-A",
                requester_id="EMP-003", preparer_id="EMP-003",
            )
            app.submit_approval_request("APR-FIN", actor_id="EMP-003")
            app.decide_approval_request(
                "APR-FIN", approver_id="OWNER", approved=True,
                reason="Owner approved through governed workflow",
            )
            app.check_business_access(
                actor_id="EMP-003", permission="finance.commit", business_id="BUS-A"
            )

            # Registry, permission, approval and access outcomes have audit evidence.
            actions = {event.action for event in repository.audit_events}
            self.assertIn("registry.create.group", actions)
            self.assertIn("registry.create.company", actions)
            self.assertIn("registry.create.business", actions)
            self.assertIn("access.grant", actions)
            self.assertIn("access.revoke", actions)
            self.assertIn("approval.record", actions)
            self.assertTrue(any(event.outcome == "denied" for event in repository.audit_events))
            repository.close()

            reopened = SQLiteRegistryRepository(database)
            try:
                self.assertEqual({"BUS-A", "BUS-B"}, set(reopened.businesses))
                self.assertEqual({}, reopened.legal_entities)
                self.assertFalse(reopened.grants["GR-B"].active)
                self.assertIn("approval:APR-FIN", reopened.approvals)
                self.assertIn("APR-FIN", reopened.approval_requests)
                self.assertTrue(any(
                    event.action == "registry.create.business" and event.resource_id == "BUS-A"
                    for event in reopened.audit_events
                ))
            finally:
                reopened.close()


if __name__ == "__main__":
    unittest.main()
