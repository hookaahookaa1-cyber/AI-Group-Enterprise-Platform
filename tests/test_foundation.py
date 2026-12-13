import unittest

from group_foundation.errors import AccessDeniedError, InvalidRecordError
from group_foundation.models import Assignment, AssignmentStatus, Business, Company, Employee, Group, JobRole, LegalEntity, RolePermissionGrant, Scope
from group_foundation.repository import (
    ApprovalRecord,
    InMemoryRegistryRepository,
    PermissionGrant,
)
from group_foundation.services import AccessController, RegistryService


class FoundationTests(unittest.TestCase):
    def setUp(self):
        self.repo = InMemoryRegistryRepository()
        self.registry = RegistryService(self.repo)
        self.registry.register_group(Group("GRP-001", "AI Group"))
        self.registry.register_company(Company("CMP-001", "GRP-001", "Planned Company"))
        self.registry.register_business(Business("BUS-A", "GRP-001", "CMP-001", "Business A"))
        self.registry.register_business(Business("BUS-B", "GRP-001", "CMP-001", "Business B"))
        self.registry.register_employee(Employee('EMP-002', 'Assigned Employee'))
        self.registry.register_employee(Employee('EMP-003', 'Finance Employee'))
        self.registry.register_role(JobRole('ROLE-002', 'Assigned Role', None))
        self.registry.register_role(JobRole('ROLE-003', 'Finance Role', None))
        self.registry.register_assignment(Assignment('ASN-002', 'EMP-002', 'ROLE-002', Scope('GRP-001'), AssignmentStatus.ASSIGNED))
        self.registry.register_assignment(Assignment('ASN-003', 'EMP-003', 'ROLE-003', Scope('GRP-001'), AssignmentStatus.ASSIGNED))
        self.access = AccessController(self.repo)
        for permission, reserved in (
            ("business:read", False), ("finance.commit", True),
            ("legal.execute", True), ("contract.bind", True),
            ("subscription.activate", True), ("strategy.restructure", True),
            ("production.launch", True),
        ):
            self.access.create_permission_definition(
                permission_id=permission, description=f"Test permission {permission}",
                owner_reserved=reserved, actor_id="OWNER",
            )
            self.access.transition_permission_definition(
                permission, target="active", actor_id="OWNER",
            )
            if reserved:
                for business_id in ("BUS-A", "BUS-B"):
                    rule_id = f"AR-{permission}-{business_id}"
                    self.access.create_authority_rule(
                        rule_id=rule_id, action=permission,
                        scope_key=f"business:{business_id}",
                        approver_type="OWNER_ONLY",
                        independent_review_required=False, actor_id="OWNER",
                    )
                    self.access.transition_authority_rule(
                        rule_id, target="active", actor_id="OWNER",
                    )
        for role_id in ("ROLE-002", "ROLE-003"):
            for permission in ("business:read", "finance.commit", "legal.execute",
                               "contract.bind", "subscription.activate",
                               "strategy.restructure", "production.launch"):
                self.access.grant_role_permission(RolePermissionGrant(
                    f"RPM-{role_id}-{permission}", role_id, permission,
                    Scope("GRP-001"), "OWNER"
                ))

    def test_business_records_can_exist_without_legal_entity(self):
        self.assertIn("BUS-A", self.repo.businesses)
        self.assertEqual({}, self.repo.legal_entities)

    def test_legal_entity_requires_evidence_reference(self):
        with self.assertRaises(InvalidRecordError):
            self.registry.register_legal_entity(
                LegalEntity("LE-001", "CMP-001", "Registered Co", "EG", "")
            )

    def test_businesses_are_isolated_by_default(self):
        with self.assertRaises(AccessDeniedError):
            self.access.require("EMP-002", "business:read", "BUS-B")
        self.assertEqual("denied", self.repo.audit_events[-1].outcome)

    def test_explicit_owner_grant_allows_scoped_access_and_can_be_revoked(self):
        grant = PermissionGrant("GR-001", "EMP-002", "business:read", "BUS-B", "OWNER")
        self.access.grant_business_access(grant)
        self.access.require("EMP-002", "business:read", "BUS-B")
        self.access.revoke_business_access("GR-001", "OWNER")
        with self.assertRaises(AccessDeniedError):
            self.access.require("EMP-002", "business:read", "BUS-B")

    def test_non_owner_cannot_issue_cross_business_grant(self):
        grant = PermissionGrant("GR-002", "EMP-002", "business:read", "BUS-B", "EMP-001")
        with self.assertRaises(AccessDeniedError):
            self.access.grant_business_access(grant)

    def test_owner_reserved_action_needs_separate_explicit_approval(self):
        self.access.grant_business_access(
            PermissionGrant("GR-003", "EMP-003", "finance.commit", "BUS-A", "OWNER")
        )
        with self.assertRaises(AccessDeniedError):
            self.access.require("EMP-003", "finance.commit", "BUS-A")
        self.access.create_approval_request(
            request_id="APR-001", action="finance.commit", business_id="BUS-A",
            requester_id="EMP-003", preparer_id="EMP-003",
        )
        self.access.submit_approval_request("APR-001", actor_id="EMP-003")
        self.access.decide_approval_request(
            "APR-001", approver_id="OWNER", approved=True,
            reason="Owner approved through governed workflow",
        )
        self.access.require("EMP-003", "finance.commit", "BUS-A")

    def test_unregistered_employee_cannot_receive_a_grant(self):
        from group_foundation.errors import RecordNotFoundError
        with self.assertRaises(RecordNotFoundError):
            self.access.grant_business_access(PermissionGrant('GR-UNKNOWN', 'MISSING', 'business:read', 'BUS-A', 'OWNER'))

    def test_assignment_scope_limits_grants(self):
        self.registry.register_group(Group('GRP-OTHER', 'Other Group'))
        self.registry.register_company(Company('CMP-OTHER', 'GRP-OTHER', 'Other Company'))
        self.registry.register_business(Business('BUS-OTHER', 'GRP-OTHER', 'CMP-OTHER', 'Other Business'))
        with self.assertRaises(AccessDeniedError):
            self.access.grant_business_access(PermissionGrant('GR-OUTSIDE', 'EMP-002', 'business:read', 'BUS-OTHER', 'OWNER'))

    def test_group_mismatch_is_rejected(self):
        self.registry.register_group(Group("GRP-002", "Other Group"))
        self.registry.register_company(Company("CMP-002", "GRP-002", "Other Company"))
        with self.assertRaises(InvalidRecordError):
            self.registry.register_business(
                Business("BUS-X", "GRP-001", "CMP-002", "Invalid Cross-Group Business")
            )


    def test_legacy_allowed_path_fails_closed_when_typed_append_is_unconfirmed(self):
        from group_foundation.errors import AuditAppendNotConfirmedError
        from group_foundation.repository import AuditAppendReceipt, AuditAppendStatus, audit_event_content_sha256

        grant = PermissionGrant("GR-ALLOW-ACK", "EMP-002", "business:read", "BUS-A", "OWNER")
        self.access.grant_business_access(grant)

        def unknown_receipt(event):
            return AuditAppendReceipt(
                AuditAppendStatus.UNKNOWN, event.event_id,
                audit_event_content_sha256(event), "CALLER_TRANSACTION_ACTIVE",
            )

        self.repo.append_audit_once = unknown_receipt
        with self.assertRaises(AuditAppendNotConfirmedError):
            self.access.require("EMP-002", "business:read", "BUS-A")
        self.assertFalse(any(
            event.outcome == "allowed" and event.resource_id == "BUS-A"
            for event in self.repo.audit_events
        ))


if __name__ == "__main__":
    unittest.main()
