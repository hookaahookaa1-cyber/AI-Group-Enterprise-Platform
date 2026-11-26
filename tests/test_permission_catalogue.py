import unittest

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError, InvalidRecordError
from group_foundation.models import AssignmentStatus, Scope
from group_foundation.repository import ApprovalRecord


class PermissionCatalogueTests(unittest.TestCase):
    def setUp(self):
        self.app = FoundationApplication()
        self.app.create_group("G-1", "Group")
        self.app.create_company("C-1", "G-1", "Company")
        self.app.create_business("B-1", "G-1", "C-1", "Business")
        self.app.create_business("B-2", "G-1", "C-1", "Other Business")
        self.app.create_employee("E-1", "Employee")
        self.app.create_employee("E-PREPARER", "Independent Preparer")
        self.app.create_employee("E-REVIEWER", "Independent Reviewer")
        self.app.create_role("R-1", "Role")
        self.app.create_assignment(
            "A-1", "E-1", "R-1", Scope("G-1", "C-1", "B-1"),
            AssignmentStatus.ASSIGNED,
        )

    def _define(self, permission, owner_reserved=False):
        self.app.create_permission_definition(
            permission_id=permission, description=f"Test {permission}",
            owner_reserved=owner_reserved, actor_id="OWNER",
        )

    def test_catalogue_activation_required_and_retirement_revokes_effective_access(self):
        self._define("business:read")
        with self.assertRaises(AccessDeniedError):
            self.app.grant_role_permission(
                mapping_id="RPM-1", role_id="R-1", permission="business:read",
                scope=Scope("G-1", "C-1", "B-1"), approved_by="OWNER",
            )
        self.app.transition_permission_definition(
            "business:read", target="active", actor_id="OWNER",
        )
        self.app.grant_role_permission(
            mapping_id="RPM-1", role_id="R-1", permission="business:read",
            scope=Scope("G-1", "C-1", "B-1"), approved_by="OWNER",
        )
        self.app.grant_business_access(
            grant_id="GR-1", subject_id="E-1", permission="business:read",
            business_id="B-1", approved_by="OWNER",
        )
        self.app.check_business_access(
            actor_id="E-1", permission="business:read", business_id="B-1",
        )
        with self.assertRaises(InvalidRecordError):
            self.app.transition_permission_definition(
                "business:read", target="retired", actor_id="OWNER",
            )
        self.app.transition_permission_definition(
            "business:read", target="retired", actor_id="OWNER",
            reason="Permission no longer required",
        )
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access(
                actor_id="E-1", permission="business:read", business_id="B-1",
            )

    def test_only_owner_can_create_activate_or_retire_catalogue_entries(self):
        with self.assertRaises(AccessDeniedError):
            self.app.create_permission_definition(
                permission_id="business:read", description="Read",
                owner_reserved=False, actor_id="E-1",
            )
        self._define("business:read")
        with self.assertRaises(AccessDeniedError):
            self.app.transition_permission_definition(
                "business:read", target="active", actor_id="E-1",
            )


    def test_reserved_approval_requires_active_matching_authority_rule(self):
        self._define("finance.commit", owner_reserved=True)
        self.app.transition_permission_definition(
            "finance.commit", target="active", actor_id="OWNER",
        )
        with self.assertRaises(AccessDeniedError):
            self.app.access.record_owner_approval(ApprovalRecord(
                "APP-NO-RULE", "finance.commit", "business:B-1", "OWNER", True,
            ))
        self.app.create_authority_rule(
            rule_id="AR-FIN-B1", action="finance.commit",
            scope_key="business:B-1", approver_type="OWNER_ONLY",
            independent_review_required=True, actor_id="OWNER",
        )
        with self.assertRaises(AccessDeniedError):
            self.app.access.record_owner_approval(ApprovalRecord(
                "APP-DRAFT-RULE", "finance.commit", "business:B-1", "OWNER", True,
            ))
        self.app.transition_authority_rule(
            "AR-FIN-B1", target="active", actor_id="OWNER",
        )
        with self.assertRaises(AccessDeniedError):
            self.app.access.record_owner_approval(ApprovalRecord(
                "APP-MISSING-REVIEW", "finance.commit", "business:B-1", "OWNER", True,
            ))
        with self.assertRaises(AccessDeniedError):
            self.app.access.record_owner_approval(ApprovalRecord(
                "APP-NO-SOD", "finance.commit", "business:B-1", "OWNER", True,
                "E-PREPARER", "E-PREPARER",
            ))
        with self.assertRaises(AccessDeniedError):
            self.app.access.record_owner_approval(ApprovalRecord(
                "APP-WRONG-SCOPE", "finance.commit", "business:B-2", "OWNER", True,
                "E-PREPARER", "E-REVIEWER",
            ))
        self.app.access.record_owner_approval(ApprovalRecord(
            "APP-VALID", "finance.commit", "business:B-1", "OWNER", True, "E-PREPARER", "E-REVIEWER",
        ))

    def test_only_owner_can_manage_authority_rules_and_delegation_is_not_enabled(self):
        self._define("finance.commit", owner_reserved=True)
        self.app.transition_permission_definition(
            "finance.commit", target="active", actor_id="OWNER",
        )
        with self.assertRaises(AccessDeniedError):
            self.app.create_authority_rule(
                rule_id="AR-NONOWNER", action="finance.commit",
                scope_key="business:B-1", approver_type="OWNER_ONLY",
                independent_review_required=True, actor_id="E-1",
            )
        with self.assertRaises(InvalidRecordError):
            self.app.create_authority_rule(
                rule_id="AR-DELEGATED", action="finance.commit",
                scope_key="business:B-1", approver_type="ROLE_BASED",
                independent_review_required=True, actor_id="OWNER",
            )

    def test_owner_reserved_permission_requires_separate_scoped_owner_approval(self):
        self._define("finance.commit", owner_reserved=True)
        self.app.transition_permission_definition(
            "finance.commit", target="active", actor_id="OWNER",
        )
        self.app.grant_role_permission(
            mapping_id="RPM-FIN", role_id="R-1", permission="finance.commit",
            scope=Scope("G-1", "C-1", "B-1"), approved_by="OWNER",
        )
        self.app.grant_business_access(
            grant_id="GR-FIN", subject_id="E-1", permission="finance.commit",
            business_id="B-1", approved_by="OWNER",
        )
        with self.assertRaises(AccessDeniedError):
            self.app.check_business_access(
                actor_id="E-1", permission="finance.commit", business_id="B-1",
            )
        self.app.create_authority_rule(
            rule_id="AR-FIN-B1", action="finance.commit",
            scope_key="business:B-1", approver_type="OWNER_ONLY",
            independent_review_required=True, actor_id="OWNER",
        )
        self.app.transition_authority_rule(
            "AR-FIN-B1", target="active", actor_id="OWNER",
        )
        self.app.access.record_owner_approval(ApprovalRecord(
            "APP-FIN", "finance.commit", "business:B-1", "OWNER", True, "E-PREPARER", "E-REVIEWER",
        ))
        self.app.check_business_access(
            actor_id="E-1", permission="finance.commit", business_id="B-1",
        )


if __name__ == "__main__":
    unittest.main()
